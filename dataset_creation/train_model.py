"""
Model Training Pipeline
Trains speech recognition + emotion detection + threat classification
"""
import json
from pathlib import Path
import logging
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
import torchaudio
from transformers import Wav2Vec2Processor, Wav2Vec2ForSequenceClassification
from sklearn.model_selection import train_test_split

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AudioDataset(Dataset):
    """Custom dataset for audio classification"""
    
    def __init__(self, metadata_list, processor):
        self.metadata = metadata_list
        self.processor = processor
        
        # Create label mappings
        self.emotion_labels = list(set(m['emotion'] for m in metadata_list))
        self.threat_labels = list(set(m['threat_level'] for m in metadata_list))
        
        self.emotion_to_id = {label: i for i, label in enumerate(self.emotion_labels)}
        self.threat_to_id = {label: i for i, label in enumerate(self.threat_labels)}
    
    def __len__(self):
        return len(self.metadata)
    
    def __getitem__(self, idx):
        sample = self.metadata[idx]
        
        # Load audio
        audio_path = Path("training_data") / sample['audio_file']
        waveform, sample_rate = torchaudio.load(audio_path)
        
        # Resample if needed (Wav2Vec2 expects 16kHz)
        if sample_rate != 16000:
            resampler = torchaudio.transforms.Resample(sample_rate, 16000)
            waveform = resampler(waveform)
        
        # Convert to mono if stereo
        if waveform.shape[0] > 1:
            waveform = torch.mean(waveform, dim=0, keepdim=True)
        
        # Process audio
        inputs = self.processor(
            waveform.squeeze().numpy(),
            sampling_rate=16000,
            return_tensors="pt",
            padding=True
        )
        
        return {
            'input_values': inputs.input_values.squeeze(),
            'emotion_label': self.emotion_to_id[sample['emotion']],
            'threat_label': self.threat_to_id[sample['threat_level']],
            'text': sample['text']
        }

class MultiTaskModel(nn.Module):
    """Multi-task model for emotion + threat detection"""
    
    def __init__(self, num_emotions, num_threats):
        super().__init__()
        
        # Load pre-trained Wav2Vec2 base model
        from transformers import Wav2Vec2Model
        self.wav2vec2 = Wav2Vec2Model.from_pretrained("facebook/wav2vec2-base")
        
        # Classification heads (768 is Wav2Vec2 hidden size)
        self.emotion_head = nn.Linear(768, num_emotions)
        self.threat_head = nn.Linear(768, num_threats)
    
    def forward(self, input_values):
        # Get Wav2Vec2 hidden states
        outputs = self.wav2vec2(input_values)
        hidden_states = outputs.last_hidden_state
        
        # Pool hidden states (mean pooling)
        pooled = torch.mean(hidden_states, dim=1)
        
        # Emotion classification
        emotion_logits = self.emotion_head(pooled)
        
        # Threat classification
        threat_logits = self.threat_head(pooled)
        
        return emotion_logits, threat_logits

class ModelTrainer:
    def __init__(self, data_dir: str = "training_data"):
        self.data_dir = Path(data_dir)
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        logger.info(f"Using device: {self.device}")
        
        # Load processor
        self.processor = Wav2Vec2Processor.from_pretrained("facebook/wav2vec2-base")
    
    def load_dataset(self):
        """Load training dataset"""
        dataset_file = self.data_dir / "metadata" / "complete_dataset.json"
        
        with open(dataset_file, 'r', encoding='utf-8') as f:
            metadata = json.load(f)
        
        logger.info(f"Loaded {len(metadata)} samples")
        return metadata
    
    def collate_fn(self, batch):
        """Custom collate function to pad audio tensors"""
        # Find max length in batch
        max_length = max(item['input_values'].shape[0] for item in batch)
        
        # Pad all tensors to max length
        padded_inputs = []
        emotion_labels = []
        threat_labels = []
        texts = []
        
        for item in batch:
            input_values = item['input_values']
            
            # Pad to max length
            if input_values.shape[0] < max_length:
                padding = torch.zeros(max_length - input_values.shape[0])
                input_values = torch.cat([input_values, padding])
            
            padded_inputs.append(input_values)
            emotion_labels.append(item['emotion_label'])
            threat_labels.append(item['threat_label'])
            texts.append(item['text'])
        
        return {
            'input_values': torch.stack(padded_inputs),
            'emotion_label': torch.tensor(emotion_labels),
            'threat_label': torch.tensor(threat_labels),
            'text': texts
        }
    
    def prepare_data(self, metadata):
        """Prepare train/val split"""
        train_meta, val_meta = train_test_split(
            metadata, 
            test_size=0.2, 
            random_state=42
        )
        
        train_dataset = AudioDataset(train_meta, self.processor)
        val_dataset = AudioDataset(val_meta, self.processor)
        
        train_loader = DataLoader(
            train_dataset, 
            batch_size=8, 
            shuffle=True,
            collate_fn=self.collate_fn
        )
        val_loader = DataLoader(
            val_dataset, 
            batch_size=8, 
            shuffle=False,
            collate_fn=self.collate_fn
        )
        
        return train_loader, val_loader, train_dataset
    
    def train(self, epochs: int = 10):
        """Train the model"""
        logger.info("\n=== Starting Training ===\n")
        
        # Load data
        metadata = self.load_dataset()
        train_loader, val_loader, train_dataset = self.prepare_data(metadata)
        
        # Create model
        model = MultiTaskModel(
            num_emotions=len(train_dataset.emotion_labels),
            num_threats=len(train_dataset.threat_labels)
        ).to(self.device)
        
        # Optimizer and loss
        optimizer = torch.optim.AdamW(model.parameters(), lr=1e-4)
        emotion_criterion = nn.CrossEntropyLoss()
        threat_criterion = nn.CrossEntropyLoss()
        
        # Training loop
        for epoch in range(epochs):
            model.train()
            total_loss = 0
            
            for batch in train_loader:
                input_values = batch['input_values'].to(self.device)
                emotion_labels = batch['emotion_label'].to(self.device)
                threat_labels = batch['threat_label'].to(self.device)
                
                # Forward pass
                emotion_logits, threat_logits = model(input_values)
                
                # Calculate losses
                emotion_loss = emotion_criterion(emotion_logits, emotion_labels)
                threat_loss = threat_criterion(threat_logits, threat_labels)
                loss = emotion_loss + threat_loss
                
                # Backward pass
                optimizer.zero_grad()
                loss.backward()
                optimizer.step()
                
                total_loss += loss.item()
            
            avg_loss = total_loss / len(train_loader)
            logger.info(f"Epoch {epoch+1}/{epochs} - Loss: {avg_loss:.4f}")
            
            # Validation
            if (epoch + 1) % 2 == 0:
                self.validate(model, val_loader)
        
        # Save model
        self.save_model(model, train_dataset)
        
        logger.info("\n✓ Training Complete!")
    
    def validate(self, model, val_loader):
        """Validate the model"""
        model.eval()
        correct_emotion = 0
        correct_threat = 0
        total = 0
        
        with torch.no_grad():
            for batch in val_loader:
                input_values = batch['input_values'].to(self.device)
                emotion_labels = batch['emotion_label'].to(self.device)
                threat_labels = batch['threat_label'].to(self.device)
                
                emotion_logits, threat_logits = model(input_values)
                
                emotion_pred = torch.argmax(emotion_logits, dim=1)
                threat_pred = torch.argmax(threat_logits, dim=1)
                
                correct_emotion += (emotion_pred == emotion_labels).sum().item()
                correct_threat += (threat_pred == threat_labels).sum().item()
                total += emotion_labels.size(0)
        
        emotion_acc = 100 * correct_emotion / total
        threat_acc = 100 * correct_threat / total
        
        logger.info(f"Validation - Emotion Acc: {emotion_acc:.2f}%, Threat Acc: {threat_acc:.2f}%")
    
    def save_model(self, model, dataset):
        """Save trained model"""
        save_dir = Path("trained_models")
        save_dir.mkdir(exist_ok=True)
        
        # Save model weights
        torch.save(model.state_dict(), save_dir / "alm_model.pt")
        
        # Save label mappings
        label_mapping = {
            "emotion_labels": dataset.emotion_labels,
            "threat_labels": dataset.threat_labels,
            "emotion_to_id": dataset.emotion_to_id,
            "threat_to_id": dataset.threat_to_id
        }
        
        with open(save_dir / "label_mapping.json", 'w') as f:
            json.dump(label_mapping, f, indent=2)
        
        logger.info(f"✓ Model saved to {save_dir}")

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Train ALM model")
    parser.add_argument('--epochs', type=int, default=10, help='Number of training epochs')
    args = parser.parse_args()
    
    trainer = ModelTrainer()
    trainer.train(epochs=args.epochs)
