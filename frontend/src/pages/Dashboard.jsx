import React, { useState, useEffect } from 'react'
import { Upload, Activity, Volume2, MessageSquare, TrendingUp, BarChart3, Zap, Shield } from 'lucide-react'
import { 
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  BarChart, Bar, Cell, PieChart, Pie, Legend
} from 'recharts'
import Card from '../components/Card'
import ThreatScoreWidget from '../components/ThreatScoreWidget'
import { useAuth } from '../contexts/AuthContext'
import { Link } from 'react-router-dom'
import { apiUrl } from '../utils/network'

const CustomTooltip = ({ active, payload, label }) => {
  if (active && payload && payload.length) {
    return (
      <div className="glass-card p-3 !rounded-lg shadow-xl">
        <p className="text-xs font-semibold text-white mb-1">{label}</p>
        {payload.map((entry, index) => (
          <p key={index} className="text-xs" style={{ color: entry.color }}>
            {entry.name}: {entry.value}
          </p>
        ))}
      </div>
    )
  }
  return null
}

const Dashboard = () => {
  const { getAuthHeader } = useAuth()
  const [stats, setStats] = useState({
    totalAnalyses: 0,
    avgThreatScore: 0,
    highThreats: 0
  })
  
  const [analytics, setAnalytics] = useState(null)
  const [loading, setLoading] = useState(true)
  const [chartData, setChartData] = useState([])
  
  useEffect(() => {
    fetchDashboardData()
  }, [])
  
  const fetchDashboardData = async () => {
    try {
      // Fetch basic stats
      const statsResponse = await fetch(apiUrl('/api/stats'), {
        headers: getAuthHeader()
      })
      const statsData = await statsResponse.json()
      
      if (statsData.database) {
        setStats(statsData.database)
      }
      
      // Fetch analytics overview
      const analyticsResponse = await fetch(apiUrl('/api/analytics/overview?days=7'), {
        headers: getAuthHeader()
      })
      const analyticsData = await analyticsResponse.json()
      
      if (analyticsData.success) {
        setAnalytics(analyticsData.data)
        setChartData(analyticsData.data.daily_stats || [])
      }
    } catch (error) {
      console.error('Failed to fetch dashboard data:', error)
    } finally {
      setLoading(false)
    }
  }
  
  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="flex flex-col items-center space-y-3">
          <div className="w-8 h-8 border-2 border-brand-500/30 border-t-brand-500 rounded-full animate-spin" />
          <p className="text-gray-500 text-sm">Loading dashboard...</p>
        </div>
      </div>
    )
  }
  
  const statCards = [
    {
      label: 'Total Analyses',
      value: stats.total_analyses,
      icon: Activity,
      color: 'brand',
      gradient: 'from-brand-500/20 to-brand-700/10',
      iconBg: 'bg-brand-500/15',
      iconColor: 'text-brand-400',
    },
    {
      label: 'Avg Threat Score',
      value: `${(stats.avg_threat_score * 100).toFixed(1)}%`,
      icon: Volume2,
      color: 'amber',
      gradient: 'from-amber-500/20 to-amber-700/10',
      iconBg: 'bg-amber-500/15',
      iconColor: 'text-amber-400',
    },
    {
      label: 'High Threats',
      value: stats.high_threat_count,
      icon: MessageSquare,
      color: 'rose',
      gradient: 'from-rose-500/20 to-rose-700/10',
      iconBg: 'bg-rose-500/15',
      iconColor: 'text-rose-400',
    },
    {
      label: 'Last 7 Days',
      value: analytics?.total_analyses || 0,
      icon: TrendingUp,
      color: 'emerald',
      gradient: 'from-emerald-500/20 to-emerald-700/10',
      iconBg: 'bg-emerald-500/15',
      iconColor: 'text-emerald-400',
    }
  ]
  
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-white">Dashboard</h2>
          <p className="text-sm text-gray-500 mt-1">Overview of your audio security analytics</p>
        </div>
        <Link 
          to="/live"
          className="btn-primary"
        >
          <Upload className="w-4 h-4" />
          <span>Upload Audio</span>
        </Link>
      </div>
      
      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {statCards.map((card, index) => {
          const Icon = card.icon
          return (
            <div key={index} className="glass-card p-5 group">
              <div className={`absolute top-0 right-0 w-32 h-32 bg-gradient-to-br ${card.gradient} rounded-full -translate-y-1/2 translate-x-1/2 opacity-50 group-hover:opacity-80 transition-opacity`} />
              <div className="relative flex items-center justify-between">
                <div>
                  <p className="text-gray-500 text-xs font-medium uppercase tracking-wider">{card.label}</p>
                  <p className="text-2xl font-bold text-white mt-1.5 font-mono">{card.value}</p>
                </div>
                <div className={`flex items-center justify-center w-11 h-11 rounded-xl ${card.iconBg}`}>
                  <Icon className={`w-5 h-5 ${card.iconColor}`} />
                </div>
              </div>
            </div>
          )
        })}
      </div>
      
      {/* Charts Section */}
      {analytics && (
        <>
          {/* Daily Activity Chart */}
          <Card title="Daily Analysis Activity & Avg Threat (7 Days)" icon={BarChart3}>
            <div className="pt-2">
              {chartData.length > 0 ? (
                <ResponsiveContainer width="100%" height={300}>
                  <AreaChart 
                    data={chartData.map(day => ({
                      ...day,
                      threatPercent: Math.round(day.avg_threat * 100)
                    }))} 
                    margin={{ top: 10, right: 10, left: -20, bottom: 0 }}
                  >
                    <defs>
                      <linearGradient id="colorCount" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#8b5cf6" stopOpacity={0.3}/>
                        <stop offset="95%" stopColor="#8b5cf6" stopOpacity={0}/>
                      </linearGradient>
                      <linearGradient id="colorThreat" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#f59e0b" stopOpacity={0.3}/>
                        <stop offset="95%" stopColor="#f59e0b" stopOpacity={0}/>
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.04)" />
                    <XAxis dataKey="date" stroke="#4b5563" fontSize={11} tickLine={false} axisLine={false} />
                    <YAxis stroke="#4b5563" fontSize={11} tickLine={false} axisLine={false} />
                    <Tooltip content={<CustomTooltip />} />
                    <Legend wrapperStyle={{ fontSize: '11px', paddingTop: '10px', color: '#9ca3af' }} />
                    <Area type="monotone" dataKey="count" name="Analyses" stroke="#8b5cf6" strokeWidth={2} fillOpacity={1} fill="url(#colorCount)" />
                    <Area type="monotone" dataKey="threatPercent" name="Avg Threat (%)" stroke="#f59e0b" strokeWidth={2} fillOpacity={1} fill="url(#colorThreat)" />
                  </AreaChart>
                </ResponsiveContainer>
              ) : (
                <p className="text-gray-500 text-sm italic py-8 text-center">No data available for chart</p>
              )}
            </div>
          </Card>
          
          {/* Threat Distribution & Hourly Patterns */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card title="Threat Level Distribution">
              <div className="flex flex-col items-center justify-center pt-2">
                {Object.values(analytics.threat_distribution || {}).reduce((a, b) => a + b, 0) > 0 ? (
                  <ResponsiveContainer width="100%" height={240}>
                    <PieChart>
                      <Pie
                        data={Object.entries(analytics.threat_distribution || {}).map(([level, count]) => ({
                          name: level,
                          value: count
                        }))}
                        cx="50%"
                        cy="45%"
                        innerRadius={55}
                        outerRadius={75}
                        paddingAngle={4}
                        dataKey="value"
                      >
                        {Object.entries(analytics.threat_distribution || {}).map(([level], index) => {
                          const colors = {
                            'CRITICAL': '#f43f5e',
                            'HIGH': '#fb923c',
                            'MEDIUM': '#facc15',
                            'LOW': '#38bdf8',
                            'NORMAL': '#34d399'
                          }
                          return <Cell key={`cell-${index}`} fill={colors[level] || '#6b7280'} />
                        })}
                      </Pie>
                      <Tooltip content={<CustomTooltip />} />
                      <Legend verticalAlign="bottom" height={36} wrapperStyle={{ fontSize: '11px', color: '#9ca3af' }} />
                    </PieChart>
                  </ResponsiveContainer>
                ) : (
                  <p className="text-gray-500 text-sm italic py-8">No threat distribution data</p>
                )}
              </div>
            </Card>
            
            <Card title="Hourly Activity Pattern">
              <div className="pt-2">
                {analytics.hourly_distribution && analytics.hourly_distribution.length > 0 ? (
                  <ResponsiveContainer width="100%" height={240}>
                    <BarChart data={analytics.hourly_distribution.map(hour => ({
                      hour: `${hour.hour}:00`,
                      count: hour.count
                    }))} margin={{ top: 10, right: 10, left: -25, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.04)" />
                      <XAxis dataKey="hour" stroke="#4b5563" fontSize={9} tickLine={false} axisLine={false} />
                      <YAxis stroke="#4b5563" fontSize={11} allowDecimals={false} tickLine={false} axisLine={false} />
                      <Tooltip content={<CustomTooltip />} />
                      <Bar dataKey="count" name="Analyses" fill="#a78bfa" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                ) : (
                  <p className="text-gray-500 text-sm italic py-8 text-center">No hourly data available</p>
                )}
              </div>
            </Card>
          </div>
        </>
      )}
      
      {/* Quick Actions */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Link to="/live" className="block group">
          <div className="glass-card p-6 text-center cursor-pointer group-hover:border-brand-500/30 transition-all">
            <div className="flex items-center justify-center w-14 h-14 rounded-2xl bg-brand-500/10 mx-auto mb-4 group-hover:bg-brand-500/20 transition-colors">
              <Zap className="w-7 h-7 text-brand-400" />
            </div>
            <h3 className="text-base font-semibold text-white mb-1.5">Live Monitor</h3>
            <p className="text-xs text-gray-500">Start real-time audio monitoring</p>
          </div>
        </Link>
        
        <Link to="/history" className="block group">
          <div className="glass-card p-6 text-center cursor-pointer group-hover:border-indigo-500/30 transition-all">
            <div className="flex items-center justify-center w-14 h-14 rounded-2xl bg-indigo-500/10 mx-auto mb-4 group-hover:bg-indigo-500/20 transition-colors">
              <BarChart3 className="w-7 h-7 text-indigo-400" />
            </div>
            <h3 className="text-base font-semibold text-white mb-1.5">View History</h3>
            <p className="text-xs text-gray-500">Browse past analyses and reports</p>
          </div>
        </Link>
        
        <Link to="/settings" className="block group">
          <div className="glass-card p-6 text-center cursor-pointer group-hover:border-emerald-500/30 transition-all">
            <div className="flex items-center justify-center w-14 h-14 rounded-2xl bg-emerald-500/10 mx-auto mb-4 group-hover:bg-emerald-500/20 transition-colors">
              <Shield className="w-7 h-7 text-emerald-400" />
            </div>
            <h3 className="text-base font-semibold text-white mb-1.5">Settings</h3>
            <p className="text-xs text-gray-500">Configure system preferences</p>
          </div>
        </Link>
      </div>
    </div>
  )
}

export default Dashboard
