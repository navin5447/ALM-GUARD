"""
Whisper Engine for Speech-to-Text Transcription
Handles audio transcription with chunking for long audio files
"""

import whisper
import torch
import numpy as np
from typing import Dict, List, Tuple
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class WhisperEngine:
    def __init__(self, model_size: str = "small"):
        """
        Initialize Whisper model
        
        Args:
            model_size: Model size (tiny, base, small, medium, large)
        """
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        logger.info(f"Loading Whisper {model_size} model on {self.device}...")
        
        try:
            self.model = whisper.load_model(model_size, device=self.device)
            logger.info("Whisper model loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load Whisper model: {e}")
            raise
    
    def transcribe_audio(self, audio_path: str, chunk_duration: int = 30) -> Dict:
        """
        Transcribe audio file with timestamp segments
        
        Args:
            audio_path: Path to audio file
            chunk_duration: Duration of each chunk in seconds
            
        Returns:
            Dictionary containing transcript and segments
        """
        try:
            logger.info(f"Transcribing audio: {audio_path}")
            
            # Transcribe with timestamps
            result = self.model.transcribe(
                audio_path,
                language="en",
                task="transcribe",
                verbose=False,
                word_timestamps=True
            )
            
            # Process segments
            segments = []
            for segment in result.get("segments", []):  # type: ignore
                segments.append({
                    "start": segment["start"],  # type: ignore
                    "end": segment["end"],  # type: ignore
                    "text": segment["text"].strip(),  # type: ignore
                    "confidence": segment.get("no_speech_prob", 0.0)  # type: ignore
                })
            
            transcript = result.get("text", "").strip()  # type: ignore
            
            logger.info(f"Transcription complete: {len(segments)} segments")
            
            return {
                "success": True,
                "transcript": transcript,
                "segments": segments,
                "language": result.get("language", "en")
            }
            
        except Exception as e:
            logger.error(f"Transcription failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "transcript": "",
                "segments": []
            }
    
    def transcribe_chunked(self, audio_path: str, chunk_duration: int = 30) -> Dict:
        """
        Transcribe long audio by processing in chunks
        
        Args:
            audio_path: Path to audio file
            chunk_duration: Duration of each chunk in seconds
            
        Returns:
            Combined transcription results
        """
        try:
            # Load audio
            audio = whisper.load_audio(audio_path)
            duration = len(audio) / whisper.audio.SAMPLE_RATE
            
            if duration <= chunk_duration:
                # Process as single file
                return self.transcribe_audio(audio_path)
            
            logger.info(f"Processing long audio ({duration:.1f}s) in chunks...")
            
            all_segments = []
            chunk_size = chunk_duration * whisper.audio.SAMPLE_RATE
            
            for i in range(0, len(audio), chunk_size):
                chunk = audio[i:i + chunk_size]
                offset = i / whisper.audio.SAMPLE_RATE
                
                # Transcribe chunk
                result = self.model.transcribe(
                    chunk,
                    language="en",
                    verbose=False
                )
                
                # Adjust timestamps
                for segment in result.get("segments", []):  # type: ignore
                    all_segments.append({
                        "start": segment["start"] + offset,  # type: ignore
                        "end": segment["end"] + offset,  # type: ignore
                        "text": segment["text"].strip()  # type: ignore
                    })
            
            # Combine all text
            full_transcript = " ".join([s["text"] for s in all_segments])
            
            return {
                "success": True,
                "transcript": full_transcript,
                "segments": all_segments,
                "language": "en"
            }
            
        except Exception as e:
            logger.error(f"Chunked transcription failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "transcript": "",
                "segments": []
            }


# Singleton instance
_whisper_instance = None

def get_whisper_engine(model_size: str = "small") -> WhisperEngine:
    """Get or create WhisperEngine singleton"""
    global _whisper_instance
    if _whisper_instance is None:
        _whisper_instance = WhisperEngine(model_size)
    return _whisper_instance
