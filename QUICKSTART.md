# 🚀 Quick Start Guide - ALM-Guard

This guide will help you get ALM-Guard up and running in minutes.

## ⚡ Fast Setup (Windows)

### 1️⃣ Backend Setup (5 minutes)

```powershell
# Navigate to backend directory
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
.\venv\Scripts\Activate.ps1

# Install dependencies (this may take a few minutes)
pip install -r requirements.txt

# Start the backend server
python app.py
```

**Expected Output:**
```
INFO:     Started server process
INFO:     Uvicorn running on http://0.0.0.0:8000
```

Keep this terminal open! ✅

### 2️⃣ Frontend Setup (3 minutes)

Open a **new terminal window**:

```powershell
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

**Expected Output:**
```
  VITE v5.0.11  ready in 1234 ms

  ➜  Local:   http://localhost:3000/
  ➜  Network: use --host to expose
```

### 3️⃣ Access the Application

Open your browser and navigate to:
```
http://localhost:3000
```

You should see the ALM-Guard dashboard! 🎉

## 📊 Testing the System

### Upload a Test Audio File

1. Go to **Live Monitor** page
2. Click **Upload File** button
3. Select an audio file (WAV, MP3, etc.)
4. View the analysis results:
   - Speech transcript
   - Detected sound events
   - Threat score and risk level

### Using the API Directly

```powershell
# Test health endpoint
curl http://localhost:8000/health

# Upload audio for analysis (example with curl)
curl -X POST http://localhost:8000/api/analyze/audio `
  -F "file=@path/to/your/audio.wav"
```

## 🔧 Common Setup Issues

### Issue: Python not found
**Solution:** Install Python 3.9+ from python.org

### Issue: npm not found
**Solution:** Install Node.js 18+ from nodejs.org

### Issue: Port 8000 already in use
**Solution:** Change port in `backend/app.py`:
```python
uvicorn.run("app:app", host="0.0.0.0", port=8001)  # Use 8001 instead
```

### Issue: CUDA errors
**Solution:** The system will automatically fall back to CPU. For GPU acceleration:
1. Install CUDA Toolkit
2. Install PyTorch with CUDA support
3. Restart the backend

### Issue: Models downloading slowly
**Solution:** First launch will download models (~1GB total). Be patient!

## 📁 Project Structure Overview

```
ALM-Guard/
├── backend/          ← Python FastAPI server
│   ├── app.py       ← Main API endpoints
│   └── modules/     ← Core processing modules
├── frontend/        ← React dashboard
│   └── src/         ← React components
└── data/            ← Store audio files here
```

## 🎯 Next Steps

1. ✅ Verify both backend and frontend are running
2. ✅ Test with a sample audio file
3. ✅ Explore the dashboard features
4. ✅ Check the API documentation at http://localhost:8000/docs

## 🆘 Need Help?

- Check the main README.md for detailed documentation
- View API docs at http://localhost:8000/docs
- Check backend logs for errors
- Ensure both servers are running simultaneously

## 🎓 Learning Resources

### Backend (FastAPI + AI Models)
- FastAPI Docs: https://fastapi.tiangolo.com
- Whisper: https://github.com/openai/whisper
- YAMNet: https://tfhub.dev/google/yamnet/1

### Frontend (React)
- React Docs: https://react.dev
- Tailwind CSS: https://tailwindcss.com
- Vite: https://vitejs.dev

---

**Ready to start?** Follow the steps above and you'll be analyzing audio in minutes! 🚀
