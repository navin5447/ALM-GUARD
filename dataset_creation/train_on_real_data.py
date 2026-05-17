"""
Train emotion and threat detection model on real audio dataset
"""
import os
import json
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from transformers import Wav2Vec2Processor, Wav2Vec2Model
import librosa
import numpy as np
from pathlib import Path
from tqdm import tqdm
import argparse
from sklearn.model_selection import train_test_split

class AudioEmotionThreatModel(nn.Module):
    """Multi-task model for emotion and threat detection"""
    def __init__(self, num_emotions=7, num_threat_levels=4):
        super().__init__()
        self.wav2vec = Wav2Vec2Model.from_pretrained("facebook/wav2vec2-base")
        
        # Freeze wav2vec initially (optional: can unfreeze later for fine-tuning)
        for param in self.wav2vec.parameters():
            param.requires_grad = False
        
        hidden_size = self.wav2vec.config.hidden_size  # 768
        
        # Emotion classification head
        self.emotion_classifier = nn.Sequential(
            nn.Linear(hidden_size, 256),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(256, num_emotions)
        )
        
        # Threat level classification head
        self.threat_classifier = nn.Sequential(
            nn.Linear(hidden_size, 256),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(256, num_threat_levels)
        )
    
    def forward(self, input_values, attention_mask=None):
        outputs = self.wav2vec(input_values, attention_mask=attention_mask)
        hidden_states = outputs.last_hidden_state
        
        # Pool over time dimension
        pooled = hidden_states.mean(dim=1)
        
        emotion_logits = self.emotion_classifier(pooled)
        threat_logits = self.threat_classifier(pooled)
        
        return emotion_logits, threat_logits


class RealAudioDataset(Dataset):
    """Dataset loader for preprocessed audio with transcripts"""
    def __init__(self, metadata_list, data_dir, processor, max_length=16000*10):
        self.metadata_list = metadata_list
        self.data_dir = Path(data_dir)
        self.processor = processor
        self.max_length = max_length
        
        # Emotion and threat labels (synthetic for now - will be improved)
        self.emotions = ['neutral', 'happy', 'sad', 'angry', 'fearful', 'surprised', 'disgusted']
        self.threat_levels = ['none', 'low', 'medium', 'high']
    
    def __len__(self):
        return len(self.metadata_list)
    
    def _assign_labels(self, text, language, duration):
        """Assign synthetic labels based on text analysis (placeholder)"""
        text_lower = text.lower()
        
        # Simple keyword-based emotion detection
        emotion = 'neutral'
        if any(word in text_lower for word in ['help', 'emergency', 'danger', 'scared']):
            emotion = 'fearful'
        elif any(word in text_lower for word in ['angry', 'hate', 'mad', 'furious']):
            emotion = 'angry'
        elif any(word in text_lower for word in ['sad', 'cry', 'depressed', 'sorry']):
            emotion = 'sad'
        elif any(word in text_lower for word in ['happy', 'joy', 'glad', 'excited']):
            emotion = 'happy'
        
        # Simple threat level detection
        threat = 'none'
        if any(word in text_lower for word in ['kill', 'attack', 'bomb', 'weapon', 'threat']):
            threat = 'high'
        elif any(word in text_lower for word in ['danger', 'emergency', 'help', 'scared']):
            threat = 'medium'
        elif any(word in text_lower for word in ['worry', 'concern', 'problem']):
            threat = 'low'
        
        return self.emotions.index(emotion), self.threat_levels.index(threat)
    
    def __getitem__(self, idx):
        metadata = self.metadata_list[idx]
        
        # Load audio file - metadata has "data\ta_in_male\file.wav", we need just "ta_in_male\file.wav"
        original_file = metadata['original_file'].replace('\\', '/')
        original_path = Path(original_file)
        
        if original_path.parts[0] == 'data':
            # Strip "data" prefix since data_dir already points to the data folder
            relative_path = Path(*original_path.parts[1:])
        else:
            relative_path = original_path
        
        audio_path = self.data_dir / relative_path
        
        # Debug: print path if file doesn't exist
        if not audio_path.exists():
            print(f"Warning: File not found at {audio_path}")
            print(f"  data_dir: {self.data_dir}")
            print(f"  relative_path: {relative_path}")
            raise FileNotFoundError(f"Audio file not found: {audio_path}")
        
        audio, sr = librosa.load(str(audio_path), sr=16000)
        
        # Truncate or pad
        if len(audio) > self.max_length:
            audio = audio[:self.max_length]
        elif len(audio) < self.max_length:
            audio = np.pad(audio, (0, self.max_length - len(audio)))
        
        # Process audio
        inputs = self.processor(audio, sampling_rate=16000, return_tensors="pt", padding=True)
        
        # Create attention mask (1 for real values, 0 for padding)
        attention_mask = torch.ones(inputs.input_values.shape[1], dtype=torch.long)
        
        # Assign labels
        emotion_label, threat_label = self._assign_labels(
            metadata['text'], 
            metadata['language'], 
            metadata['duration']
        )
        
        return {
            'input_values': inputs.input_values.squeeze(0),
            'attention_mask': attention_mask,
            'emotion_label': emotion_label,
            'threat_label': threat_label,
            'text': metadata['text']
        }


def collate_fn(batch):
    """Custom collate function to handle variable length audio"""
    input_values = torch.stack([item['input_values'] for item in batch])
    attention_mask = torch.stack([item['attention_mask'] for item in batch])
    emotion_labels = torch.tensor([item['emotion_label'] for item in batch])
    threat_labels = torch.tensor([item['threat_label'] for item in batch])
    
    return {
        'input_values': input_values,
        'attention_mask': attention_mask,
        'emotion_labels': emotion_labels,
        'threat_labels': threat_labels
    }


def train_epoch(model, dataloader, optimizer, criterion, device):
    """Train for one epoch"""
    model.train()
    total_loss = 0
    emotion_correct = 0
    threat_correct = 0
    total_samples = 0
    
    progress_bar = tqdm(dataloader, desc="Training")
    for batch in progress_bar:
        input_values = batch['input_values'].to(device)
        attention_mask = batch['attention_mask'].to(device)
        emotion_labels = batch['emotion_labels'].to(device)
        threat_labels = batch['threat_labels'].to(device)
        
        optimizer.zero_grad()
        
        emotion_logits, threat_logits = model(input_values, attention_mask)
        
        emotion_loss = criterion(emotion_logits, emotion_labels)
        threat_loss = criterion(threat_logits, threat_labels)
        loss = emotion_loss + threat_loss
        
        loss.backward()
        optimizer.step()
        
        total_loss += loss.item()
        
        # Calculate accuracy
        emotion_preds = emotion_logits.argmax(dim=1)
        threat_preds = threat_logits.argmax(dim=1)
        emotion_correct += (emotion_preds == emotion_labels).sum().item()
        threat_correct += (threat_preds == threat_labels).sum().item()
        total_samples += emotion_labels.size(0)
        
        progress_bar.set_postfix({
            'loss': f'{loss.item():.4f}',
            'emotion_acc': f'{emotion_correct/total_samples:.2%}',
            'threat_acc': f'{threat_correct/total_samples:.2%}'
        })
    
    return total_loss / len(dataloader), emotion_correct / total_samples, threat_correct / total_samples


def validate(model, dataloader, criterion, device):
    """Validate the model"""
    model.eval()
    total_loss = 0
    emotion_correct = 0
    threat_correct = 0
    total_samples = 0
    
    with torch.no_grad():
        for batch in tqdm(dataloader, desc="Validating"):
            input_values = batch['input_values'].to(device)
            attention_mask = batch['attention_mask'].to(device)
            emotion_labels = batch['emotion_labels'].to(device)
            threat_labels = batch['threat_labels'].to(device)
            
            emotion_logits, threat_logits = model(input_values, attention_mask)
            
            emotion_loss = criterion(emotion_logits, emotion_labels)
            threat_loss = criterion(threat_logits, threat_labels)
            loss = emotion_loss + threat_loss
            
            total_loss += loss.item()
            
            emotion_preds = emotion_logits.argmax(dim=1)
            threat_preds = threat_logits.argmax(dim=1)
            emotion_correct += (emotion_preds == emotion_labels).sum().item()
            threat_correct += (threat_preds == threat_labels).sum().item()
            total_samples += emotion_labels.size(0)
    
    return total_loss / len(dataloader), emotion_correct / total_samples, threat_correct / total_samples


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--data_dir', type=str, default=r'C:\Users\Navinkumar\Downloads\ALM\data', help='Directory with raw audio files')
    parser.add_argument('--metadata', type=str, default='processed_dataset/metadata/complete_dataset.json', 
                       help='Path to metadata JSON')
    parser.add_argument('--output_dir', type=str, default='../trained_models', help='Output directory for model')
    parser.add_argument('--batch_size', type=int, default=8, help='Batch size')
    parser.add_argument('--epochs', type=int, default=10, help='Number of epochs')
    parser.add_argument('--lr', type=float, default=1e-4, help='Learning rate')
    parser.add_argument('--max_samples', type=int, default=None, help='Limit number of samples for testing')
    parser.add_argument('--resume', action='store_true', help='Resume training from last checkpoint')
    args = parser.parse_args()
    
    print("=" * 60)
    print("ALM Guard - Real Dataset Training")
    print("=" * 60)
    
    # Load metadata
    print(f"\n[1/6] Loading metadata from {args.metadata}...")
    with open(args.metadata, 'r', encoding='utf-8') as f:
        metadata = json.load(f)
    
    if args.max_samples:
        metadata = metadata[:args.max_samples]
    
    print(f"✓ Loaded {len(metadata)} samples")
    
    # Split train/validation
    print("\n[2/6] Splitting dataset (80% train, 20% validation)...")
    train_metadata, val_metadata = train_test_split(metadata, test_size=0.2, random_state=42)
    print(f"✓ Train: {len(train_metadata)} samples")
    print(f"✓ Val:   {len(val_metadata)} samples")
    
    # Initialize processor and model
    print("\n[3/6] Initializing Wav2Vec2 processor and model...")
    processor = Wav2Vec2Processor.from_pretrained("facebook/wav2vec2-base")
    model = AudioEmotionThreatModel()
    
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f"✓ Using device: {device}")
    model.to(device)
    
    # Create datasets
    print("\n[4/6] Creating datasets...")
    train_dataset = RealAudioDataset(train_metadata, args.data_dir, processor)
    val_dataset = RealAudioDataset(val_metadata, args.data_dir, processor)
    
    train_loader = DataLoader(train_dataset, batch_size=args.batch_size, shuffle=True, 
                             collate_fn=collate_fn, num_workers=0)
    val_loader = DataLoader(val_dataset, batch_size=args.batch_size, shuffle=False, 
                           collate_fn=collate_fn, num_workers=0)
    print(f"✓ Train batches: {len(train_loader)}")
    print(f"✓ Val batches:   {len(val_loader)}")
    
    # Setup training
    print("\n[5/6] Setting up training...")
    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=args.lr)
    
    # Resume from checkpoint if requested
    start_epoch = 0
    best_val_loss = float('inf')
    checkpoint_path = Path(args.output_dir) / 'alm_real_model.pt'
    
    if args.resume and checkpoint_path.exists():
        print(f"✓ Loading checkpoint from {checkpoint_path}...")
        checkpoint = torch.load(checkpoint_path, map_location=device)
        model.load_state_dict(checkpoint['model_state_dict'])
        optimizer.load_state_dict(checkpoint['optimizer_state_dict'])
        start_epoch = checkpoint['epoch'] + 1
        best_val_loss = checkpoint['val_loss']
        print(f"✓ Resuming from epoch {start_epoch + 1}")
        print(f"✓ Previous best val loss: {best_val_loss:.4f}")
    
    print(f"✓ Optimizer: Adam (lr={args.lr})")
    print(f"✓ Criterion: CrossEntropyLoss")
    print(f"✓ Epochs: {args.epochs}")
    
    # Training loop
    print("\n[6/6] Starting training...")
    print("=" * 60)
    
    for epoch in range(start_epoch, args.epochs):
        print(f"\nEpoch {epoch+1}/{args.epochs}")
        print("-" * 60)
        
        train_loss, train_emotion_acc, train_threat_acc = train_epoch(
            model, train_loader, optimizer, criterion, device
        )
        
        val_loss, val_emotion_acc, val_threat_acc = validate(
            model, val_loader, criterion, device
        )
        
        print(f"\nResults:")
        print(f"  Train Loss: {train_loss:.4f} | Emotion Acc: {train_emotion_acc:.2%} | Threat Acc: {train_threat_acc:.2%}")
        print(f"  Val Loss:   {val_loss:.4f} | Emotion Acc: {val_emotion_acc:.2%} | Threat Acc: {val_threat_acc:.2%}")
        
        # Save best model
        if val_loss < best_val_loss:
            best_val_loss = val_loss
            output_path = Path(args.output_dir) / 'alm_real_model.pt'
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            torch.save({
                'epoch': epoch,
                'model_state_dict': model.state_dict(),
                'optimizer_state_dict': optimizer.state_dict(),
                'val_loss': val_loss,
                'emotion_acc': val_emotion_acc,
                'threat_acc': val_threat_acc,
            }, output_path)
            print(f"  ✓ Saved best model to {output_path}")
    
    print("\n" + "=" * 60)
    print("Training complete!")
    print(f"Best validation loss: {best_val_loss:.4f}")
    print(f"Model saved to: {output_path}")
    print("=" * 60)


if __name__ == '__main__':
    main()
