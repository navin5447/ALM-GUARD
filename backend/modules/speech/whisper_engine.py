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
    
    def transcribe_audio(self, audio_path: str, chunk_duration: int = 30, diarize: bool = True, language: str = None) -> Dict:
        """
        Transcribe audio file with timestamp segments and speaker diarization
        
        Args:
            audio_path: Path to audio file
            chunk_duration: Duration of each chunk in seconds
            diarize: Whether to perform speaker diarization
            language: Language code to transcribe (e.g. 'en', 'te', 'ta', 'hi', or None/auto)
            
        Returns:
            Dictionary containing transcript, segments (with speaker labels), and language
        """
        try:
            logger.info(f"Transcribing audio: {audio_path}")
            
            # Fetch language from settings if not explicitly specified
            if language is None:
                try:
                    import settings_manager
                    settings = settings_manager.get_settings()
                    lang_setting = settings.get("analysis", {}).get("transcriptionLanguage", "auto")
                    if lang_setting and lang_setting != "auto":
                        language = lang_setting
                except Exception as se:
                    logger.warning(f"Could not load transcription language from settings: {se}")

            # If language is auto, set to None for Whisper auto-detection
            if language == "auto":
                language = None
                
            # Transcribe with timestamps
            result = self.model.transcribe(
                audio_path,
                language=language,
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
            
            # Run speaker diarization if requested (disabled as requested by user)
            if False and diarize and segments:
                try:
                    from modules.speech.diarizer import get_speaker_diarizer
                    diarizer = get_speaker_diarizer()
                    segments = diarizer.diarize_audio(audio_path, segments)
                except Exception as de:
                    logger.error(f"Diarization failed inside WhisperEngine: {de}")
            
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
    
    def transcribe_chunked(self, audio_path: str, chunk_duration: int = 30, diarize: bool = True, language: str = None) -> Dict:
        """
        Transcribe long audio by processing in chunks, with speaker diarization
        
        Args:
            audio_path: Path to audio file
            chunk_duration: Duration of each chunk in seconds
            diarize: Whether to perform speaker diarization
            language: Language code to transcribe (e.g. 'en', 'te', 'ta', 'hi', or None/auto)
            
        Returns:
            Combined transcription results with speaker labels
        """
        try:
            # Load audio
            audio = whisper.load_audio(audio_path)
            duration = len(audio) / whisper.audio.SAMPLE_RATE
            
            if duration <= chunk_duration:
                # Process as single file
                return self.transcribe_audio(audio_path, diarize=diarize, language=language)
            
            logger.info(f"Processing long audio ({duration:.1f}s) in chunks...")
            
            all_segments = []
            chunk_size = chunk_duration * whisper.audio.SAMPLE_RATE
            
            # Fetch language from settings if not explicitly specified
            if language is None:
                try:
                    import settings_manager
                    settings = settings_manager.get_settings()
                    lang_setting = settings.get("analysis", {}).get("transcriptionLanguage", "auto")
                    if lang_setting and lang_setting != "auto":
                        language = lang_setting
                except Exception as se:
                    logger.warning(f"Could not load transcription language from settings: {se}")

            # If language is auto, set to None for Whisper auto-detection
            if language == "auto":
                language = None

            for i in range(0, len(audio), chunk_size):
                chunk = audio[i:i + chunk_size]
                offset = i / whisper.audio.SAMPLE_RATE
                
                # Transcribe chunk
                result = self.model.transcribe(
                    chunk,
                    language=language,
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
            
            # Run speaker diarization on combined segments (disabled as requested by user)
            if False and diarize and all_segments:
                try:
                    from modules.speech.diarizer import get_speaker_diarizer
                    diarizer = get_speaker_diarizer()
                    all_segments = diarizer.diarize_audio(audio_path, all_segments)
                except Exception as de:
                    logger.error(f"Diarization failed inside WhisperEngine chunked processing: {de}")
            
            return {
                "success": True,
                "transcript": full_transcript,
                "segments": all_segments,
                "language": result.get("language", "en")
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
