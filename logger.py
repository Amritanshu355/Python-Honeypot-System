"""
Logger module for the Python Honeypot System.

Provides structured logging with:
- Rotating file handlers
- Console output
- Different log levels
- Structured format for analysis
"""

import logging
import os
from logging.handlers import RotatingFileHandler
from datetime import datetime
from typing import Optional
import threading

import config


class HoneypotLogger:
    """
    Thread-safe logger for the honeypot system.
    
    Handles all logging operations including:
    - Server events
    - Connection events
    - Login attempts
    - Error tracking
    """
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        """Singleton pattern for global logger access."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        """Initialize the logger with rotating file handler."""
        if hasattr(self, '_initialized') and self._initialized:
            return
        
        self._initialized = True
        self.logger = logging.getLogger('honeypot')
        self.logger.setLevel(getattr(logging, config.LOG_LEVEL))
        
        # Clear existing handlers
        self.logger.handlers.clear()
        
        # Ensure log directory exists
        os.makedirs(os.path.dirname(config.LOG_FILE), exist_ok=True)
        
        # File handler with rotation
        file_handler = RotatingFileHandler(
            config.LOG_FILE,
            maxBytes=config.LOG_MAX_SIZE,
            backupCount=config.LOG_BACKUP_COUNT
        )
        file_handler.setLevel(logging.DEBUG)
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        
        # Formatter
        formatter = logging.Formatter(
            '%(asctime)s | %(levelname)-8s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        # Add handlers
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
    
    def server_started(self, host: str, port: int):
        """Log server start event."""
        self.logger.info(f"SSH Honeypot server started on {host}:{port}")
    
    def server_stopped(self):
        """Log server stop event."""
        self.logger.info("SSH Honeypot server stopped")
    
    def new_connection(self, ip: str, port: int, session_id: str):
        """Log new connection event."""
        self.logger.info(f"[{session_id[:8]}] New connection from {ip}:{port}")
    
    def login_attempt(
        self,
        ip: str,
        username: str,
        password: str,
        session_id: str,
        brute_force: bool = False
    ):
        """Log login attempt event."""
        bf_flag = " [BRUTE FORCE]" if brute_force else ""
        self.logger.warning(
            f"[{session_id[:8]}] Login attempt{bf_flag} - "
            f"IP: {ip} | Username: {username} | Password: {password}"
        )
    
    def client_disconnected(self, ip: str, session_id: str, duration: float):
        """Log client disconnect event."""
        self.logger.info(
            f"[{session_id[:8]}] Client {ip} disconnected after {duration:.2f}s"
        )
    
    def brute_force_detected(self, ip: str, attempts: int):
        """Log brute force detection."""
        self.logger.warning(
            f"BRUTE FORCE DETECTED from {ip} - {attempts} attempts"
        )
    
    def error(self, message: str, exception: Optional[Exception] = None):
        """Log error event."""
        if exception:
            self.logger.error(f"{message}: {str(exception)}", exc_info=True)
        else:
            self.logger.error(message)
    
    def info(self, message: str):
        """Log info level message."""
        self.logger.info(message)
    
    def warning(self, message: str):
        """Log warning level message."""
        self.logger.warning(message)
    
    def debug(self, message: str):
        """Log debug level message."""
        self.logger.debug(message)


# Global logger instance
logger = HoneypotLogger()
