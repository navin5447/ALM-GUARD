import React from 'react'
import { MessageSquare, Volume2, Clock } from 'lucide-react'
import Card from './Card'

const EventsPanel = ({ events = [] }) => {
  const getEventIcon = (type) => {
    switch (type) {
      case 'speech': return MessageSquare
      case 'sound': return Volume2
      default: return Clock
    }
  }
  
  const getEventBadge = (confidence) => {
    if (confidence >= 0.8) return 'text-emerald-400 bg-emerald-500/10'
    if (confidence >= 0.5) return 'text-amber-400 bg-amber-500/10'
    return 'text-gray-400 bg-white/[0.04]'
  }
  
  return (
    <Card title="Recent Events" icon={Clock}>
      <div className="space-y-2.5 max-h-96 overflow-y-auto">
        {events.length === 0 ? (
          <div className="text-center text-gray-500 py-8 text-sm italic">
            No audio events detected yet
          </div>
        ) : (
          events.map((event, idx) => {
            const Icon = getEventIcon(event.type)
            const badgeClass = getEventBadge(event.confidence || 0)
            
            return (
              <div 
                key={idx}
                className="flex items-start space-x-3 p-3 rounded-lg bg-white/[0.02] border border-white/[0.04] hover:bg-white/[0.04] transition-all"
              >
                <div className="flex items-center justify-center w-8 h-8 rounded-lg bg-white/[0.04] flex-shrink-0">
                  <Icon className="w-4 h-4 text-brand-400" />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between">
                    <span className="font-medium text-white text-sm truncate">{event.label || event.text}</span>
                    <span className="text-[10px] text-gray-500 font-mono">{event.timestamp}</span>
                  </div>
                  {event.confidence !== undefined && (
                    <div className="mt-1 flex items-center space-x-2">
                      <span className={`text-[10px] px-1.5 py-0.5 rounded font-mono ${badgeClass}`}>
                        {Math.round(event.confidence * 100)}% confidence
                      </span>
                    </div>
                  )}
                </div>
              </div>
            )
          })
        )}
      </div>
    </Card>
  )
}

export default EventsPanel
