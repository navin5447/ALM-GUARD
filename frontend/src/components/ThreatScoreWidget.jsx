import React from 'react'
import { AlertTriangle, CheckCircle, AlertCircle, Info } from 'lucide-react'

const ThreatScoreWidget = ({ score = 0, riskLevel = 'NORMAL' }) => {
  const getScoreColor = (score) => {
    if (score >= 0.7) return 'text-rose-400'
    if (score >= 0.4) return 'text-amber-400'
    if (score >= 0.2) return 'text-cyan-400'
    return 'text-emerald-400'
  }
  
  const getBarGradient = (score) => {
    if (score >= 0.7) return 'bg-gradient-to-r from-rose-600 to-rose-400'
    if (score >= 0.4) return 'bg-gradient-to-r from-amber-600 to-amber-400'
    if (score >= 0.2) return 'bg-gradient-to-r from-cyan-600 to-cyan-400'
    return 'bg-gradient-to-r from-emerald-600 to-emerald-400'
  }
  
  const getRiskIcon = (level) => {
    switch (level) {
      case 'HIGH':
      case 'CRITICAL': return AlertTriangle
      case 'MEDIUM': return AlertCircle
      case 'LOW': return Info
      default: return CheckCircle
    }
  }
  
  const RiskIcon = getRiskIcon(riskLevel)
  const scoreColor = getScoreColor(score)
  const barGradient = getBarGradient(score)
  const percentage = Math.round(score * 100)
  
  return (
    <div className="glass-card p-6">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-base font-semibold text-white">Threat Score</h3>
        <div className="flex items-center justify-center w-8 h-8 rounded-lg bg-white/[0.04]">
          <RiskIcon className={`w-4.5 h-4.5 ${scoreColor}`} />
        </div>
      </div>
      
      <div className="text-center">
        <div className={`text-5xl font-bold ${scoreColor} mb-2 font-mono tracking-tight`}>
          {percentage}%
        </div>
        <p className="text-xs text-gray-500 font-medium uppercase tracking-wider mb-4">
          Risk Level: <span className={`font-semibold ${scoreColor}`}>{riskLevel}</span>
        </p>
        
        <div className="w-full bg-white/[0.04] rounded-full h-2.5 overflow-hidden p-0.5 border border-white/[0.04]">
          <div 
            className={`h-full rounded-full ${barGradient} transition-all duration-500`}
            style={{ width: `${percentage}%` }}
          />
        </div>
      </div>
    </div>
  )
}

export default ThreatScoreWidget
