# ALM-Guard 🛡️

**Audio Language Model Guard** - An intelligent audio analysis system combining speech recognition, sound detection, and contextual reasoning for comprehensive audio monitoring.

## 🎯 Overview

ALM-Guard is a full-stack application that analyzes audio streams in real-time, combining:
- **Speech Recognition** using OpenAI Whisper
- **Sound Event Detection** using Google's YAMNet
- **Contextual Fusion** for threat assessment and reasoning

## 🏗️ Project Structure

```
ALM-Guard/
├── backend/
│   ├── app.py                    # FastAPI server
│   ├── requirements.txt          # Python dependencies
│   └── modules/
│       ├── speech/
│       │   └── whisper_engine.py    # Speech-to-text engine
│       ├── sound/
│       │   └── sound_detector.py    # Sound event detection
│       ├── fusion/
│       │   └── fusion_engine.py     # Data fusion & reasoning
│       └── utils/
│           └── audio_preprocess.py  # Audio utilities
├── frontend/
│   ├── src/
│   │   ├── components/           # React components
│   │   ├── pages/                # Page components
│   │   ├── hooks/                # Custom hooks
│   │   └── styles/               # CSS styles
│   ├── package.json
│   └── vite.config.js
├── data/
│   ├── raw/                      # Raw audio files
│   └── processed/                # Processed data
├── models/                       # Model checkpoints
└── README.md
```

## 🚀 Quick Start

### Backend Setup

1. **Create Python Virtual Environment**
```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
```

2. **Install Dependencies**
```powershell
pip install -r requirements.txt
```

3. **Run Backend Server**
```powershell
python app.py
```

Server will start on `http://localhost:8000`

### Frontend Setup

1. **Install Node Dependencies**
```powershell
cd frontend
npm install
```

2. **Run Development Server**
```powershell
npm run dev
```

Frontend will start on `http://localhost:3000`

### Vercel Deployment

To deploy the frontend on Vercel from the repository root:

1. Set the project root to this repository.
2. Add these environment variables in Vercel:
  - `VITE_API_URL` for your backend API origin, for example `https://your-backend.example.com`
  - `VITE_WS_URL` for your backend WebSocket origin, for example `wss://your-backend.example.com`
3. Keep the default build settings from [vercel.json](vercel.json).

The frontend uses relative routes locally, but production should point to the deployed backend so the API calls and WebSocket connection resolve correctly.

## 📋 Requirements

### Backend
- Python 3.9+
- CUDA-capable GPU (optional, for faster inference)
- 8GB+ RAM recommended

### Frontend
- Node.js 18+
- npm or yarn

## 🔧 Configuration

### Backend Models

The system automatically downloads required models on first run:
- **Whisper**: `small` model (default)
- **YAMNet**: Loaded from TensorFlow Hub

To use a different Whisper model, edit `backend/app.py`:
```python
whisper_engine = get_whisper_engine(model_size="base")  # tiny, base, small, medium, large
```

## 📡 API Endpoints

### REST API

#### `POST /api/analyze/audio`
Analyze uploaded audio file
- **Input**: Audio file (multipart/form-data)
- **Output**: Complete analysis with speech, sound events, and fusion reasoning

#### `POST /api/transcribe`
Speech-to-text only
- **Input**: Audio file
- **Output**: Transcript and segments

#### `POST /api/detect-sound`
Sound detection only
- **Input**: Audio file
- **Output**: Detected sound events

#### `GET /health`
Health check endpoint

### WebSocket

#### `WS /ws/audio-stream`
Real-time audio streaming (in development)

## 💻 Usage Examples

### Using the Web Interface

1. Navigate to `http://localhost:3000`
2. Use the **Live Monitor** page to upload audio files
3. View real-time analysis results including:
   - Speech transcript
   - Detected sound events
   - Threat score and risk level
   - Contextual reasoning

### Using the API Directly

```python
import requests

# Analyze audio file
with open('audio.wav', 'rb') as f:
    files = {'file': f}
    response = requests.post('http://localhost:8000/api/analyze/audio', files=files)
    result = response.json()
    
print(f"Transcript: {result['speech_text']}")
print(f"Threat Score: {result['metadata']['threat_score']}")
print(f"Sound Events: {result['sound_events']}")
```

## 🧠 How It Works

### 1. Speech Recognition (Whisper)
- Loads audio file and resamples to 16kHz
- Processes through Whisper model
- Returns transcript with timestamps

### 2. Sound Detection (YAMNet)
- Preprocesses audio to YAMNet format
- Classifies audio into 521 sound categories
- Returns top predictions with confidence scores

### 3. Fusion Engine
- Combines speech and sound data
- Calculates threat score based on:
  - Threat keywords in transcript
  - Dangerous sound events
- Generates contextual reasoning prompt for LLM analysis

### 4. Threat Assessment
Risk levels:
- **HIGH** (≥70%): Immediate attention required
- **MEDIUM** (40-69%): Monitoring recommended
- **LOW** (20-39%): Informational
- **NORMAL** (<20%): No concerns

## 🎨 Frontend Features

### Dashboard
- System statistics overview
- Recent events timeline
- Current threat level

### Live Monitor
- Real-time audio analysis
- File upload capability
- WebSocket streaming (planned)
- Live transcript display

### History
- Past analysis records
- Search and filter
- Detailed event views

## 🔒 Security Considerations

- Audio files are stored temporarily and deleted after processing
- WebSocket connections should use WSS in production
- Implement authentication for production deployment
- Set proper CORS origins in `app.py`

## 🛠️ Development

### Adding New Features

1. **Backend**: Add modules in `backend/modules/`
2. **Frontend**: Add components in `frontend/src/components/`
3. **API Endpoints**: Extend `backend/app.py`

### Testing

```powershell
# Backend tests
cd backend
pytest

# Frontend tests
cd frontend
npm test
```

## 📊 Performance Tips

1. **Use GPU**: Install CUDA and cuDNN for faster inference
2. **Model Selection**: Use smaller Whisper models for speed
3. **Chunking**: Process long audio files in chunks
4. **Caching**: Cache frequently analyzed audio

## 🐛 Troubleshooting

### Common Issues

**Issue**: Models downloading slowly
- **Solution**: Ensure stable internet connection, models are large (100MB+)

**Issue**: CUDA out of memory
- **Solution**: Use smaller model or process on CPU

**Issue**: WebSocket connection fails
- **Solution**: Check firewall settings, ensure backend is running

**Issue**: Audio format not supported
- **Solution**: Convert to WAV format first using `audio_preprocess.convert_to_wav_if_needed()`

## 📝 License

MIT License - See LICENSE file for details

## 🤝 Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Open a Pull Request

## 📧 Contact

For questions and support, please open an issue on GitHub.

## 🙏 Acknowledgments

- **OpenAI Whisper** for speech recognition
- **Google YAMNet** for sound event detection
- **FastAPI** for backend framework
- **React** for frontend framework

---

Built with ❤️ for audio intelligence and security monitoring
