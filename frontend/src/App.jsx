import React from 'react'
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider, useAuth } from './contexts/AuthContext'
import Navbar from './components/Navbar'
import Sidebar from './components/Sidebar'
import Dashboard from './pages/Dashboard'
import LiveMonitor from './pages/LiveMonitor'
import History from './pages/History'
import Settings from './pages/Settings'
import SystemHealth from './pages/SystemHealth'
import Login from './pages/Login'
import Register from './pages/Register'

// Protected Route wrapper
const ProtectedRoute = ({ children }) => {
  const { user, loading } = useAuth()
  
  if (loading) {
    return (
      <div className="min-h-screen bg-[#0c0914] flex items-center justify-center">
        <div className="flex flex-col items-center space-y-4 animate-fade-in">
          <div className="relative">
            <div className="absolute -inset-2 bg-brand-500/20 rounded-full blur-xl animate-glow-pulse" />
            <div className="relative w-12 h-12 rounded-full bg-gradient-to-br from-brand-500 to-brand-700 flex items-center justify-center">
              <svg className="w-6 h-6 text-white animate-spin" viewBox="0 0 24 24" fill="none">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
              </svg>
            </div>
          </div>
          <p className="text-gray-400 text-sm font-medium">Loading ALM-Guard...</p>
        </div>
      </div>
    )
  }
  
  if (!user) {
    return <Navigate to="/login" replace />
  }
  
  return children
}

// Main App Layout
const AppLayout = () => {
  return (
    <div className="min-h-screen bg-[#0c0914] text-gray-200">
      {/* Ambient background glow orbs */}
      <div className="ambient-glow w-[600px] h-[600px] bg-brand-700 -top-60 -left-40" />
      <div className="ambient-glow w-[500px] h-[500px] bg-indigo-700 top-1/2 -right-40" />
      <div className="ambient-glow w-[400px] h-[400px] bg-purple-900 bottom-0 left-1/3" />

      <Navbar />
      <div className="flex">
        <Sidebar />
        <main className="flex-1 p-6 ml-64 min-h-[calc(100vh-60px)] animate-fade-in">
          <Routes>
            <Route path="/" element={<ProtectedRoute><Dashboard /></ProtectedRoute>} />
            <Route path="/live" element={<ProtectedRoute><LiveMonitor /></ProtectedRoute>} />
            <Route path="/history" element={<ProtectedRoute><History /></ProtectedRoute>} />
            <Route path="/settings" element={<ProtectedRoute><Settings /></ProtectedRoute>} />
            <Route path="/health" element={<ProtectedRoute><SystemHealth /></ProtectedRoute>} />
          </Routes>
        </main>
      </div>
    </div>
  )
}

function App() {
  return (
    <AuthProvider>
      <Router>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route path="/*" element={<AppLayout />} />
        </Routes>
      </Router>
    </AuthProvider>
  )
}

export default App
