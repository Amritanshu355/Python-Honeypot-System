"""
Database module for the Python Honeypot System.

Handles all SQLite database operations including:
- Connection management
- Login attempt logging
- IP statistics tracking
- Analytics queries
"""

from pathlib import Path
import sqlite3
import threading
from datetime import datetime
from typing import List, Dict, Optional, Tuple
from contextlib import contextmanager

import config


class Database:
    """
    Thread-safe SQLite database manager for the honeypot.
    
    Attributes:
        db_path: Path to the SQLite database file
        _local: Thread-local storage for connections
    """
    
    def __init__(self, db_path: str = None):
        """
        Initialize the database manager.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path or config.DATABASE_PATH
        self._local = threading.local()
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()
    
    @contextmanager
    def _get_connection(self):
        """
        Get a thread-local database connection.
        
        Yields:
            sqlite3.Connection: Database connection
        """
        if not hasattr(self._local, 'conn') or self._local.conn is None:
            self._local.conn = sqlite3.connect(self.db_path)
            self._local.conn.row_factory = sqlite3.Row
        
        try:
            yield self._local.conn
        except Exception as e:
            self._local.conn.rollback()
            raise e
    
    def _init_db(self):
        """
        Initialize database schema.
        
        Creates tables if they don't exist.
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Login attempts table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS login_attempts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    ip_address TEXT NOT NULL,
                    username TEXT NOT NULL,
                    password TEXT NOT NULL,
                    port INTEGER NOT NULL,
                    session_id TEXT NOT NULL,
                    connection_duration REAL DEFAULT 0,
                    auth_status TEXT DEFAULT 'failed',
                    brute_force_flag INTEGER DEFAULT 0
                )
            ''')
            
            # IP statistics table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS ip_statistics (
                    ip TEXT PRIMARY KEY,
                    first_seen DATETIME DEFAULT CURRENT_TIMESTAMP,
                    last_seen DATETIME DEFAULT CURRENT_TIMESTAMP,
                    attempts INTEGER DEFAULT 1,
                    brute_force_count INTEGER DEFAULT 0
                )
            ''')
            
            # Create indexes for faster queries
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_login_ip 
                ON login_attempts(ip_address)
            ''')
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_login_timestamp 
                ON login_attempts(timestamp)
            ''')
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_login_session 
                ON login_attempts(session_id)
            ''')
            
            conn.commit()
    
    def log_login_attempt(
        self,
        ip_address: str,
        username: str,
        password: str,
        port: int,
        session_id: str,
        connection_duration: float = 0,
        brute_force: bool = False
    ) -> int:
        """
        Log a login attempt to the database.
        
        Args:
            ip_address: Attacker's IP address
            username: Attempted username
            password: Attempted password
            port: Source port
            session_id: Unique session identifier
            connection_duration: Duration of connection in seconds
            brute_force: Whether this is flagged as brute force
            
        Returns:
            int: ID of the inserted record
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Insert login attempt
            cursor.execute('''
                INSERT INTO login_attempts 
                (ip_address, username, password, port, session_id, 
                 connection_duration, brute_force_flag)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (ip_address, username, "[redacted]", port, session_id,
                  connection_duration, 1 if brute_force else 0))
            
            attempt_id = cursor.lastrowid
            
            # Update IP statistics
            cursor.execute('''
                INSERT INTO ip_statistics (ip, first_seen, last_seen, attempts, brute_force_count)
                VALUES (?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, 1, ?)
                ON CONFLICT(ip) DO UPDATE SET 
                    last_seen = CURRENT_TIMESTAMP,
                    attempts = attempts + 1,
                    brute_force_count = brute_force_count + excluded.brute_force_count
            ''', (ip_address, 1 if brute_force else 0))
            
            conn.commit()
            return attempt_id
    
    def get_recent_attempts(self, limit: int = 100) -> List[Dict]:
        """
        Get recent login attempts.
        
        Args:
            limit: Maximum number of records to return
            
        Returns:
            List of dictionaries containing attempt data
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM login_attempts 
                ORDER BY timestamp DESC, id DESC
                LIMIT ?
            ''', (limit,))
            
            return [dict(row) for row in cursor.fetchall()]
    
    def get_total_attempts(self) -> int:
        """Get total number of login attempts."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT COUNT(*) FROM login_attempts')
            return cursor.fetchone()[0]
    
    def get_unique_ips(self) -> int:
        """Get number of unique IP addresses."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT COUNT(DISTINCT ip_address) FROM login_attempts')
            return cursor.fetchone()[0]
    
    def get_today_attempts(self) -> int:
        """Get number of attempts today."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT COUNT(*) FROM login_attempts 
                WHERE date(timestamp) = date('now')
            ''')
            return cursor.fetchone()[0]
    
    def get_top_ips(self, limit: int = 10) -> List[Dict]:
        """
        Get top attacking IP addresses.
        
        Args:
            limit: Maximum number of IPs to return
            
        Returns:
            List of dictionaries with IP and attempt count
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT ip_address, COUNT(*) as attempts
                FROM login_attempts
                GROUP BY ip_address
                ORDER BY attempts DESC
                LIMIT ?
            ''', (limit,))
            
            return [dict(row) for row in cursor.fetchall()]
    
    def get_top_usernames(self, limit: int = 10) -> List[Dict]:
        """Get most commonly used usernames."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT username, COUNT(*) as count
                FROM login_attempts
                GROUP BY username
                ORDER BY count DESC
                LIMIT ?
            ''', (limit,))
            
            return [dict(row) for row in cursor.fetchall()]
    
    def get_top_passwords(self, limit: int = 10) -> List[Dict]:
        """Get most commonly used passwords."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT password, COUNT(*) as count
                FROM login_attempts
                GROUP BY password
                ORDER BY count DESC
                LIMIT ?
            ''', (limit,))
            
            return [dict(row) for row in cursor.fetchall()]
    
    def get_attacks_by_hour(self) -> List[Dict]:
        """Get attack counts grouped by hour."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT strftime('%H', timestamp) as hour, COUNT(*) as count
                FROM login_attempts
                GROUP BY hour
                ORDER BY hour
            ''')
            
            return [dict(row) for row in cursor.fetchall()]
    
    def get_attacks_by_day(self, days: int = 7) -> List[Dict]:
        """Get attack counts grouped by day."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT date(timestamp) as date, COUNT(*) as count
                FROM login_attempts
                WHERE timestamp >= date('now', '-' || ? || ' days')
                GROUP BY date
                ORDER BY date
            ''', (days,))
            
            return [dict(row) for row in cursor.fetchall()]
    
    def check_brute_force(self, ip_address: str, timeframe: int = 60, threshold: int = 5) -> bool:
        """
        Check if an IP is performing brute force attack.
        
        Args:
            ip_address: IP to check
            timeframe: Time window in seconds
            threshold: Number of attempts to trigger brute force
            
        Returns:
            bool: True if brute force detected
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT COUNT(*) FROM login_attempts
                WHERE ip_address = ? 
                AND timestamp >= datetime('now', '-' || ? || ' seconds')
            ''', (ip_address, timeframe))
            
            count = cursor.fetchone()[0]
            return count >= threshold
    
    def get_brute_force_ips(self) -> List[Dict]:
        """Get IPs flagged for brute force attacks."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT ip_address, COUNT(*) as brute_force_count
                FROM login_attempts
                WHERE brute_force_flag = 1
                GROUP BY ip_address
                ORDER BY brute_force_count DESC
            ''')
            
            return [dict(row) for row in cursor.fetchall()]
    
    def get_ip_details(self, ip_address: str) -> Optional[Dict]:
        """Get detailed statistics for an IP address."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Get IP stats
            cursor.execute('''
                SELECT * FROM ip_statistics WHERE ip = ?
            ''', (ip_address,))
            stats = cursor.fetchone()
            
            if not stats:
                return None
            
            # Get recent attempts from this IP
            cursor.execute('''
                SELECT * FROM login_attempts 
                WHERE ip_address = ?
                ORDER BY timestamp DESC
                LIMIT 50
            ''', (ip_address,))
            attempts = [dict(row) for row in cursor.fetchall()]
            
            result = dict(stats)
            result['recent_attempts'] = attempts
            
            return result
    
    def search_attempts(
        self,
        ip: str = None,
        username: str = None,
        start_date: str = None,
        end_date: str = None,
        limit: int = 100
    ) -> List[Dict]:
        """
        Search login attempts with filters.
        
        Args:
            ip: Filter by IP address (partial match)
            username: Filter by username (partial match)
            start_date: Start date filter (YYYY-MM-DD)
            end_date: End date filter (YYYY-MM-DD)
            limit: Maximum results
            
        Returns:
            List of matching attempts
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            query = "SELECT * FROM login_attempts WHERE 1=1"
            params = []
            
            if ip:
                query += " AND ip_address LIKE ?"
                params.append(f"%{ip}%")
            
            if username:
                query += " AND username LIKE ?"
                params.append(f"%{username}%")
            
            if start_date:
                query += " AND date(timestamp) >= ?"
                params.append(start_date)
            
            if end_date:
                query += " AND date(timestamp) <= ?"
                params.append(end_date)
            
            query += " ORDER BY timestamp DESC, id DESC LIMIT ?"
            params.append(limit)
            
            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]
    
    def export_to_csv(self, filepath: str) -> bool:
        """Export all login attempts to CSV file."""
        import csv
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM login_attempts ORDER BY timestamp DESC")
            
            rows = cursor.fetchall()
            if not rows:
                return False
            
            with open(filepath, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows([dict(row) for row in rows])
            
            return True
    
    def export_to_json(self, filepath: str) -> bool:
        """Export all login attempts to JSON file."""
        import json
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM login_attempts ORDER BY timestamp DESC")
            
            rows = [dict(row) for row in cursor.fetchall()]
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(rows, f, indent=2, default=str)
            
            return True


# Global database instance
db = Database()
