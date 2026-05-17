"""
Process existing downloaded audio datasets
Transcribes with Whisper and creates training dataset
"""
import os
import json
from pathlib import Path
import logging
import whisper
from tqdm import tqdm
import librosa

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DatasetProcessor:
    def __init__(self, data_dir: str = "../data"):
        self.data_dir = Path(data_dir)
        self.output_dir = Path("processed_dataset")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Create subdirs
        self.audio_dir = self.output_dir / "audio"
        self.transcripts_dir = self.output_dir / "transcripts"
        self.metadata_dir = self.output_dir / "metadata"
        
        for d in [self.audio_dir, self.transcripts_dir, self.metadata_dir]:
            d.mkdir(parents=True, exist_ok=True)
        
        # Load Whisper
        logger.info("Loading Whisper model (medium)...")
        self.model = whisper.load_model("medium")
        logger.info("✓ Model loaded")
    
    def find_audio_files(self):
        """Find all audio files in data directory"""
        audio_extensions = {'.wav', '.mp3', '.flac', '.m4a'}
        audio_files = []
        
        for ext in audio_extensions:
            audio_files.extend(self.data_dir.rglob(f"*{ext}"))
        
        logger.info(f"Found {len(audio_files)} audio files")
        return audio_files
    
    def detect_language(self, file_path: Path) -> str:
        """Detect language from file path"""
        path_str = str(file_path).lower()
        
        if 'te_in' in path_str or 'telugu' in path_str:
            return 'te'
        elif 'ta_in' in path_str or 'tamil' in path_str:
            return 'ta'
        elif 'hi_in' in path_str or 'hindi' in path_str:
            return 'hi'
        elif 'librispeech' in path_str or 'en' in path_str:
            return 'en'
        else:
            return None  # Auto-detect
    
    def get_duration(self, audio_path: Path) -> float:
        """Get audio duration in seconds"""
        try:
            duration = librosa.get_duration(path=str(audio_path))
            return duration
        except:
            return 0.0
    
    def process_all(self, limit: int = None, resume: bool = True):
        """Process all audio files"""
        audio_files = self.find_audio_files()
        
        # Load existing progress
        existing_files = set()
        if resume:
            existing_transcripts = list(self.transcripts_dir.glob("*.json"))
            logger.info(f"Found {len(existing_transcripts)} already processed files")
            existing_files = set(existing_transcripts)
        
        if limit:
            audio_files = audio_files[:limit]
            logger.info(f"Processing first {limit} files (testing mode)")
        
        logger.info(f"\n{'='*60}")
        logger.info(f"Processing {len(audio_files)} audio files")
        logger.info(f"Resuming from file {len(existing_files) + 1}")
        logger.info(f"{'='*60}\n")
        
        dataset = []
        sample_id = len(existing_files)
        
        # Group by language
        by_language = {}
        for audio_file in audio_files:
            lang = self.detect_language(audio_file)
            if lang not in by_language:
                by_language[lang] = []
            by_language[lang].append(audio_file)
        
        logger.info("Files by language:")
        for lang, files in by_language.items():
            logger.info(f"  {lang or 'auto-detect'}: {len(files)} files")
        
        # Process each file
        for audio_file in tqdm(audio_files, desc="Processing", initial=sample_id, total=len(audio_files)):
            sample_id += 1
            
            # Skip if already processed
            transcript_file = self.transcripts_dir / f"sample_{sample_id:06d}.json"
            if transcript_file.exists():
                continue
            
            try:
                # Detect language
                lang = self.detect_language(audio_file)
                
                # Transcribe
                result = self.model.transcribe(
                    str(audio_file),
                    language=lang,
                    verbose=False
                )
                
                # Get duration
                duration = self.get_duration(audio_file)
                
                # Create metadata
                metadata = {
                    "id": sample_id,
                    "original_file": str(audio_file.relative_to(self.data_dir.parent)),
                    "text": result["text"].strip(),
                    "language": result.get("language", lang or "unknown"),
                    "duration": duration,
                    "source": audio_file.parent.name
                }
                
                dataset.append(metadata)
                
                # Save individual transcript (already defined above)
                with open(transcript_file, 'w', encoding='utf-8') as f:
                    json.dump(metadata, f, ensure_ascii=False, indent=2)
                
            except Exception as e:
                logger.error(f"Failed to process {audio_file.name}: {e}")
        
        # Save complete dataset
        dataset_file = self.metadata_dir / "complete_dataset.json"
        with open(dataset_file, 'w', encoding='utf-8') as f:
            json.dump(dataset, f, ensure_ascii=False, indent=2)
        
        # Calculate statistics
        stats = self.calculate_stats(dataset)
        stats_file = self.metadata_dir / "dataset_stats.json"
        with open(stats_file, 'w', encoding='utf-8') as f:
            json.dump(stats, f, indent=2)
        
        logger.info(f"\n{'='*60}")
        logger.info(f"✓ Processed {len(dataset)} files")
        logger.info(f"✓ Dataset saved to: {dataset_file}")
        logger.info(f"✓ Statistics saved to: {stats_file}")
        logger.info(f"{'='*60}\n")
        
        self.print_stats(stats)
        
        return dataset
    
    def calculate_stats(self, dataset: list) -> dict:
        """Calculate dataset statistics"""
        stats = {
            "total_samples": len(dataset),
            "total_duration_hours": sum(s.get("duration", 0) for s in dataset) / 3600,
            "by_language": {},
            "by_source": {}
        }
        
        for sample in dataset:
            # Count by language
            lang = sample.get("language", "unknown")
            if lang not in stats["by_language"]:
                stats["by_language"][lang] = {
                    "count": 0,
                    "duration_hours": 0
                }
            stats["by_language"][lang]["count"] += 1
            stats["by_language"][lang]["duration_hours"] += sample.get("duration", 0) / 3600
            
            # Count by source
            source = sample.get("source", "unknown")
            if source not in stats["by_source"]:
                stats["by_source"][source] = 0
            stats["by_source"][source] += 1
        
        return stats
    
    def print_stats(self, stats: dict):
        """Print statistics"""
        logger.info("\n" + "="*60)
        logger.info("DATASET STATISTICS")
        logger.info("="*60)
        logger.info(f"Total samples: {stats['total_samples']}")
        logger.info(f"Total duration: {stats['total_duration_hours']:.2f} hours")
        
        logger.info("\nBy Language:")
        for lang, info in stats["by_language"].items():
            logger.info(f"  {lang}: {info['count']} samples ({info['duration_hours']:.2f} hours)")
        
        logger.info("\nBy Source:")
        for source, count in stats["by_source"].items():
            logger.info(f"  {source}: {count} samples")
        
        logger.info("="*60)

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Process existing audio datasets")
    parser.add_argument('--limit', type=int, default=None,
                       help='Process only first N files (for testing)')
    args = parser.parse_args()
    
    processor = DatasetProcessor()
    processor.process_all(limit=args.limit)
    
    print("\n" + "="*60)
    print("NEXT STEP: Train model on processed data")
    print("="*60)
    print("python train_on_real_data.py")
