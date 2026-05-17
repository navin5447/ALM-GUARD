"""
System health monitoring for ALM-Guard
Tracks system performance, resource usage, and service status
"""

import psutil
import os
import time
from datetime import datetime, timedelta
from typing import Dict, List
import platform
from database import get_connection

# Track system start time
START_TIME = time.time()

def get_system_info() -> Dict:
    """Get basic system information"""
    return {
        "platform": platform.system(),
        "platform_version": platform.version(),
        "architecture": platform.machine(),
        "processor": platform.processor(),
        "python_version": platform.python_version(),
        "hostname": platform.node()
    }

def get_cpu_usage() -> Dict:
    """Get CPU usage statistics"""
    cpu_percent = psutil.cpu_percent(interval=1, percpu=True)
    
    return {
        "overall": psutil.cpu_percent(interval=0.1),
        "per_core": cpu_percent,
        "core_count": psutil.cpu_count(logical=False),
        "thread_count": psutil.cpu_count(logical=True),
        "load_average": psutil.getloadavg() if hasattr(psutil, 'getloadavg') else None
    }

def get_memory_usage() -> Dict:
    """Get memory usage statistics"""
    memory = psutil.virtual_memory()
    swap = psutil.swap_memory()
    
    return {
        "total": memory.total,
        "available": memory.available,
        "used": memory.used,
        "percent": memory.percent,
        "swap_total": swap.total,
        "swap_used": swap.used,
        "swap_percent": swap.percent
    }

def get_disk_usage() -> Dict:
    """Get disk usage statistics"""
    disk = psutil.disk_usage('/')
    
    io_counters = psutil.disk_io_counters()
    
    return {
        "total": disk.total,
        "used": disk.used,
        "free": disk.free,
        "percent": disk.percent,
        "read_bytes": io_counters.read_bytes if io_counters else 0,
        "write_bytes": io_counters.write_bytes if io_counters else 0,
        "read_count": io_counters.read_count if io_counters else 0,
        "write_count": io_counters.write_count if io_counters else 0
    }

def get_network_stats() -> Dict:
    """Get network statistics"""
    net_io = psutil.net_io_counters()
    
    return {
        "bytes_sent": net_io.bytes_sent,
        "bytes_recv": net_io.bytes_recv,
        "packets_sent": net_io.packets_sent,
        "packets_recv": net_io.packets_recv,
        "errors_in": net_io.errin,
        "errors_out": net_io.errout,
        "drops_in": net_io.dropin,
        "drops_out": net_io.dropout
    }

def get_process_info() -> Dict:
    """Get current process information"""
    process = psutil.Process()
    
    with process.oneshot():
        return {
            "pid": process.pid,
            "cpu_percent": process.cpu_percent(interval=0.1),
            "memory_percent": process.memory_percent(),
            "memory_info": process.memory_info()._asdict(),
            "threads": process.num_threads(),
            "open_files": len(process.open_files()),
            "connections": len(process.connections()),
            "create_time": process.create_time(),
            "status": process.status()
        }

def get_database_stats() -> Dict:
    """Get database statistics"""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        # Get table sizes
        cursor.execute('''
            SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'
        ''')
        tables = cursor.fetchall()
        
        table_stats = {}
        total_records = 0
        
        for table in tables:
            table_name = table[0]
            cursor.execute(f'SELECT COUNT(*) FROM {table_name}')
            count = cursor.fetchone()[0]
            table_stats[table_name] = count
            total_records += count
        
        # Get database file size
        db_path = 'audio_analysis.db'
        db_size = os.path.getsize(db_path) if os.path.exists(db_path) else 0
        
        conn.close()
        
        return {
            "tables": table_stats,
            "total_records": total_records,
            "size_bytes": db_size,
            "size_mb": round(db_size / (1024 * 1024), 2)
        }
    except Exception as e:
        return {"error": str(e)}

def get_uptime() -> Dict:
    """Get system uptime"""
    uptime_seconds = time.time() - START_TIME
    
    days = int(uptime_seconds // 86400)
    hours = int((uptime_seconds % 86400) // 3600)
    minutes = int((uptime_seconds % 3600) // 60)
    seconds = int(uptime_seconds % 60)
    
    return {
        "total_seconds": uptime_seconds,
        "formatted": f"{days}d {hours}h {minutes}m {seconds}s",
        "days": days,
        "hours": hours,
        "minutes": minutes,
        "seconds": seconds
    }

def get_service_status() -> Dict:
    """Get status of key services"""
    services = {
        "api": "healthy",
        "database": "unknown",
        "whisper_engine": "unknown",
        "sound_detector": "unknown"
    }
    
    # Check database
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT 1')
        cursor.fetchone()
        conn.close()
        services["database"] = "healthy"
    except:
        services["database"] = "unhealthy"
    
    return services

def get_health_summary() -> Dict:
    """Get comprehensive health summary"""
    cpu = get_cpu_usage()
    memory = get_memory_usage()
    disk = get_disk_usage()
    
    # Determine overall health status
    issues = []
    
    if cpu["overall"] > 80:
        issues.append("High CPU usage")
    
    if memory["percent"] > 85:
        issues.append("High memory usage")
    
    if disk["percent"] > 90:
        issues.append("Low disk space")
    
    status = "healthy" if len(issues) == 0 else "degraded" if len(issues) < 3 else "unhealthy"
    
    return {
        "status": status,
        "timestamp": datetime.now().isoformat(),
        "uptime": get_uptime(),
        "issues": issues,
        "cpu_usage": cpu["overall"],
        "memory_usage": memory["percent"],
        "disk_usage": disk["percent"],
        "services": get_service_status()
    }

def get_performance_metrics(hours: int = 24) -> Dict:
    """Get performance metrics over time"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cutoff = datetime.now() - timedelta(hours=hours)
    
    # Average processing time (if we had this data)
    # For now, return basic metrics
    cursor.execute('''
        SELECT 
            COUNT(*) as total_analyses,
            AVG(threat_score) as avg_threat,
            COUNT(CASE WHEN risk_level IN ('HIGH', 'CRITICAL') THEN 1 END) as high_threats
        FROM analyses
        WHERE created_at >= ?
    ''', (cutoff.isoformat(),))
    
    row = cursor.fetchone()
    conn.close()
    
    return {
        "period_hours": hours,
        "total_analyses": row[0] if row else 0,
        "avg_threat_score": row[1] if row and row[1] else 0,
        "high_threats": row[2] if row else 0,
        "analyses_per_hour": round(row[0] / hours, 2) if row and row[0] else 0
    }

def get_alerts() -> List[Dict]:
    """Get current system alerts"""
    alerts = []
    
    cpu = get_cpu_usage()
    memory = get_memory_usage()
    disk = get_disk_usage()
    
    if cpu["overall"] > 80:
        alerts.append({
            "severity": "warning" if cpu["overall"] < 90 else "critical",
            "component": "cpu",
            "message": f"High CPU usage: {cpu['overall']}%",
            "value": cpu["overall"]
        })
    
    if memory["percent"] > 85:
        alerts.append({
            "severity": "warning" if memory["percent"] < 95 else "critical",
            "component": "memory",
            "message": f"High memory usage: {memory['percent']}%",
            "value": memory["percent"]
        })
    
    if disk["percent"] > 90:
        alerts.append({
            "severity": "warning" if disk["percent"] < 95 else "critical",
            "component": "disk",
            "message": f"Low disk space: {disk['percent']}% used",
            "value": disk["percent"]
        })
    
    return alerts

def format_bytes(bytes_value: int) -> str:
    """Format bytes to human readable string"""
    float_value = float(bytes_value)
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if float_value < 1024.0:
            return f"{float_value:.2f} {unit}"
        float_value /= 1024.0
    return f"{float_value:.2f} PB"
