# 📡 ALM-Guard API Documentation

## Base URL
```
http://localhost:8000
```

## Interactive Documentation
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

---

## 🔍 Endpoints

### 1. Health Check

**GET** `/health`

Check system health and model status.

**Response:**
```json
{
  "status": "healthy",
  "models": {
    "whisper": true,
    "sound_detector": true,
    "fusion_engine": true
  },
  "timestamp": "2025-12-03T10:30:00"
}
```

---

### 2. Complete Audio Analysis

**POST** `/api/analyze/audio`

Performs complete analysis: speech recognition + sound detection + fusion reasoning.

**Request:**
- Method: `POST`
- Content-Type: `multipart/form-data`
- Body: `file` (audio file)

**Supported Formats:**
- WAV, MP3, OGG, FLAC, M4A

**Example (cURL):**
```bash
curl -X POST http://localhost:8000/api/analyze/audio \
  -F "file=@audio.wav"
```

**Example (Python):**
```python
import requests

with open('audio.wav', 'rb') as f:
    files = {'file': f}
    response = requests.post(
        'http://localhost:8000/api/analyze/audio',
        files=files
    )
    result = response.json()
```

**Response:**
```json
{
  "success": true,
  "filename": "audio.wav",
  "timestamp": "2025-12-03T10:30:00",
  "speech_text": "This is the transcribed text from the audio",
  "sound_events": [
    {
      "label": "Speech",
      "confidence": 0.95,
      "class_id": 0
    },
    {
      "label": "Music",
      "confidence": 0.42,
      "class_id": 137
    }
  ],
  "fusion_reasoning": "Detailed reasoning prompt text...",
  "metadata": {
    "threat_score": 0.15,
    "risk_level": "NORMAL",
    "timestamp": "2025-12-03T10:30:00"
  },
  "analysis": {
    "timestamp": "2025-12-03T10:30:00",
    "speech": {
      "transcript": "Full transcript",
      "segment_count": 5,
      "has_speech": true
    },
    "sound": {
      "detected_events": [...],
      "primary_event": "Speech"
    },
    "analysis": {
      "threat_score": 0.15,
      "risk_level": "NORMAL",
      "contains_threat_keywords": false
    }
  }
}
```

---

### 3. Speech Transcription Only

**POST** `/api/transcribe`

Transcribe audio to text using Whisper.

**Request:**
- Method: `POST`
- Content-Type: `multipart/form-data`
- Body: `file` (audio file)

**Example:**
```python
import requests

with open('audio.wav', 'rb') as f:
    response = requests.post(
        'http://localhost:8000/api/transcribe',
        files={'file': f}
    )
    result = response.json()
    print(result['transcript'])
```

**Response:**
```json
{
  "success": true,
  "transcript": "Complete transcription text",
  "segments": [
    {
      "start": 0.0,
      "end": 2.5,
      "text": "First segment",
      "confidence": 0.02
    },
    {
      "start": 2.5,
      "end": 5.0,
      "text": "Second segment",
      "confidence": 0.01
    }
  ],
  "language": "en"
}
```

---

### 4. Sound Event Detection Only

**POST** `/api/detect-sound`

Detect and classify sound events using YAMNet.

**Request:**
- Method: `POST`
- Content-Type: `multipart/form-data`
- Body: `file` (audio file)

**Example:**
```python
import requests

with open('audio.wav', 'rb') as f:
    response = requests.post(
        'http://localhost:8000/api/detect-sound',
        files={'file': f}
    )
    result = response.json()
    
for event in result['events']:
    print(f"{event['label']}: {event['confidence']:.2%}")
```

**Response:**
```json
{
  "success": true,
  "events": [
    {
      "label": "Speech",
      "confidence": 0.89,
      "class_id": 0
    },
    {
      "label": "Music",
      "confidence": 0.45,
      "class_id": 137
    },
    {
      "label": "Silence",
      "confidence": 0.12,
      "class_id": 20
    }
  ],
  "total_frames": 156
}
```

---

### 5. System Statistics

**GET** `/api/stats`

Get current system statistics.

**Response:**
```json
{
  "active_connections": 2,
  "models_loaded": {
    "whisper": true,
    "sound_detector": true,
    "fusion_engine": true
  },
  "timestamp": "2025-12-03T10:30:00"
}
```

---

## 🔌 WebSocket API

### Real-time Audio Streaming

**WebSocket** `/ws/audio-stream`

Connect for real-time audio streaming (in development).

**Connection:**
```javascript
const ws = new WebSocket('ws://localhost:8000/ws/audio-stream');

ws.onopen = () => {
  console.log('Connected');
  
  // Send audio chunk
  ws.send(JSON.stringify({
    type: 'audio_chunk',
    data: audioData
  }));
};

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log('Received:', data);
};
```

**Message Types:**

Send:
```json
{
  "type": "audio_chunk",
  "data": "base64_encoded_audio"
}
```

Receive:
```json
{
  "type": "processing",
  "message": "Audio chunk received",
  "timestamp": "2025-12-03T10:30:00"
}
```

---

## ⚠️ Error Responses

### 400 Bad Request
```json
{
  "detail": "File must be an audio file"
}
```

### 500 Internal Server Error
```json
{
  "detail": "Analysis failed: [error message]"
}
```

---

## 📊 Response Field Descriptions

### Threat Score
- **Type:** Float (0.0 - 1.0)
- **Description:** Calculated threat level based on speech and sound analysis
- **Scale:**
  - 0.0 - 0.19: NORMAL
  - 0.2 - 0.39: LOW
  - 0.4 - 0.69: MEDIUM
  - 0.7 - 1.0: HIGH

### Risk Level
- **Type:** String
- **Values:** `NORMAL`, `LOW`, `MEDIUM`, `HIGH`
- **Description:** Categorical risk assessment

### Confidence
- **Type:** Float (0.0 - 1.0)
- **Description:** Model confidence in prediction
- **Interpretation:**
  - > 0.8: High confidence
  - 0.5 - 0.8: Medium confidence
  - < 0.5: Low confidence

---

## 🔐 Authentication (Production)

For production deployment, implement authentication:

```python
from fastapi import Depends, HTTPException, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

security = HTTPBearer()

async def verify_token(credentials: HTTPAuthorizationCredentials = Security(security)):
    # Implement token verification
    pass

@app.post("/api/analyze/audio", dependencies=[Depends(verify_token)])
async def analyze_audio(file: UploadFile):
    # Protected endpoint
    pass
```

---

## 💡 Usage Tips

1. **File Size:** Limit uploads to 100MB for optimal performance
2. **Audio Format:** WAV files process fastest (no conversion needed)
3. **Sample Rate:** Audio is resampled to 16kHz internally
4. **Parallel Processing:** API handles multiple concurrent requests
5. **Caching:** Models are loaded once and cached in memory

---

## 📚 Integration Examples

### Python Client
```python
import requests
import os

class ALMGuardClient:
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
    
    def analyze(self, audio_path):
        with open(audio_path, 'rb') as f:
            response = requests.post(
                f"{self.base_url}/api/analyze/audio",
                files={'file': f}
            )
        return response.json()
    
    def transcribe(self, audio_path):
        with open(audio_path, 'rb') as f:
            response = requests.post(
                f"{self.base_url}/api/transcribe",
                files={'file': f}
            )
        return response.json()

# Usage
client = ALMGuardClient()
result = client.analyze("audio.wav")
print(f"Threat Score: {result['metadata']['threat_score']}")
```

### JavaScript/TypeScript
```typescript
async function analyzeAudio(file: File): Promise<any> {
  const formData = new FormData();
  formData.append('file', file);
  
  const response = await fetch('http://localhost:8000/api/analyze/audio', {
    method: 'POST',
    body: formData
  });
  
  return response.json();
}

// Usage
const fileInput = document.querySelector('input[type="file"]');
const file = fileInput.files[0];
const result = await analyzeAudio(file);
console.log('Threat Score:', result.metadata.threat_score);
```

---

## 🐛 Debugging

Enable debug mode in `app.py`:
```python
uvicorn.run(
    "app:app",
    host="0.0.0.0",
    port=8000,
    reload=True,
    log_level="debug"  # Add this
)
```

View logs:
```powershell
# Backend logs show all API calls and processing steps
# Look for INFO, WARNING, and ERROR messages
```

---

For more information, visit the interactive docs at http://localhost:8000/docs
