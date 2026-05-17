"""
Audio Preprocessing Utilities
Common audio processing functions for the ALM-Guard system
"""

import librosa
import soundfile as sf
import numpy as np
from pydub import AudioSegment
from pydub.utils import which
from typing import Tuple, List
import os
import logging
import glob

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Try to locate FFmpeg
def _find_ffmpeg():
    """Find FFmpeg installation"""
    # Check if ffmpeg is already in PATH
    if which("ffmpeg"):
        logger.info("FFmpeg found in PATH")
        return
    
    # WinGet installation path (most common for Windows)
    winget_path = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Microsoft', 'WinGet', 'Links', 'ffmpeg.exe')
    if os.path.exists(winget_path):
        ffprobe_path = os.path.join(os.path.dirname(winget_path), 'ffprobe.exe')
        AudioSegment.converter = winget_path
        AudioSegment.ffmpeg = winget_path
        AudioSegment.ffprobe = ffprobe_path
        logger.info(f"Found FFmpeg at: {winget_path}")
        return
    
    # Common Windows installation paths
    possible_paths = [
        r"C:\ffmpeg\bin",
        r"C:\Program Files\ffmpeg\bin",
        os.path.expanduser(r"~\scoop\apps\ffmpeg\current\bin"),
    ]
    
    # Search for FFmpeg in common locations
    for path in possible_paths:
        if os.path.exists(path):
            ffmpeg_exe = os.path.join(path, "ffmpeg.exe")
            if os.path.exists(ffmpeg_exe):
                AudioSegment.converter = ffmpeg_exe
                AudioSegment.ffmpeg = ffmpeg_exe
                AudioSegment.ffprobe = os.path.join(path, "ffprobe.exe")
                logger.info(f"Found FFmpeg at: {ffmpeg_exe}")
                return
    
    logger.warning("FFmpeg not found. Audio conversion may fail.")

# Initialize FFmpeg
_find_ffmpeg()


def load_audio(file_path: str, target_sr: int = 16000, mono: bool = True) -> Tuple[np.ndarray, int]:
    """
    Load audio file with specified sample rate
    
    Args:
        file_path: Path to audio file
        target_sr: Target sample rate in Hz
        mono: Convert to mono if True
        
    Returns:
        Tuple of (waveform, sample_rate)
    """
    try:
        logger.info(f"Loading audio: {file_path}")
        
        waveform, sr = librosa.load(
            file_path,
            sr=target_sr,
            mono=mono
        )
        
        logger.info(f"Audio loaded: {len(waveform)} samples at {sr} Hz")
        return waveform, sr
        
    except Exception as e:
        logger.error(f"Failed to load audio: {e}")
        raise


def normalize_audio(waveform: np.ndarray, target_level: float = 0.95) -> np.ndarray:
    """
    Normalize audio to target level
    
    Args:
        waveform: Input audio waveform
        target_level: Target peak level (0.0 to 1.0)
        
    Returns:
        Normalized waveform
    """
    try:
        max_val = np.max(np.abs(waveform))
        
        if max_val > 0:
            normalized = waveform * (target_level / max_val)
        else:
            normalized = waveform
        
        return normalized.astype(np.float32)
        
    except Exception as e:
        logger.error(f"Normalization failed: {e}")
        raise


def split_into_chunks(waveform: np.ndarray, sr: int, duration: float = 30.0) -> List[np.ndarray]:
    """
    Split audio into chunks of specified duration
    
    Args:
        waveform: Input audio waveform
        sr: Sample rate
        duration: Chunk duration in seconds
        
    Returns:
        List of audio chunks
    """
    try:
        chunk_samples = int(duration * sr)
        chunks = []
        
        for i in range(0, len(waveform), chunk_samples):
            chunk = waveform[i:i + chunk_samples]
            
            # Pad last chunk if needed
            if len(chunk) < chunk_samples:
                chunk = np.pad(chunk, (0, chunk_samples - len(chunk)), mode='constant')
            
            chunks.append(chunk)
        
        logger.info(f"Split audio into {len(chunks)} chunks")
        return chunks
        
    except Exception as e:
        logger.error(f"Chunking failed: {e}")
        raise


def convert_to_wav_if_needed(input_path: str, output_path: str | None = None) -> str:
    """
    Convert audio file to WAV format if needed using librosa
    
    Args:
        input_path: Path to input audio file
        output_path: Path for output WAV file (optional)
        
    Returns:
        Path to WAV file
    """
    try:
        file_ext = os.path.splitext(input_path)[1].lower()
        
        # Already WAV
        if file_ext == '.wav':
            logger.info("File is already WAV format")
            return input_path
        
        # Generate output path if not provided
        if output_path is None:
            output_path = os.path.splitext(input_path)[0] + '.wav'
        
        logger.info(f"Converting {file_ext} to WAV using librosa...")
        
        # Load audio with librosa (supports many formats without FFmpeg)
        waveform, sr = librosa.load(input_path, sr=16000, mono=True)
        
        # Save as WAV
        sf.write(output_path, waveform, 16000)
        
        logger.info(f"Converted to: {output_path}")
        return output_path
        
    except Exception as e:
        logger.error(f"Conversion failed: {e}")
        raise


def apply_noise_reduction(waveform: np.ndarray, sr: int) -> np.ndarray:
    """
    Apply simple noise reduction using spectral gating
    
    Args:
        waveform: Input audio waveform
        sr: Sample rate
        
    Returns:
        Noise-reduced waveform
    """
    try:
        # Compute spectrogram
        stft = librosa.stft(waveform)
        magnitude, phase = librosa.magphase(stft)
        
        # Estimate noise floor (bottom 20%)
        noise_floor = np.percentile(magnitude, 20, axis=1, keepdims=True)
        
        # Apply soft mask
        mask = np.maximum(magnitude - 2 * noise_floor, 0) / (magnitude + 1e-10)
        
        # Apply mask
        stft_filtered = mask * magnitude * phase
        
        # Reconstruct waveform
        waveform_filtered = librosa.istft(stft_filtered, length=len(waveform))
        
        return waveform_filtered.astype(np.float32)
        
    except Exception as e:
        logger.error(f"Noise reduction failed: {e}")
        return waveform


def extract_features(waveform: np.ndarray, sr: int) -> dict:
    """
    Extract audio features for analysis
    
    Args:
        waveform: Input audio waveform
        sr: Sample rate
        
    Returns:
        Dictionary of audio features
    """
    try:
        features = {
            # Energy and amplitude
            "rms_energy": float(np.sqrt(np.mean(waveform**2))),
            "peak_amplitude": float(np.max(np.abs(waveform))),
            
            # Spectral features
            "spectral_centroid": float(np.mean(librosa.feature.spectral_centroid(y=waveform, sr=sr))),
            "spectral_rolloff": float(np.mean(librosa.feature.spectral_rolloff(y=waveform, sr=sr))),
            
            # Temporal features
            "zero_crossing_rate": float(np.mean(librosa.feature.zero_crossing_rate(waveform))),
            "duration": len(waveform) / sr
        }
        
        return features
        
    except Exception as e:
        logger.error(f"Feature extraction failed: {e}")
        return {}


def save_audio(waveform: np.ndarray, sr: int, output_path: str):
    """
    Save audio waveform to file
    
    Args:
        waveform: Audio waveform to save
        sr: Sample rate
        output_path: Output file path
    """
    try:
        sf.write(output_path, waveform, sr)
        logger.info(f"Audio saved to: {output_path}")
        
    except Exception as e:
        logger.error(f"Failed to save audio: {e}")
        raise
