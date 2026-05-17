"""
Extract manually downloaded datasets
"""
import os
import zipfile
import tarfile
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ManualExtractor:
    def __init__(self, corpus_dir: str = "multilang_corpus"):
        self.corpus_dir = Path(corpus_dir)
        self.extracted_dir = self.corpus_dir / "extracted"
        self.extracted_dir.mkdir(parents=True, exist_ok=True)
    
    def extract_all(self):
        """Extract all archives in corpus directory"""
        logger.info("\n=== Extracting Manually Downloaded Datasets ===\n")
        
        if not self.corpus_dir.exists():
            logger.error(f"Directory not found: {self.corpus_dir}")
            logger.info(f"Please create it and place downloaded files there.")
            return
        
        # Find all archives
        archives = list(self.corpus_dir.glob("*.tar.gz")) + \
                   list(self.corpus_dir.glob("*.zip")) + \
                   list(self.corpus_dir.glob("*.tgz"))
        
        if not archives:
            logger.warning("No archives found!")
            logger.info(f"Please download datasets and place them in: {self.corpus_dir}")
            logger.info("See MANUAL_DOWNLOAD_LINKS.md for download links")
            return
        
        logger.info(f"Found {len(archives)} archives to extract:\n")
        for archive in archives:
            logger.info(f"  - {archive.name} ({archive.stat().st_size / (1024*1024):.1f} MB)")
        
        # Extract each archive
        for archive in archives:
            logger.info(f"\nExtracting {archive.name}...")
            
            try:
                output_dir = self.extracted_dir / archive.stem
                
                if archive.suffix == '.zip':
                    with zipfile.ZipFile(archive, 'r') as zip_ref:
                        zip_ref.extractall(output_dir)
                
                elif archive.suffix in ['.gz', '.tgz'] or '.tar' in archive.name:
                    with tarfile.open(archive, 'r:*') as tar:
                        tar.extractall(output_dir)
                
                logger.info(f"✓ Extracted to: {output_dir}")
                
            except Exception as e:
                logger.error(f"✗ Failed to extract {archive.name}: {e}")
        
        # Scan for audio files
        self.scan_audio_files()
    
    def scan_audio_files(self):
        """Count all audio files"""
        logger.info("\n" + "="*60)
        logger.info("Audio Files Summary")
        logger.info("="*60)
        
        audio_extensions = {'.wav', '.mp3', '.flac', '.m4a', '.ogg'}
        total_files = 0
        total_size = 0
        
        for lang_dir in self.extracted_dir.iterdir():
            if not lang_dir.is_dir():
                continue
            
            audio_files = []
            for ext in audio_extensions:
                audio_files.extend(lang_dir.rglob(f"*{ext}"))
            
            if audio_files:
                size = sum(f.stat().st_size for f in audio_files)
                logger.info(f"{lang_dir.name}:")
                logger.info(f"  Files: {len(audio_files)}")
                logger.info(f"  Size: {size / (1024*1024*1024):.2f} GB")
                total_files += len(audio_files)
                total_size += size
        
        logger.info("="*60)
        logger.info(f"✓ Total: {total_files} audio files")
        logger.info(f"✓ Total size: {total_size / (1024*1024*1024):.2f} GB")
        logger.info("="*60)
        
        if total_files > 0:
            logger.info("\n✅ Ready for transcription!")
            logger.info("Next step: python transcribe_real_data.py")
        else:
            logger.warning("\n⚠ No audio files found!")
            logger.info("Check if archives were extracted correctly.")

if __name__ == "__main__":
    extractor = ManualExtractor()
    extractor.extract_all()
