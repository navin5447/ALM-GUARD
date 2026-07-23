import { useState, useEffect, useRef } from 'react'
import { wsUrl } from '../utils/network'

const useWebSocket = (url, onMessage) => {
  const [connected, setConnected] = useState(false)
  const ws = useRef(null)
  
  // Create a ref for onMessage to avoid re-triggering connection setup on callback changes
  const onMessageRef = useRef(onMessage)
  useEffect(() => {
    onMessageRef.current = onMessage
  }, [onMessage])
  
  useEffect(() => {
    const connect = () => {
      try {
        ws.current = new WebSocket(wsUrl(url))
        
        ws.current.onopen = () => {
          console.log('WebSocket connected')
          setConnected(true)
        }
        
        ws.current.onclose = () => {
          console.log('WebSocket disconnected')
          setConnected(false)
          
          // Reconnect after 3 seconds
          setTimeout(connect, 3000)
        }
        
        ws.current.onerror = (error) => {
          console.error('WebSocket error:', error)
        }
        
        ws.current.onmessage = (event) => {
          try {
            const data = JSON.parse(event.data)
            console.log('WebSocket message:', data)
            if (onMessageRef.current) {
              onMessageRef.current(data)
            }
          } catch (error) {
            console.error('Failed to parse message:', error)
          }
        }
      } catch (error) {
        console.error('Failed to create WebSocket:', error)
      }
    }
    
    connect()
    
    return () => {
      if (ws.current) {
        ws.current.close()
      }
    }
  }, [url])
  
  const sendMessage = (message) => {
    if (ws.current && ws.current.readyState === WebSocket.OPEN) {
      ws.current.send(JSON.stringify(message))
    }
  }
  
  return { connected, sendMessage }
}

export default useWebSocket
