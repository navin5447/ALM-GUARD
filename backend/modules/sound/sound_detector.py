"""
Sound Event Detection using YAMNet
Detects and classifies environmental sounds
"""

import tensorflow as tf
import tensorflow_hub as hub
import numpy as np
import librosa
from typing import List, Dict, Tuple
import logging
import csv
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SoundDetector:
    def __init__(self):
        """Initialize YAMNet model from TensorFlow Hub"""
        logger.info("Loading YAMNet model...")
        
        try:
            # Load YAMNet model
            self.model = hub.load('https://tfhub.dev/google/yamnet/1')
            
            # Load class names
            self.class_names = self._load_class_names()
            
            logger.info(f"YAMNet model loaded with {len(self.class_names)} classes")
            
        except Exception as e:
            logger.error(f"Failed to load YAMNet model: {e}")
            raise
    
    def _load_class_names(self) -> List[str]:
        """Load YAMNet class names"""
        # YAMNet class names (AudioSet ontology)
        class_map_url = 'https://raw.githubusercontent.com/tensorflow/models/master/research/audioset/yamnet/yamnet_class_map.csv'
        
        try:
            import urllib.request
            import tempfile
            
            # Use Windows-compatible temp directory
            temp_dir = tempfile.gettempdir()
            class_map_path = os.path.join(temp_dir, 'yamnet_class_map.csv')
            
            logger.info(f"Downloading YAMNet class names to: {class_map_path}")
            urllib.request.urlretrieve(class_map_url, class_map_path)
            
            class_names = []
            with open(class_map_path, 'r') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    class_names.append(row['display_name'])
            
            logger.info(f"Successfully loaded {len(class_names)} sound class names")
            return class_names
            
        except Exception as e:
            logger.error(f"Could not load class names: {e}")
            # Return default classes if download fails
            return [f"class_{i}" for i in range(521)]
    
    def preprocess_audio(self, audio_path: str, target_sr: int = 16000) -> np.ndarray:
        """
        Preprocess audio for YAMNet
        
        Args:
            audio_path: Path to audio file
            target_sr: Target sample rate (YAMNet expects 16kHz)
            
        Returns:
            Preprocessed audio waveform
        """
        try:
            # Load audio
            waveform, sr = librosa.load(audio_path, sr=target_sr, mono=True)
            
            # Normalize to [-1.0, 1.0]
            waveform = waveform / np.max(np.abs(waveform))
            
            return waveform.astype(np.float32)
            
        except Exception as e:
            logger.error(f"Audio preprocessing failed: {e}")
            raise
    
    def detect_sound(self, audio_path: str, top_k: int = 3) -> Dict:
        """
        Detect sound events in audio file
        
        Args:
            audio_path: Path to audio file
            top_k: Number of top predictions to return (default 10 for improved threat detection)
            
        Returns:
            Dictionary with detected sound events
        """
        try:
            logger.info(f"Detecting sounds in: {audio_path}")
            
            # Preprocess audio
            waveform = self.preprocess_audio(audio_path)
            
            # Run inference
            scores, embeddings, spectrogram = self.model(waveform)  # type: ignore
            
            # Get mean scores across all frames
            mean_scores = np.mean(scores, axis=0)
            
            # Get top predictions
            top_indices = np.argsort(mean_scores)[-top_k:][::-1]  # Get top predictions (top 10 for fusion)
            
            predictions = []
            for idx in top_indices:
                predictions.append({
                    "label": self.class_names[idx],
                    "confidence": float(mean_scores[idx]),
                    "class_id": int(idx)
                })
            
            logger.info(f"Detected {len(predictions)} sound events")
            
            return {
                "success": True,
                "events": predictions,
                "total_frames": scores.shape[0]
            }
            
        except Exception as e:
            logger.error(f"Sound detection failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "events": []
            }
    
    def detect_sound_streaming(self, waveform: np.ndarray, top_k: int = 3) -> Dict:
        """
        Detect sounds in streaming audio chunk
        
        Args:
            waveform: Audio waveform (16kHz, mono)
            top_k: Number of top predictions
            
        Returns:
            Dictionary with detected events
        """
        try:
            # Normalize
            if np.max(np.abs(waveform)) > 0:
                waveform = waveform / np.max(np.abs(waveform))
            
            # Run inference
            scores, embeddings, spectrogram = self.model(waveform.astype(np.float32))  # type: ignore
            
            # Get mean scores
            mean_scores = np.mean(scores, axis=0)
            top_indices = np.argsort(mean_scores)[-top_k:][::-1]
            
            predictions = []
            for idx in top_indices:
                predictions.append({
                    "label": self.class_names[idx],
                    "confidence": float(mean_scores[idx])
                })
            
            return {
                "success": True,
                "events": predictions
            }
            
        except Exception as e:
            logger.error(f"Streaming detection failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "events": []
            }


# Singleton instance
_detector_instance = None

def get_sound_detector() -> SoundDetector:
    """Get or create SoundDetector singleton"""
    global _detector_instance
    if _detector_instance is None:
        _detector_instance = SoundDetector()
    return _detector_instance
