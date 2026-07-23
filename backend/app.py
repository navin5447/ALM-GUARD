"""
ALM-Guard Backend API
FastAPI server for audio processing, speech recognition, and sound detection
"""

from fastapi import FastAPI, File, UploadFile, WebSocket, WebSocketDisconnect, HTTPException, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
import uvicorn
import os
import tempfile
import logging
from datetime import datetime
from typing import List, Optional, Dict, Any
import json
import wave

from modules.speech.whisper_engine import get_whisper_engine
from modules.sound.sound_detector import get_sound_detector
from modules.fusion.fusion_engine import get_fusion_engine
from modules.utils import audio_preprocess
import database
import settings_manager
import auth
from email_alerts import get_email_service
import analytics
import notifications
import audit_log
import system_health
import scheduled_reports

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="ALM-Guard API",
    description="""
    **Audio Language Model Guard** - Comprehensive Speech and Sound Analysis System
    
    ## Features
    - **Audio Analysis**: Upload audio files for speech recognition and sound detection
    - **Real-time Monitoring**: WebSocket support for live audio streaming
    - **Threat Assessment**: Fusion-based threat scoring with risk levels
    - **User Management**: JWT authentication with role-based access control
    - **Analytics**: Advanced analytics and reporting capabilities
    - **Notifications**: Real-time notification system
    - **System Health**: Comprehensive system monitoring and health checks
    
    ## Authentication
    Most endpoints require JWT authentication. Include the token in the Authorization header:
    ```
    Authorization: Bearer <your_token>
    ```
    
    ## Role-Based Access
    - **Admin**: Full system access
    - **Operator**: Audio analysis and monitoring
    - **Viewer**: Read-only access
    
    ## Default Credentials
    - Username: `admin`
    - Password: `admin123`
    """,
    version="2.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    contact={
        "name": "ALM-Guard Support",
        "email": "support@almguard.com"
    },
    license_info={
        "name": "MIT License",
        "url": "https://opensource.org/licenses/MIT"
    }
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================================================
# PYDANTIC MODELS (for API documentation)
# ============================================================================

class LoginRequest(BaseModel):
    username: str = Field(description="Username", examples=["admin"])
    password: str = Field(description="Password", examples=["admin123"])

class RegisterRequest(BaseModel):
    username: str = Field(..., description="Username", min_length=3)
    email: str = Field(..., description="Email address")
    password: str = Field(..., description="Password", min_length=6)
    role: str = Field(default="operator", description="User role: admin, operator, or viewer")

class LoginResponse(BaseModel):
    success: bool
    access_token: str
    token_type: str
    user: Dict[str, Any]

class AnalysisResponse(BaseModel):
    success: bool
    filename: str
    timestamp: str
    speech_text: str
    sound_events: List[Dict]
    fusion_reasoning: str
    metadata: Dict
    analysis: Dict
    analysis_id: Optional[int]

class HealthResponse(BaseModel):
    status: str = Field(description="Health status", examples=["healthy"])
    timestamp: str
    service: str = Field(description="Service name", examples=["ALM-Guard API"])

# Global model instances (lazy loading)
whisper_engine = None
sound_detector = None
fusion_engine = None

# Security
security = HTTPBearer(auto_error=False)


# Dependency to get current user from JWT token
async def get_current_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)):
    """Verify JWT token and return current user"""
    if not credentials:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    token = credentials.credentials
    user_data = auth.verify_token(token)
    
    if not user_data:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    
    return user_data


# Optional authentication (allows unauthenticated access)
async def get_current_user_optional(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)):
    """Get current user if authenticated, otherwise None"""
    if not credentials:
        return None
    
    token = credentials.credentials
    return auth.verify_token(token)


# Dependency to check admin role
async def require_admin(current_user: dict = Depends(get_current_user)):
    """Require admin role"""
    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return current_user

# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []
    
    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"WebSocket connected. Total connections: {len(self.active_connections)}")
    
    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)
        logger.info(f"WebSocket disconnected. Total connections: {len(self.active_connections)}")
    
    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.error(f"Broadcast error: {e}")

manager = ConnectionManager()


@app.on_event("startup")
async def startup_event():
    """Initialize models and database on startup"""
    global whisper_engine, sound_detector, fusion_engine
    
    logger.info("Initializing ALM-Guard system...")
    
    try:
        # Initialize database
        database.init_db()
        logger.info("Database initialized")
        
        # Initialize authentication
        auth.init_auth_db()
        logger.info("Authentication system initialized")
        
        # Initialize models
        whisper_engine = get_whisper_engine(model_size="small")
        sound_detector = get_sound_detector()
        fusion_engine = get_fusion_engine()
        logger.info("All models initialized successfully")
    except Exception as e:
        logger.error(f"Initialization failed: {e}")


@app.get("/")
async def root():
    """API root endpoint"""
    return {
        "service": "ALM-Guard API",
        "version": "1.0.0",
        "status": "online",
        "timestamp": datetime.utcnow().isoformat()
    }


@app.get("/health")
async def basic_health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "models": {
            "whisper": whisper_engine is not None,
            "sound_detector": sound_detector is not None,
            "fusion_engine": fusion_engine is not None
        },
        "timestamp": datetime.utcnow().isoformat()
    }


@app.post("/api/analyze/audio")
async def analyze_audio(file: UploadFile = File(...), current_user: dict = Depends(get_current_user)):
    """
    Analyze uploaded audio file
    Performs speech transcription, sound detection, and fusion analysis
    """
    temp_file = None
    wav_file = None
    
    try:
        logger.info(f"Processing audio file: {file.filename}")
        
        # Log audit trail
        audit_log.log_action(
            action="analyze_audio",
            user_id=current_user.get("user_id") or current_user.get("id"),
            username=current_user.get("username", "unknown"),
            resource="analysis",
            details={"filename": file.filename},
            status="started"
        )
        
        # Validate file type - check both content type and extension
        suffix = os.path.splitext(file.filename)[1].lower() if file.filename else ".wav"
        valid_extensions = ['.wav', '.mp3', '.mpeg', '.mp4', '.m4a', '.ogg', '.flac', '.aac', '.wma']
        
        is_valid = False
        if file.content_type and file.content_type.startswith("audio/"):
            is_valid = True
        elif suffix in valid_extensions:
            is_valid = True
            
        if not is_valid:
            raise HTTPException(status_code=400, detail=f"Invalid audio file format. Supported: {', '.join(valid_extensions)}")
        
        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            content = await file.read()
            tmp.write(content)
            temp_file = tmp.name
        
        # Convert to WAV if needed
        wav_file = audio_preprocess.convert_to_wav_if_needed(temp_file)
        
        # Step 1: Speech Recognition
        logger.info("Running speech recognition...")
        if whisper_engine is None:
            raise HTTPException(status_code=503, detail="Whisper engine not initialized")
        speech_result = whisper_engine.transcribe_audio(wav_file)
        
        # Step 2: Sound Detection
        logger.info("Running sound detection...")
        if sound_detector is None:
            raise HTTPException(status_code=503, detail="Sound detector not initialized")
        sound_result = sound_detector.detect_sound(wav_file, top_k=10)
        
        # Step 3: Fusion Analysis
        logger.info("Running fusion analysis...")
        if fusion_engine is None:
            raise HTTPException(status_code=503, detail="Fusion engine not initialized")
        fusion_result = fusion_engine.process_complete_analysis(
            speech_result,
            sound_result
        )
        
        # Add segments to metadata so they are saved to database
        db_metadata = fusion_result.get("metadata", {}).copy()
        db_metadata["segments"] = speech_result.get("segments", [])

        # Build response
        response = {
            "success": True,
            "filename": file.filename,
            "timestamp": datetime.utcnow().isoformat(),
            "speech_text": speech_result.get("transcript", ""),
            "segments": speech_result.get("segments", []),
            "sound_events": sound_result.get("events", []),
            "fusion_reasoning": fusion_result.get("reasoning_prompt", ""),
            "metadata": db_metadata,
            "analysis": fusion_result.get("fusion_data", {})
        }
        
        # Save to database
        try:
            analysis_id = database.save_analysis(
                filename=file.filename or "unknown.wav",
                transcript=speech_result.get("transcript", ""),
                threat_score=fusion_result.get("metadata", {}).get("threat_score", 0),
                risk_level=fusion_result.get("metadata", {}).get("risk_level", "NORMAL"),
                sounds=sound_result.get("events", []),
                metadata=db_metadata
            )
            response["analysis_id"] = analysis_id
            logger.info(f"Saved analysis to database with ID: {analysis_id}")
            
            # Log successful analysis
            risk_level = fusion_result.get("metadata", {}).get("risk_level", "NORMAL")
            audit_log.log_action(
                action="analyze_audio",
                user_id=current_user.get("user_id") or current_user.get("id"),
                username=current_user.get("username", "unknown"),
                resource="analysis",
                resource_id=str(analysis_id),
                details={
                    "filename": file.filename,
                    "risk_level": risk_level,
                    "threat_score": fusion_result.get("metadata", {}).get("threat_score", 0)
                },
                status="success"
            )
            
            # Send email alert for high/critical threats
            if risk_level in ["HIGH", "CRITICAL"]:
                try:
                    email_service = get_email_service()
                    alert_data = {
                        "risk_level": risk_level,
                        "threat_score": fusion_result.get("metadata", {}).get("threat_score", 0),
                        "transcript": speech_result.get("transcript", ""),
                        "filename": file.filename,
                        "sounds": sound_result.get("events", []),
                        "timestamp": datetime.utcnow().isoformat()
                    }
                    email_service.send_threat_alert(alert_data)
                    
                    # Create notification for threat
                    notifications.create_notification(
                        user_id=None,  # Broadcast to all users
                        notification_type="threat",
                        title=f"{risk_level} Threat Detected",
                        message=f"Audio analysis detected a {risk_level} threat in {file.filename}",
                        data={
                            "analysis_id": analysis_id,
                            "risk_level": risk_level,
                            "filename": file.filename
                        }
                    )
                except Exception as email_error:
                    logger.warning(f"Failed to send email alert: {email_error}")
            
        except Exception as db_error:
            logger.warning(f"Failed to save to database: {db_error}")
        
        logger.info("Analysis complete")
        return JSONResponse(content=response)
        
    except Exception as e:
        logger.error(f"Audio analysis failed: {e}")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")
    
    finally:
        # Cleanup temporary files
        if temp_file and os.path.exists(temp_file):
            try:
                os.unlink(temp_file)
                if wav_file and temp_file != wav_file and os.path.exists(wav_file):
                    os.unlink(wav_file)
            except Exception as e:
                logger.warning(f"Cleanup failed: {e}")


@app.post("/api/analyze/emotion-threat")
async def analyze_emotion_threat(file: UploadFile = File(...), current_user: dict = Depends(get_current_user)):
    """
    Analyze audio for emotion and threat detection using trained model
    Returns emotion classification and threat level predictions
    """
    from inference import get_model
    
    temp_file = None
    
    try:
        # Validate audio file
        if not file.filename.endswith(('.wav', '.mp3', '.flac', '.m4a', '.ogg', '.webm')):
            raise HTTPException(status_code=400, detail="Invalid audio format. Supported: wav, mp3, flac, m4a, ogg, webm")
        
        # Save uploaded file
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as temp:
            content = await file.read()
            temp.write(content)
            temp_file = temp.name
        
        logger.info(f"Analyzing emotion/threat for: {file.filename}")
        
        # Load trained model (singleton)
        model = get_model('../trained_models/alm_real_model.pt')
        
        # Run prediction
        result = model.predict(temp_file)
        
        # Log to audit trail
        audit_log.log_action(
            action="emotion_threat_analysis",
            user_id=current_user.get("user_id") or current_user.get("id"),
            username=current_user.get("username", "unknown"),
            resource="analysis",
            details={
                'filename': file.filename,
                'emotion': result['emotion']['label'],
                'emotion_confidence': result['emotion']['confidence'],
                'threat_level': result['threat']['level'],
                'threat_confidence': result['threat']['confidence']
            },
            status="success"
        )
        
        response = {
            "success": True,
            "filename": file.filename,
            "timestamp": datetime.utcnow().isoformat(),
            "emotion": result['emotion'],
            "threat": result['threat'],
            "user": current_user.get('username')
        }
        
        return JSONResponse(content=response)
        
    except Exception as e:
        logger.error(f"Emotion/threat analysis failed: {e}")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")
    
    finally:
        # Cleanup temporary file
        if temp_file and os.path.exists(temp_file):
            try:
                os.unlink(temp_file)
            except Exception as e:
                logger.warning(f"Cleanup failed: {e}")


@app.post("/api/transcribe")
async def transcribe_audio(file: UploadFile = File(...), current_user: dict = Depends(get_current_user)):
    """
    Transcribe audio file to text only
    """
    temp_file = None
    wav_file = None
    
    try:
        logger.info(f"Transcribing audio: {file.filename}")
        
        # Save uploaded file
        suffix = os.path.splitext(file.filename)[1] if file.filename else ".wav"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            content = await file.read()
            tmp.write(content)
            temp_file = tmp.name
        
        # Convert to WAV
        wav_file = audio_preprocess.convert_to_wav_if_needed(temp_file)
        
        # Transcribe
        if whisper_engine is None:
            raise HTTPException(status_code=503, detail="Whisper engine not initialized")
        result = whisper_engine.transcribe_audio(wav_file)
        
        return JSONResponse(content={
            "success": result["success"],
            "transcript": result.get("transcript", ""),
            "segments": result.get("segments", []),
            "language": result.get("language", "en")
        })
        
    except Exception as e:
        logger.error(f"Transcription failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    
    finally:
        if temp_file and os.path.exists(temp_file):
            try:
                os.unlink(temp_file)
                if wav_file and temp_file != wav_file and os.path.exists(wav_file):
                    os.unlink(wav_file)
            except:
                pass


@app.post("/api/detect-sound")
async def detect_sound(file: UploadFile = File(...), current_user: dict = Depends(get_current_user)):
    """
    Detect sound events in audio file
    """
    temp_file = None
    wav_file = None
    
    try:
        logger.info(f"Detecting sounds: {file.filename}")
        
        # Save uploaded file
        suffix = os.path.splitext(file.filename)[1] if file.filename else ".wav"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            content = await file.read()
            tmp.write(content)
            temp_file = tmp.name
        
        # Convert to WAV
        wav_file = audio_preprocess.convert_to_wav_if_needed(temp_file)
        
        # Detect sounds
        if sound_detector is None:
            raise HTTPException(status_code=503, detail="Sound detector not initialized")
        result = sound_detector.detect_sound(wav_file, top_k=5)
        
        return JSONResponse(content=result)
        
    except Exception as e:
        logger.error(f"Sound detection failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    
    finally:
        if temp_file and os.path.exists(temp_file):
            try:
                os.unlink(temp_file)
                if wav_file and temp_file != wav_file and os.path.exists(wav_file):
                    os.unlink(wav_file)
            except:
                pass


@app.websocket("/ws/audio-stream-mock")
async def websocket_audio_handler(websocket: WebSocket):
    """
    WebSocket endpoint for real-time audio streaming (Mock)
    """
    await manager.connect(websocket)
    
    try:
        while True:
            # Receive audio data
            data = await websocket.receive_text()
            message = json.loads(data)
            
            if message.get("type") == "audio_chunk":
                # Process audio chunk
                # In production, implement proper audio chunk processing
                
                response = {
                    "type": "processing",
                    "message": "Audio chunk received",
                    "timestamp": datetime.utcnow().isoformat()
                }
                
                await websocket.send_json(response)
            
            elif message.get("type") == "ping":
                await websocket.send_json({"type": "pong"})
    
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        logger.info("WebSocket client disconnected")
    
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(websocket)


@app.get("/api/stats")
async def get_stats(current_user: Optional[dict] = Depends(get_current_user_optional)):
    """Get system statistics"""
    db_stats = database.get_statistics()
    
    return {
        "active_connections": len(manager.active_connections),
        "models_loaded": {
            "whisper": whisper_engine is not None,
            "sound_detector": sound_detector is not None,
            "fusion_engine": fusion_engine is not None
        },
        "database": db_stats,
        "timestamp": datetime.utcnow().isoformat()
    }


@app.get("/api/history")
async def get_history(limit: int = 100, offset: int = 0, current_user: Optional[dict] = Depends(get_current_user_optional)):
    """Get analysis history"""
    try:
        analyses = database.get_all_analyses(limit=limit, offset=offset)
        return {
            "success": True,
            "count": len(analyses),
            "analyses": analyses
        }
    except Exception as e:
        logger.error(f"Failed to fetch history: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/history/{analysis_id}")
async def get_history_item(analysis_id: int, current_user: Optional[dict] = Depends(get_current_user_optional)):
    """Get single analysis by ID"""
    try:
        analysis = database.get_analysis_by_id(analysis_id)
        if analysis:
            return {"success": True, "analysis": analysis}
        else:
            raise HTTPException(status_code=404, detail="Analysis not found")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to fetch analysis: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/history/{analysis_id}")
async def delete_history_item(analysis_id: int, current_user: dict = Depends(get_current_user)):
    """Delete analysis by ID"""
    try:
        deleted = database.delete_analysis(analysis_id)
        if deleted:
            return {"success": True, "message": "Analysis deleted"}
        else:
            raise HTTPException(status_code=404, detail="Analysis not found")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete analysis: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/export/csv")
async def export_csv(limit: int = 100, current_user: Optional[dict] = Depends(get_current_user_optional)):
    """Export analyses as CSV"""
    try:
        from modules.utils.export_utils import generate_csv_report
        from fastapi.responses import StreamingResponse
        
        analyses = database.get_all_analyses(limit=limit)
        csv_content = generate_csv_report(analyses)
        
        return StreamingResponse(
            iter([csv_content]),
            media_type="text/csv",
            headers={
                "Content-Disposition": f"attachment; filename=alm_guard_export_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"
            }
        )
    except Exception as e:
        logger.error(f"CSV export failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/export/pdf")
async def export_pdf(limit: int = 50, current_user: Optional[dict] = Depends(get_current_user_optional)):
    """Export analyses as PDF"""
    try:
        from modules.utils.export_utils import generate_pdf_report
        from fastapi.responses import StreamingResponse
        
        analyses = database.get_all_analyses(limit=limit)
        pdf_bytes = generate_pdf_report(analyses)
        
        return StreamingResponse(
            iter([pdf_bytes]),
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename=alm_guard_report_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.pdf"
            }
        )
    except Exception as e:
        logger.error(f"PDF export failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/export/analysis/{analysis_id}/pdf")
async def export_single_analysis_pdf(analysis_id: int, current_user: Optional[dict] = Depends(get_current_user_optional)):
    """Export single analysis as PDF"""
    try:
        from modules.utils.export_utils import generate_single_analysis_pdf
        from fastapi.responses import StreamingResponse
        
        analysis = database.get_analysis_by_id(analysis_id)
        if not analysis:
            raise HTTPException(status_code=404, detail="Analysis not found")
        
        pdf_bytes = generate_single_analysis_pdf(analysis)
        
        return StreamingResponse(
            iter([pdf_bytes]),
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename=analysis_{analysis_id}_{datetime.utcnow().strftime('%Y%m%d')}.pdf"
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Single analysis PDF export failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/analyze/batch")
async def analyze_batch(files: List[UploadFile] = File(...), current_user: dict = Depends(get_current_user)):
    """
    Analyze multiple audio files in batch
    """
    if len(files) > 10:
        raise HTTPException(status_code=400, detail="Maximum 10 files allowed per batch")
    
    results = []
    
    for file in files:
        temp_file = None
        wav_file = None
        try:
            logger.info(f"Processing batch file: {file.filename}")
            
            # Validate file type
            suffix = os.path.splitext(file.filename)[1].lower() if file.filename else ".wav"
            valid_extensions = ['.wav', '.mp3', '.mpeg', '.mp4', '.m4a', '.ogg', '.flac', '.aac', '.wma']
            
            is_valid = False
            if file.content_type and file.content_type.startswith("audio/"):
                is_valid = True
            elif suffix in valid_extensions:
                is_valid = True
                
            if not is_valid:
                results.append({
                    "filename": file.filename,
                    "success": False,
                    "error": f"Invalid audio format"
                })
                continue
            
            # Save uploaded file temporarily
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                content = await file.read()
                tmp.write(content)
                temp_file = tmp.name
            
            # Convert to WAV if needed
            wav_file = audio_preprocess.convert_to_wav_if_needed(temp_file)
            
            # Process audio - check engines are initialized
            if whisper_engine is None or sound_detector is None or fusion_engine is None:
                raise HTTPException(status_code=503, detail="Analysis engines not initialized")
                
            speech_result = whisper_engine.transcribe_audio(wav_file)
            sound_result = sound_detector.detect_sound(wav_file, top_k=10)
            fusion_result = fusion_engine.process_complete_analysis(speech_result, sound_result)
            
            # Save to database
            try:
                analysis_id = database.save_analysis(
                    filename=file.filename or "unknown.wav",
                    transcript=speech_result.get("transcript", ""),
                    threat_score=fusion_result.get("metadata", {}).get("threat_score", 0),
                    risk_level=fusion_result.get("metadata", {}).get("risk_level", "NORMAL"),
                    sounds=sound_result.get("events", []),
                    metadata=fusion_result.get("metadata", {})
                )
                
                results.append({
                    "filename": file.filename,
                    "success": True,
                    "analysis_id": analysis_id,
                    "threat_score": fusion_result.get("metadata", {}).get("threat_score", 0),
                    "risk_level": fusion_result.get("metadata", {}).get("risk_level", "NORMAL"),
                    "transcript": speech_result.get("transcript", "")[:100]
                })
                
            except Exception as db_error:
                logger.warning(f"Failed to save batch analysis: {db_error}")
                results.append({
                    "filename": file.filename,
                    "success": False,
                    "error": "Database save failed"
                })
            
        except Exception as e:
            logger.error(f"Batch processing failed for {file.filename}: {e}")
            results.append({
                "filename": file.filename,
                "success": False,
                "error": str(e)
            })
        
        finally:
            # Cleanup temporary files
            if temp_file and os.path.exists(temp_file):
                try:
                    os.unlink(temp_file)
                    if wav_file and temp_file != wav_file and os.path.exists(wav_file):
                        os.unlink(wav_file)
                except:
                    pass
    
    successful = sum(1 for r in results if r.get("success"))
    
    return {
        "success": True,
        "total": len(files),
        "successful": successful,
        "failed": len(files) - successful,
        "results": results
    }


@app.get("/api/settings")
async def get_settings():
    """Get current settings"""
    try:
        settings = settings_manager.get_settings()
        return {
            "success": True,
            "settings": settings
        }
    except Exception as e:
        logger.error(f"Failed to get settings: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/settings")
async def update_settings(request: dict):
    """Update settings"""
    try:
        # Validate settings
        is_valid, error_msg = settings_manager.validate_settings(request)
        if not is_valid:
            raise HTTPException(status_code=400, detail=error_msg)
        
        # Save settings
        success = settings_manager.save_settings(request)
        if success:
            return {
                "success": True,
                "message": "Settings updated successfully"
            }
        else:
            raise HTTPException(status_code=500, detail="Failed to save settings")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update settings: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/settings/reset")
async def reset_settings():
    """Reset settings to defaults"""
    try:
        success = settings_manager.reset_settings()
        if success:
            return {
                "success": True,
                "message": "Settings reset to defaults",
                "settings": settings_manager.get_settings()
            }
        else:
            raise HTTPException(status_code=500, detail="Failed to reset settings")
    except Exception as e:
        logger.error(f"Failed to reset settings: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Authentication Endpoints ====================

@app.post("/api/auth/register")
async def register(request: RegisterRequest):
    """Register new user"""
    try:
        # Validate role
        if request.role not in ["admin", "operator", "viewer"]:
            raise HTTPException(status_code=400, detail="Invalid role")
        
        user_id = auth.create_user(request.username, request.email, request.password, request.role)
        
        if user_id:
            return {
                "success": True,
                "message": "User created successfully",
                "user_id": user_id
            }
        else:
            raise HTTPException(status_code=400, detail="Username or email already exists")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Registration failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/auth/login")
async def login(request: LoginRequest):
    """Login and get JWT token"""
    try:
        # DEBUG: Log received request
        logger.info(f"Login request received - Username: {request.username}")
        
        user_data = auth.authenticate_user(request.username, request.password)
        
        if not user_data:
            # Log failed login attempt
            audit_log.log_action(
                action="login",
                username=request.username,
                status="failure",
                details={"reason": "Invalid credentials"}
            )
            raise HTTPException(status_code=401, detail="Invalid credentials")
        
        # Create access token
        access_token = auth.create_access_token(user_data)
        
        # Log successful login
        audit_log.log_action(
            action="login",
            user_id=user_data["id"],
            username=user_data["username"],
            status="success"
        )
        
        # Create notification
        notifications.create_notification(
            user_id=user_data["id"],
            notification_type="system",
            title="New Login",
            message=f"Successful login from your account",
            data={"timestamp": datetime.now().isoformat()}
        )
        
        return {
            "success": True,
            "access_token": access_token,
            "token_type": "bearer",
            "user": {
                "id": user_data["id"],
                "username": user_data["username"],
                "email": user_data["email"],
                "role": user_data["role"]
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/auth/me")
async def get_current_user_info(current_user: dict = Depends(get_current_user)):
    """Get current user information"""
    user_data = auth.get_user_by_id(current_user["user_id"])
    if user_data:
        return {
            "success": True,
            "user": user_data
        }
    else:
        raise HTTPException(status_code=404, detail="User not found")


@app.get("/api/auth/users")
async def get_users(current_user: dict = Depends(require_admin)):
    """Get all users (admin only)"""
    try:
        users = auth.get_all_users()
        return {
            "success": True,
            "users": users
        }
    except Exception as e:
        logger.error(f"Failed to get users: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/api/auth/users/{user_id}")
async def update_user_endpoint(user_id: int, email: Optional[str] = None, 
                               role: Optional[str] = None, is_active: Optional[bool] = None,
                               current_user: dict = Depends(require_admin)):
    """Update user (admin only)"""
    try:
        kwargs = {}
        if email is not None:
            kwargs['email'] = email
        if role is not None:
            kwargs['role'] = role
        if is_active is not None:
            kwargs['is_active'] = 1 if is_active else 0
        
        success = auth.update_user(user_id, **kwargs)
        
        if success:
            return {
                "success": True,
                "message": "User updated successfully"
            }
        else:
            raise HTTPException(status_code=400, detail="Failed to update user")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update user: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/auth/users/{user_id}")
async def delete_user_endpoint(user_id: int, current_user: dict = Depends(require_admin)):
    """Delete user (admin only)"""
    try:
        # Prevent deleting self
        if user_id == current_user["user_id"]:
            raise HTTPException(status_code=400, detail="Cannot delete your own account")
        
        success = auth.delete_user(user_id)
        
        if success:
            return {
                "success": True,
                "message": "User deleted successfully"
            }
        else:
            raise HTTPException(status_code=400, detail="Failed to delete user")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete user: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Email Alert Endpoints ====================

@app.post("/api/alerts/configure")
async def configure_email_alerts(smtp_server: str, smtp_port: int, username: str, 
                                 password: str, from_email: Optional[str] = None,
                                 current_user: dict = Depends(require_admin)):
    """Configure email alert settings (admin only)"""
    try:
        email_service = get_email_service()
        email_service.configure(smtp_server, smtp_port, username, password, from_email)
        return {
            "success": True,
            "message": "Email alerts configured successfully"
        }
    except Exception as e:
        logger.error(f"Failed to configure email alerts: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/alerts/recipients/add")
async def add_alert_recipient(email: str, current_user: dict = Depends(require_admin)):
    """Add email alert recipient (admin only)"""
    try:
        email_service = get_email_service()
        email_service.add_recipient(email)
        return {
            "success": True,
            "message": f"Recipient {email} added"
        }
    except Exception as e:
        logger.error(f"Failed to add recipient: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/alerts/recipients/remove")
async def remove_alert_recipient(email: str, current_user: dict = Depends(require_admin)):
    """Remove email alert recipient (admin only)"""
    try:
        email_service = get_email_service()
        email_service.remove_recipient(email)
        return {
            "success": True,
            "message": f"Recipient {email} removed"
        }
    except Exception as e:
        logger.error(f"Failed to remove recipient: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/alerts/test")
async def send_test_alert(email: str, current_user: dict = Depends(require_admin)):
    """Send test email alert (admin only)"""
    try:
        email_service = get_email_service()
        success = email_service.send_test_email(email)
        
        if success:
            return {
                "success": True,
                "message": f"Test email sent to {email}"
            }
        else:
            raise HTTPException(status_code=500, detail="Failed to send test email")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to send test email: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Analytics Endpoints ====================

@app.get("/api/analytics/overview")
async def get_analytics_overview(days: int = 30, current_user: dict = Depends(get_current_user)):
    """Get analytics overview"""
    try:
        data = analytics.get_analytics_overview(days)
        return {
            "success": True,
            "data": data
        }
    except Exception as e:
        logger.error(f"Failed to get analytics overview: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/analytics/timeline")
async def get_threat_timeline(days: int = 7, current_user: dict = Depends(get_current_user)):
    """Get threat timeline"""
    try:
        data = analytics.get_threat_timeline(days)
        return {
            "success": True,
            "timeline": data
        }
    except Exception as e:
        logger.error(f"Failed to get threat timeline: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/analytics/sounds")
async def get_sound_statistics(days: int = 30, current_user: dict = Depends(get_current_user)):
    """Get sound event statistics"""
    try:
        data = analytics.get_sound_event_statistics(days)
        return {
            "success": True,
            "data": data
        }
    except Exception as e:
        logger.error(f"Failed to get sound statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/analytics/patterns")
async def get_threat_patterns_endpoint(current_user: dict = Depends(get_current_user)):
    """Get threat pattern analysis"""
    try:
        data = analytics.get_threat_patterns()
        return {
            "success": True,
            "data": data
        }
    except Exception as e:
        logger.error(f"Failed to get threat patterns: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/analytics/performance")
async def get_performance_metrics(current_user: dict = Depends(get_current_user)):
    """Get system performance metrics"""
    try:
        data = analytics.get_performance_metrics()
        return {
            "success": True,
            "metrics": data
        }
    except Exception as e:
        logger.error(f"Failed to get performance metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/analytics/compare")
async def get_comparative_analysis(start_period: int = 30, compare_period: int = 30,
                                   current_user: dict = Depends(get_current_user)):
    """Get comparative period analysis"""
    try:
        data = analytics.get_comparative_analysis(start_period, compare_period)
        return {
            "success": True,
            "data": data
        }
    except Exception as e:
        logger.error(f"Failed to get comparative analysis: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.websocket("/ws/audio-stream")
async def websocket_audio_stream(websocket: WebSocket):
    """
    WebSocket endpoint for real-time audio streaming
    Client sends audio chunks, server processes and returns results
    """
    await manager.connect(websocket)
    
    try:
        # Send initial connection message
        await websocket.send_json({
            "type": "connection",
            "status": "connected",
            "message": "Ready to receive audio stream"
        })
        
        audio_buffer = []
        chunk_duration = 3.0  # Process every 3 seconds of audio
        sample_rate = 16000
        expected_samples = int(chunk_duration * sample_rate)
        
        while True:
            # Receive audio data from client
            data = await websocket.receive()
            
            if data["type"] == "websocket.disconnect":
                break
            
            # Handle text messages (control commands)
            if "text" in data:
                message = json.loads(data["text"])
                
                if message.get("type") == "ping":
                    await websocket.send_json({"type": "pong"})
                    continue
                
                if message.get("type") == "stop":
                    audio_buffer.clear()
                    await websocket.send_json({
                        "type": "stopped",
                        "message": "Audio processing stopped"
                    })
                    continue
            
            # Handle binary audio data
            if "bytes" in data:
                audio_chunk = data["bytes"]
                audio_buffer.append(audio_chunk)
                
                # Calculate total samples received
                total_bytes = sum(len(chunk) for chunk in audio_buffer)
                total_samples = total_bytes // 2  # Assuming 16-bit audio
                
                # Process when we have enough audio
                if total_samples >= expected_samples:
                    try:
                        # Combine audio chunks
                        combined_audio = b''.join(audio_buffer)
                        
                        # Save to temporary file
                        with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as tmp:
                            # Write WAV header
                            import wave
                            with wave.open(tmp.name, 'wb') as wav_file:
                                wav_file.setnchannels(1)
                                wav_file.setsampwidth(2)  # 16-bit
                                wav_file.setframerate(sample_rate)
                                wav_file.writeframes(combined_audio)
                            
                            temp_file = tmp.name
                        
                        # Process audio
                        if whisper_engine and sound_detector and fusion_engine:
                            # Speech recognition
                            speech_result = whisper_engine.transcribe_audio(temp_file)
                            
                            # Sound detection
                            sound_result = sound_detector.detect_sound(temp_file, top_k=10)
                            
                            # Fusion analysis
                            fusion_result = fusion_engine.process_complete_analysis(
                                speech_result,
                                sound_result
                            )
                            
                            # Prepare metadata with segments
                            db_metadata = fusion_result.get("metadata", {}).copy()
                            db_metadata["segments"] = speech_result.get("segments", [])

                            # Send results back to client
                            await websocket.send_json({
                                "type": "analysis",
                                "timestamp": datetime.utcnow().isoformat(),
                                "transcript": speech_result.get("transcript", ""),
                                "segments": speech_result.get("segments", []),
                                "sounds": sound_result.get("events", []),
                                "threat_score": fusion_result.get("metadata", {}).get("threat_score", 0),
                                "risk_level": fusion_result.get("metadata", {}).get("risk_level", "NORMAL"),
                                "metadata": db_metadata
                            })
                            
                            # Save to database
                            try:
                                database.save_analysis(
                                    filename="stream_recording.wav",
                                    transcript=speech_result.get("transcript", ""),
                                    threat_score=fusion_result.get("metadata", {}).get("threat_score", 0),
                                    risk_level=fusion_result.get("metadata", {}).get("risk_level", "NORMAL"),
                                    sounds=sound_result.get("events", []),
                                    metadata=db_metadata
                                )
                            except Exception as db_error:
                                logger.warning(f"Failed to save stream analysis: {db_error}")
                        
                        # Cleanup
                        os.unlink(temp_file)
                        
                    except Exception as process_error:
                        logger.error(f"Stream processing error: {process_error}")
                        await websocket.send_json({
                            "type": "error",
                            "message": f"Processing failed: {str(process_error)}"
                        })
                    
                    finally:
                        # Clear buffer for next chunk
                        audio_buffer.clear()
    
    except WebSocketDisconnect:
        logger.info("Client disconnected from audio stream")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
    finally:
        manager.disconnect(websocket)


# ============================================================================
# NOTIFICATION ENDPOINTS
# ============================================================================

@app.get("/api/notifications")
async def get_notifications(
    unread_only: bool = False,
    limit: int = 50,
    current_user: dict = Depends(get_current_user)
):
    """Get user notifications"""
    try:
        user_id = current_user.get('id') or current_user.get('user_id')
        notifs = notifications.get_user_notifications(
            user_id=user_id,
            unread_only=unread_only,
            limit=limit
        )
        
        unread_count = notifications.get_unread_count(user_id)
        
        return {
            "success": True,
            "notifications": notifs,
            "unread_count": unread_count
        }
    except Exception as e:
        logger.error(f"Failed to get notifications: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/notifications/{notification_id}/read")
async def mark_notification_read(
    notification_id: int,
    current_user: dict = Depends(get_current_user)
):
    """Mark notification as read"""
    try:
        success = notifications.mark_as_read(notification_id, current_user['id'])
        
        if not success:
            raise HTTPException(status_code=404, detail="Notification not found")
        
        return {"success": True, "message": "Notification marked as read"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to mark notification as read: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/notifications/read-all")
async def mark_all_notifications_read(current_user: dict = Depends(get_current_user)):
    """Mark all notifications as read"""
    try:
        count = notifications.mark_all_as_read(current_user['id'])
        return {
            "success": True,
            "message": f"Marked {count} notifications as read",
            "count": count
        }
    except Exception as e:
        logger.error(f"Failed to mark all notifications as read: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/notifications/{notification_id}")
async def delete_notification(
    notification_id: int,
    current_user: dict = Depends(get_current_user)
):
    """Delete a notification"""
    try:
        success = notifications.delete_notification(notification_id, current_user['id'])
        
        if not success:
            raise HTTPException(status_code=404, detail="Notification not found")
        
        return {"success": True, "message": "Notification deleted"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete notification: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# SYSTEM HEALTH ENDPOINTS
# ============================================================================

@app.get("/api/health")
async def health_check():
    """Basic health check endpoint (public)"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "service": "ALM-Guard API"
    }


@app.get("/api/health/detailed")
async def detailed_health(current_user: dict = Depends(require_admin)):
    """Detailed health check with system metrics (admin only)"""
    try:
        summary = system_health.get_health_summary()
        return {
            "success": True,
            "data": summary
        }
    except Exception as e:
        logger.error(f"Failed to get health summary: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/health/metrics")
async def system_metrics(current_user: dict = Depends(require_admin)):
    """Get comprehensive system metrics (admin only)"""
    try:
        return {
            "success": True,
            "data": {
                "system": system_health.get_system_info(),
                "cpu": system_health.get_cpu_usage(),
                "memory": system_health.get_memory_usage(),
                "disk": system_health.get_disk_usage(),
                "network": system_health.get_network_stats(),
                "process": system_health.get_process_info(),
                "database": system_health.get_database_stats(),
                "uptime": system_health.get_uptime()
            }
        }
    except Exception as e:
        logger.error(f"Failed to get system metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/health/alerts")
async def system_alerts(current_user: dict = Depends(require_admin)):
    """Get current system alerts (admin only)"""
    try:
        alerts = system_health.get_alerts()
        return {
            "success": True,
            "alerts": alerts,
            "count": len(alerts)
        }
    except Exception as e:
        logger.error(f"Failed to get system alerts: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/health/performance")
async def performance_metrics(
    hours: int = 24,
    current_user: dict = Depends(require_admin)
):
    """Get performance metrics over time (admin only)"""
    try:
        metrics = system_health.get_performance_metrics(hours)
        return {
            "success": True,
            "data": metrics
        }
    except Exception as e:
        logger.error(f"Failed to get performance metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# AUDIT LOG ENDPOINTS
# ============================================================================

@app.get("/api/audit-logs")
async def get_audit_logs(
    user_id: Optional[int] = None,
    action: Optional[str] = None,
    resource: Optional[str] = None,
    status: Optional[str] = None,
    days: int = 30,
    limit: int = 100,
    offset: int = 0,
    current_user: dict = Depends(require_admin)
):
    """Get audit logs (admin only)"""
    try:
        result = audit_log.get_audit_logs(
            user_id=user_id,
            action=action,
            resource=resource,
            status=status,
            days=days,
            limit=limit,
            offset=offset
        )
        
        return {
            "success": True,
            **result
        }
    except Exception as e:
        logger.error(f"Failed to get audit logs: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/audit-logs/user/{user_id}/summary")
async def get_user_activity(
    user_id: int,
    days: int = 30,
    current_user: dict = Depends(require_admin)
):
    """Get user activity summary (admin only)"""
    try:
        summary = audit_log.get_user_activity_summary(user_id, days)
        return {"success": True, "data": summary}
    except Exception as e:
        logger.error(f"Failed to get user activity: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/audit-logs/system/stats")
async def get_system_activity(
    days: int = 7,
    current_user: dict = Depends(require_admin)
):
    """Get system activity statistics (admin only)"""
    try:
        stats = audit_log.get_system_activity_stats(days)
        return {"success": True, "data": stats}
    except Exception as e:
        logger.error(f"Failed to get system activity: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# SCHEDULED REPORTS ENDPOINTS
# ============================================================================

@app.get("/api/reports/schedules")
async def get_report_schedules(current_user: dict = Depends(require_admin)):
    """Get all report schedules (admin only)"""
    try:
        schedules = scheduled_reports.get_all_schedules()
        return {
            "success": True,
            "schedules": schedules
        }
    except Exception as e:
        logger.error(f"Failed to get schedules: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/reports/schedules")
async def create_report_schedule(
    name: str,
    frequency: str,
    report_type: str,
    recipients: List[str],
    current_user: dict = Depends(require_admin)
):
    """Create a new report schedule (admin only)"""
    try:
        schedule_id = scheduled_reports.create_schedule(
            name=name,
            frequency=frequency,
            report_type=report_type,
            recipients=recipients
        )
        
        audit_log.log_action(
            action="create_report_schedule",
            user_id=current_user.get("user_id") or current_user.get("id"),
            username=current_user.get("username", "unknown"),
            resource="schedule",
            resource_id=str(schedule_id),
            details={"name": name, "frequency": frequency},
            status="success"
        )
        
        return {
            "success": True,
            "schedule_id": schedule_id,
            "message": "Report schedule created"
        }
    except Exception as e:
        logger.error(f"Failed to create schedule: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/api/reports/schedules/{schedule_id}")
async def update_report_schedule(
    schedule_id: int,
    name: Optional[str] = None,
    frequency: Optional[str] = None,
    report_type: Optional[str] = None,
    recipients: Optional[List[str]] = None,
    enabled: Optional[bool] = None,
    current_user: dict = Depends(require_admin)
):
    """Update a report schedule (admin only)"""
    try:
        kwargs = {}
        if name is not None:
            kwargs['name'] = name
        if frequency is not None:
            kwargs['frequency'] = frequency
        if report_type is not None:
            kwargs['report_type'] = report_type
        if recipients is not None:
            kwargs['recipients'] = recipients
        if enabled is not None:
            kwargs['enabled'] = enabled
        
        success = scheduled_reports.update_schedule(schedule_id, **kwargs)
        
        if success:
            audit_log.log_action(
                action="update_report_schedule",
                user_id=current_user.get("user_id") or current_user.get("id"),
                username=current_user.get("username", "unknown"),
                resource="schedule",
                resource_id=str(schedule_id),
                status="success"
            )
            return {"success": True, "message": "Schedule updated"}
        else:
            raise HTTPException(status_code=404, detail="Schedule not found")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update schedule: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/reports/schedules/{schedule_id}")
async def delete_report_schedule(
    schedule_id: int,
    current_user: dict = Depends(require_admin)
):
    """Delete a report schedule (admin only)"""
    try:
        success = scheduled_reports.delete_schedule(schedule_id)
        
        if success:
            audit_log.log_action(
                action="delete_report_schedule",
                user_id=current_user.get("user_id") or current_user.get("id"),
                username=current_user.get("username", "unknown"),
                resource="schedule",
                resource_id=str(schedule_id),
                status="success"
            )
            return {"success": True, "message": "Schedule deleted"}
        else:
            raise HTTPException(status_code=404, detail="Schedule not found")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete schedule: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/reports/schedules/{schedule_id}/send")
async def send_report_now(
    schedule_id: int,
    current_user: dict = Depends(require_admin)
):
    """Manually trigger a scheduled report (admin only)"""
    try:
        success = scheduled_reports.send_scheduled_report(schedule_id)
        
        if success:
            return {"success": True, "message": "Report sent successfully"}
        else:
            raise HTTPException(status_code=500, detail="Failed to send report")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to send report: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    uvicorn.run(
        "app:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
