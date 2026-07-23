import React, { useState, useEffect, useRef } from 'react'
import { Radio, Mic, Square, Upload, Bell, CheckCircle2 } from 'lucide-react'
import Card from '../components/Card'
import ThreatScoreWidget from '../components/ThreatScoreWidget'
import EventsPanel from '../components/EventsPanel'
import WaveformVisualizer from '../components/WaveformVisualizer'
import EmotionThreatWidget from '../components/EmotionThreatWidget'
import useWebSocket from '../hooks/useWebSocket'
import { apiUrl } from '../utils/network'

const LiveMonitor = () => {
  const [isRecording, setIsRecording] = useState(false)
  const [events, setEvents] = useState([])
  const [currentTranscript, setCurrentTranscript] = useState('')
  const [currentSegments, setCurrentSegments] = useState([])
  const [threatScore, setThreatScore] = useState(0)
  const [riskLevel, setRiskLevel] = useState('NORMAL')
  const [isUploading, setIsUploading] = useState(false)
  const [uploadError, setUploadError] = useState('')
  const [notificationsEnabled, setNotificationsEnabled] = useState(false)
  const [emotion, setEmotion] = useState(null)
  const [threat, setThreat] = useState(null)
  
  const fileInputRef = useRef(null)
  const mediaRecorderRef = useRef(null)
  const audioChunksRef = useRef([])
  const streamRef = useRef(null)
  
  // WebSocket connection
  const { connected, sendMessage } = useWebSocket('/ws/audio-stream', (data) => {
    if (data.type === 'analysis') {
      if (data.transcript) {
        setCurrentTranscript(prev => prev ? `${prev}\n${data.transcript}` : data.transcript)
      }
      if (data.segments && data.segments.length > 0) {
        setCurrentSegments(prev => [...prev, ...data.segments])
      }
      setThreatScore(data.threat_score || 0)
      setRiskLevel(data.risk_level || 'NORMAL')
      
      // Update events list
      const newEvents = data.sounds.map(event => ({
        type: 'sound',
        label: event.label,
        confidence: event.confidence,
        timestamp: new Date().toLocaleTimeString()
      }))
      if (data.transcript) {
        newEvents.unshift({
          type: 'speech',
          text: data.transcript.substring(0, 50) + '...',
          confidence: 1,
          timestamp: new Date().toLocaleTimeString()
        })
      }
      setEvents(prev => [...newEvents, ...prev].slice(0, 20))
    }
  })
  
  // Request notification permission on mount
  useEffect(() => {
    if ('Notification' in window && Notification.permission === 'default') {
      Notification.requestPermission().then(permission => {
        setNotificationsEnabled(permission === 'granted')
      })
    } else if ('Notification' in window) {
      setNotificationsEnabled(Notification.permission === 'granted')
    }
  }, [])
  
  // Show notification for high threats
  const showNotification = (title, body, threat) => {
    if (!notificationsEnabled) return
    
    const notification = new Notification(title, {
      body,
      icon: '/favicon.ico',
      badge: '/favicon.ico',
      tag: 'threat-alert',
      requireInteraction: threat === 'CRITICAL'
    })
    
    notification.onclick = () => {
      window.focus()
      notification.close()
    }
  }
  
  const handleStartRecording = async () => {
    setCurrentTranscript('')
    setCurrentSegments([])
    setEvents([])
    setThreatScore(0)
    setRiskLevel('NORMAL')
    setEmotion(null)
    setThreat(null)
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ 
        audio: {
          channelCount: 1,
          sampleRate: 16000
        } 
      })
      streamRef.current = stream
      
      const mediaRecorder = new MediaRecorder(stream, {
        mimeType: MediaRecorder.isTypeSupported('audio/webm') ? 'audio/webm' : 'audio/ogg'
      })
      mediaRecorderRef.current = mediaRecorder
      audioChunksRef.current = []
      
      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          audioChunksRef.current.push(event.data)
        }
      }
      
      mediaRecorder.onstop = async () => {
        const audioBlob = new Blob(audioChunksRef.current, { type: 'audio/wav' })
        await processAudioBlob(audioBlob)
      }
      
      mediaRecorder.start(1000) // Collect data every second
      setIsRecording(true)
    } catch (error) {
      console.error('Error accessing microphone:', error)
      alert('Could not access microphone. Please check permissions.')
    }
  }
  
  const handleStopRecording = () => {
    if (mediaRecorderRef.current && isRecording) {
      mediaRecorderRef.current.stop()
      if (streamRef.current) {
        streamRef.current.getTracks().forEach(track => track.stop())
      }
      setIsRecording(false)
    }
  }
  
  const processAudioBlob = async (blob) => {
    setIsUploading(true)
    setUploadError('')
    
    try {
      const formData = new FormData()
      formData.append('file', blob, 'live_recording.wav')
      
      const token = localStorage.getItem('token')
      const headers = {}
      if (token) {
        headers['Authorization'] = `Bearer ${token}`
      }
      
      // Step 1: Main analysis (Whisper + YAMNet + Fusion)
      const response = await fetch(apiUrl('/api/analyze/audio'), {
        method: 'POST',
        headers: headers,
        body: formData
      })
      
      if (!response.ok) {
        throw new Error('Analysis failed')
      }
      
      const data = await response.json()
      
      setCurrentTranscript(data.speech_text || '')
      setCurrentSegments(data.segments || [])
      setThreatScore(data.metadata?.threat_score || 0)
      setRiskLevel(data.metadata?.risk_level || 'NORMAL')
      
      // Show notification if high/critical threat
      const risk = data.metadata?.risk_level || 'NORMAL'
      if (risk === 'CRITICAL' || risk === 'HIGH') {
        showNotification(
          `${risk} Threat Detected!`,
          `Threat Score: ${Math.round((data.metadata?.threat_score || 0) * 100)}%`,
          risk
        )
      }
      
      // Add sound events to list
      if (data.sound_events) {
        const newEvents = data.sound_events.map(event => ({
          type: 'sound',
          label: event.label,
          confidence: event.confidence,
          timestamp: new Date().toLocaleTimeString()
        }))
        setEvents(newEvents)
      }
      
      // Step 2: Emotion & Threat Detection
      try {
        const emotionFormData = new FormData()
        emotionFormData.append('file', blob, 'live_recording.wav')
        
        const emotionResponse = await fetch(apiUrl('/api/analyze/emotion-threat'), {
          method: 'POST',
          headers: headers,
          body: emotionFormData
        })
        
        if (emotionResponse.ok) {
          const emotionData = await emotionResponse.json()
          if (emotionData.success) {
            setEmotion(emotionData.emotion)
            setThreat(emotionData.threat)
          }
        }
      } catch (emotionErr) {
        console.warn('Emotion analysis failed:', emotionErr)
      }
      
    } catch (error) {
      console.error('Audio processing failed:', error)
      setUploadError(error.message || 'Failed to process audio')
    } finally {
      setIsUploading(false)
    }
  }
  
  const handleFileUpload = async (event) => {
    const files = event.target.files
    if (!files || files.length === 0) return
    
    setIsUploading(true)
    setUploadError('')
    setCurrentTranscript('')
    setCurrentSegments([])
    setEvents([])
    setThreatScore(0)
    setRiskLevel('NORMAL')
    setEmotion(null)
    setThreat(null)
    
    // Single file upload
    if (files.length === 1) {
      const file = files[0]
      try {
        const formData = new FormData()
        formData.append('file', file)
        
        const token = localStorage.getItem('token')
        const headers = {}
        if (token) {
          headers['Authorization'] = `Bearer ${token}`
        }
        
        const response = await fetch(apiUrl('/api/analyze/audio'), {
          method: 'POST',
          headers: headers,
          body: formData
        })
        
        if (!response.ok) {
          const errorText = await response.text()
          throw new Error(`Server error (${response.status})`)
        }
        
        const data = await response.json()
        
        setCurrentTranscript(data.speech_text || '')
        setCurrentSegments(data.segments || [])
        setThreatScore(data.metadata?.threat_score || 0)
        setRiskLevel(data.metadata?.risk_level || 'NORMAL')
        
        const risk = data.metadata?.risk_level || 'NORMAL'
        if (risk === 'CRITICAL' || risk === 'HIGH') {
          showNotification(
            `${risk} Threat Detected!`,
            `File: ${file.name} - Threat Score: ${Math.round((data.metadata?.threat_score || 0) * 100)}%`,
            risk
          )
        }
        
        if (data.sound_events) {
          const newEvents = data.sound_events.map(ev => ({
            type: 'sound',
            label: ev.label,
            confidence: ev.confidence,
            timestamp: new Date().toLocaleTimeString()
          }))
          setEvents(newEvents)
        }
        
        // Emotion & Threat detection
        try {
          const emotionFormData = new FormData()
          emotionFormData.append('file', file)
          
          const emotionResponse = await fetch(apiUrl('/api/analyze/emotion-threat'), {
            method: 'POST',
            headers: headers,
            body: emotionFormData
          })
          
          if (emotionResponse.ok) {
            const emotionData = await emotionResponse.json()
            if (emotionData.success) {
              setEmotion(emotionData.emotion)
              setThreat(emotionData.threat)
            }
          }
        } catch (emotionErr) {
          console.warn('Emotion analysis failed:', emotionErr)
        }
        
      } catch (error) {
        console.error('File upload failed:', error)
        setUploadError(`Upload failed: ${error.message}`)
      } finally {
        setIsUploading(false)
        if (fileInputRef.current) {
          fileInputRef.current.value = ''
        }
      }
    } 
    // Batch upload
    else {
      const formData = new FormData()
      for (let i = 0; i < files.length; i++) {
        formData.append('files', files[i])
      }
      
      try {
        const token = localStorage.getItem('token')
        const headers = {}
        if (token) {
          headers['Authorization'] = `Bearer ${token}`
        }
        
        const response = await fetch(apiUrl('/api/analyze/batch'), {
          method: 'POST',
          headers: headers,
          body: formData
        })
        
        if (!response.ok) {
          const errorText = await response.text()
          throw new Error(`Server error (${response.status})`)
        }
        
        const data = await response.json()
        
        if (data.success) {
          showNotification(
            `Batch Processing Complete`,
            `Processed ${data.successful}/${data.total} files successfully`,
            'NORMAL'
          )
          
          const newEvents = []
          data.results.forEach(result => {
            if (result.success) {
              newEvents.push({
                type: 'batch',
                label: `${result.filename} - ${result.risk_level}`,
                confidence: result.threat_score,
                timestamp: new Date().toLocaleTimeString()
              })
              
              if (result.risk_level === 'CRITICAL' || result.risk_level === 'HIGH') {
                showNotification(
                  `${result.risk_level} Threat in ${result.filename}`,
                  `Threat Score: ${Math.round(result.threat_score * 100)}%`,
                  result.risk_level
                )
              }
            }
          })
          
          setEvents(prev => [...newEvents, ...prev].slice(0, 20))
          setUploadError(`Batch complete: ${data.successful} succeeded, ${data.failed} failed`)
        } else {
          setUploadError('Batch upload failed')
        }
      } catch (error) {
        console.error('Batch upload failed:', error)
        setUploadError(`Batch upload failed: ${error.message}`)
      } finally {
        setIsUploading(false)
        if (fileInputRef.current) {
          fileInputRef.current.value = ''
        }
      }
    }
  }
  
  const toggleNotifications = async () => {
    if (!('Notification' in window)) {
      alert('This browser does not support notifications')
      return
    }
    
    if (Notification.permission === 'granted') {
      setNotificationsEnabled(!notificationsEnabled)
    } else if (Notification.permission !== 'denied') {
      const permission = await Notification.requestPermission()
      setNotificationsEnabled(permission === 'granted')
    } else {
      alert('Notifications blocked. Enable in browser settings.')
    }
  }
  
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-white">Live Audio Monitor</h2>
          <p className="text-sm text-gray-500 mt-1">Real-time speech-to-text and threat classification</p>
        </div>
        
        <div className="flex items-center space-x-3">
          <button
            onClick={toggleNotifications}
            className={`flex items-center space-x-2 px-3 py-1.5 rounded-lg text-xs font-medium transition-all cursor-pointer ${
              notificationsEnabled 
                ? 'bg-brand-600/15 text-brand-300 border border-brand-500/20' 
                : 'glass-card text-gray-400'
            }`}
            title={notificationsEnabled ? 'Notifications enabled' : 'Enable notifications'}
          >
            <Bell className="w-3.5 h-3.5" />
            <span>{notificationsEnabled ? 'Alerts On' : 'Alerts Off'}</span>
          </button>
          
          <div className="flex items-center space-x-1.5 px-3 py-1.5 rounded-full bg-white/[0.04] border border-white/[0.06]">
            <div className={`w-2 h-2 rounded-full ${connected ? 'bg-emerald-400 animate-pulse' : 'bg-rose-500'}`} />
            <span className="text-xs text-gray-400 font-medium">
              {connected ? 'Stream Connected' : 'Stream Standby'}
            </span>
          </div>
        </div>
      </div>
      
      {/* Control Panel */}
      <Card title="Audio Controls" icon={Mic}>
        <div className="flex items-center space-x-4">
          {!isRecording ? (
            <>
              <button
                onClick={handleStartRecording}
                className="btn-danger"
              >
                <Mic className="w-4.5 h-4.5 animate-pulse" />
                <span>Start Recording</span>
              </button>
              
              <input
                ref={fileInputRef}
                type="file"
                accept="audio/*"
                onChange={handleFileUpload}
                multiple
                className="hidden"
              />
              
              <button
                onClick={() => fileInputRef.current?.click()}
                disabled={isUploading}
                className="btn-primary text-sm disabled:opacity-40"
              >
                <Upload className="w-4 h-4" />
                <span>{isUploading ? 'Processing...' : 'Upload Files'}</span>
              </button>
              
              {uploadError && (
                <p className="text-rose-400 text-xs font-medium">{uploadError}</p>
              )}
            </>
          ) : (
            <button
              onClick={handleStopRecording}
              className="btn-danger !bg-rose-600 !text-white animate-pulse"
            >
              <Square className="w-4.5 h-4.5" />
              <span>Stop Recording</span>
            </button>
          )}
        </div>
      </Card>
      
      {/* Waveform Visualizer */}
      <WaveformVisualizer isRecording={isRecording} stream={streamRef.current} />
      
      {/* Live Transcript */}
      <Card title="Live Transcript">
        <div className="glass-card p-4 min-h-32 max-h-60 overflow-y-auto space-y-2.5">
          {currentSegments.length > 0 ? (
            currentSegments.map((seg, idx) => (
              <div key={idx} className="flex flex-col p-3 rounded-lg bg-white/[0.02] border border-white/[0.04]">
                <div className="flex items-center justify-between text-[10px] text-gray-500 mb-1">
                  <span className="font-semibold text-brand-400 uppercase tracking-wider">Speech Segment {idx + 1}</span>
                  <span className="font-mono">{seg.start.toFixed(1)}s — {seg.end.toFixed(1)}s</span>
                </div>
                <p className="text-white text-sm leading-relaxed">{seg.text}</p>
              </div>
            ))
          ) : (
            <p className="text-gray-500 text-xs italic py-4 text-center">
              {isRecording ? 'Listening for speech...' : 'Transcript will appear here after recording or uploading...'}
            </p>
          )}
        </div>
      </Card>
      
      {/* Events and Threat Score */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <EventsPanel events={events} />
        </div>
        
        <div className="space-y-6">
          <ThreatScoreWidget score={threatScore} riskLevel={riskLevel} />
          <EmotionThreatWidget emotion={emotion} threat={threat} />
        </div>
      </div>
    </div>
  )
}

export default LiveMonitor
