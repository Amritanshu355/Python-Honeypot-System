"""
Flask Web Application for Python Honeypot System.

Provides:
- Web dashboard for monitoring
- REST API for data access
- Attack analytics and reporting
"""

import os
import json
from datetime import datetime
from threading import Thread

from flask import Flask, render_template, jsonify, request, redirect, url_for, send_file
from flask import send_from_directory

import config
from database import db
from logger import logger
from ssh_server import SSHHoneypot


app = Flask(__name__)
app.config['SECRET_KEY'] = config.SECRET_KEY
app.config["TRUSTED_HOSTS"] = ["localhost", "127.0.0.1"]

# Global honeypot instance
honeypot = None


def start_honeypot():
    """Start the SSH honeypot in a background thread."""
    global honeypot
    honeypot = SSHHoneypot()
    honeypot.start()


# ============================================================================
# WEB ROUTES
# ============================================================================

@app.route('/')
def dashboard():
    from pathlib import Path
    html = (Path(app.root_path) / 'demo' / 'index.html').read_text(encoding='utf-8')
    return html.replace('<head>', '<head><meta name=local-lab>', 1)


@app.route('/land.svg', defaults={'asset': 'land.svg'})
@app.route('/base.js', defaults={'asset': 'base.js'})
@app.route('/dashboard.js', defaults={'asset': 'dashboard.js'})
@app.route('/ui.css', defaults={'asset': 'ui.css'})
def land(asset):
    return send_from_directory('demo', asset)


@app.route('/api/events')
def events():
    rows = db.get_recent_attempts(limit=200)
    return jsonify([{
        'time': row['timestamp'].replace(' ', 'T') + 'Z',
        'source': row['ip_address'],
        'level': 'High' if row['brute_force_flag'] else 'Low',
        'region': 'Local lab',
    } for row in rows])


@app.route('/overview')
def index():
    """Home dashboard page."""
    stats = {
        'total_attacks': db.get_total_attempts(),
        'unique_ips': db.get_unique_ips(),
        'today_attacks': db.get_today_attempts(),
        'active_connections': honeypot.get_active_connections() if honeypot else 0,
        'recent_attacks': db.get_recent_attempts(limit=10),
        'top_ips': db.get_top_ips(limit=5),
        'brute_force_ips': db.get_brute_force_ips()[:5],
    }
    return render_template('index.html', stats=stats)


@app.route('/attacks')
def attacks():
    """Attack logs page."""
    page = request.args.get('page', 1, type=int)
    per_page = 50
    
    # Get filters
    ip_filter = request.args.get('ip', '')
    username_filter = request.args.get('username', '')
    
    attempts = db.search_attempts(
        ip=ip_filter,
        username=username_filter,
        limit=per_page
    )
    
    return render_template(
        'attacks.html',
        attempts=attempts,
        ip_filter=ip_filter,
        username_filter=username_filter
    )


@app.route('/analytics')
def analytics():
    """Analytics page with charts."""
    data = {
        'attacks_by_hour': db.get_attacks_by_hour(),
        'attacks_by_day': db.get_attacks_by_day(days=7),
        'top_ips': db.get_top_ips(limit=10),
        'top_usernames': db.get_top_usernames(limit=10),
        'top_passwords': db.get_top_passwords(limit=10),
    }
    return render_template('analytics.html', data=data)


@app.route('/settings')
def settings():
    """Settings page."""
    return render_template('settings.html', listener_active=bool(honeypot and honeypot.running), config={
        'SSH_HOST': config.SSH_HOST,
        'SSH_PORT': config.SSH_PORT,
        'MAX_CONNECTIONS': config.MAX_CONNECTIONS,
        'BRUTE_FORCE_THRESHOLD': config.BRUTE_FORCE_THRESHOLD,
        'BRUTE_FORCE_TIMEFRAME': config.BRUTE_FORCE_TIMEFRAME,
    })


@app.route('/ip/<ip_address>')
def ip_details(ip_address):
    """Detailed view for a specific IP address."""
    details = db.get_ip_details(ip_address)
    if not details:
        return render_template('error.html', message=f"IP {ip_address} not found"), 404
    
    return render_template('ip_details.html', ip_data=details)


# ============================================================================
# API ENDPOINTS
# ============================================================================

@app.route('/api/stats')
def api_stats():
    """Get current statistics."""
    return jsonify({
        'total_attacks': db.get_total_attempts(),
        'unique_ips': db.get_unique_ips(),
        'today_attacks': db.get_today_attempts(),
        'active_connections': honeypot.get_active_connections() if honeypot else 0,
    })


@app.route('/api/attacks')
def api_attacks():
    """Get recent attacks."""
    limit = request.args.get('limit', 100, type=int)
    return jsonify(db.get_recent_attempts(limit=limit))


@app.route('/api/attacks/search')
def api_attacks_search():
    """Search attacks with filters."""
    return jsonify(db.search_attempts(
        ip=request.args.get('ip'),
        username=request.args.get('username'),
        start_date=request.args.get('start_date'),
        end_date=request.args.get('end_date'),
        limit=request.args.get('limit', 100, type=int)
    ))


@app.route('/api/analytics/hourly')
def api_analytics_hourly():
    """Get attacks grouped by hour."""
    return jsonify(db.get_attacks_by_hour())


@app.route('/api/analytics/daily')
def api_analytics_daily():
    """Get attacks grouped by day."""
    days = request.args.get('days', 7, type=int)
    return jsonify(db.get_attacks_by_day(days=days))


@app.route('/api/analytics/top-ips')
def api_analytics_top_ips():
    """Get top attacking IPs."""
    limit = request.args.get('limit', 10, type=int)
    return jsonify(db.get_top_ips(limit=limit))


@app.route('/api/analytics/top-usernames')
def api_analytics_top_usernames():
    """Get most used usernames."""
    limit = request.args.get('limit', 10, type=int)
    return jsonify(db.get_top_usernames(limit=limit))


@app.route('/api/analytics/top-passwords')
def api_analytics_top_passwords():
    """Get most used passwords."""
    limit = request.args.get('limit', 10, type=int)
    return jsonify(db.get_top_passwords(limit=limit))


@app.route('/api/brute-force')
def api_brute_force():
    """Get IPs flagged for brute force."""
    return jsonify(db.get_brute_force_ips())


@app.route('/api/ip/<ip_address>')
def api_ip_details(ip_address):
    """Get details for a specific IP."""
    details = db.get_ip_details(ip_address)
    if not details:
        return jsonify({'error': 'IP not found'}), 404
    return jsonify(details)


# ============================================================================
# EXPORT ENDPOINTS
# ============================================================================

@app.route('/export/csv')
def export_csv():
    """Export all data to CSV."""
    filename = f"honeypot_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    filepath = os.path.join(config.REPORTS_PATH, filename)
    
    os.makedirs(config.REPORTS_PATH, exist_ok=True)
    
    if db.export_to_csv(filepath):
        return send_file(filepath, as_attachment=True, download_name=filename)
    else:
        return jsonify({'error': 'No data to export'}), 404


@app.route('/export/json')
def export_json():
    """Export all data to JSON."""
    filename = f"honeypot_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    filepath = os.path.join(config.REPORTS_PATH, filename)
    
    os.makedirs(config.REPORTS_PATH, exist_ok=True)
    
    if db.export_to_json(filepath):
        return send_file(filepath, as_attachment=True, download_name=filename)
    else:
        return jsonify({'error': 'No data to export'}), 404


# ============================================================================
# ERROR HANDLERS
# ============================================================================

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    return render_template('error.html', message="Page not found"), 404


@app.errorhandler(500)
def server_error(error):
    """Handle 500 errors."""
    logger.error("Server error", error)
    return render_template('error.html', message="Internal server error"), 500


# ============================================================================
# TEMPLATE FILTERS
# ============================================================================

@app.template_filter('datetime')
def format_datetime(value):
    """Format datetime string."""
    if not value:
        return "N/A"
    try:
        dt = datetime.fromisoformat(str(value))
        return dt.strftime('%Y-%m-%d %H:%M:%S')
    except:
        return str(value)


@app.template_filter('mask_password')
def mask_password(value):
    """Partially mask password for display."""
    if not value or len(value) < 3:
        return '***'
    return value[0] + '*' * (len(value) - 2) + value[-1]


# ============================================================================
# MAIN ENTRY POINT
# ============================================================================

if __name__ == '__main__':
    print("\n" + "="*60)
    print("Python Honeypot System")
    print("="*60)
    print(f"Dashboard: http://{config.FLASK_HOST}:{config.FLASK_PORT}")
    print('SSH lab listener is opt-in via ENABLE_LAB_SSH=1')
    print("="*60 + "\n")
    
    if os.environ.get('ENABLE_LAB_SSH') == '1':
        Thread(target=start_honeypot, daemon=True).start()
    
    # Start Flask app
    app.run(
        host=config.FLASK_HOST,
        port=config.FLASK_PORT,
        debug=config.FLASK_DEBUG,
        use_reloader=False  # Don't reload when honeypot is running
    )
