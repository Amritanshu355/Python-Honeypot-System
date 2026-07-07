# Python Honeypot System

A complete, production-quality educational cybersecurity project that simulates an SSH server to attract and log unauthorized login attempts.

![Python](https://img.shields.io/badge/Python-3.12+-blue.svg)
![Flask](https://img.shields.io/badge/Flask-2.3+-green.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

## ⚠️ Disclaimer

**This project is for EDUCATIONAL PURPOSES ONLY.** 

- Use only in isolated, controlled environments
- Never expose to the internet or production networks
- All activity should be authorized and monitored
- The authors are not responsible for misuse

## Features

### 🔐 Fake SSH Server
- Listens on configurable port (default: 2222)
- Realistic SSH banner (OpenSSH 8.9p1)
- Accepts any username/password combination
- Never grants shell access
- Supports multiple simultaneous connections
- Thread-safe implementation

### 📊 Web Dashboard
- **Home**: Real-time statistics and recent attacks
- **Attack Logs**: Searchable table with filters
- **Analytics**: Interactive charts (Chart.js)
- **Settings**: Configuration and API documentation

### 🛡️ Brute Force Detection
- Detects 5+ attempts per minute from same IP
- Flags suspicious IPs automatically
- Highlights brute force attacks in dashboard

### 📈 Analytics
- Attacks by hour (bar chart)
- Attacks by day (line chart)
- Top attacking IPs (doughnut chart)
- Most common usernames/passwords

### 📤 Reporting
- Export to CSV
- Export to JSON
- REST API for programmatic access

### 🔧 Additional Features
- SQLite database for persistent storage
- Rotating log files
- Thread-safe operations
- Responsive dark theme UI
- REST API endpoints

## Installation

### Prerequisites
- Python 3.12 or higher
- pip (Python package manager)

### Setup

1. **Clone or download the project**
   ```bash
   cd honeypot-system
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the application**
   ```bash
   python app.py
   ```

4. **Access the dashboard**
   - Web Dashboard: http://localhost:5000
   - SSH Honeypot: localhost:2222

## Usage

### Starting the Honeypot

```bash
python app.py
```

This starts both:
- **SSH Honeypot** on port 2222
- **Flask Dashboard** on port 5000

### Testing the SSH Honeypot

Connect using any SSH client:
```bash
ssh -p 2222 anyuser@localhost
```
Use any password - all attempts are logged.

### Accessing the Dashboard

Open your browser to: http://localhost:5000

## Project Structure

```
honeypot-system/
├── app.py                 # Flask web application
├── ssh_server.py          # SSH honeypot server
├── database.py            # SQLite database operations
├── logger.py              # Logging module
├── config.py              # Configuration settings
├── requirements.txt       # Python dependencies
├── README.md              # This file
│
├── database/              # SQLite database storage
│   └── honeypot.db
│
├── logs/                  # Rotating log files
│   └── honeypot.log
│
├── templates/             # HTML templates
│   ├── base.html
│   ├── index.html
│   ├── attacks.html
│   ├── analytics.html
│   ├── settings.html
│   ├── ip_details.html
│   └── error.html
│
├── static/                # Static assets
│   ├── css/
│   │   └── style.css
│   ├── js/
│   │   └── main.js
│   └── images/
│
└── reports/               # Exported reports
```

## Configuration

Edit `config.py` to customize settings:

```python
# SSH Server
SSH_HOST = "0.0.0.0"
SSH_PORT = 2222
MAX_CONNECTIONS = 100

# Flask
FLASK_PORT = 5000
FLASK_DEBUG = True

# Brute Force Detection
BRUTE_FORCE_THRESHOLD = 5  # attempts per minute
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/stats` | Current statistics |
| GET | `/api/attacks` | Recent attacks |
| GET | `/api/attacks/search` | Search with filters |
| GET | `/api/analytics/hourly` | Attacks by hour |
| GET | `/api/analytics/daily` | Attacks by day |
| GET | `/api/analytics/top-ips` | Top attacking IPs |
| GET | `/api/analytics/top-usernames` | Common usernames |
| GET | `/api/analytics/top-passwords` | Common passwords |
| GET | `/api/brute-force` | Brute force IPs |
| GET | `/api/ip/<address>` | IP details |
| GET | `/export/csv` | Download CSV |
| GET | `/export/json` | Download JSON |

## Security Considerations

⚠️ **CRITICAL SECURITY NOTES:**

1. **Never run on production networks**
2. **Never expose to the internet**
3. **Never grant real shell access** (disabled by default)
4. **Run in isolated VMs or containers**
5. **Monitor all activity**
6. **Change default ports and keys**
7. **Use firewall rules to restrict access**

## Technologies Used

- **Python 3.12+** - Core language
- **Flask** - Web framework
- **Paramiko** - SSH server implementation
- **SQLite** - Database
- **Bootstrap 5** - UI framework
- **Chart.js** - Data visualization
- **Threading** - Concurrent connections

## Future Improvements

- [ ] Email alerts for suspicious IPs
- [ ] WebSocket live updates
- [ ] Docker/Docker Compose support
- [ ] GeoIP location lookup
- [ ] Session timeline visualization
- [ ] Login heatmap by hour
- [ ] Automatic database backups
- [ ] Multi-user authentication
- [ ] Custom attack signatures
- [ ] Integration with threat intelligence feeds

## Screenshots

### Dashboard
![Dashboard](screenshots/dashboard.png)

### Attack Logs
![Attacks](screenshots/attacks.png)

### Analytics
![Analytics](screenshots/analytics.png)

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Contributing

Contributions are welcome! Please read the contributing guidelines first.

## Acknowledgments

- Built for educational purposes in cybersecurity
- Inspired by various honeypot projects
- Thanks to the Python and security communities

---

**Remember: This is a HONEYPOT for educational use only. Use responsibly!**
