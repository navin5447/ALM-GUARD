"""
Analytics module for ALM-Guard
Provides advanced analytics and statistics
"""

import sqlite3
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from collections import defaultdict
import json

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DB_PATH = "alm_guard.db"


def get_connection():
    """Get database connection"""
    return sqlite3.connect(DB_PATH, check_same_thread=False)


def get_analytics_overview(days: int = 30) -> Dict:
    """
    Get comprehensive analytics overview
    
    Args:
        days: Number of days to analyze
        
    Returns:
        Analytics data dictionary
    """
    try:
        conn = get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Date range
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days)
        
        # Total analyses in period
        cursor.execute('''
            SELECT COUNT(*) as total
            FROM analyses
            WHERE created_at >= ?
        ''', (start_date.isoformat(),))
        total_analyses = cursor.fetchone()['total']
        
        # Threat distribution
        cursor.execute('''
            SELECT risk_level, COUNT(*) as count
            FROM analyses
            WHERE created_at >= ?
            GROUP BY risk_level
        ''', (start_date.isoformat(),))
        
        threat_distribution = {}
        for row in cursor.fetchall():
            threat_distribution[row['risk_level']] = row['count']
        
        # Average threat score
        cursor.execute('''
            SELECT AVG(threat_score) as avg_score, 
                   MIN(threat_score) as min_score,
                   MAX(threat_score) as max_score
            FROM analyses
            WHERE created_at >= ?
        ''', (start_date.isoformat(),))
        
        score_stats = cursor.fetchone()
        
        # Daily statistics
        cursor.execute('''
            SELECT DATE(created_at) as date, 
                   COUNT(*) as count,
                   AVG(threat_score) as avg_threat
            FROM analyses
            WHERE created_at >= ?
            GROUP BY DATE(created_at)
            ORDER BY date
        ''', (start_date.isoformat(),))
        
        daily_stats = [dict(row) for row in cursor.fetchall()]
        
        # Hourly distribution
        cursor.execute('''
            SELECT strftime('%H', created_at) as hour,
                   COUNT(*) as count
            FROM analyses
            WHERE created_at >= ?
            GROUP BY hour
            ORDER BY hour
        ''', (start_date.isoformat(),))
        
        hourly_distribution = [dict(row) for row in cursor.fetchall()]
        
        conn.close()
        
        return {
            "period_days": days,
            "total_analyses": total_analyses,
            "threat_distribution": threat_distribution,
            "threat_scores": {
                "average": round(score_stats['avg_score'] or 0, 4),
                "minimum": round(score_stats['min_score'] or 0, 4),
                "maximum": round(score_stats['max_score'] or 0, 4)
            },
            "daily_stats": daily_stats,
            "hourly_distribution": hourly_distribution
        }
        
    except Exception as e:
        logger.error(f"Failed to get analytics overview: {e}")
        return {}


def get_threat_timeline(days: int = 7) -> List[Dict]:
    """
    Get threat level timeline
    
    Args:
        days: Number of days
        
    Returns:
        List of timeline data points
    """
    try:
        conn = get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        start_date = datetime.utcnow() - timedelta(days=days)
        
        cursor.execute('''
            SELECT 
                datetime(created_at) as timestamp,
                threat_score,
                risk_level,
                filename
            FROM analyses
            WHERE created_at >= ?
            ORDER BY created_at
        ''', (start_date.isoformat(),))
        
        timeline = [dict(row) for row in cursor.fetchall()]
        conn.close()
        
        return timeline
        
    except Exception as e:
        logger.error(f"Failed to get threat timeline: {e}")
        return []


def get_sound_event_statistics(days: int = 30) -> Dict:
    """
    Get statistics on detected sound events
    
    Args:
        days: Number of days to analyze
        
    Returns:
        Sound event statistics
    """
    try:
        conn = get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        start_date = datetime.utcnow() - timedelta(days=days)
        
        cursor.execute('''
            SELECT sounds
            FROM analyses
            WHERE created_at >= ? AND sounds IS NOT NULL
        ''', (start_date.isoformat(),))
        
        sound_counter = defaultdict(int)
        sound_confidence = defaultdict(list)
        
        for row in cursor.fetchall():
            try:
                sounds = json.loads(row['sounds'])
                for sound in sounds:
                    label = sound.get('label', 'Unknown')
                    confidence = sound.get('confidence', 0)
                    sound_counter[label] += 1
                    sound_confidence[label].append(confidence)
            except:
                continue
        
        # Calculate average confidence
        sound_stats = []
        for label, count in sound_counter.items():
            avg_confidence = sum(sound_confidence[label]) / len(sound_confidence[label])
            sound_stats.append({
                "label": label,
                "count": count,
                "avg_confidence": round(avg_confidence, 4)
            })
        
        # Sort by count
        sound_stats.sort(key=lambda x: x['count'], reverse=True)
        
        conn.close()
        
        return {
            "period_days": days,
            "unique_sounds": len(sound_stats),
            "top_sounds": sound_stats[:20]
        }
        
    except Exception as e:
        logger.error(f"Failed to get sound statistics: {e}")
        return {}


def get_threat_patterns() -> Dict:
    """
    Analyze threat patterns and correlations
    
    Returns:
        Threat pattern analysis
    """
    try:
        conn = get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # High threat sound correlations
        cursor.execute('''
            SELECT sounds, transcript
            FROM analyses
            WHERE risk_level IN ('HIGH', 'CRITICAL')
            AND sounds IS NOT NULL
            LIMIT 100
        ''')
        
        high_threat_sounds = defaultdict(int)
        keywords_in_threats = defaultdict(int)
        
        for row in cursor.fetchall():
            try:
                sounds = json.loads(row['sounds'])
                transcript = row['transcript'] or ""
                
                for sound in sounds[:3]:  # Top 3 sounds
                    label = sound.get('label', '')
                    high_threat_sounds[label] += 1
                
                # Extract keywords from transcript
                words = transcript.lower().split()
                threat_keywords = ['help', 'emergency', 'fire', 'danger', 'alarm', 'police']
                for keyword in threat_keywords:
                    if keyword in words:
                        keywords_in_threats[keyword] += 1
                        
            except:
                continue
        
        conn.close()
        
        return {
            "common_high_threat_sounds": [
                {"label": k, "occurrences": v} 
                for k, v in sorted(high_threat_sounds.items(), key=lambda x: x[1], reverse=True)[:10]
            ],
            "threat_keywords": [
                {"keyword": k, "occurrences": v}
                for k, v in sorted(keywords_in_threats.items(), key=lambda x: x[1], reverse=True)
            ]
        }
        
    except Exception as e:
        logger.error(f"Failed to analyze threat patterns: {e}")
        return {}


def get_performance_metrics() -> Dict:
    """
    Get system performance metrics
    
    Returns:
        Performance metrics
    """
    try:
        conn = get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Recent processing times (if available in metadata)
        cursor.execute('''
            SELECT metadata
            FROM analyses
            ORDER BY created_at DESC
            LIMIT 100
        ''')
        
        processing_times = []
        for row in cursor.fetchall():
            try:
                metadata = json.loads(row['metadata'])
                if 'processing_time' in metadata:
                    processing_times.append(metadata['processing_time'])
            except:
                continue
        
        # Database size
        cursor.execute("SELECT page_count * page_size as size FROM pragma_page_count(), pragma_page_size()")
        db_size = cursor.fetchone()['size']
        
        # Total analyses
        cursor.execute("SELECT COUNT(*) as total FROM analyses")
        total_analyses = cursor.fetchone()['total']
        
        conn.close()
        
        metrics = {
            "total_analyses": total_analyses,
            "database_size_mb": round(db_size / (1024 * 1024), 2)
        }
        
        if processing_times:
            metrics["avg_processing_time"] = round(sum(processing_times) / len(processing_times), 2)
        
        return metrics
        
    except Exception as e:
        logger.error(f"Failed to get performance metrics: {e}")
        return {}


def get_comparative_analysis(start_period: int = 30, compare_period: int = 30) -> Dict:
    """
    Compare two time periods
    
    Args:
        start_period: Days for current period
        compare_period: Days for comparison period
        
    Returns:
        Comparative analysis
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        # Current period
        current_start = datetime.utcnow() - timedelta(days=start_period)
        
        cursor.execute('''
            SELECT COUNT(*) as count, AVG(threat_score) as avg_threat
            FROM analyses
            WHERE created_at >= ?
        ''', (current_start.isoformat(),))
        
        current = cursor.fetchone()
        
        # Previous period
        previous_start = current_start - timedelta(days=compare_period)
        previous_end = current_start
        
        cursor.execute('''
            SELECT COUNT(*) as count, AVG(threat_score) as avg_threat
            FROM analyses
            WHERE created_at >= ? AND created_at < ?
        ''', (previous_start.isoformat(), previous_end.isoformat()))
        
        previous = cursor.fetchone()
        
        conn.close()
        
        # Calculate changes
        count_change = ((current[0] - previous[0]) / previous[0] * 100) if previous[0] > 0 else 0
        threat_change = ((current[1] - previous[1]) / previous[1] * 100) if previous[1] and previous[1] > 0 else 0
        
        return {
            "current_period": {
                "days": start_period,
                "analyses": current[0],
                "avg_threat": round(current[1] or 0, 4)
            },
            "previous_period": {
                "days": compare_period,
                "analyses": previous[0],
                "avg_threat": round(previous[1] or 0, 4)
            },
            "changes": {
                "analyses_change_percent": round(count_change, 2),
                "threat_change_percent": round(threat_change, 2)
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to get comparative analysis: {e}")
        return {}
