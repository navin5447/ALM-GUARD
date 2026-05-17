"""
Inference module for ALM Guard trained model
"""
import torch
import torch.nn as nn
from transformers import Wav2Vec2Processor, Wav2Vec2Model
import librosa
import numpy as np
from pathlib import Path


class AudioEmotionThreatModel(nn.Module):
    """Multi-task model for emotion and threat detection"""
    def __init__(self, num_emotions=7, num_threat_levels=4):
        super().__init__()
        self.wav2vec = Wav2Vec2Model.from_pretrained("facebook/wav2vec2-base")
        
        # Freeze wav2vec initially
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


class ALMGuardInference:
    """Inference class for ALM Guard model"""
    
    EMOTIONS = ['neutral', 'happy', 'sad', 'angry', 'fearful', 'surprised', 'disgusted']
    THREAT_LEVELS = ['none', 'low', 'medium', 'high']
    
    def __init__(self, model_path, device='cpu'):
        self.device = torch.device(device)
        
        # Load processor
        print("Loading Wav2Vec2 processor...")
        self.processor = Wav2Vec2Processor.from_pretrained("facebook/wav2vec2-base")
        
        # Load model
        print(f"Loading trained model from {model_path}...")
        self.model = AudioEmotionThreatModel()
        checkpoint = torch.load(model_path, map_location=self.device)
        self.model.load_state_dict(checkpoint['model_state_dict'])
        self.model.to(self.device)
        self.model.eval()
        
        print(f"Model loaded successfully! (Epoch {checkpoint['epoch']})")
        print(f"  Emotion Acc: {checkpoint.get('emotion_acc', 0):.2%}")
        print(f"  Threat Acc:  {checkpoint.get('threat_acc', 0):.2%}")
    
    def preprocess_audio(self, audio_path, max_length=16000*10):
        """Load and preprocess audio file"""
        # Load audio
        audio, sr = librosa.load(audio_path, sr=16000)
        
        # Truncate or pad
        if len(audio) > max_length:
            audio = audio[:max_length]
        elif len(audio) < max_length:
            audio = np.pad(audio, (0, max_length - len(audio)))
        
        # Process with Wav2Vec2 processor
        inputs = self.processor(audio, sampling_rate=16000, return_tensors="pt", padding=True)
        
        return inputs.input_values.to(self.device)
    
    def predict(self, audio_path):
        """
        Predict emotion and threat level from audio file
        
        Args:
            audio_path: Path to audio file
            
        Returns:
            dict with emotion and threat predictions
        """
        # Preprocess audio
        input_values = self.preprocess_audio(audio_path)
        
        # Run inference
        with torch.no_grad():
            emotion_logits, threat_logits = self.model(input_values)
            
            # Get probabilities
            emotion_probs = torch.softmax(emotion_logits, dim=1)
            threat_probs = torch.softmax(threat_logits, dim=1)
            
            # Get predictions
            emotion_idx = emotion_logits.argmax(dim=1).item()
            threat_idx = threat_logits.argmax(dim=1).item()
            
            # Get confidence scores
            emotion_confidence = emotion_probs[0, emotion_idx].item()
            threat_confidence = threat_probs[0, threat_idx].item()
        
        return {
            'emotion': {
                'label': self.EMOTIONS[emotion_idx],
                'confidence': emotion_confidence,
                'probabilities': {
                    emotion: prob.item() 
                    for emotion, prob in zip(self.EMOTIONS, emotion_probs[0])
                }
            },
            'threat': {
                'level': self.THREAT_LEVELS[threat_idx],
                'confidence': threat_confidence,
                'probabilities': {
                    level: prob.item() 
                    for level, prob in zip(self.THREAT_LEVELS, threat_probs[0])
                }
            }
        }
    
    def predict_batch(self, audio_paths):
        """Predict for multiple audio files"""
        return [self.predict(path) for path in audio_paths]


# Global model instance (loaded once when server starts)
_model_instance = None

def get_model(model_path='trained_models/alm_real_model.pt'):
    """Get or initialize the global model instance"""
    global _model_instance
    if _model_instance is None:
        _model_instance = ALMGuardInference(model_path)
    return _model_instance


if __name__ == '__main__':
    # Test inference
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python inference.py <audio_file>")
        sys.exit(1)
    
    audio_file = sys.argv[1]
    
    # Load model
    model = ALMGuardInference('../trained_models/alm_real_model.pt')
    
    # Run prediction
    print(f"\nAnalyzing: {audio_file}")
    print("-" * 60)
    
    result = model.predict(audio_file)
    
    print(f"\nEmotion: {result['emotion']['label']} ({result['emotion']['confidence']:.2%} confidence)")
    print(f"Threat:  {result['threat']['level']} ({result['threat']['confidence']:.2%} confidence)")
    
    print("\nEmotion Probabilities:")
    for emotion, prob in result['emotion']['probabilities'].items():
        print(f"  {emotion:12s}: {prob:.2%}")
    
    print("\nThreat Probabilities:")
    for level, prob in result['threat']['probabilities'].items():
        print(f"  {level:12s}: {prob:.2%}")
