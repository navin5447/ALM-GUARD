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
        # Load audio
        audio, sr = librosa.load(audio_path, sr=16000)
        
        # Calculate RMS energy for shouting/loud sound detection
        rms = np.sqrt(np.mean(audio**2)) if len(audio) > 0 else 0.0
        
        # Preprocess audio for neural network
        max_length = 16000 * 10
        if len(audio) > max_length:
            audio_padded = audio[:max_length]
        else:
            audio_padded = np.pad(audio, (0, max_length - len(audio)))
            
        inputs = self.processor(audio_padded, sampling_rate=16000, return_tensors="pt", padding=True)
        input_values = inputs.input_values.to(self.device)
        
        # Run inference
        with torch.no_grad():
            emotion_logits, threat_logits = self.model(input_values)
            
            # Get probabilities
            emotion_probs = torch.softmax(emotion_logits, dim=1)
            threat_probs = torch.softmax(threat_logits, dim=1)
        
        # Convert to editable numpy arrays
        emo_p = emotion_probs[0].cpu().numpy().copy()
        thr_p = threat_probs[0].cpu().numpy().copy()
        
        # Indices mapping:
        # EMOTIONS = ['neutral', 'happy', 'sad', 'angry', 'fearful', 'surprised', 'disgusted']
        # THREAT_LEVELS = ['none', 'low', 'medium', 'high']
        neutral_idx = 0
        happy_idx = 1
        sad_idx = 2
        angry_idx = 3
        fearful_idx = 4
        
        none_idx = 0
        low_idx = 1
        medium_idx = 2
        high_idx = 3
        
        # 1. Volume-based adjustment (shouting/screaming)
        if rms > 0.08:
            emo_p[angry_idx] += 0.4
            emo_p[fearful_idx] += 0.3
            emo_p[neutral_idx] -= 0.5
            
            thr_p[high_idx] += 0.3
            thr_p[medium_idx] += 0.3
            thr_p[none_idx] -= 0.5
            
        # 2. Keyword-based analysis from audio transcription (transcribed via Whisper engine)
        transcript = ""
        try:
            from modules.speech.whisper_engine import get_whisper_engine
            engine = get_whisper_engine()
            tx_result = engine.transcribe_audio(audio_path, diarize=False)
            transcript = tx_result.get("transcript", "").lower()
        except Exception as e:
            # Fallback if Whisper is busy or offline
            pass
            
        if transcript:
            fearful_words = ['help', 'danger', 'scared', 'afraid', 'rescue', 'panic', 'உதவி', 'ஆபத்து', 'பயம்', 'காப்பாற்று', 'मदद', 'खतरा', 'डर', 'बचाओ', 'సహాయం', 'ప్రమాదం', 'భయం']
            angry_words = ['angry', 'hate', 'mad', 'furious', 'kill', 'attack', 'fight', 'கொலை', 'அடி', 'தாக்கு', 'கோபம்', 'வெறுப்பு', 'गुस्सा', 'मारो', 'हत्या', 'కోపం', 'చంపడం']
            sad_words = ['sad', 'cry', 'depressed', 'sorry', 'pain', 'அழு', 'சோகம்', 'வருத்தம்', 'रोना', 'दुख', 'ఏడవడం', 'విచారం']
            happy_words = ['happy', 'joy', 'glad', 'excited', 'great', 'awesome', 'மகிழ்ச்சி', 'சந்தோஷம்', 'நன்றி', 'खुश', 'अच्छा', 'ధన్యవాదాలు']

            high_threat_words = ['kill', 'attack', 'bomb', 'weapon', 'gun', 'terrorist', 'shoot', 'கொலை', 'தாக்கு', 'குண்டு', 'ஆயுதம்', 'துப்பாக்கி', 'बम', 'हत्या', 'हमला', 'हथियार', 'చంపడం', 'బాంబు']
            medium_threat_words = ['danger', 'emergency', 'help', 'scared', 'fire', 'smoke', 'siren', 'ஆபத்து', 'உதவி', 'தீ', 'போலீஸ்', 'खतरा', 'मदद', 'आग', 'पुलिस', 'సహాయం', 'ప్రమాదం']
            low_threat_words = ['worry', 'concern', 'problem', 'worse', 'வருத்தம்', 'பிரச்சனை', 'चिंता', 'समस्या', 'ఆందోళన', 'సమస్య']
            
            # Boost emotions
            if any(w in transcript for w in fearful_words):
                emo_p[fearful_idx] += 0.6
                emo_p[neutral_idx] -= 0.5
            if any(w in transcript for w in angry_words):
                emo_p[angry_idx] += 0.6
                emo_p[neutral_idx] -= 0.5
            if any(w in transcript for w in sad_words):
                emo_p[sad_idx] += 0.6
                emo_p[neutral_idx] -= 0.5
            if any(w in transcript for w in happy_words):
                emo_p[happy_idx] += 0.6
                emo_p[neutral_idx] -= 0.5
                
            # Boost threats
            if any(w in transcript for w in high_threat_words):
                thr_p[high_idx] += 0.7
                thr_p[none_idx] -= 0.6
            elif any(w in transcript for w in medium_threat_words):
                thr_p[medium_idx] += 0.6
                thr_p[none_idx] -= 0.5
            elif any(w in transcript for w in low_threat_words):
                thr_p[low_idx] += 0.5
                thr_p[none_idx] -= 0.3
                
        # Normalization and argmax
        emo_p = np.clip(emo_p, 0.0, None)
        if np.sum(emo_p) > 0:
            emo_p = emo_p / np.sum(emo_p)
            
        thr_p = np.clip(thr_p, 0.0, None)
        if np.sum(thr_p) > 0:
            thr_p = thr_p / np.sum(thr_p)
            
        emotion_idx = int(np.argmax(emo_p))
        emotion_confidence = float(emo_p[emotion_idx])
        
        threat_idx = int(np.argmax(thr_p))
        threat_confidence = float(thr_p[threat_idx])
        
        return {
            'emotion': {
                'label': self.EMOTIONS[emotion_idx],
                'confidence': emotion_confidence,
                'probabilities': {
                    emotion: float(prob) 
                    for emotion, prob in zip(self.EMOTIONS, emo_p)
                }
            },
            'threat': {
                'level': self.THREAT_LEVELS[threat_idx],
                'confidence': threat_confidence,
                'probabilities': {
                    level: float(prob) 
                    for level, prob in zip(self.THREAT_LEVELS, thr_p)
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
