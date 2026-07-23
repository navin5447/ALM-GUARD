"""
Settings management for ALM-Guard
Stores and retrieves user settings
"""

import json
import os
import logging
from typing import Dict, Optional, Any

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

SETTINGS_FILE = "alm_guard_settings.json"

DEFAULT_SETTINGS = {
    "whisperModel": "small",
    "threatThresholds": {
        "low": 0.15,
        "medium": 0.3,
        "high": 0.6,
        "critical": 0.8
    },
    "notifications": {
        "enabled": True,
        "onHigh": True,
        "onCritical": True,
        "sound": True
    },
    "analysis": {
        "autoSave": True,
        "soundEventCount": 10,
        "transcriptionLanguage": "auto"
    }
}


def get_settings() -> Dict:
    """Load settings from file or return defaults"""
    try:
        if os.path.exists(SETTINGS_FILE):
            with open(SETTINGS_FILE, 'r') as f:
                settings = json.load(f)
                logger.info("Settings loaded from file")
                return settings
        else:
            logger.info("No settings file found, using defaults")
            return DEFAULT_SETTINGS.copy()
    except Exception as e:
        logger.error(f"Failed to load settings: {e}")
        return DEFAULT_SETTINGS.copy()


def save_settings(settings: Dict) -> bool:
    """Save settings to file"""
    try:
        with open(SETTINGS_FILE, 'w') as f:
            json.dump(settings, f, indent=2)
        logger.info("Settings saved successfully")
        return True
    except Exception as e:
        logger.error(f"Failed to save settings: {e}")
        return False


def get_threat_level(score: float, settings: Optional[Dict] = None) -> str:
    """
    Determine threat level based on score and settings
    
    Args:
        score: Threat score (0.0 - 1.0)
        settings: Optional settings dict with custom thresholds
        
    Returns:
        Risk level string
    """
    if settings is None:
        settings = get_settings()
    
    thresholds = settings.get("threatThresholds", DEFAULT_SETTINGS["threatThresholds"])
    
    if score >= thresholds["critical"]:
        return "CRITICAL"
    elif score >= thresholds["high"]:
        return "HIGH"
    elif score >= thresholds["medium"]:
        return "MEDIUM"
    elif score >= thresholds["low"]:
        return "LOW"
    else:
        return "NORMAL"


def reset_settings() -> bool:
    """Reset settings to defaults"""
    try:
        return save_settings(DEFAULT_SETTINGS.copy())
    except Exception as e:
        logger.error(f"Failed to reset settings: {e}")
        return False


def update_setting(key: str, value: Any) -> bool:
    """Update a single setting"""
    try:
        settings = get_settings()
        
        # Handle nested keys (e.g., "threatThresholds.low")
        if '.' in key:
            parts = key.split('.')
            current = settings
            for part in parts[:-1]:
                if part not in current:
                    current[part] = {}
                current = current[part]
            current[parts[-1]] = value
        else:
            settings[key] = value
        
        return save_settings(settings)
    except Exception as e:
        logger.error(f"Failed to update setting {key}: {e}")
        return False


def validate_settings(settings: Dict) -> tuple[bool, str]:
    """
    Validate settings structure and values
    
    Returns:
        (is_valid, error_message)
    """
    try:
        # Check required keys
        required_keys = ["whisperModel", "threatThresholds", "notifications", "analysis"]
        for key in required_keys:
            if key not in settings:
                return False, f"Missing required key: {key}"
        
        # Validate threat thresholds
        thresholds = settings["threatThresholds"]
        if not (0 <= thresholds["low"] <= thresholds["medium"] <= thresholds["high"] <= thresholds["critical"] <= 1):
            return False, "Invalid threshold values or order"
        
        # Validate whisper model
        valid_models = ["tiny", "base", "small", "medium", "large"]
        if settings["whisperModel"] not in valid_models:
            return False, f"Invalid Whisper model. Must be one of: {valid_models}"
        
        # Validate sound event count
        if not (1 <= settings["analysis"]["soundEventCount"] <= 20):
            return False, "Sound event count must be between 1 and 20"
        
        return True, ""
        
    except Exception as e:
        return False, f"Validation error: {str(e)}"
