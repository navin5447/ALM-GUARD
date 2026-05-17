"""
Real-time notification system for ALM-Guard
Manages in-app notifications via WebSocket and stores notification history
"""

from datetime import datetime
from typing import List, Dict, Optional
import json
from database import get_connection

# Active WebSocket connections
active_connections: Dict[str, List] = {}

def init_notifications_db():
    """Initialize notifications table"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            type TEXT NOT NULL,
            title TEXT NOT NULL,
            message TEXT NOT NULL,
            data TEXT,
            read INTEGER DEFAULT 0,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')
    
    conn.commit()
    conn.close()

def create_notification(
    user_id: Optional[int],
    notification_type: str,
    title: str,
    message: str,
    data: Optional[Dict] = None
) -> int:
    """
    Create a new notification
    
    Args:
        user_id: User ID (None for broadcast to all users)
        notification_type: Type of notification (threat, system, analysis, etc.)
        title: Notification title
        message: Notification message
        data: Additional data as dict
    
    Returns:
        Notification ID
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    data_json = json.dumps(data) if data else None
    timestamp = datetime.now().isoformat()
    
    if user_id is None:
        # Broadcast to all users
        cursor.execute('SELECT id FROM users')
        users = cursor.fetchall()
        
        notification_ids = []
        for user in users:
            cursor.execute('''
                INSERT INTO notifications (user_id, type, title, message, data, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (user[0], notification_type, title, message, data_json, timestamp))
            notification_ids.append(cursor.lastrowid)
        
        conn.commit()
        conn.close()
        return int(notification_ids[0]) if notification_ids else 0
    else:
        cursor.execute('''
            INSERT INTO notifications (user_id, type, title, message, data, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (user_id, notification_type, title, message, data_json, timestamp))
        
        notification_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return int(notification_id) if notification_id else 0

def get_user_notifications(user_id: int, unread_only: bool = False, limit: int = 50) -> List[Dict]:
    """Get notifications for a user"""
    conn = get_connection()
    cursor = conn.cursor()
    
    query = '''
        SELECT id, type, title, message, data, read, created_at
        FROM notifications
        WHERE user_id = ?
    '''
    
    if unread_only:
        query += ' AND read = 0'
    
    query += ' ORDER BY created_at DESC LIMIT ?'
    
    cursor.execute(query, (user_id, limit))
    rows = cursor.fetchall()
    conn.close()
    
    notifications = []
    for row in rows:
        notifications.append({
            'id': row[0],
            'type': row[1],
            'title': row[2],
            'message': row[3],
            'data': json.loads(row[4]) if row[4] else None,
            'read': bool(row[5]),
            'created_at': row[6]
        })
    
    return notifications

def mark_as_read(notification_id: int, user_id: int) -> bool:
    """Mark a notification as read"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        UPDATE notifications
        SET read = 1
        WHERE id = ? AND user_id = ?
    ''', (notification_id, user_id))
    
    success = cursor.rowcount > 0
    conn.commit()
    conn.close()
    
    return success

def mark_all_as_read(user_id: int) -> int:
    """Mark all notifications as read for a user"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        UPDATE notifications
        SET read = 1
        WHERE user_id = ? AND read = 0
    ''', (user_id,))
    
    count = cursor.rowcount
    conn.commit()
    conn.close()
    
    return count

def delete_notification(notification_id: int, user_id: int) -> bool:
    """Delete a notification"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        DELETE FROM notifications
        WHERE id = ? AND user_id = ?
    ''', (notification_id, user_id))
    
    success = cursor.rowcount > 0
    conn.commit()
    conn.close()
    
    return success

def get_unread_count(user_id: int) -> int:
    """Get count of unread notifications"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT COUNT(*) FROM notifications
        WHERE user_id = ? AND read = 0
    ''', (user_id,))
    
    count = cursor.fetchone()[0]
    conn.close()
    
    return count

def cleanup_old_notifications(days: int = 30):
    """Delete notifications older than specified days"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cutoff_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    cutoff_date = cutoff_date.replace(day=cutoff_date.day - days)
    cutoff_str = cutoff_date.isoformat()
    
    cursor.execute('''
        DELETE FROM notifications
        WHERE created_at < ? AND read = 1
    ''', (cutoff_str,))
    
    count = cursor.rowcount
    conn.commit()
    conn.close()
    
    return count

# WebSocket notification helpers
async def broadcast_notification(notification: Dict):
    """Broadcast notification to all connected WebSocket clients"""
    for user_connections in active_connections.values():
        for websocket in user_connections:
            try:
                await websocket.send_json({
                    'type': 'notification',
                    'data': notification
                })
            except:
                pass

async def send_user_notification(user_id: int, notification: Dict):
    """Send notification to specific user's WebSocket connections"""
    user_key = str(user_id)
    if user_key in active_connections:
        for websocket in active_connections[user_key]:
            try:
                await websocket.send_json({
                    'type': 'notification',
                    'data': notification
                })
            except:
                pass

# Initialize on import
init_notifications_db()
