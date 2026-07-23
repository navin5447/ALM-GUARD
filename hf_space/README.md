# ALM-Guard Backend - Hugging Face Space

This is the audio analysis backend for **ALM-Guard**, deployed as a Hugging Face Space (FastAPI + Docker).

## Features

- **Speech Recognition**: Whisper-based transcription
- **Sound Detection**: YAMNet-based audio event classification  
- **Threat Assessment**: Real-time threat scoring and risk level prediction
- **User Management**: JWT-based authentication with role-based access control
- **Analysis History**: Store and retrieve past analyses
- **Settings Management**: Configurable analysis parameters

## API Endpoints

### Authentication
- `POST /api/auth/login` - Login and get JWT token
- `POST /api/auth/register` - Register new user
- `GET /api/auth/me` - Get current user info

### Analysis
- `POST /api/analyze/audio` - Analyze uploaded audio file
- `POST /api/analyze/emotion-threat` - Emotion and threat analysis
- `GET /api/history` - Get analysis history
- `GET /api/history/{id}` - Get single analysis
- `DELETE /api/history/{id}` - Delete analysis
- `GET /api/stats` - Get system statistics

### Health & Settings
- `GET /health` - Health check
- `GET /api/health/detailed` - Detailed health information
- `GET /api/settings` - Get current settings
- `POST /api/settings` - Update settings

## Default Credentials

- **Username**: `admin`
- **Password**: `admin123`

**Note**: Change these in production!

## Environment Variables

- `SECRET_KEY` - JWT secret key (auto-generated if not set)
- `PORT` - Server port (default: 8000, Hugging Face sets automatically)

## Deployment

This Space is automatically deployed when changes are pushed to the Hugging Face repo.

The Space will:
1. Install dependencies from `requirements.txt`
2. Start the FastAPI server on port 7860 (Hugging Face default)
3. Expose the API at `https://huggingface.co/spaces/<USERNAME>/<SPACE_NAME>/api/<route>`

## Integration with Frontend

Update your frontend's `.env` or Vercel environment variables:

```
VITE_API_URL=https://huggingface.co/spaces/<USERNAME>/<SPACE_NAME>/api
VITE_WS_URL=wss://huggingface.co/spaces/<USERNAME>/<SPACE_NAME>/ws
```

## Model Information

### Whisper (Speech Recognition)
- **Model**: OpenAI Whisper (small)
- **Language**: English
- **Accuracy**: ~85% on clean audio

### YAMNet (Sound Detection)
- **Model**: Google YAMNet v1
- **Classes**: 521 sound categories
- **Framework**: TensorFlow

## Limitations on Hugging Face Spaces

- **Storage**: Ephemeral (data is lost when the Space restarts)
- **WebSocket**: Not supported; use polling for real-time updates
- **GPU**: Available on paid tier, CPU default
- **Timeout**: 30-minute inactivity timeout

For production deployments, consider:
- **Hugging Face Inference Endpoints** (stable, paid)
- **Docker on cloud VM** (Heroku, Render, Azure, AWS)
- **On-premises server** (for local deployments)

## Support

For issues or questions, contact the development team.
