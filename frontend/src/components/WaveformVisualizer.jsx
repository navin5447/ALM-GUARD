import React, { useRef, useEffect } from 'react'
import { Activity } from 'lucide-react'

const WaveformVisualizer = ({ isRecording, stream }) => {
  const canvasRef = useRef(null)
  const animationRef = useRef(null)
  const analyserRef = useRef(null)
  const audioContextRef = useRef(null)

  useEffect(() => {
    if (!stream || !isRecording) {
      if (animationRef.current) {
        cancelAnimationFrame(animationRef.current)
        animationRef.current = null
      }
      if (audioContextRef.current) {
        audioContextRef.current.close()
        audioContextRef.current = null
      }
      const canvas = canvasRef.current
      if (canvas) {
        const ctx = canvas.getContext('2d')
        ctx.clearRect(0, 0, canvas.width, canvas.height)
      }
      return
    }

    const audioContext = new (window.AudioContext || window.webkitAudioContext)()
    audioContextRef.current = audioContext
    
    const analyser = audioContext.createAnalyser()
    analyser.fftSize = 2048
    analyserRef.current = analyser

    const source = audioContext.createMediaStreamSource(stream)
    source.connect(analyser)

    const bufferLength = analyser.frequencyBinCount
    const dataArray = new Uint8Array(bufferLength)

    const canvas = canvasRef.current
    const ctx = canvas.getContext('2d')
    
    canvas.width = canvas.offsetWidth
    canvas.height = canvas.offsetHeight

    const draw = () => {
      animationRef.current = requestAnimationFrame(draw)

      analyser.getByteTimeDomainData(dataArray)

      // Background
      ctx.fillStyle = 'rgba(12, 9, 20, 0.6)'
      ctx.fillRect(0, 0, canvas.width, canvas.height)

      // Waveform
      ctx.lineWidth = 2.5
      ctx.strokeStyle = '#8b5cf6'
      ctx.beginPath()

      const sliceWidth = canvas.width / bufferLength
      let x = 0

      for (let i = 0; i < bufferLength; i++) {
        const v = dataArray[i] / 128.0
        const y = (v * canvas.height) / 2

        if (i === 0) {
          ctx.moveTo(x, y)
        } else {
          ctx.lineTo(x, y)
        }

        x += sliceWidth
      }

      ctx.lineTo(canvas.width, canvas.height / 2)
      ctx.stroke()

      // Glow effect
      ctx.shadowBlur = 12
      ctx.shadowColor = 'rgba(139, 92, 246, 0.8)'
      ctx.stroke()
      ctx.shadowBlur = 0
    }

    draw()

    return () => {
      if (animationRef.current) {
        cancelAnimationFrame(animationRef.current)
      }
      if (audioContextRef.current) {
        audioContextRef.current.close()
      }
    }
  }, [stream, isRecording])

  return (
    <div className="glass-card p-5">
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center space-x-2.5">
          <div className="flex items-center justify-center w-8 h-8 rounded-lg bg-brand-500/15">
            <Activity className="w-4.5 h-4.5 text-brand-400" />
          </div>
          <h3 className="text-base font-semibold text-white">Audio Waveform</h3>
        </div>
        {isRecording && (
          <span className="badge-critical animate-pulse">
            RECORDING
          </span>
        )}
      </div>
      <canvas
        ref={canvasRef}
        className="w-full h-32 rounded-lg bg-white/[0.02] border border-white/[0.04]"
        style={{ display: 'block' }}
      />
      {!isRecording && (
        <p className="text-center text-gray-500 text-xs mt-3">
          Start recording to visualize live audio input
        </p>
      )}
    </div>
  )
}

export default WaveformVisualizer
