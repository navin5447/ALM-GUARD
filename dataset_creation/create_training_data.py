"""
Complete Training Data Creator
Generates audio + transcripts + labels from scratch
"""
import os
import json
from pathlib import Path
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TrainingDataCreator:
    def __init__(self, output_dir: str = "training_data"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Create subdirectories
        self.audio_dir = self.output_dir / "audio"
        self.transcripts_dir = self.output_dir / "transcripts"
        self.metadata_dir = self.output_dir / "metadata"
        
        for dir_path in [self.audio_dir, self.transcripts_dir, self.metadata_dir]:
            dir_path.mkdir(parents=True, exist_ok=True)
    
    def generate_synthetic_dataset(self, num_samples: int = 100):
        """Generate synthetic training data using TTS"""
        try:
            from gtts import gTTS
        except ImportError:
            logger.error("Install gtts first: pip install gtts")
            return
        
        logger.info(f"\n=== Generating {num_samples} Training Samples ===\n")
        
        # Sample texts for different scenarios
        scenarios = {
            "threat": [
                "There is a suspicious package near the entrance",
                "I heard gunshots from the north building",
                "Someone is following me, I need help",
                "There's smoke coming from the basement",
                "Unidentified person trying to access restricted area"
            ],
            "emergency": [
                "Medical emergency on third floor",
                "Fire alarm activated in building B",
                "Security breach at main gate",
                "Need immediate assistance",
                "Evacuate the building now"
            ],
            "normal": [
                "Meeting scheduled for 3 PM today",
                "Can you check the inventory report",
                "The conference room is available",
                "Please update the attendance sheet",
                "I'll be working from home tomorrow"
            ]
        }
        
        languages = {
            'en': 'English',
            'hi': 'Hindi',
            'ta': 'Tamil'
        }
        
        dataset = []
        sample_id = 0
        
        for lang_code, lang_name in languages.items():
            logger.info(f"Generating {lang_name} samples...")
            
            for category, texts in scenarios.items():
                for i, text in enumerate(texts):
                    sample_id += 1
                    
                    # Generate audio
                    audio_file = self.audio_dir / f"sample_{sample_id:04d}_{lang_code}_{category}.mp3"
                    
                    try:
                        tts = gTTS(text=text, lang=lang_code)
                        tts.save(str(audio_file))
                        
                        # Create metadata
                        metadata = {
                            "id": sample_id,
                            "audio_file": str(audio_file.relative_to(self.output_dir)),
                            "text": text,
                            "language": lang_code,
                            "category": category,
                            "emotion": self.infer_emotion(category),
                            "threat_level": self.infer_threat_level(category),
                            "created_at": datetime.now().isoformat()
                        }
                        
                        dataset.append(metadata)
                        
                        # Save individual transcript
                        transcript_file = self.transcripts_dir / f"sample_{sample_id:04d}.json"
                        with open(transcript_file, 'w', encoding='utf-8') as f:
                            json.dump(metadata, f, ensure_ascii=False, indent=2)
                        
                        logger.info(f"✓ Generated sample {sample_id}: {category} ({lang_name})")
                        
                    except Exception as e:
                        logger.error(f"Failed to generate sample {sample_id}: {e}")
                    
                    if sample_id >= num_samples:
                        break
                if sample_id >= num_samples:
                    break
            if sample_id >= num_samples:
                break
        
        # Save complete dataset
        dataset_file = self.metadata_dir / "complete_dataset.json"
        with open(dataset_file, 'w', encoding='utf-8') as f:
            json.dump(dataset, f, ensure_ascii=False, indent=2)
        
        # Save dataset statistics
        stats = self.calculate_stats(dataset)
        stats_file = self.metadata_dir / "dataset_stats.json"
        with open(stats_file, 'w', encoding='utf-8') as f:
            json.dump(stats, f, indent=2)
        
        logger.info(f"\n{'='*60}")
        logger.info(f"✓ Generated {len(dataset)} training samples")
        logger.info(f"✓ Audio files: {self.audio_dir}")
        logger.info(f"✓ Transcripts: {self.transcripts_dir}")
        logger.info(f"✓ Dataset: {dataset_file}")
        logger.info(f"{'='*60}\n")
        
        return dataset
    
    def infer_emotion(self, category: str) -> str:
        """Infer emotion from category"""
        emotion_map = {
            "threat": "fear",
            "emergency": "panic",
            "normal": "neutral"
        }
        return emotion_map.get(category, "neutral")
    
    def infer_threat_level(self, category: str) -> str:
        """Infer threat level from category"""
        threat_map = {
            "threat": "high",
            "emergency": "critical",
            "normal": "low"
        }
        return threat_map.get(category, "low")
    
    def calculate_stats(self, dataset: list) -> dict:
        """Calculate dataset statistics"""
        stats = {
            "total_samples": len(dataset),
            "by_language": {},
            "by_category": {},
            "by_emotion": {},
            "by_threat_level": {}
        }
        
        for sample in dataset:
            # Count by language
            lang = sample.get("language", "unknown")
            stats["by_language"][lang] = stats["by_language"].get(lang, 0) + 1
            
            # Count by category
            category = sample.get("category", "unknown")
            stats["by_category"][category] = stats["by_category"].get(category, 0) + 1
            
            # Count by emotion
            emotion = sample.get("emotion", "unknown")
            stats["by_emotion"][emotion] = stats["by_emotion"].get(emotion, 0) + 1
            
            # Count by threat level
            threat = sample.get("threat_level", "unknown")
            stats["by_threat_level"][threat] = stats["by_threat_level"].get(threat, 0) + 1
        
        return stats

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Create training dataset")
    parser.add_argument('--samples', type=int, default=100, 
                       help='Number of samples to generate')
    args = parser.parse_args()
    
    creator = TrainingDataCreator()
    creator.generate_synthetic_dataset(num_samples=args.samples)
    
    print("\n" + "="*60)
    print("NEXT STEP: Train the model")
    print("="*60)
    print("python train_model.py")
