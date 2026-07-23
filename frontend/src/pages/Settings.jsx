import React, { useState, useEffect } from 'react'
import { Settings as SettingsIcon, Save, RotateCcw, Bell, Sliders, Database } from 'lucide-react'
import Card from '../components/Card'
import { apiUrl } from '../utils/network'

const Settings = () => {
  const [settings, setSettings] = useState({
    whisperModel: 'small',
    threatThresholds: {
      low: 0.15,
      medium: 0.3,
      high: 0.6,
      critical: 0.8
    },
    notifications: {
      enabled: true,
      onHigh: true,
      onCritical: true,
      sound: true
    },
    analysis: {
      autoSave: true,
      soundEventCount: 10,
      transcriptionLanguage: 'auto'
    }
  })
  
  const [saved, setSaved] = useState(false)
  const [loading, setLoading] = useState(true)
  
  useEffect(() => {
    loadSettings()
  }, [])
  
  const loadSettings = async () => {
    try {
      const response = await fetch(apiUrl('/api/settings'))
      if (response.ok) {
        const data = await response.json()
        if (data.settings) {
          setSettings(data.settings)
        }
      }
    } catch (error) {
      console.error('Failed to load settings:', error)
    } finally {
      setLoading(false)
    }
  }
  
  const handleSave = async () => {
    try {
      const response = await fetch(apiUrl('/api/settings'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(settings)
      })
      
      if (response.ok) {
        setSaved(true)
        setTimeout(() => setSaved(false), 3000)
      } else {
        alert('Failed to save settings')
      }
    } catch (error) {
      console.error('Failed to save settings:', error)
      alert('Failed to save settings: ' + error.message)
    }
  }
  
  const handleReset = () => {
    if (confirm('Reset all settings to defaults?')) {
      setSettings({
        whisperModel: 'small',
        threatThresholds: {
          low: 0.15,
          medium: 0.3,
          high: 0.6,
          critical: 0.8
        },
        notifications: {
          enabled: true,
          onHigh: true,
          onCritical: true,
          sound: true
        },
        analysis: {
          autoSave: true,
          soundEventCount: 10,
          transcriptionLanguage: 'auto'
        }
      })
    }
  }
  
  const updateThreshold = (key, value) => {
    setSettings(prev => ({
      ...prev,
      threatThresholds: {
        ...prev.threatThresholds,
        [key]: parseFloat(value)
      }
    }))
  }
  
  const updateNotification = (key, value) => {
    setSettings(prev => ({
      ...prev,
      notifications: {
        ...prev.notifications,
        [key]: value
      }
    }))
  }
  
  const updateAnalysis = (key, value) => {
    setSettings(prev => ({
      ...prev,
      analysis: {
        ...prev.analysis,
        [key]: value
      }
    }))
  }
  
  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <p className="text-gray-400">Loading settings...</p>
      </div>
    )
  }
  
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-3">
          <SettingsIcon className="w-8 h-8 text-brand-400" />
          <h2 className="text-3xl font-bold text-white">Settings</h2>
        </div>
        
        <div className="flex items-center space-x-3">
          <button
            onClick={handleReset}
            className="flex items-center space-x-2 bg-gray-600 hover:bg-white/[0.06] text-white px-4 py-2 rounded-lg transition"
          >
            <RotateCcw className="w-4 h-4" />
            <span>Reset</span>
          </button>
          
          <button
            onClick={handleSave}
            className={`flex items-center space-x-2 px-4 py-2 rounded-lg transition ${
              saved 
                ? 'bg-green-600' 
                : 'bg-brand-600 hover:bg-brand-700'
            } text-white`}
          >
            <Save className="w-4 h-4" />
            <span>{saved ? 'Saved!' : 'Save Settings'}</span>
          </button>
        </div>
      </div>
      
      {/* Model Settings */}
      <Card title="Model Configuration" icon={Database}>
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-2">
              Whisper Model Size
            </label>
            <select
              value={settings.whisperModel}
              onChange={(e) => setSettings(prev => ({ ...prev, whisperModel: e.target.value }))}
              className="w-full bg-white/[0.04] border border-white/[0.08] rounded-lg px-4 py-2 text-white focus:outline-none focus:border-brand-500"
            >
              <option value="tiny">Tiny (fastest, less accurate)</option>
              <option value="base">Base</option>
              <option value="small">Small (recommended)</option>
              <option value="medium">Medium (slower, more accurate)</option>
              <option value="large">Large (slowest, most accurate)</option>
            </select>
            <p className="text-xs text-gray-500 mt-1">
              Larger models are more accurate but slower. Requires restart to apply.
            </p>
          </div>
          
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-2">
              Sound Event Detection Count
            </label>
            <input
              type="number"
              min="1"
              max="20"
              value={settings.analysis.soundEventCount}
              onChange={(e) => updateAnalysis('soundEventCount', parseInt(e.target.value))}
              className="w-full bg-white/[0.04] border border-white/[0.08] rounded-lg px-4 py-2 text-white focus:outline-none focus:border-brand-500"
            />
            <p className="text-xs text-gray-500 mt-1">
              Number of top sound events to detect (1-20)
            </p>
          </div>
          
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-2">
              Transcription Language
            </label>
            <select
              value={settings.analysis.transcriptionLanguage}
              onChange={(e) => updateAnalysis('transcriptionLanguage', e.target.value)}
              className="w-full bg-white/[0.04] border border-white/[0.08] rounded-lg px-4 py-2 text-white focus:outline-none focus:border-brand-500"
            >
              <option value="auto">Auto-detect</option>
              <option value="en">English</option>
              <option value="te">Telugu</option>
              <option value="ta">Tamil</option>
              <option value="hi">Hindi</option>
              <option value="es">Spanish</option>
              <option value="fr">French</option>
              <option value="de">German</option>
              <option value="zh">Chinese</option>
            </select>
          </div>
        </div>
      </Card>
      
      {/* Threat Thresholds */}
      <Card title="Threat Score Thresholds" icon={Sliders}>
        <div className="space-y-4">
          <p className="text-sm text-gray-400 mb-4">
            Adjust the threat score ranges for each risk level (0.0 - 1.0)
          </p>
          
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-brand-300 mb-2">
                Low Threshold
              </label>
              <input
                type="number"
                min="0"
                max="1"
                step="0.01"
                value={settings.threatThresholds.low}
                onChange={(e) => updateThreshold('low', e.target.value)}
                className="w-full bg-white/[0.04] border border-white/[0.08] rounded-lg px-4 py-2 text-white focus:outline-none focus:border-brand-500"
              />
            </div>
            
            <div>
              <label className="block text-sm font-medium text-yellow-400 mb-2">
                Medium Threshold
              </label>
              <input
                type="number"
                min="0"
                max="1"
                step="0.01"
                value={settings.threatThresholds.medium}
                onChange={(e) => updateThreshold('medium', e.target.value)}
                className="w-full bg-white/[0.04] border border-white/[0.08] rounded-lg px-4 py-2 text-white focus:outline-none focus:border-brand-500"
              />
            </div>
            
            <div>
              <label className="block text-sm font-medium text-orange-400 mb-2">
                High Threshold
              </label>
              <input
                type="number"
                min="0"
                max="1"
                step="0.01"
                value={settings.threatThresholds.high}
                onChange={(e) => updateThreshold('high', e.target.value)}
                className="w-full bg-white/[0.04] border border-white/[0.08] rounded-lg px-4 py-2 text-white focus:outline-none focus:border-brand-500"
              />
            </div>
            
            <div>
              <label className="block text-sm font-medium text-red-400 mb-2">
                Critical Threshold
              </label>
              <input
                type="number"
                min="0"
                max="1"
                step="0.01"
                value={settings.threatThresholds.critical}
                onChange={(e) => updateThreshold('critical', e.target.value)}
                className="w-full bg-white/[0.04] border border-white/[0.08] rounded-lg px-4 py-2 text-white focus:outline-none focus:border-brand-500"
              />
            </div>
          </div>
          
          <div className="bg-gray-800 rounded-lg p-3 text-xs text-gray-400">
            <p><strong>Current Ranges:</strong></p>
            <p>• NORMAL: 0.00 - {settings.threatThresholds.low.toFixed(2)}</p>
            <p>• LOW: {settings.threatThresholds.low.toFixed(2)} - {settings.threatThresholds.medium.toFixed(2)}</p>
            <p>• MEDIUM: {settings.threatThresholds.medium.toFixed(2)} - {settings.threatThresholds.high.toFixed(2)}</p>
            <p>• HIGH: {settings.threatThresholds.high.toFixed(2)} - {settings.threatThresholds.critical.toFixed(2)}</p>
            <p>• CRITICAL: {settings.threatThresholds.critical.toFixed(2)} - 1.00</p>
          </div>
        </div>
      </Card>
      
      {/* Notification Settings */}
      <Card title="Notifications" icon={Bell}>
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-300">Enable Notifications</p>
              <p className="text-xs text-gray-500">Show browser notifications for threats</p>
            </div>
            <label className="relative inline-flex items-center cursor-pointer">
              <input
                type="checkbox"
                checked={settings.notifications.enabled}
                onChange={(e) => updateNotification('enabled', e.target.checked)}
                className="sr-only peer"
              />
              <div className="w-11 h-6 bg-white/[0.06] peer-focus:outline-none peer-focus:ring-2 peer-focus:ring-blue-500 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-brand-600"></div>
            </label>
          </div>
          
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-300">Notify on High Threats</p>
              <p className="text-xs text-gray-500">Alert when threat level is HIGH</p>
            </div>
            <label className="relative inline-flex items-center cursor-pointer">
              <input
                type="checkbox"
                checked={settings.notifications.onHigh}
                onChange={(e) => updateNotification('onHigh', e.target.checked)}
                className="sr-only peer"
              />
              <div className="w-11 h-6 bg-white/[0.06] peer-focus:outline-none peer-focus:ring-2 peer-focus:ring-blue-500 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-orange-600"></div>
            </label>
          </div>
          
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-300">Notify on Critical Threats</p>
              <p className="text-xs text-gray-500">Alert when threat level is CRITICAL</p>
            </div>
            <label className="relative inline-flex items-center cursor-pointer">
              <input
                type="checkbox"
                checked={settings.notifications.onCritical}
                onChange={(e) => updateNotification('onCritical', e.target.checked)}
                className="sr-only peer"
              />
              <div className="w-11 h-6 bg-white/[0.06] peer-focus:outline-none peer-focus:ring-2 peer-focus:ring-blue-500 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-red-600"></div>
            </label>
          </div>
          
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-300">Notification Sound</p>
              <p className="text-xs text-gray-500">Play sound with notifications</p>
            </div>
            <label className="relative inline-flex items-center cursor-pointer">
              <input
                type="checkbox"
                checked={settings.notifications.sound}
                onChange={(e) => updateNotification('sound', e.target.checked)}
                className="sr-only peer"
              />
              <div className="w-11 h-6 bg-white/[0.06] peer-focus:outline-none peer-focus:ring-2 peer-focus:ring-blue-500 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-brand-600"></div>
            </label>
          </div>
        </div>
      </Card>
      
      {/* Analysis Settings */}
      <Card title="Analysis Options">
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-300">Auto-save Analysis</p>
              <p className="text-xs text-gray-500">Automatically save all analyses to database</p>
            </div>
            <label className="relative inline-flex items-center cursor-pointer">
              <input
                type="checkbox"
                checked={settings.analysis.autoSave}
                onChange={(e) => updateAnalysis('autoSave', e.target.checked)}
                className="sr-only peer"
              />
              <div className="w-11 h-6 bg-white/[0.06] peer-focus:outline-none peer-focus:ring-2 peer-focus:ring-blue-500 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-brand-600"></div>
            </label>
          </div>
        </div>
      </Card>
    </div>
  )
}

export default Settings
