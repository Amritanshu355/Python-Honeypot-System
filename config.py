"""
Configuration settings for the Python Honeypot System.

All configurable values are centralized in this file for easy modification.
"""

# SSH Server Configuration
SSH_HOST = "0.0.0.0"
SSH_PORT = 2222
SSH_BANNER = "SSH-2.0-OpenSSH_8.9p1 Ubuntu-3ubuntu0.1"
MAX_CONNECTIONS = 100
CONNECTION_TIMEOUT = 30  # seconds

# Flask Configuration
FLASK_HOST = "0.0.0.0"
FLASK_PORT = 5000
FLASK_DEBUG = True
SECRET_KEY = "honeypot-secret-key-change-in-production"

# Database Configuration
DATABASE_PATH = "database/honeypot.db"

# Logging Configuration
LOG_FILE = "logs/honeypot.log"
LOG_MAX_SIZE = 10 * 1024 * 1024  # 10 MB
LOG_BACKUP_COUNT = 5
LOG_LEVEL = "INFO"

# Brute Force Detection
BRUTE_FORCE_THRESHOLD = 5  # attempts per minute
BRUTE_FORCE_TIMEFRAME = 60  # seconds

# Reports Configuration
REPORTS_PATH = "reports"

# Security Settings
# WARNING: This is a honeypot - never grant real shell access
ALLOW_SHELL_ACCESS = False  # Always keep False for safety
