import React from 'react'
import { Shield, LogOut, User, Zap } from 'lucide-react'
import { useAuth } from '../contexts/AuthContext'
import { useNavigate } from 'react-router-dom'
import NotificationCenter from './NotificationCenter'

const Navbar = () => {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  
  const handleLogout = () => {
    logout()
    navigate('/login')
  }
  
  return (
    <nav className="glass-navbar px-6 py-3.5">
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-3">
          <div className="relative">
            <div className="absolute -inset-1 bg-brand-500/30 rounded-xl blur-md animate-glow-pulse" />
            <div className="relative flex items-center justify-center w-9 h-9 rounded-xl bg-gradient-to-br from-brand-500 to-brand-700">
              <Shield className="w-5 h-5 text-white" />
            </div>
          </div>
          <div>
            <h1 className="text-lg font-bold text-white tracking-tight">ALM-Guard</h1>
            <p className="text-[11px] text-gray-500 font-medium tracking-wide">AUDIO THREAT DETECTION</p>
          </div>
        </div>
        
        <div className="flex items-center space-x-3">
          <div className="flex items-center space-x-1.5 px-3 py-1.5 rounded-full bg-emerald-500/10 border border-emerald-500/20">
            <div className="w-1.5 h-1.5 bg-emerald-400 rounded-full animate-pulse" />
            <span className="text-xs text-emerald-400 font-medium">Online</span>
          </div>
          
          {user && (
            <>
              <NotificationCenter />
              
              <div className="flex items-center space-x-2 px-3 py-2 rounded-lg bg-white/[0.04] border border-white/[0.06]">
                <div className="flex items-center justify-center w-6 h-6 rounded-full bg-brand-600/20">
                  <User className="w-3.5 h-3.5 text-brand-400" />
                </div>
                <span className="text-sm text-gray-300 font-medium">{user.username}</span>
                <span className="text-[10px] text-gray-500 px-1.5 py-0.5 rounded bg-white/[0.06] uppercase tracking-wide font-semibold">{user.role}</span>
              </div>
              
              <button 
                onClick={handleLogout}
                className="btn-danger text-sm"
              >
                <LogOut className="w-4 h-4" />
                <span>Logout</span>
              </button>
            </>
          )}
        </div>
      </div>
    </nav>
  )
}

export default Navbar
