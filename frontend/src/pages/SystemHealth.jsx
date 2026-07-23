import React, { useState, useEffect } from 'react'
import { Activity, Cpu, HardDrive, Server, AlertTriangle, CheckCircle, XCircle, TrendingUp, Database, RefreshCw } from 'lucide-react'
import Card from '../components/Card'
import { useAuth } from '../contexts/AuthContext'
import { apiUrl } from '../utils/network'

const SystemHealth = () => {
  const { getAuthHeader } = useAuth()
  const [health, setHealth] = useState(null)
  const [metrics, setMetrics] = useState(null)
  const [alerts, setAlerts] = useState([])
  const [performance, setPerformance] = useState(null)
  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)

  useEffect(() => {
    fetchHealthData()
    const interval = setInterval(fetchHealthData, 10000) // Update every 10 seconds
    return () => clearInterval(interval)
  }, [])

  const fetchHealthData = async () => {
    setRefreshing(true)
    try {
      const [healthRes, metricsRes, alertsRes, perfRes] = await Promise.all([
        fetch(apiUrl('/api/health/detailed'), { headers: getAuthHeader() }),
        fetch(apiUrl('/api/health/metrics'), { headers: getAuthHeader() }),
        fetch(apiUrl('/api/health/alerts'), { headers: getAuthHeader() }),
        fetch(apiUrl('/api/health/performance?hours=24'), { headers: getAuthHeader() })
      ])

      const healthData = await healthRes.json()
      const metricsData = await metricsRes.json()
      const alertsData = await alertsRes.json()
      const perfData = await perfRes.json()

      if (healthData.success) setHealth(healthData.data)
      if (metricsData.success) setMetrics(metricsData.data)
      if (alertsData.success) setAlerts(alertsData.alerts)
      if (perfData.success) setPerformance(perfData.data)
    } catch (error) {
      console.error('Failed to fetch health data:', error)
    } finally {
      setLoading(false)
      setRefreshing(false)
    }
  }

  const formatBytes = (bytes) => {
    if (bytes === 0) return '0 B'
    const k = 1024
    const sizes = ['B', 'KB', 'MB', 'GB', 'TB']
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i]
  }

  const getStatusIcon = (status) => {
    switch (status) {
      case 'healthy':
        return <CheckCircle className="w-8 h-8 text-emerald-400" />
      case 'degraded':
        return <AlertTriangle className="w-8 h-8 text-amber-400" />
      case 'unhealthy':
        return <XCircle className="w-8 h-8 text-rose-400" />
      default:
        return <Activity className="w-8 h-8 text-gray-500" />
    }
  }

  const getUsageColor = (percent) => {
    if (percent < 60) return 'bg-emerald-400'
    if (percent < 80) return 'bg-amber-400'
    return 'bg-rose-400'
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="flex flex-col items-center space-y-3">
          <div className="w-8 h-8 border-2 border-brand-500/30 border-t-brand-500 rounded-full animate-spin" />
          <p className="text-gray-500 text-sm">Loading system health...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-white">System Health</h2>
          <p className="text-sm text-gray-500 mt-1">Real-time system performance and hardware metrics</p>
        </div>
        <button
          onClick={fetchHealthData}
          disabled={refreshing}
          className="btn-ghost text-sm cursor-pointer"
        >
          <RefreshCw className={`w-4 h-4 ${refreshing ? 'animate-spin' : ''}`} />
          <span>Refresh</span>
        </button>
      </div>

      {/* Overall Status */}
      {health && (
        <Card>
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-4">
              {getStatusIcon(health.status)}
              <div>
                <h3 className="text-xl font-bold text-white capitalize">{health.status}</h3>
                <p className="text-xs text-gray-500">System Status</p>
              </div>
            </div>
            <div className="text-right">
              <p className="text-xs text-gray-500 uppercase tracking-wider font-medium">Uptime</p>
              <p className="text-lg font-bold text-white font-mono">{health.uptime?.formatted}</p>
            </div>
          </div>

          {health.issues && health.issues.length > 0 && (
            <div className="mt-4 p-3 bg-amber-500/10 border border-amber-500/20 rounded-lg">
              <p className="text-xs font-semibold text-amber-400 mb-1.5 uppercase tracking-wider">Active Issues:</p>
              <ul className="space-y-1">
                {health.issues.map((issue, idx) => (
                  <li key={idx} className="text-xs text-amber-300">• {issue}</li>
                ))}
              </ul>
            </div>
          )}
        </Card>
      )}

      {/* System Metrics */}
      {metrics && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {/* CPU */}
          <Card title="CPU Usage" icon={Cpu}>
            <div className="space-y-3">
              <div>
                <div className="flex justify-between mb-1.5 text-xs">
                  <span className="text-gray-500 font-medium">Overall Utilization</span>
                  <span className="font-bold text-white font-mono">{metrics.cpu.overall.toFixed(1)}%</span>
                </div>
                <div className="w-full bg-white/[0.04] rounded-full h-2 overflow-hidden">
                  <div
                    className={`${getUsageColor(metrics.cpu.overall)} h-full rounded-full transition-all duration-500`}
                    style={{ width: `${metrics.cpu.overall}%` }}
                  />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-2 text-xs pt-1">
                <div className="glass-card p-2.5">
                  <p className="text-gray-500 font-medium">Cores</p>
                  <p className="text-white font-bold font-mono mt-0.5">{metrics.cpu.core_count}</p>
                </div>
                <div className="glass-card p-2.5">
                  <p className="text-gray-500 font-medium">Threads</p>
                  <p className="text-white font-bold font-mono mt-0.5">{metrics.cpu.thread_count}</p>
                </div>
              </div>
            </div>
          </Card>

          {/* Memory */}
          <Card title="Memory Usage" icon={Server}>
            <div className="space-y-3">
              <div>
                <div className="flex justify-between mb-1.5 text-xs">
                  <span className="text-gray-500 font-medium">RAM Allocation</span>
                  <span className="font-bold text-white font-mono">{metrics.memory.percent.toFixed(1)}%</span>
                </div>
                <div className="w-full bg-white/[0.04] rounded-full h-2 overflow-hidden">
                  <div
                    className={`${getUsageColor(metrics.memory.percent)} h-full rounded-full transition-all duration-500`}
                    style={{ width: `${metrics.memory.percent}%` }}
                  />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-2 text-xs pt-1">
                <div className="glass-card p-2.5">
                  <p className="text-gray-500 font-medium">Used</p>
                  <p className="text-white font-bold font-mono mt-0.5">{formatBytes(metrics.memory.used)}</p>
                </div>
                <div className="glass-card p-2.5">
                  <p className="text-gray-500 font-medium">Total</p>
                  <p className="text-white font-bold font-mono mt-0.5">{formatBytes(metrics.memory.total)}</p>
                </div>
              </div>
            </div>
          </Card>

          {/* Disk */}
          <Card title="Disk Usage" icon={HardDrive}>
            <div className="space-y-3">
              <div>
                <div className="flex justify-between mb-1.5 text-xs">
                  <span className="text-gray-500 font-medium">Storage Capacity</span>
                  <span className="font-bold text-white font-mono">{metrics.disk.percent.toFixed(1)}%</span>
                </div>
                <div className="w-full bg-white/[0.04] rounded-full h-2 overflow-hidden">
                  <div
                    className={`${getUsageColor(metrics.disk.percent)} h-full rounded-full transition-all duration-500`}
                    style={{ width: `${metrics.disk.percent}%` }}
                  />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-2 text-xs pt-1">
                <div className="glass-card p-2.5">
                  <p className="text-gray-500 font-medium">Free</p>
                  <p className="text-white font-bold font-mono mt-0.5">{formatBytes(metrics.disk.free)}</p>
                </div>
                <div className="glass-card p-2.5">
                  <p className="text-gray-500 font-medium">Total</p>
                  <p className="text-white font-bold font-mono mt-0.5">{formatBytes(metrics.disk.total)}</p>
                </div>
              </div>
            </div>
          </Card>
        </div>
      )}

      {/* System Alerts */}
      {alerts && alerts.length > 0 && (
        <Card title="Recent System Alerts" icon={AlertTriangle}>
          <div className="space-y-2">
            {alerts.map((alert, idx) => (
              <div
                key={idx}
                className="flex items-center justify-between p-3 rounded-lg bg-white/[0.02] border border-white/[0.04]"
              >
                <div className="flex items-center space-x-3">
                  <AlertTriangle className="w-4 h-4 text-amber-400 flex-shrink-0" />
                  <span className="text-sm text-gray-300">{alert.message}</span>
                </div>
                <span className="text-xs text-gray-500 font-mono">
                  {new Date(alert.timestamp).toLocaleTimeString()}
                </span>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  )
}

export default SystemHealth
