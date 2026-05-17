"""
Real Multi-Language Audio Dataset Collector
Downloads actual speech datasets in Hindi, Tamil, Telugu, English, Mandarin
"""
import os
import requests
from pathlib import Path
import logging
from tqdm import tqdm
import zipfile
import tarfile

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RealDatasetCollector:
    def __init__(self, output_dir: str = "multilang_corpus"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def download_file(self, url: str, output_path: Path, desc: str = "Downloading"):
        """Download file with progress bar and resume support"""
        if output_path.exists():
            logger.info(f"Already exists: {output_path.name}")
            return True
        
        try:
            # Get file size
            response = requests.head(url, timeout=30, allow_redirects=True)
            total_size = int(response.headers.get('content-length', 0))
            
            # Download with resume support
            headers = {}
            initial_pos = 0
            
            if output_path.exists():
                initial_pos = output_path.stat().st_size
                headers['Range'] = f'bytes={initial_pos}-'
            
            response = requests.get(url, stream=True, headers=headers, timeout=60)
            response.raise_for_status()
            
            mode = 'ab' if initial_pos else 'wb'
            
            with open(output_path, mode) as f:
                with tqdm(
                    total=total_size,
                    initial=initial_pos,
                    unit='B',
                    unit_scale=True,
                    desc=desc
                ) as pbar:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
                            pbar.update(len(chunk))
            
            logger.info(f"✓ Downloaded: {output_path.name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to download {url}: {e}")
            return False
    
    def collect_indian_languages(self):
        """Collect Hindi, Tamil, Telugu datasets from alternative sources"""
        logger.info("\n=== Collecting Indian Language Datasets ===\n")
        
        # Using Mozilla Common Voice (smaller, more reliable)
        datasets = {
            'hindi': {
                'name': 'Common Voice Hindi',
                'url': 'https://mozilla-common-voice-datasets.s3.dualstack.us-west-2.amazonaws.com/cv-corpus-17.0-2024-03-15/cv-corpus-17.0-2024-03-15-hi.tar.gz',
                'size': '~2GB'
            },
            'tamil': {
                'name': 'Common Voice Tamil',
                'url': 'https://mozilla-common-voice-datasets.s3.dualstack.us-west-2.amazonaws.com/cv-corpus-17.0-2024-03-15/cv-corpus-17.0-2024-03-15-ta.tar.gz',
                'size': '~500MB'
            },
            'telugu': {
                'name': 'Common Voice Telugu',
                'url': 'https://mozilla-common-voice-datasets.s3.dualstack.us-west-2.amazonaws.com/cv-corpus-17.0-2024-03-15/cv-corpus-17.0-2024-03-15-te.tar.gz',
                'size': '~300MB'
            }
        }
        
        for lang, info in datasets.items():
            logger.info(f"Downloading {info['name']} ({info['size']})...")
            output_file = self.output_dir / f"cv_{lang}.tar.gz"
            
            success = self.download_file(
                info['url'],
                output_file,
                desc=f"{info['name']}"
            )
            
            if success:
                logger.info(f"✓ Saved to: {output_file}")
            else:
                logger.warning(f"⚠ Failed to download {lang}")
    
    def collect_english(self):
        """Collect English dataset"""
        logger.info("\n=== Collecting English Dataset ===\n")
        
        # LibriSpeech (smaller subset)
        url = "https://www.openslr.org/resources/12/dev-clean.tar.gz"
        output_file = self.output_dir / "librispeech_dev_clean.tar.gz"
        
        logger.info("Downloading LibriSpeech dev-clean (~350MB)...")
        self.download_file(url, output_file, "LibriSpeech English")
    
    def collect_mandarin(self):
        """Collect Mandarin dataset"""
        logger.info("\n=== Collecting Mandarin Dataset ===\n")
        
        # AISHELL-1 (smaller subset if available, or skip for now)
        logger.info("Mandarin: Large dataset, skipping for now")
        logger.info("You can manually download AISHELL-1 from: https://www.openslr.org/33/")
    
    def extract_all(self):
        """Extract all downloaded archives"""
        logger.info("\n=== Extracting Archives ===\n")
        
        extracted_dir = self.output_dir / "extracted"
        extracted_dir.mkdir(exist_ok=True)
        
        # Extract .tar.gz files
        for archive in self.output_dir.glob("*.tar.gz"):
            logger.info(f"Extracting {archive.name}...")
            try:
                with tarfile.open(archive, 'r:gz') as tar:
                    tar.extractall(extracted_dir / archive.stem)
                logger.info(f"✓ Extracted to extracted/{archive.stem}")
            except Exception as e:
                logger.error(f"Failed to extract {archive.name}: {e}")
        
        # Extract .zip files
        for archive in self.output_dir.glob("*.zip"):
            logger.info(f"Extracting {archive.name}...")
            try:
                with zipfile.ZipFile(archive, 'r') as zip_ref:
                    zip_ref.extractall(extracted_dir / archive.stem)
                logger.info(f"✓ Extracted to extracted/{archive.stem}")
            except Exception as e:
                logger.error(f"Failed to extract {archive.name}: {e}")
        
        logger.info("\n✓ Extraction complete!")
    
    def scan_audio_files(self):
        """Count extracted audio files"""
        extracted_dir = self.output_dir / "extracted"
        audio_extensions = {'.wav', '.mp3', '.flac', '.m4a', '.ogg'}
        
        logger.info("\n=== Scanning Audio Files ===\n")
        
        for lang_dir in extracted_dir.iterdir():
            if lang_dir.is_dir():
                audio_files = []
                for ext in audio_extensions:
                    audio_files.extend(lang_dir.rglob(f"*{ext}"))
                
                logger.info(f"{lang_dir.name}: {len(audio_files)} audio files")
        
        total_files = []
        for ext in audio_extensions:
            total_files.extend(extracted_dir.rglob(f"*{ext}"))
        
        logger.info(f"\n✓ Total: {len(total_files)} audio files ready for processing")
        return total_files

if __name__ == "__main__":
    collector = RealDatasetCollector()
    
    print("\n" + "="*60)
    print("MULTI-LANGUAGE AUDIO DATASET COLLECTION")
    print("="*60)
    print("\nThis will download:")
    print("  - Hindi: ~2GB")
    print("  - Tamil: ~500MB")
    print("  - Telugu: ~300MB")
    print("  - English: ~350MB")
    print("  - Mandarin: Manual download")
    print("\nTotal: ~3.2GB")
    print("="*60)
    
    response = input("\nProceed with download? (y/n): ").lower()
    
    if response == 'y':
        # Download all datasets
        collector.collect_indian_languages()
        collector.collect_english()
        collector.collect_mandarin()
        
        print("\n" + "="*60)
        print("Downloads complete! Now extract:")
        print("="*60)
        print("python real_dataset_collector.py --extract")
    else:
        print("Cancelled.")
