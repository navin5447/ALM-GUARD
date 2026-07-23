"""
Authentication and User Management
JWT-based authentication with role-based access control
"""

import os
import sqlite3
import hashlib
import secrets
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, List
import jwt
from jwt.exceptions import ExpiredSignatureError, InvalidTokenError
import bcrypt

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DB_PATH = "alm_guard.db"

# Load SECRET_KEY from environment variable with secure fallback
SECRET_KEY = os.getenv("SECRET_KEY", "alm-guard-secret-key-2026-production-change-this-in-real-deployment")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 24 hours


def get_connection():
    """Get database connection"""
    return sqlite3.connect(DB_PATH, check_same_thread=False)


def init_auth_db():
    """Initialize authentication tables"""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        # Create users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT DEFAULT 'operator',
                is_active INTEGER DEFAULT 1,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                last_login TEXT
            )
        ''')
        
        # Create sessions table for token tracking
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                token TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                expires_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        conn.commit()
        
        # Create default admin user if no users exist
        cursor.execute('SELECT COUNT(*) FROM users')
        if cursor.fetchone()[0] == 0:
            create_user(
                username="admin",
                email="admin@almguard.local",
                password="admin123",
                role="admin"
            )
            logger.info("Default admin user created (username: admin, password: admin123)")
        
        conn.close()
        logger.info("Authentication database initialized")
        
    except Exception as e:
        logger.error(f"Failed to initialize auth database: {e}")
        raise


def hash_password(password: str) -> str:
    """Hash password using bcrypt"""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')


def verify_password(password: str, password_hash: str) -> bool:
    """Verify password against hash (supports bcrypt and fallback to legacy SHA-256)"""
    try:
        if password_hash.startswith('$2b$') or password_hash.startswith('$2a$'):
            return bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))
    except Exception:
        pass
    # Fallback for legacy SHA-256 hashes
    return hashlib.sha256(password.encode('utf-8')).hexdigest() == password_hash


def create_user(username: str, email: str, password: str, role: str = "operator") -> Optional[int]:
    """
    Create new user
    
    Args:
        username: Unique username
        email: User email
        password: Plain text password (will be hashed)
        role: User role (admin, operator, viewer)
        
    Returns:
        User ID or None if failed
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        password_hash = hash_password(password)
        
        cursor.execute('''
            INSERT INTO users (username, email, password_hash, role)
            VALUES (?, ?, ?, ?)
        ''', (username, email, password_hash, role))
        
        user_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        logger.info(f"User created: {username} (ID: {user_id}, Role: {role})")
        return user_id
        
    except sqlite3.IntegrityError as e:
        logger.error(f"User creation failed (duplicate): {e}")
        return None
    except Exception as e:
        logger.error(f"User creation failed: {e}")
        return None


def authenticate_user(username: str, password: str) -> Optional[Dict]:
    """
    Authenticate user and return user data
    
    Args:
        username: Username or email
        password: Plain text password
        
    Returns:
        User dict or None if authentication failed
    """
    try:
        conn = get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Check by username or email
        cursor.execute('''
            SELECT * FROM users 
            WHERE (username = ? OR email = ?) AND is_active = 1
        ''', (username, username))
        
        user = cursor.fetchone()
        
        if not user:
            logger.warning(f"Authentication failed: User not found - {username}")
            return None
        
        if not verify_password(password, user['password_hash']):
            logger.warning(f"Authentication failed: Invalid password - {username}")
            return None
        
        # Update last login
        cursor.execute('''
            UPDATE users SET last_login = ? WHERE id = ?
        ''', (datetime.utcnow().isoformat(), user['id']))
        conn.commit()
        
        conn.close()
        
        logger.info(f"User authenticated: {username}")
        
        return {
            "id": user["id"],
            "username": user["username"],
            "email": user["email"],
            "role": user["role"],
            "created_at": user["created_at"],
            "last_login": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Authentication error: {e}")
        return None


def create_access_token(user_data: Dict) -> str:
    """
    Create JWT access token
    
    Args:
        user_data: User information
        
    Returns:
        JWT token string
    """
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode = {
        "sub": user_data["username"],
        "user_id": user_data["id"],
        "role": user_data["role"],
        "exp": expire
    }
    
    token = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    
    # Save session to database
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO sessions (user_id, token, expires_at)
            VALUES (?, ?, ?)
        ''', (user_data["id"], token, expire.isoformat()))
        conn.commit()
        conn.close()
    except Exception as e:
        logger.warning(f"Failed to save session: {e}")
    
    return token


def verify_token(token: str) -> Optional[Dict]:
    """
    Verify JWT token and return user data
    
    Args:
        token: JWT token
        
    Returns:
        User data dict or None if invalid
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        user_id = payload.get("user_id")
        role = payload.get("role")
        
        if username is None or user_id is None:
            return None
        
        return {
            "username": username,
            "user_id": user_id,
            "role": role
        }
        
    except ExpiredSignatureError:
        logger.warning("Token expired")
        return None
    except InvalidTokenError as e:
        logger.warning(f"Token verification failed: {e}")
        return None


def get_user_by_id(user_id: int) -> Optional[Dict]:
    """Get user by ID"""
    try:
        conn = get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
        user = cursor.fetchone()
        conn.close()
        
        if user:
            return {
                "id": user["id"],
                "username": user["username"],
                "email": user["email"],
                "role": user["role"],
                "is_active": bool(user["is_active"]),
                "created_at": user["created_at"],
                "last_login": user["last_login"]
            }
        return None
        
    except Exception as e:
        logger.error(f"Failed to get user: {e}")
        return None


def get_all_users() -> List[Dict]:
    """Get all users (admin only)"""
    try:
        conn = get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('SELECT id, username, email, role, is_active, created_at, last_login FROM users')
        users = cursor.fetchall()
        conn.close()
        
        return [dict(user) for user in users]
        
    except Exception as e:
        logger.error(f"Failed to get users: {e}")
        return []


def update_user(user_id: int, **kwargs) -> bool:
    """Update user information"""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        # Build update query
        updates = []
        values = []
        
        for key, value in kwargs.items():
            if key in ['email', 'role', 'is_active']:
                updates.append(f"{key} = ?")
                values.append(value)
            elif key == 'password':
                updates.append("password_hash = ?")
                values.append(hash_password(value))
        
        if not updates:
            return False
        
        values.append(user_id)
        query = f"UPDATE users SET {', '.join(updates)} WHERE id = ?"
        
        cursor.execute(query, values)
        conn.commit()
        conn.close()
        
        logger.info(f"User {user_id} updated")
        return True
        
    except Exception as e:
        logger.error(f"Failed to update user: {e}")
        return False


def delete_user(user_id: int) -> bool:
    """Delete user (soft delete by setting is_active = 0)"""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute('UPDATE users SET is_active = 0 WHERE id = ?', (user_id,))
        conn.commit()
        conn.close()
        
        logger.info(f"User {user_id} deactivated")
        return True
        
    except Exception as e:
        logger.error(f"Failed to delete user: {e}")
        return False


def check_permission(user_role: str, required_role: str) -> bool:
    """
    Check if user has required permission
    
    Role hierarchy: admin > operator > viewer
    """
    roles = {
        "admin": 3,
        "operator": 2,
        "viewer": 1
    }
    
    user_level = roles.get(user_role, 0)
    required_level = roles.get(required_role, 0)
    
    return user_level >= required_level
