"""
Database module for ALM-Guard
Stores analysis results using SQLite
"""

import sqlite3
import json
from datetime import datetime
from typing import List, Dict, Optional
import logging
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DB_PATH = "alm_guard.db"


def get_connection():
    """Get database connection"""
    return sqlite3.connect(DB_PATH, check_same_thread=False)


def init_db():
    """Initialize database with required tables"""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        # Create analyses table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                filename TEXT NOT NULL,
                transcript TEXT,
                threat_score REAL,
                risk_level TEXT,
                sounds TEXT,
                metadata TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
        logger.info("Database initialized successfully")
        
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise


def save_analysis(
    filename: str,
    transcript: str,
    threat_score: float,
    risk_level: str,
    sounds: List[Dict],
    metadata: Dict
) -> int:
    """
    Save analysis result to database
    
    Returns:
        Analysis ID
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO analyses (timestamp, filename, transcript, threat_score, risk_level, sounds, metadata)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            datetime.utcnow().isoformat(),
            filename,
            transcript,
            threat_score,
            risk_level,
            json.dumps(sounds),
            json.dumps(metadata)
        ))
        
        analysis_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        if analysis_id is None:
            raise ValueError("Failed to get analysis ID from database")
        
        logger.info(f"Saved analysis {analysis_id} for file: {filename}")
        return analysis_id
        
    except Exception as e:
        logger.error(f"Failed to save analysis: {e}")
        raise


def get_all_analyses(limit: int = 100, offset: int = 0) -> List[Dict]:
    """
    Get all analyses from database
    
    Args:
        limit: Maximum number of results
        offset: Offset for pagination
        
    Returns:
        List of analysis dictionaries
    """
    try:
        conn = get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM analyses 
            ORDER BY created_at DESC 
            LIMIT ? OFFSET ?
        ''', (limit, offset))
        
        rows = cursor.fetchall()
        conn.close()
        
        analyses = []
        for row in rows:
            analyses.append({
                "id": row["id"],
                "timestamp": row["timestamp"],
                "filename": row["filename"],
                "transcript": row["transcript"],
                "threat_score": row["threat_score"],
                "risk_level": row["risk_level"],
                "sounds": json.loads(row["sounds"]) if row["sounds"] else [],
                "metadata": json.loads(row["metadata"]) if row["metadata"] else {},
                "created_at": row["created_at"]
            })
        
        return analyses
        
    except Exception as e:
        logger.error(f"Failed to fetch analyses: {e}")
        return []


def get_analysis_by_id(analysis_id: int) -> Optional[Dict]:
    """Get single analysis by ID"""
    try:
        conn = get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM analyses WHERE id = ?', (analysis_id,))
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return {
                "id": row["id"],
                "timestamp": row["timestamp"],
                "filename": row["filename"],
                "transcript": row["transcript"],
                "threat_score": row["threat_score"],
                "risk_level": row["risk_level"],
                "sounds": json.loads(row["sounds"]) if row["sounds"] else [],
                "metadata": json.loads(row["metadata"]) if row["metadata"] else {},
                "created_at": row["created_at"]
            }
        return None
        
    except Exception as e:
        logger.error(f"Failed to fetch analysis {analysis_id}: {e}")
        return None


def get_statistics() -> Dict:
    """Get overall statistics"""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT COUNT(*) FROM analyses')
        total = cursor.fetchone()[0]
        
        cursor.execute('SELECT AVG(threat_score) FROM analyses')
        avg_threat = cursor.fetchone()[0] or 0
        
        cursor.execute('SELECT COUNT(*) FROM analyses WHERE risk_level IN ("HIGH", "CRITICAL")')
        high_threats = cursor.fetchone()[0]
        
        conn.close()
        
        return {
            "total_analyses": total,
            "avg_threat_score": round(avg_threat, 3),
            "high_threat_count": high_threats
        }
        
    except Exception as e:
        logger.error(f"Failed to get statistics: {e}")
        return {
            "total_analyses": 0,
            "avg_threat_score": 0,
            "high_threat_count": 0
        }


def delete_analysis(analysis_id: int) -> bool:
    """Delete analysis by ID"""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM analyses WHERE id = ?', (analysis_id,))
        conn.commit()
        deleted = cursor.rowcount > 0
        conn.close()
        return deleted
    except Exception as e:
        logger.error(f"Failed to delete analysis {analysis_id}: {e}")
        return False
