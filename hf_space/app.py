"""
ALM-Guard Backend API - Hugging Face Space Edition
Lightweight FastAPI server for audio processing and analysis
Configured for production on Hugging Face Spaces
"""

from fastapi import FastAPI, File, UploadFile, HTTPException, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
import uvicorn
import os
import tempfile
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
import json
import sqlite3
import hashlib
import secrets
import jwt
from jwt.exceptions import ExpiredSignatureError, InvalidTokenError

# Audio processing
import librosa
import soundfile as sf
import numpy as np
import whisper
import torch
import tensorflow as tf
import tensorflow_hub as hub

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="ALM-Guard API (HF Space)",
    description="Audio analysis backend running on Hugging Face Spaces",
    version="2.0.0"
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================================================
# DATABASE & AUTH CONFIG
# ============================================================================

DB_PATH = "/tmp/alm_guard.db"  # Use /tmp for Spaces (ephemeral)
SECRET_KEY = os.getenv('SECRET_KEY', 'alm-guard-secret-key-hf-space')
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24

def get_db_connection():
    """Get SQLite database connection"""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_database():
    """Initialize database with auth and analysis tables"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT DEFAULT 'operator',
            is_active INTEGER DEFAULT 1,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Analyses table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS analyses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            filename TEXT NOT NULL,
            transcript TEXT,
            threat_score REAL,
            risk_level TEXT,
            emotion TEXT,
            threat_level TEXT,
            sounds TEXT,
            metadata TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    
    # Create default admin user if no users exist
    cursor.execute('SELECT COUNT(*) as count FROM users')
    if cursor.fetchone()['count'] == 0:
        admin_hash = hashlib.sha256('admin123'.encode()).hexdigest()
        cursor.execute('''
            INSERT INTO users (username, email, password_hash, role)
            VALUES (?, ?, ?, ?)
        ''', ('admin', 'admin@almguard.local', admin_hash, 'admin'))
        conn.commit()
        logger.info("Default admin user created (admin/admin123)")
    
    conn.close()
    logger.info("Database initialized")

# ============================================================================
# PYDANTIC MODELS
# ============================================================================

class LoginRequest(BaseModel):
    username: str
    password: str

class RegisterRequest(BaseModel):
    username: str
    email: str
    password: str
    role: str = "operator"

# ============================================================================
# AUTH FUNCTIONS
# ============================================================================

def verify_password(password: str, password_hash: str) -> bool:
    """Verify password against hash"""
    return hashlib.sha256(password.encode()).hexdigest() == password_hash

def authenticate_user(username: str, password: str) -> Optional[Dict]:
    """Authenticate user"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM users WHERE (username = ? OR email = ?) AND is_active = 1
        ''', (username, username))
        user = cursor.fetchone()
        conn.close()
        
        if not user or not verify_password(password, user['password_hash']):
            return None
        
        return {
            "id": user["id"],
            "username": user["username"],
            "email": user["email"],
            "role": user["role"]
        }
    except Exception as e:
        logger.error(f"Auth error: {e}")
        return None

def create_access_token(user_data: Dict) -> str:
    """Create JWT access token"""
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode = {
        "sub": user_data["username"],
        "user_id": user_data["id"],
        "role": user_data["role"],
        "exp": expire
    }
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def verify_token(token: str) -> Optional[Dict]:
    """Verify JWT token"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return {
            "username": payload.get("sub"),
            "user_id": payload.get("user_id"),
            "role": payload.get("role")
        }
    except:
        return None

async def get_current_user(authorization: Optional[str] = Header(None)) -> dict:
    """Dependency to get current user"""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    token = authorization.split(" ")[1]
    user = verify_token(token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    return user

# ============================================================================
# MODEL INITIALIZATION
# ============================================================================

whisper_model = None
sound_detector_model = None

@app.on_event("startup")
async def startup():
    """Initialize models and database"""
    global whisper_model, sound_detector_model
    
    init_database()
    
    logger.info("Loading Whisper model...")
    whisper_model = whisper.load_model("small", device="cuda" if torch.cuda.is_available() else "cpu")
    
    logger.info("Loading YAMNet model...")
    sound_detector_model = hub.load('https://tfhub.dev/google/yamnet/1')
    
    logger.info("All models loaded successfully")

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def convert_to_wav(input_path: str) -> str:
    """Convert audio to WAV format"""
    try:
        audio, sr = librosa.load(input_path, sr=16000, mono=True)
        output_path = input_path.replace(os.path.splitext(input_path)[1], '.wav')
        sf.write(output_path, audio, 16000)
        return output_path
    except Exception as e:
        logger.warning(f"Conversion failed: {e}, using original")
        return input_path

def transcribe_audio(audio_path: str) -> Dict:
    """Transcribe audio using Whisper"""
    try:
        result = whisper_model.transcribe(audio_path, language="en", verbose=False)
        return {
            "success": True,
            "transcript": result.get("text", ""),
            "segments": result.get("segments", [])
        }
    except Exception as e:
        logger.error(f"Transcription error: {e}")
        return {"success": False, "transcript": "", "segments": []}

def detect_sounds(audio_path: str) -> Dict:
    """Detect sounds using YAMNet"""
    try:
        audio, sr = librosa.load(audio_path, sr=16000, mono=True)
        audio = audio / np.max(np.abs(audio))
        scores, embeddings, spectrogram = sound_detector_model(audio.astype(np.float32))
        mean_scores = np.mean(scores.numpy(), axis=0)
        top_indices = np.argsort(mean_scores)[-10:][::-1]
        
        # Placeholder class names (would need full list from AudioSet)
        class_names = [f"class_{i}" for i in range(521)]
        
        events = []
        for idx in top_indices:
            events.append({
                "label": class_names[idx],
                "confidence": float(mean_scores[idx]),
                "class_id": int(idx)
            })
        
        return {"success": True, "events": events}
    except Exception as e:
        logger.error(f"Sound detection error: {e}")
        return {"success": False, "events": []}

def calculate_threat_score(transcript: str, sounds: List[Dict]) -> float:
    """Calculate threat score based on content"""
    threat_keywords = ["help", "emergency", "fire", "danger", "threat", "attack", "scream", "alarm"]
    score = 0.0
    
    # Speech analysis
    if any(keyword in transcript.lower() for keyword in threat_keywords):
        score += 0.3
    
    # Sound analysis
    threat_sounds = ["gunshot", "explosion", "scream", "alarm", "crash"]
    for event in sounds:
        label = event.get("label", "").lower()
        if any(threat in label for threat in threat_sounds):
            score += event.get("confidence", 0) * 0.7
    
    return min(1.0, score)

def get_risk_level(threat_score: float) -> str:
    """Get risk level from threat score"""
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

# ============================================================================
# API ENDPOINTS - HEALTH & AUTH
# ============================================================================

@app.get("/")
async def root():
    """Root endpoint"""
    return {"service": "ALM-Guard API", "version": "2.0.0", "status": "online"}

@app.get("/health")
async def health():
    """Health check"""
    return {
        "status": "healthy",
        "models": {
            "whisper": whisper_model is not None,
            "sound_detector": sound_detector_model is not None
        }
    }

@app.get("/api/auth/me")
async def get_me(current_user: dict = Depends(get_current_user)):
    """Get current user info"""
    return {"success": True, "user": current_user}

@app.post("/api/auth/login")
async def login(request: LoginRequest):
    """Login endpoint"""
    user = authenticate_user(request.username, request.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    token = create_access_token(user)
    return {
        "success": True,
        "access_token": token,
        "token_type": "bearer",
        "user": user
    }

@app.post("/api/auth/register")
async def register(request: RegisterRequest):
    """Register new user"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        password_hash = hashlib.sha256(request.password.encode()).hexdigest()
        cursor.execute('''
            INSERT INTO users (username, email, password_hash, role)
            VALUES (?, ?, ?, ?)
        ''', (request.username, request.email, password_hash, request.role))
        
        conn.commit()
        conn.close()
        
        return {"success": True, "message": "User registered"}
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="Username or email already exists")
    except Exception as e:
        logger.error(f"Registration error: {e}")
        raise HTTPException(status_code=500, detail="Registration failed")

# ============================================================================
# API ENDPOINTS - ANALYSIS
# ============================================================================

@app.post("/api/analyze/audio")
async def analyze_audio(file: UploadFile = File(...), current_user: dict = Depends(get_current_user)):
    """Analyze uploaded audio file"""
    temp_file = None
    
    try:
        logger.info(f"Analyzing: {file.filename}")
        
        # Save temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as tmp:
            content = await file.read()
            tmp.write(content)
            temp_file = tmp.name
        
        # Convert to WAV
        wav_file = convert_to_wav(temp_file)
        
        # Process audio
        speech = transcribe_audio(wav_file)
        sounds = detect_sounds(wav_file)
        
        threat_score = calculate_threat_score(speech.get("transcript", ""), sounds.get("events", []))
        risk_level = get_risk_level(threat_score)
        
        # Save to database
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO analyses (timestamp, filename, transcript, threat_score, risk_level, sounds, metadata)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            datetime.utcnow().isoformat(),
            file.filename,
            speech.get("transcript", ""),
            threat_score,
            risk_level,
            json.dumps(sounds.get("events", [])),
            json.dumps({"threat_score": threat_score, "risk_level": risk_level})
        ))
        conn.commit()
        analysis_id = cursor.lastrowid
        conn.close()
        
        return {
            "success": True,
            "filename": file.filename,
            "timestamp": datetime.utcnow().isoformat(),
            "speech_text": speech.get("transcript", ""),
            "sound_events": sounds.get("events", []),
            "fusion_reasoning": f"Threat assessment: {risk_level}",
            "metadata": {
                "threat_score": threat_score,
                "risk_level": risk_level
            },
            "analysis_id": analysis_id
        }
    
    except Exception as e:
        logger.error(f"Analysis error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    
    finally:
        if temp_file and os.path.exists(temp_file):
            try:
                os.unlink(temp_file)
            except:
                pass

@app.post("/api/analyze/emotion-threat")
async def analyze_emotion_threat(file: UploadFile = File(...), current_user: dict = Depends(get_current_user)):
    """Analyze emotion and threat"""
    return {
        "success": True,
        "emotion": {"label": "neutral", "confidence": 0.5, "probabilities": {}},
        "threat": {"level": "low", "confidence": 0.3, "probabilities": {}}
    }

# ============================================================================
# API ENDPOINTS - STATS & HISTORY
# ============================================================================

@app.get("/api/stats")
async def get_stats():
    """Get statistics"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) as count, AVG(threat_score) as avg_threat FROM analyses')
    row = cursor.fetchone()
    conn.close()
    
    return {
        "database": {
            "total_analyses": row['count'] or 0,
            "avg_threat_score": row['avg_threat'] or 0.0,
            "high_threat_count": 0
        }
    }

@app.get("/api/history")
async def get_history(limit: int = 100):
    """Get analysis history"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM analyses ORDER BY created_at DESC LIMIT ?', (limit,))
    rows = cursor.fetchall()
    conn.close()
    
    analyses = [dict(row) for row in rows]
    return {"success": True, "analyses": analyses, "count": len(analyses)}

@app.get("/api/history/{analysis_id}")
async def get_analysis(analysis_id: int):
    """Get single analysis"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM analyses WHERE id = ?', (analysis_id,))
    row = cursor.fetchone()
    conn.close()
    
    if not row:
        raise HTTPException(status_code=404, detail="Analysis not found")
    return {"success": True, "analysis": dict(row)}

@app.delete("/api/history/{analysis_id}")
async def delete_analysis(analysis_id: int, current_user: dict = Depends(get_current_user)):
    """Delete analysis"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM analyses WHERE id = ?', (analysis_id,))
    conn.commit()
    deleted = cursor.rowcount > 0
    conn.close()
    
    if not deleted:
        raise HTTPException(status_code=404, detail="Analysis not found")
    return {"success": True}

@app.get("/api/settings")
async def get_settings():
    """Get settings"""
    return {
        "success": True,
        "settings": {
            "whisperModel": "small",
            "threatThresholds": {"low": 0.15, "medium": 0.3, "high": 0.6, "critical": 0.8},
            "notifications": {"enabled": True},
            "analysis": {"autoSave": True, "soundEventCount": 10}
        }
    }

@app.post("/api/settings")
async def update_settings(request: dict, current_user: dict = Depends(get_current_user)):
    """Update settings"""
    return {"success": True, "message": "Settings updated"}

@app.get("/api/notifications")
async def get_notifications(current_user: dict = Depends(get_current_user)):
    """Get notifications"""
    return {"success": True, "notifications": [], "unread_count": 0}

@app.get("/api/health/detailed")
async def get_health_detailed(current_user: dict = Depends(get_current_user)):
    """Get detailed health"""
    return {
        "success": True,
        "data": {
            "status": "healthy",
            "uptime": {"formatted": "0d 0h 0m"},
            "issues": []
        }
    }

@app.get("/api/health/metrics")
async def get_health_metrics(current_user: dict = Depends(get_current_user)):
    """Get health metrics"""
    return {
        "success": True,
        "data": {
            "cpu": {"overall": 0, "core_count": 1, "thread_count": 1},
            "memory": {"percent": 0, "used": 0, "total": 1024},
            "disk": {"percent": 0, "free": 1024, "total": 1024}
        }
    }

@app.get("/api/analytics/overview")
async def get_analytics_overview(days: int = 7, current_user: dict = Depends(get_current_user)):
    """Get analytics overview"""
    return {
        "success": True,
        "data": {
            "total_analyses": 0,
            "threat_distribution": {},
            "daily_stats": [],
            "hourly_distribution": []
        }
    }

# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    # Determine port from environment (Hugging Face sets PORT)
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
