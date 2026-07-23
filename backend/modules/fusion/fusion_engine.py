"""
Fusion Engine - Combines speech and sound data for context reasoning
Generates structured prompts for LLM analysis
"""

import logging
from typing import Dict, List, Any
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FusionEngine:
    def __init__(self):
        """Initialize Fusion Engine"""
        self.threat_keywords = [
            "help", "emergency", "fire", "danger", "threat", "attack",
            "scream", "alarm", "explosion", "gunshot", "crash"
        ]
    
    def fuse_data(self, speech_data: Dict, sound_data: Dict) -> Dict:
        """
        Combine speech transcript and sound events into unified context
        
        Args:
            speech_data: Output from WhisperEngine
            sound_data: Output from SoundDetector
            
        Returns:
            Fused context dictionary
        """
        try:
            logger.info("Fusing speech and sound data...")
            
            # Extract speech information
            transcript = speech_data.get("transcript", "")
            segments = speech_data.get("segments", [])
            
            # Extract sound information
            sound_events = sound_data.get("events", [])
            
            # Calculate threat score
            threat_score = self._calculate_threat_score(transcript, sound_events)
            
            # Build fusion context
            fusion_context = {
                "timestamp": datetime.utcnow().isoformat(),
                "speech": {
                    "transcript": transcript,
                    "segment_count": len(segments),
                    "has_speech": len(transcript) > 0
                },
                "sound": {
                    "detected_events": [
                        {
                            "label": event["label"],
                            "confidence": event["confidence"]
                        }
                        for event in sound_events
                    ],
                    "primary_event": sound_events[0]["label"] if sound_events else "silence"
                },
                "analysis": {
                    "threat_score": threat_score,
                    "risk_level": self._get_risk_level(threat_score),
                    "contains_threat_keywords": self._contains_threat_keywords(transcript)
                }
            }
            
            logger.info(f"Fusion complete - Threat Score: {threat_score:.2f}")
            
            return {
                "success": True,
                "fusion_data": fusion_context
            }
            
        except Exception as e:
            logger.error(f"Fusion failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "fusion_data": {}
            }
    
    def _calculate_threat_score(self, transcript: str, sound_events: List[Dict]) -> float:
        """
        Calculate threat score based on speech and sound
        
        Returns:
            Threat score between 0.0 and 1.0
        """
        score = 0.0
        
        # Check for threat keywords in transcript
        transcript_lower = transcript.lower()
        threat_count = sum(1 for keyword in self.threat_keywords if keyword in transcript_lower)
        
        if threat_count > 0:
            score += min(0.5, threat_count * 0.15)
        
        # Check sound events with weighted threat levels
        critical_threats = {
            "gunshot": 0.9,
            "gun shot": 0.9,
            "explosion": 0.9,
            "bomb": 0.9,
        }
        
        high_threats = {
            "scream": 0.7,
            "fire alarm": 0.7,
            "smoke detector": 0.7,
            "breaking glass": 0.6,
            "glass": 0.6,
        }
        
        medium_threats = {
            "siren": 0.4,
            "alarm": 0.4,
            "crash": 0.4,
            "emergency": 0.5,
        }
        
        for event in sound_events:
            label = event["label"].lower()
            confidence = event.get("confidence", 0.0)
            
            # Ignore low confidence sound events to prevent false positives
            if confidence < 0.25:
                continue
            
            # Critical threats
            for threat, weight in critical_threats.items():
                if threat in label:
                    score += confidence * weight
                    break
            else:
                # High threats
                for threat, weight in high_threats.items():
                    if threat in label:
                        score += confidence * weight
                        break
                else:
                    # Medium threats
                    for threat, weight in medium_threats.items():
                        if threat in label:
                            score += confidence * weight
                            break
        
        # Boost score if any critical/high/medium threat is present in any detected sound (top 10) with significant confidence
        found_gunshot = False
        for event in sound_events:
            label = event["label"].lower()
            confidence = event.get("confidence", 0.0)
            
            # Require higher confidence for the boost to prevent false positives
            if confidence < 0.40:
                continue
                
            # Critical threats
            for threat, weight in critical_threats.items():
                if threat in label:
                    score = max(score, weight)
                    if threat in ["gunshot", "gun shot"]:
                        found_gunshot = True
                    break
            else:
                # High threats
                for threat, weight in high_threats.items():
                    if threat in label:
                        score = max(score, weight)
                        break
                else:
                    # Medium threats
                    for threat, weight in medium_threats.items():
                        if threat in label:
                            score = max(score, weight)
                            break
        # If gunshot is found anywhere in top 10 with sufficient confidence, ensure score is at least 0.9
        if found_gunshot:
            score = max(score, 0.9)
        
        # Normalize score to 0.0-1.0 range
        return min(1.0, score)
    
    def _get_risk_level(self, threat_score: float) -> str:
        """Determine risk level from threat score"""
        if threat_score >= 0.8:
            return "CRITICAL"
        elif threat_score >= 0.6:
            return "HIGH"
        elif threat_score >= 0.3:
            return "MEDIUM"
        elif threat_score >= 0.15:
            return "LOW"
        else:
            return "NORMAL"
    
    def _contains_threat_keywords(self, transcript: str) -> bool:
        """Check if transcript contains threat keywords"""
        transcript_lower = transcript.lower()
        return any(keyword in transcript_lower for keyword in self.threat_keywords)
    
    def generate_reasoning(self, fusion_data: Dict) -> Dict:
        """
        Generate LLM reasoning prompt from fusion data
        
        Args:
            fusion_data: Fused context from fuse_data()
            
        Returns:
            Dictionary with reasoning prompt and metadata
        """
        try:
            logger.info("Generating reasoning prompt...")
            
            speech_info = fusion_data.get("speech", {})
            sound_info = fusion_data.get("sound", {})
            analysis_info = fusion_data.get("analysis", {})
            
            # Build structured prompt
            prompt = f"""
# Audio Context Analysis

## Speech Content
Transcript: "{speech_info.get('transcript', 'No speech detected')}"
Segments: {speech_info.get('segment_count', 0)}
Has Speech: {speech_info.get('has_speech', False)}

## Sound Events
Primary Event: {sound_info.get('primary_event', 'Unknown')}
Detected Events:
"""
            
            for event in sound_info.get('detected_events', []):
                prompt += f"  - {event['label']} (confidence: {event['confidence']:.2f})\n"
            
            prompt += f"""
## Threat Analysis
Threat Score: {analysis_info.get('threat_score', 0):.2f}
Risk Level: {analysis_info.get('risk_level', 'UNKNOWN')}
Contains Threat Keywords: {analysis_info.get('contains_threat_keywords', False)}

## Task
Based on the above audio context, provide:
1. A summary of the situation
2. Any potential safety concerns or threats
3. Recommended actions (if any)
4. Context classification (normal, suspicious, emergency)

Please analyze the situation and respond with structured reasoning.
"""
            
            logger.info("Reasoning prompt generated")
            
            return {
                "success": True,
                "prompt": prompt.strip(),
                "metadata": {
                    "threat_score": analysis_info.get('threat_score', 0),
                    "risk_level": analysis_info.get('risk_level', 'UNKNOWN'),
                    "timestamp": fusion_data.get('timestamp')
                }
            }
            
        except Exception as e:
            logger.error(f"Prompt generation failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "prompt": "",
                "metadata": {}
            }
    
    def process_complete_analysis(self, speech_data: Dict, sound_data: Dict) -> Dict:
        """
        Complete pipeline: fusion + reasoning generation
        
        Args:
            speech_data: Speech transcription results
            sound_data: Sound detection results
            
        Returns:
            Complete analysis including fusion and reasoning
        """
        # Fuse data
        fusion_result = self.fuse_data(speech_data, sound_data)
        
        if not fusion_result["success"]:
            return fusion_result
        
        # Generate reasoning
        reasoning_result = self.generate_reasoning(fusion_result["fusion_data"])
        
        return {
            "success": True,
            "fusion_data": fusion_result["fusion_data"],
            "reasoning_prompt": reasoning_result.get("prompt", ""),
            "metadata": reasoning_result.get("metadata", {})
        }


# Singleton instance
_fusion_instance = None

def get_fusion_engine() -> FusionEngine:
    """Get or create FusionEngine singleton"""
    global _fusion_instance
    if _fusion_instance is None:
        _fusion_instance = FusionEngine()
    return _fusion_instance
