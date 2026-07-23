import React from 'react'
import { Link, useLocation } from 'react-router-dom'
import { LayoutDashboard, Radio, Clock, Settings, Activity, Shield } from 'lucide-react'

const Sidebar = () => {
  const location = useLocation()
  
  const menuItems = [
    { path: '/', icon: LayoutDashboard, label: 'Dashboard' },
    { path: '/live', icon: Radio, label: 'Live Monitor' },
    { path: '/history', icon: Clock, label: 'History' },
    { path: '/health', icon: Activity, label: 'System Health' },
    { path: '/settings', icon: Settings, label: 'Settings' }
  ]
  
  return (
    <aside className="glass-sidebar w-64 pt-[60px]">
      <nav className="p-4 mt-2">
        <p className="text-[10px] uppercase tracking-[0.15em] text-gray-500 font-semibold px-4 mb-3">Navigation</p>
        <ul className="space-y-1">
          {menuItems.map((item) => {
            const Icon = item.icon
            const isActive = location.pathname === item.path
            
            return (
              <li key={item.path}>
                <Link
                  to={item.path}
                  className={`group flex items-center space-x-3 px-4 py-2.5 rounded-lg transition-all duration-200 cursor-pointer ${
                    isActive
                      ? 'bg-brand-600/15 text-brand-300 border border-brand-500/20 shadow-glow-purple/10'
                      : 'text-gray-400 hover:bg-white/[0.04] hover:text-white border border-transparent'
                  }`}
                >
                  <div className={`flex items-center justify-center w-8 h-8 rounded-lg transition-all duration-200 ${
                    isActive
                      ? 'bg-brand-600/20'
                      : 'bg-white/[0.04] group-hover:bg-white/[0.08]'
                  }`}>
                    <Icon className={`w-4 h-4 ${isActive ? 'text-brand-400' : ''}`} />
                  </div>
                  <span className="font-medium text-sm">{item.label}</span>
                  {isActive && (
                    <div className="ml-auto w-1.5 h-1.5 rounded-full bg-brand-400" />
                  )}
                </Link>
              </li>
            )
          })}
        </ul>
      </nav>
      
      {/* Bottom branding */}
      <div className="absolute bottom-0 left-0 right-0 p-4 border-t border-white/[0.04]">
        <div className="flex items-center space-x-2 px-2">
          <Shield className="w-4 h-4 text-brand-500/50" />
          <span className="text-[10px] text-gray-600 font-medium tracking-wide">ALM-GUARD v1.0</span>
        </div>
      </div>
    </aside>
  )
}

export default Sidebar
