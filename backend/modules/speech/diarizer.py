"""
Speaker Diarization Module - Groups transcribed segments by speaker identity.
Uses SpeechBrain's pre-trained ECAPA-TDNN model for speaker embeddings with
an offline MFCC/acoustic feature clustering fallback.
"""

import os
import logging
import numpy as np
import librosa
import torch
from typing import List, Dict, Any, Optional
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SpeakerDiarizer:
    def __init__(self):
        """Initialize the SpeakerDiarizer"""
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.classifier = None
        self.use_fallback = False
        
        # Lazy load the SpeechBrain classifier to speed up startup
        self._load_speechbrain()

    def _load_speechbrain(self) -> bool:
        """Load the SpeechBrain ECAPA-TDNN classifier model"""
        if self.use_fallback:
            return False
            
        try:
            logger.info("Initializing SpeechBrain speaker classifier...")
            from speechbrain.inference.classifiers import EncoderClassifier
            
            # This loads the cached classifier (or downloads it if not present)
            self.classifier = EncoderClassifier.from_hparams(
                source="speechbrain/spkrec-ecapa-voxceleb",
                run_opts={"device": self.device}
            )
            logger.info("SpeechBrain speaker classifier loaded successfully.")
            return True
        except Exception as e:
            logger.warning(
                f"Failed to load SpeechBrain model: {e}. "
                "Diarization will use the local MFCC fallback instead."
            )
            self.use_fallback = True
            return False

    def _extract_speechbrain_embedding(self, y: np.ndarray, sr: int) -> np.ndarray:
        """Extract speaker embedding using SpeechBrain model"""
        if self.classifier is None:
            if not self._load_speechbrain():
                raise RuntimeError("SpeechBrain not available")
                
        # SpeechBrain expects torch.Tensor of shape [batch, time]
        signal = torch.tensor(y, dtype=torch.float32).unsqueeze(0).to(self.device)
        
        with torch.no_grad():
            embeddings = self.classifier.encode_batch(signal)
            # Embeddings shape: [1, 1, 192] -> squeeze to [192]
            emb_np = embeddings.squeeze().cpu().numpy()
            
        return emb_np

    def _extract_mfcc_fallback(self, y: np.ndarray, sr: int) -> np.ndarray:
        """
        Extract MFCC and acoustic features for fallback clustering
        (100% offline baseline)
        """
        # Extract 20 MFCCs
        mfccs = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=20)
        # Average over frames to get a single vector per segment
        mfcc_mean = np.mean(mfccs, axis=1)
        mfcc_std = np.std(mfccs, axis=1)
        
        # Add spectral centroid & roll-off
        spectral_centroid = librosa.feature.spectral_centroid(y=y, sr=sr)
        spectral_rolloff = librosa.feature.spectral_rolloff(y=y, sr=sr)
        
        features = np.concatenate([
            mfcc_mean,
            mfcc_std,
            [np.mean(spectral_centroid), np.std(spectral_centroid)],
            [np.mean(spectral_rolloff), np.std(spectral_rolloff)]
        ])
        
        return features

    def diarize_audio(self, audio_path: str, segments: List[Dict[str, Any]], num_speakers: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Diarize transcribed segments of an audio file and assign speaker labels.
        
        Args:
            audio_path: Path to the audio file.
            segments: List of segment dictionaries (each must contain 'start', 'end', and 'text').
            num_speakers: Optional target number of speakers.
            
        Returns:
            Updated segments list containing speaker assignments.
        """
        if not segments:
            return []
            
        # If there is only 1 segment, it's trivial
        if len(segments) == 1:
            segments[0]["speaker"] = "Speaker 1"
            return segments
            
        logger.info(f"Diarizing {len(segments)} segments in {audio_path}...")
        
        # Load audio properties
        try:
            # We will load segment-by-segment at 16kHz
            sr = 16000
            embeddings = []
            valid_segment_indices = []
            
            for idx, seg in enumerate(segments):
                start_time = seg["start"]
                end_time = seg["end"]
                duration = end_time - start_time
                
                if duration < 0.1:
                    # Skip extremely short segments to prevent signal processing errors
                    continue
                    
                # Load segment audio
                y, _ = librosa.load(audio_path, sr=sr, offset=start_time, duration=duration)
                
                if len(y) < 160:  # Minimum samples needed for feature calculation
                    continue
                    
                # Extract features
                try:
                    if not self.use_fallback:
                        emb = self._extract_speechbrain_embedding(y, sr)
                    else:
                        emb = self._extract_mfcc_fallback(y, sr)
                    
                    embeddings.append(emb)
                    valid_segment_indices.append(idx)
                except Exception as ex:
                    logger.warning(f"Failed to extract features for segment {idx}: {ex}. Switching to fallback.")
                    self.use_fallback = True
                    try:
                        emb = self._extract_mfcc_fallback(y, sr)
                        embeddings.append(emb)
                        valid_segment_indices.append(idx)
                    except Exception as fallback_ex:
                        logger.error(f"Fallback feature extraction failed for segment {idx}: {fallback_ex}")
            
            if not embeddings:
                # Fallback if no valid embeddings could be computed
                for seg in segments:
                    seg["speaker"] = "Speaker 1"
                return segments
                
            # Perform clustering on embeddings
            X = np.array(embeddings)
            
            # Standardize features (essential for clustering)
            scaler = StandardScaler()
            X_scaled = scaler.fit_transform(X)
            
            # Determine number of clusters
            n_samples = len(X_scaled)
            if num_speakers is not None:
                n_clusters = min(num_speakers, n_samples)
            else:
                # Estimate optimal cluster count (heuristic: 2-3 speakers for short clips)
                n_clusters = 2
                if n_samples >= 4:
                    # Look at silhouette score or similar heuristic
                    # For safety and speed, we will use a simple heuristic capping at 4 speakers max for safety
                    n_clusters = min(3, n_samples)
            
            n_clusters = max(1, n_clusters)
            logger.info(f"Clustering {n_samples} segment embeddings into {n_clusters} speakers...")
            
            kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init='auto')
            labels = kmeans.fit_predict(X_scaled)
            
            # Assign speaker labels to segments
            for local_idx, global_idx in enumerate(valid_segment_indices):
                speaker_id = labels[local_idx] + 1
                segments[global_idx]["speaker"] = f"Speaker {speaker_id}"
                
            # Handle any segments that were skipped (assign nearest neighbor or Speaker 1)
            for idx, seg in enumerate(segments):
                if "speaker" not in seg:
                    # Find nearest valid segment
                    nearest_speaker = "Speaker 1"
                    min_dist = float('inf')
                    for valid_idx in valid_segment_indices:
                        dist = abs(valid_idx - idx)
                        if dist < min_dist:
                            min_dist = dist
                            nearest_speaker = segments[valid_idx]["speaker"]
                    seg["speaker"] = nearest_speaker
                    
            logger.info("Diarization complete.")
            return segments
            
        except Exception as e:
            logger.error(f"Diarization pipeline encountered an error: {e}. Assigning default speaker labels.")
            for seg in segments:
                seg["speaker"] = "Speaker 1"
            return segments


# Singleton instance
_diarizer_instance = None

def get_speaker_diarizer() -> SpeakerDiarizer:
    """Get or create SpeakerDiarizer singleton"""
    global _diarizer_instance
    if _diarizer_instance is None:
        _diarizer_instance = SpeakerDiarizer()
    return _diarizer_instance
