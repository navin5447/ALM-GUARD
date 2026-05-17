"""
Integration Example: Complete Audio Analysis Pipeline
Demonstrates how all modules work together
"""

import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from modules.speech.whisper_engine import get_whisper_engine
from modules.sound.sound_detector import get_sound_detector
from modules.fusion.fusion_engine import get_fusion_engine
from modules.utils import audio_preprocess


def analyze_audio_file(audio_path: str):
    """
    Complete pipeline for analyzing an audio file
    
    Steps:
    1. Preprocess audio (convert to WAV if needed)
    2. Transcribe speech using Whisper
    3. Detect sound events using YAMNet
    4. Fuse data and generate reasoning
    5. Return complete analysis
    """
    
    print("=" * 60)
    print("ALM-Guard Audio Analysis Pipeline")
    print("=" * 60)
    
    # Step 1: Preprocess audio
    print("\n[1/4] Preprocessing audio...")
    wav_path = audio_preprocess.convert_to_wav_if_needed(audio_path)
    print(f"✓ Audio ready: {wav_path}")
    
    # Step 2: Speech recognition
    print("\n[2/4] Running speech recognition (Whisper)...")
    whisper_engine = get_whisper_engine(model_size="small")
    speech_result = whisper_engine.transcribe_audio(wav_path)
    
    if speech_result["success"]:
        print(f"✓ Transcript: {speech_result['transcript'][:100]}...")
        print(f"  Segments: {len(speech_result['segments'])}")
    else:
        print(f"✗ Speech recognition failed: {speech_result.get('error')}")
    
    # Step 3: Sound detection
    print("\n[3/4] Running sound event detection (YAMNet)...")
    sound_detector = get_sound_detector()
    sound_result = sound_detector.detect_sound(wav_path, top_k=5)
    
    if sound_result["success"]:
        print(f"✓ Detected {len(sound_result['events'])} sound events:")
        for event in sound_result['events'][:3]:
            print(f"  - {event['label']}: {event['confidence']:.2%}")
    else:
        print(f"✗ Sound detection failed: {sound_result.get('error')}")
    
    # Step 4: Fusion and reasoning
    print("\n[4/4] Running fusion engine...")
    fusion_engine = get_fusion_engine()
    fusion_result = fusion_engine.process_complete_analysis(
        speech_result,
        sound_result
    )
    
    if fusion_result["success"]:
        metadata = fusion_result["metadata"]
        print(f"✓ Analysis complete!")
        print(f"  Threat Score: {metadata['threat_score']:.2%}")
        print(f"  Risk Level: {metadata['risk_level']}")
    else:
        print(f"✗ Fusion failed: {fusion_result.get('error')}")
    
    # Final output
    print("\n" + "=" * 60)
    print("COMPLETE ANALYSIS RESULT")
    print("=" * 60)
    
    result = {
        "success": True,
        "audio_file": audio_path,
        "speech_text": speech_result.get("transcript", ""),
        "sound_events": sound_result.get("events", []),
        "fusion_reasoning": fusion_result.get("reasoning_prompt", ""),
        "metadata": fusion_result.get("metadata", {})
    }
    
    print(f"\nSpeech Transcript:")
    print(f"{result['speech_text']}\n")
    
    print(f"Top Sound Events:")
    for event in result['sound_events'][:5]:
        print(f"  • {event['label']} ({event['confidence']:.1%})")
    
    print(f"\nThreat Assessment:")
    print(f"  Score: {result['metadata']['threat_score']:.2%}")
    print(f"  Level: {result['metadata']['risk_level']}")
    
    print("\n" + "=" * 60)
    
    return result


if __name__ == "__main__":
    # Example usage
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python integration_example.py <audio_file>")
        print("\nExample:")
        print("  python integration_example.py data/raw/sample.wav")
        sys.exit(1)
    
    audio_file = sys.argv[1]
    
    if not os.path.exists(audio_file):
        print(f"Error: File not found: {audio_file}")
        sys.exit(1)
    
    # Run analysis
    result = analyze_audio_file(audio_file)
