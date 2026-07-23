import React from 'react'
import { Smile, AlertTriangle, TrendingUp } from 'lucide-react'

const EmotionThreatWidget = ({ emotion, threat }) => {
  if (!emotion && !threat) return null
  
  const emotionColors = {
    neutral: 'text-gray-400',
    happy: 'text-amber-400',
    sad: 'text-cyan-400',
    angry: 'text-rose-400',
    fearful: 'text-brand-400',
    surprised: 'text-pink-400',
    disgusted: 'text-emerald-400'
  }
  
  const threatColors = {
    none: 'text-emerald-400',
    low: 'text-cyan-400',
    medium: 'text-amber-400',
    high: 'text-rose-400'
  }
  
  const emotionEmojis = {
    neutral: '😐',
    happy: '😊',
    sad: '😢',
    angry: '😠',
    fearful: '😨',
    surprised: '😲',
    disgusted: '🤢'
  }
  
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
      {/* Emotion Card */}
      {emotion && (
        <div className="glass-card p-5">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center space-x-2.5">
              <div className="flex items-center justify-center w-8 h-8 rounded-lg bg-brand-500/15">
                <Smile className="w-4.5 h-4.5 text-brand-400" />
              </div>
              <h3 className="text-sm font-semibold text-white">Emotion</h3>
            </div>
            <span className="text-2xl">{emotionEmojis[emotion.label]}</span>
          </div>
          
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <span className={`text-base font-bold capitalize ${emotionColors[emotion.label]}`}>
                {emotion.label}
              </span>
              <span className="text-lg font-bold text-white font-mono">
                {(emotion.confidence * 100).toFixed(1)}%
              </span>
            </div>
            
            <div className="space-y-2">
              <p className="text-xs text-gray-500 font-medium uppercase tracking-wider mb-2">Confidence Breakdown</p>
              {Object.entries(emotion.probabilities || {})
                .sort((a, b) => b[1] - a[1])
                .slice(0, 3)
                .map(([emo, prob]) => (
                  <div key={emo} className="flex items-center gap-2">
                    <div className="flex-1">
                      <div className="flex justify-between text-xs mb-1">
                        <span className="capitalize text-gray-400">{emo}</span>
                        <span className="text-gray-500 font-mono">{(prob * 100).toFixed(1)}%</span>
                      </div>
                      <div className="w-full bg-white/[0.04] rounded-full h-1.5 overflow-hidden">
                        <div
                          className={`h-full rounded-full ${emotionColors[emo]} bg-current`}
                          style={{ width: `${prob * 100}%` }}
                        />
                      </div>
                    </div>
                  </div>
                ))}
            </div>
          </div>
        </div>
      )}
      
      {/* Threat Card */}
      {threat && (
        <div className="glass-card p-5">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center space-x-2.5">
              <div className="flex items-center justify-center w-8 h-8 rounded-lg bg-rose-500/15">
                <AlertTriangle className="w-4.5 h-4.5 text-rose-400" />
              </div>
              <h3 className="text-sm font-semibold text-white">Threat Level</h3>
            </div>
            <TrendingUp className={`w-5 h-5 ${threatColors[threat.level]}`} />
          </div>
          
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <span className={`text-base font-bold uppercase ${threatColors[threat.level]}`}>
                {threat.level}
              </span>
              <span className="text-lg font-bold text-white font-mono">
                {(threat.confidence * 100).toFixed(1)}%
              </span>
            </div>
            
            <div className="space-y-2">
              <p className="text-xs text-gray-500 font-medium uppercase tracking-wider mb-2">Threat Assessment</p>
              {Object.entries(threat.probabilities || {})
                .sort((a, b) => b[1] - a[1])
                .map(([level, prob]) => (
                  <div key={level} className="flex items-center gap-2">
                    <div className="flex-1">
                      <div className="flex justify-between text-xs mb-1">
                        <span className="capitalize text-gray-400">{level}</span>
                        <span className="text-gray-500 font-mono">{(prob * 100).toFixed(1)}%</span>
                      </div>
                      <div className="w-full bg-white/[0.04] rounded-full h-1.5 overflow-hidden">
                        <div
                          className={`h-full rounded-full ${threatColors[level]} bg-current`}
                          style={{ width: `${prob * 100}%` }}
                        />
                      </div>
                    </div>
                  </div>
                ))}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default EmotionThreatWidget
