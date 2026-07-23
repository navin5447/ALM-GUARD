import React, { useState, useEffect } from 'react'
import { History as HistoryIcon, Trash2, FileAudio, Calendar, TrendingUp, Download, FileText, Search, Filter, X } from 'lucide-react'
import Card from '../components/Card'
import { apiUrl } from '../utils/network'
import { useAuth } from '../contexts/AuthContext'

const History = () => {
  const { getAuthHeader } = useAuth()
  const [analyses, setAnalyses] = useState([])
  const [filteredAnalyses, setFilteredAnalyses] = useState([])
  const [loading, setLoading] = useState(true)
  const [selectedAnalysis, setSelectedAnalysis] = useState(null)
  const [stats, setStats] = useState({ total_analyses: 0, avg_threat_score: 0, high_threat_count: 0 })
  const [exporting, setExporting] = useState(false)
  
  // Filter states
  const [searchText, setSearchText] = useState('')
  const [riskFilter, setRiskFilter] = useState('ALL')
  const [dateFilter, setDateFilter] = useState('ALL')
  const [showFilters, setShowFilters] = useState(false)

  useEffect(() => {
    fetchHistory()
    fetchStats()
  }, [])
  
  useEffect(() => {
    applyFilters()
  }, [analyses, searchText, riskFilter, dateFilter])

  const fetchHistory = async () => {
    try {
      const response = await fetch(apiUrl('/api/history?limit=50'), {
        headers: getAuthHeader()
      })
      const data = await response.json()
      if (data.success) {
        setAnalyses(data.analyses)
      }
    } catch (error) {
      console.error('Failed to fetch history:', error)
    } finally {
      setLoading(false)
    }
  }
  
  const applyFilters = () => {
    let filtered = [...analyses]
    
    // Search filter
    if (searchText) {
      const search = searchText.toLowerCase()
      filtered = filtered.filter(a => 
        a.filename?.toLowerCase().includes(search) ||
        a.transcript?.toLowerCase().includes(search) ||
        a.sounds?.some(s => s.label?.toLowerCase().includes(search))
      )
    }
    
    // Risk level filter
    if (riskFilter !== 'ALL') {
      filtered = filtered.filter(a => a.risk_level === riskFilter)
    }
    
    // Date filter
    if (dateFilter !== 'ALL') {
      const now = new Date()
      const cutoff = new Date()
      
      switch (dateFilter) {
        case 'TODAY':
          cutoff.setHours(0, 0, 0, 0)
          break
        case 'WEEK':
          cutoff.setDate(now.getDate() - 7)
          break
        case 'MONTH':
          cutoff.setMonth(now.getMonth() - 1)
          break
      }
      
      filtered = filtered.filter(a => new Date(a.created_at) >= cutoff)
    }
    
    setFilteredAnalyses(filtered)
  }
  
  const clearFilters = () => {
    setSearchText('')
    setRiskFilter('ALL')
    setDateFilter('ALL')
  }
  
  const fetchStats = async () => {
    try {
      const response = await fetch(apiUrl('/api/stats'), {
        headers: getAuthHeader()
      })
      const data = await response.json()
      if (data.database) {
        setStats(data.database)
      }
    } catch (error) {
      console.error('Failed to fetch stats:', error)
    }
  }

  const handleDelete = async (id) => {
    if (!confirm('Delete this analysis?')) return
    
    try {
      const response = await fetch(apiUrl(`/api/history/${id}`), {
        method: 'DELETE',
        headers: getAuthHeader()
      })
      const data = await response.json()
      if (data.success) {
        setAnalyses(analyses.filter(a => a.id !== id))
        fetchStats()
      }
    } catch (error) {
      console.error('Failed to delete:', error)
    }
  }

  const getRiskBadge = (level) => {
    const badges = {
      'CRITICAL': 'badge-critical',
      'HIGH': 'badge-high',
      'MEDIUM': 'badge-medium',
      'LOW': 'badge-low',
      'NORMAL': 'badge-normal'
    }
    return badges[level] || 'badge-normal'
  }
  
  const handleExportCSV = async () => {
    setExporting(true)
    try {
      const response = await fetch(apiUrl('/api/export/csv?limit=1000'), {
        headers: getAuthHeader()
      })
      const blob = await response.blob()
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `alm_guard_export_${new Date().toISOString().split('T')[0]}.csv`
      document.body.appendChild(a)
      a.click()
      window.URL.revokeObjectURL(url)
      document.body.removeChild(a)
    } catch (error) {
      console.error('CSV export failed:', error)
      alert('Export failed: ' + error.message)
    } finally {
      setExporting(false)
    }
  }
  
  const handleExportPDF = async () => {
    setExporting(true)
    try {
      const response = await fetch(apiUrl('/api/export/pdf?limit=50'), {
        headers: getAuthHeader()
      })
      const blob = await response.blob()
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `alm_guard_report_${new Date().toISOString().split('T')[0]}.pdf`
      document.body.appendChild(a)
      a.click()
      window.URL.revokeObjectURL(url)
      document.body.removeChild(a)
    } catch (error) {
      console.error('PDF export failed:', error)
      alert('Export failed: ' + error.message)
    } finally {
      setExporting(false)
    }
  }
  
  const handleExportSinglePDF = async (analysisId) => {
    try {
      const response = await fetch(apiUrl(`/api/export/analysis/${analysisId}/pdf`), {
        headers: getAuthHeader()
      })
      const blob = await response.blob()
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `analysis_${analysisId}_${new Date().toISOString().split('T')[0]}.pdf`
      document.body.appendChild(a)
      a.click()
      window.URL.revokeObjectURL(url)
      document.body.removeChild(a)
    } catch (error) {
      console.error('PDF export failed:', error)
      alert('Export failed: ' + error.message)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-white">Analysis History</h2>
          <p className="text-sm text-gray-500 mt-1">Browse and manage your past audio analyses</p>
        </div>
        
        <div className="flex items-center space-x-2">
          <button
            onClick={handleExportCSV}
            disabled={exporting || analyses.length === 0}
            className="btn-ghost text-sm disabled:opacity-40 disabled:cursor-not-allowed"
          >
            <FileText className="w-4 h-4" />
            <span>{exporting ? 'Exporting...' : 'CSV'}</span>
          </button>
          
          <button
            onClick={handleExportPDF}
            disabled={exporting || analyses.length === 0}
            className="btn-primary text-sm disabled:opacity-40 disabled:cursor-not-allowed"
          >
            <Download className="w-4 h-4" />
            <span>{exporting ? 'Exporting...' : 'PDF'}</span>
          </button>
        </div>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {[
          { label: 'Total Analyses', value: stats.total_analyses, icon: FileAudio, iconBg: 'bg-brand-500/15', iconColor: 'text-brand-400' },
          { label: 'Avg Threat Score', value: `${(stats.avg_threat_score * 100).toFixed(1)}%`, icon: TrendingUp, iconBg: 'bg-amber-500/15', iconColor: 'text-amber-400' },
          { label: 'High Threats', value: stats.high_threat_count, icon: HistoryIcon, iconBg: 'bg-rose-500/15', iconColor: 'text-rose-400' },
        ].map((stat, i) => {
          const Icon = stat.icon
          return (
            <div key={i} className="glass-card p-5">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-gray-500 text-xs font-medium uppercase tracking-wider">{stat.label}</p>
                  <p className="text-2xl font-bold text-white mt-1.5 font-mono">{stat.value}</p>
                </div>
                <div className={`flex items-center justify-center w-11 h-11 rounded-xl ${stat.iconBg}`}>
                  <Icon className={`w-5 h-5 ${stat.iconColor}`} />
                </div>
              </div>
            </div>
          )
        })}
      </div>
      
      {/* Search and Filter */}
      <div className="glass-card p-5">
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3 flex-1">
              <Search className="w-4 h-4 text-gray-500" />
              <input
                type="text"
                placeholder="Search by filename, transcript, or sound events..."
                value={searchText}
                onChange={(e) => setSearchText(e.target.value)}
                className="glass-input text-sm !py-2"
              />
              {searchText && (
                <button
                  onClick={() => setSearchText('')}
                  className="text-gray-500 hover:text-white transition-colors cursor-pointer"
                >
                  <X className="w-4 h-4" />
                </button>
              )}
            </div>
            <button
              onClick={() => setShowFilters(!showFilters)}
              className={`ml-3 btn-ghost text-sm ${showFilters ? '!border-brand-500/30 !text-brand-400' : ''}`}
            >
              <Filter className="w-4 h-4" />
              <span>Filters</span>
            </button>
          </div>
          
          {showFilters && (
            <div className="flex items-center space-x-4 pt-4 border-t border-white/[0.06]">
              <div>
                <label className="block text-xs text-gray-500 mb-1.5 font-medium">Risk Level</label>
                <select
                  value={riskFilter}
                  onChange={(e) => setRiskFilter(e.target.value)}
                  className="glass-input text-sm !py-2 cursor-pointer"
                >
                  <option value="ALL">All Levels</option>
                  <option value="CRITICAL">Critical</option>
                  <option value="HIGH">High</option>
                  <option value="MEDIUM">Medium</option>
                  <option value="LOW">Low</option>
                  <option value="NORMAL">Normal</option>
                </select>
              </div>
              
              <div>
                <label className="block text-xs text-gray-500 mb-1.5 font-medium">Time Period</label>
                <select
                  value={dateFilter}
                  onChange={(e) => setDateFilter(e.target.value)}
                  className="glass-input text-sm !py-2 cursor-pointer"
                >
                  <option value="ALL">All Time</option>
                  <option value="TODAY">Today</option>
                  <option value="WEEK">Last 7 Days</option>
                  <option value="MONTH">Last 30 Days</option>
                </select>
              </div>
              
              <div className="flex-1 flex items-end justify-end">
                <button
                  onClick={clearFilters}
                  className="text-xs text-brand-400 hover:text-brand-300 cursor-pointer font-medium transition-colors"
                >
                  Clear Filters
                </button>
              </div>
            </div>
          )}
          
          <div className="text-xs text-gray-500">
            Showing {filteredAnalyses.length} of {analyses.length} analyses
          </div>
        </div>
      </div>

      {/* History List */}
      <div className="space-y-3">
        {loading ? (
          <div className="glass-card p-8 text-center">
            <div className="w-6 h-6 border-2 border-brand-500/30 border-t-brand-500 rounded-full animate-spin mx-auto mb-3" />
            <p className="text-gray-500 text-sm">Loading analyses...</p>
          </div>
        ) : filteredAnalyses.length === 0 ? (
          <div className="glass-card p-12 text-center">
            <FileAudio className="w-12 h-12 text-gray-600 mx-auto mb-4" />
            <p className="text-gray-400 text-sm">
              {analyses.length === 0 
                ? 'No analyses yet. Upload an audio file to get started!' 
                : 'No analyses match your filters. Try adjusting the search criteria.'}
            </p>
          </div>
        ) : (
          filteredAnalyses.map((analysis) => (
            <div 
              key={analysis.id} 
              onClick={() => setSelectedAnalysis(analysis)}
              className="glass-card p-4 cursor-pointer group hover:border-brand-500/25"
              title="Click to view detailed diarized transcript"
            >
              <div className="flex items-start justify-between">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center space-x-3 mb-2">
                    <div className="flex items-center justify-center w-8 h-8 rounded-lg bg-brand-500/10">
                      <FileAudio className="w-4 h-4 text-brand-400" />
                    </div>
                    <span className="text-white font-medium text-sm truncate">{analysis.filename}</span>
                    <span className={getRiskBadge(analysis.risk_level)}>
                      {analysis.risk_level}
                    </span>
                    <span className="text-gray-500 text-xs font-mono">
                      {(analysis.threat_score * 100).toFixed(0)}%
                    </span>
                  </div>
                  
                  <div className="flex items-center space-x-2 text-xs text-gray-500 mb-2 ml-11">
                    <Calendar className="w-3.5 h-3.5" />
                    <span>{new Date(analysis.created_at).toLocaleString()}</span>
                  </div>
                  
                  {analysis.transcript && (
                    <p className="text-gray-400 text-xs mb-2 ml-11 line-clamp-2 leading-relaxed italic">
                      "{analysis.transcript}"
                    </p>
                  )}
                  
                  {analysis.sounds && analysis.sounds.length > 0 && (
                    <div className="flex flex-wrap gap-1.5 mt-2 ml-11">
                      {analysis.sounds.slice(0, 3).map((sound, idx) => (
                        <span key={idx} className="px-2 py-0.5 bg-white/[0.04] border border-white/[0.06] rounded text-[10px] text-gray-400">
                          {sound.label} ({(sound.confidence * 100).toFixed(0)}%)
                        </span>
                      ))}
                    </div>
                  )}
                </div>
                
                <div className="flex items-center space-x-1 opacity-0 group-hover:opacity-100 transition-opacity">
                  <button
                    onClick={(e) => { e.stopPropagation(); handleExportSinglePDF(analysis.id); }}
                    className="p-2 text-gray-500 hover:text-brand-400 hover:bg-brand-500/10 rounded-lg transition-all cursor-pointer"
                    title="Export PDF"
                  >
                    <Download className="w-4 h-4" />
                  </button>
                  
                  <button
                    onClick={(e) => { e.stopPropagation(); handleDelete(analysis.id); }}
                    className="p-2 text-gray-500 hover:text-rose-400 hover:bg-rose-500/10 rounded-lg transition-all cursor-pointer"
                    title="Delete"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            </div>
          ))
        )}
      </div>

      {/* Analysis Details Modal */}
      {selectedAnalysis && (
        <div className="glass-modal animate-fade-in">
          <div className="glass-modal-backdrop" onClick={() => setSelectedAnalysis(null)} />
          <div className="glass-modal-content max-w-2xl w-full shadow-2xl">
            {/* Modal Header */}
            <div className="flex items-center justify-between p-5 border-b border-white/[0.06]">
              <div className="flex items-center space-x-3">
                <div className="flex items-center justify-center w-9 h-9 rounded-lg bg-brand-500/15">
                  <FileAudio className="w-4.5 h-4.5 text-brand-400" />
                </div>
                <div>
                  <h3 className="text-base font-bold text-white">{selectedAnalysis.filename}</h3>
                  <p className="text-[11px] text-gray-500 mt-0.5">
                    {new Date(selectedAnalysis.created_at).toLocaleString()}
                  </p>
                </div>
              </div>
              <button 
                onClick={() => setSelectedAnalysis(null)}
                className="text-gray-500 hover:text-white p-1.5 hover:bg-white/[0.06] rounded-lg transition-all cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            
            {/* Modal Body */}
            <div className="p-5 overflow-y-auto space-y-5 flex-1 max-h-[60vh]">
              {/* Overview widgets */}
              <div className="grid grid-cols-2 gap-3">
                <div className="glass-card p-4">
                  <p className="text-[10px] text-gray-500 uppercase tracking-wider font-medium">Risk Level</p>
                  <div className="mt-2">
                    <span className={getRiskBadge(selectedAnalysis.risk_level)}>
                      {selectedAnalysis.risk_level}
                    </span>
                  </div>
                </div>
                <div className="glass-card p-4">
                  <p className="text-[10px] text-gray-500 uppercase tracking-wider font-medium">Threat Score</p>
                  <p className="text-xl font-bold text-white mt-1.5 font-mono">
                    {(selectedAnalysis.threat_score * 100).toFixed(0)}%
                  </p>
                </div>
              </div>

              {/* Speech Transcript Timeline */}
              <div>
                <h4 className="text-xs font-semibold text-gray-400 mb-2.5 uppercase tracking-wider">Speech Transcript</h4>
                <div className="glass-card p-4 max-h-56 overflow-y-auto space-y-2.5">
                  {selectedAnalysis.metadata?.segments && selectedAnalysis.metadata.segments.length > 0 ? (
                    selectedAnalysis.metadata.segments.map((seg, idx) => (
                      <div key={idx} className="flex flex-col p-3 rounded-lg bg-white/[0.02] border border-white/[0.04]">
                        <div className="flex items-center justify-between text-[10px] text-gray-500 mb-1.5">
                          <span className="font-semibold text-brand-400 uppercase tracking-wider">Segment {idx + 1}</span>
                          <span className="font-mono">{seg.start.toFixed(1)}s — {seg.end.toFixed(1)}s</span>
                        </div>
                        <p className="text-white text-sm leading-relaxed">{seg.text}</p>
                      </div>
                    ))
                  ) : (
                    <p className="text-gray-400 text-sm italic">
                      {selectedAnalysis.transcript ? `"${selectedAnalysis.transcript}"` : 'No speech detected in this recording.'}
                    </p>
                  )}
                </div>
              </div>
              
              {/* Detected Sound events */}
              {selectedAnalysis.sounds && selectedAnalysis.sounds.length > 0 && (
                <div>
                  <h4 className="text-xs font-semibold text-gray-400 mb-2.5 uppercase tracking-wider">Detected Sound Events</h4>
                  <div className="flex flex-wrap gap-2">
                    {selectedAnalysis.sounds.map((sound, idx) => (
                      <span key={idx} className="px-3 py-1.5 glass-card text-xs !rounded-lg">
                        <span className="font-medium text-white">{sound.label}</span>{' '}
                        <span className="text-gray-500">({(sound.confidence * 100).toFixed(0)}%)</span>
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>
            
            {/* Modal Footer */}
            <div className="p-4 border-t border-white/[0.06] flex justify-end space-x-2">
              <button 
                onClick={() => handleExportSinglePDF(selectedAnalysis.id)}
                className="btn-primary text-sm"
              >
                <Download className="w-4 h-4" />
                <span>Export Report</span>
              </button>
              <button 
                onClick={() => setSelectedAnalysis(null)}
                className="btn-ghost text-sm"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default History
