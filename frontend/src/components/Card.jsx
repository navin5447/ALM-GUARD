import React from 'react'

const Card = ({ children, className = '', title, icon: Icon }) => {
  return (
    <div className={`glass-card p-6 ${className}`}>
      {(title || Icon) && (
        <div className="flex items-center space-x-2.5 mb-4">
          {Icon && (
            <div className="flex items-center justify-center w-8 h-8 rounded-lg bg-brand-600/15">
              <Icon className="w-4.5 h-4.5 text-brand-400" />
            </div>
          )}
          {title && <h3 className="text-base font-semibold text-white">{title}</h3>}
        </div>
      )}
      {children}
    </div>
  )
}

export default Card
