import React, { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'
import { Shield, LogIn, AlertCircle } from 'lucide-react'

const Login = () => {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  
  const { login } = useAuth()
  const navigate = useNavigate()
  
  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    
    const result = await login(username, password)
    
    if (result.success) {
      navigate('/')
    } else {
      setError(result.error || 'Login failed')
    }
    
    setLoading(false)
  }
  
  return (
    <div className="min-h-screen bg-[#0c0914] flex items-center justify-center p-4 relative overflow-hidden">
      {/* Ambient glow */}
      <div className="ambient-glow w-[500px] h-[500px] bg-brand-700 -top-40 -right-20" />
      <div className="ambient-glow w-[400px] h-[400px] bg-indigo-800 bottom-0 -left-20" />
      
      <div className="max-w-md w-full relative z-10 animate-fade-in">
        <div className="text-center mb-8">
          <div className="flex justify-center mb-5">
            <div className="relative">
              <div className="absolute -inset-3 bg-brand-500/25 rounded-2xl blur-xl animate-glow-pulse" />
              <div className="relative flex items-center justify-center w-16 h-16 rounded-2xl bg-gradient-to-br from-brand-500 to-brand-700 shadow-glow-purple">
                <Shield className="w-8 h-8 text-white" />
              </div>
            </div>
          </div>
          <h1 className="text-3xl font-bold text-white mb-1.5">ALM-Guard</h1>
          <p className="text-gray-500 text-sm">Audio Language Model Guard System</p>
        </div>
        
        <div className="glass-card p-8">
          <h2 className="text-xl font-bold text-white mb-6">Sign In</h2>
          
          {error && (
            <div className="bg-rose-500/10 border border-rose-500/30 rounded-lg p-3 mb-5 flex items-start space-x-2.5">
              <AlertCircle className="w-5 h-5 text-rose-400 flex-shrink-0 mt-0.5" />
              <p className="text-rose-400 text-sm">{error}</p>
            </div>
          )}
          
          <form onSubmit={handleSubmit} className="space-y-5">
            <div>
              <label className="block text-sm font-medium text-gray-400 mb-2">
                Username
              </label>
              <input
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="glass-input"
                placeholder="Enter your username"
                required
                autoFocus
              />
            </div>
            
            <div>
              <label className="block text-sm font-medium text-gray-400 mb-2">
                Password
              </label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="glass-input"
                placeholder="Enter your password"
                required
              />
            </div>
            
            <button
              type="submit"
              disabled={loading}
              className="btn-primary w-full py-3"
            >
              <LogIn className="w-5 h-5" />
              <span>{loading ? 'Signing in...' : 'Sign In'}</span>
            </button>
          </form>
          
          <div className="mt-6 text-center">
            <p className="text-gray-500 text-sm">
              Don't have an account?{' '}
              <Link to="/register" className="text-brand-400 hover:text-brand-300 font-medium transition-colors">
                Register
              </Link>
            </p>
          </div>
          
          <div className="mt-6 pt-5 border-t border-white/[0.06]">
            <p className="text-xs text-gray-600 text-center">
              Default credentials: <span className="text-gray-400 font-mono">admin / admin123</span>
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}

export default Login
