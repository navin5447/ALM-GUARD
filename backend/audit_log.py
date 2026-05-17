"""
Audit logging system for ALM-Guard
Tracks all user activities and system events for compliance and security
"""

from datetime import datetime, timedelta
from typing import List, Dict, Optional
import json
from database import get_connection

def init_audit_db():
    """Initialize audit log table"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            username TEXT,
            action TEXT NOT NULL,
            resource TEXT,
            resource_id TEXT,
            details TEXT,
            ip_address TEXT,
            user_agent TEXT,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')
    
    # Create index for faster queries
    cursor.execute('''
        CREATE INDEX IF NOT EXISTS idx_audit_user_id ON audit_logs(user_id)
    ''')
    cursor.execute('''
        CREATE INDEX IF NOT EXISTS idx_audit_created_at ON audit_logs(created_at)
    ''')
    cursor.execute('''
        CREATE INDEX IF NOT EXISTS idx_audit_action ON audit_logs(action)
    ''')
    
    conn.commit()
    conn.close()

def log_action(
    action: str,
    user_id: Optional[int] = None,
    username: Optional[str] = None,
    resource: Optional[str] = None,
    resource_id: Optional[str] = None,
    details: Optional[Dict] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    status: str = 'success'
):
    """
    Log an action to the audit trail
    
    Args:
        action: Action performed (login, logout, create_user, analyze_audio, etc.)
        user_id: User ID who performed the action
        username: Username (for display purposes)
        resource: Resource type (user, analysis, settings, etc.)
        resource_id: ID of the resource affected
        details: Additional details as dict
        ip_address: Client IP address
        user_agent: Client user agent string
        status: Action status (success, failure, error)
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    details_json = json.dumps(details) if details else None
    timestamp = datetime.now().isoformat()
    
    cursor.execute('''
        INSERT INTO audit_logs (
            user_id, username, action, resource, resource_id,
            details, ip_address, user_agent, status, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        user_id, username, action, resource, resource_id,
        details_json, ip_address, user_agent, status, timestamp
    ))
    
    conn.commit()
    conn.close()

def get_audit_logs(
    user_id: Optional[int] = None,
    action: Optional[str] = None,
    resource: Optional[str] = None,
    status: Optional[str] = None,
    days: int = 30,
    limit: int = 100,
    offset: int = 0
) -> Dict:
    """
    Get audit logs with optional filters
    
    Returns:
        Dict with logs list and total count
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    # Build query
    query = 'SELECT * FROM audit_logs WHERE 1=1'
    params = []
    
    # Date filter
    cutoff_date = datetime.now() - timedelta(days=days)
    query += ' AND created_at >= ?'
    params.append(cutoff_date.isoformat())
    
    # Optional filters
    if user_id:
        query += ' AND user_id = ?'
        params.append(user_id)
    
    if action:
        query += ' AND action = ?'
        params.append(action)
    
    if resource:
        query += ' AND resource = ?'
        params.append(resource)
    
    if status:
        query += ' AND status = ?'
        params.append(status)
    
    # Get total count
    count_query = query.replace('SELECT *', 'SELECT COUNT(*)')
    cursor.execute(count_query, params)
    total = cursor.fetchone()[0]
    
    # Get paginated results
    query += ' ORDER BY created_at DESC LIMIT ? OFFSET ?'
    params.extend([limit, offset])
    
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    
    logs = []
    for row in rows:
        logs.append({
            'id': row[0],
            'user_id': row[1],
            'username': row[2],
            'action': row[3],
            'resource': row[4],
            'resource_id': row[5],
            'details': json.loads(row[6]) if row[6] else None,
            'ip_address': row[7],
            'user_agent': row[8],
            'status': row[9],
            'created_at': row[10]
        })
    
    return {
        'logs': logs,
        'total': total,
        'limit': limit,
        'offset': offset
    }

def get_user_activity_summary(user_id: int, days: int = 30) -> Dict:
    """Get summary of user activity"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cutoff_date = datetime.now() - timedelta(days=days)
    
    # Total actions
    cursor.execute('''
        SELECT COUNT(*) FROM audit_logs
        WHERE user_id = ? AND created_at >= ?
    ''', (user_id, cutoff_date.isoformat()))
    total_actions = cursor.fetchone()[0]
    
    # Actions by type
    cursor.execute('''
        SELECT action, COUNT(*) as count
        FROM audit_logs
        WHERE user_id = ? AND created_at >= ?
        GROUP BY action
        ORDER BY count DESC
        LIMIT 10
    ''', (user_id, cutoff_date.isoformat()))
    actions_breakdown = [{'action': row[0], 'count': row[1]} for row in cursor.fetchall()]
    
    # Failed actions
    cursor.execute('''
        SELECT COUNT(*) FROM audit_logs
        WHERE user_id = ? AND created_at >= ? AND status != 'success'
    ''', (user_id, cutoff_date.isoformat()))
    failed_actions = cursor.fetchone()[0]
    
    # Last activity
    cursor.execute('''
        SELECT action, created_at FROM audit_logs
        WHERE user_id = ?
        ORDER BY created_at DESC
        LIMIT 1
    ''', (user_id,))
    last_activity = cursor.fetchone()
    
    conn.close()
    
    return {
        'user_id': user_id,
        'total_actions': total_actions,
        'failed_actions': failed_actions,
        'actions_breakdown': actions_breakdown,
        'last_activity': {
            'action': last_activity[0],
            'timestamp': last_activity[1]
        } if last_activity else None
    }

def get_system_activity_stats(days: int = 7) -> Dict:
    """Get overall system activity statistics"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cutoff_date = datetime.now() - timedelta(days=days)
    
    # Total actions
    cursor.execute('''
        SELECT COUNT(*) FROM audit_logs
        WHERE created_at >= ?
    ''', (cutoff_date.isoformat(),))
    total_actions = cursor.fetchone()[0]
    
    # Unique users
    cursor.execute('''
        SELECT COUNT(DISTINCT user_id) FROM audit_logs
        WHERE created_at >= ?
    ''', (cutoff_date.isoformat(),))
    unique_users = cursor.fetchone()[0]
    
    # Actions by day
    cursor.execute('''
        SELECT DATE(created_at) as date, COUNT(*) as count
        FROM audit_logs
        WHERE created_at >= ?
        GROUP BY date
        ORDER BY date DESC
    ''', (cutoff_date.isoformat(),))
    daily_activity = [{'date': row[0], 'count': row[1]} for row in cursor.fetchall()]
    
    # Most active users
    cursor.execute('''
        SELECT username, COUNT(*) as count
        FROM audit_logs
        WHERE created_at >= ?
        GROUP BY username
        ORDER BY count DESC
        LIMIT 10
    ''', (cutoff_date.isoformat(),))
    most_active_users = [{'username': row[0], 'actions': row[1]} for row in cursor.fetchall()]
    
    # Failed actions
    cursor.execute('''
        SELECT COUNT(*) FROM audit_logs
        WHERE created_at >= ? AND status != 'success'
    ''', (cutoff_date.isoformat(),))
    failed_actions = cursor.fetchone()[0]
    
    conn.close()
    
    return {
        'period_days': days,
        'total_actions': total_actions,
        'unique_users': unique_users,
        'failed_actions': failed_actions,
        'daily_activity': daily_activity,
        'most_active_users': most_active_users
    }

def cleanup_old_logs(days: int = 90):
    """Delete audit logs older than specified days"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cutoff_date = datetime.now() - timedelta(days=days)
    
    cursor.execute('''
        DELETE FROM audit_logs
        WHERE created_at < ?
    ''', (cutoff_date.isoformat(),))
    
    count = cursor.rowcount
    conn.commit()
    conn.close()
    
    return count

# Initialize on import
init_audit_db()
