"""
Sample Data Generator for Python Honeypot System.

Generates test data for demonstration purposes.
Run this before testing the dashboard.
"""

import random
import uuid
import sys

# Add parent directory to path
sys.path.insert(0, '.')

from database import db


# Sample data for realistic attack simulation
SAMPLE_USERNAMES = [
    'root', 'admin', 'administrator', 'user', 'test', 'guest', 'oracle',
    'postgres', 'mysql', 'ftp', 'www', 'apache', 'nginx', 'ubuntu',
    'centos', 'pi', 'pi', 'support', 'sales', 'info', 'contact',
    'git', 'jenkins', 'deploy', 'backup', 'svn', 'cvs', 'www-data'
]

SAMPLE_IPS = [f'192.0.2.{i}' for i in range(1, 17)]


def generate_sample_data(num_attempts: int = 200):
    """
    Generate sample login attempts.
    
    Args:
        num_attempts: Number of attempts to generate
    """
    print(f"Generating {num_attempts} sample login attempts...")
    
    for i in range(num_attempts):
        # Random IP (some IPs more likely to be brute force)
        if random.random() < 0.3:
            ip = random.choice(SAMPLE_IPS[:4])
        else:
            ip = random.choice(SAMPLE_IPS)
        
        # Random credentials
        username = random.choice(SAMPLE_USERNAMES)
        
        # Random port
        port = random.randint(40000, 65000)
        
        # Session ID
        session_id = str(uuid.uuid4())
        
        # Duration
        duration = random.uniform(1, 30)
        
        # Simulate brute force (multiple attempts from same IP)
        is_brute_force = random.random() < 0.2
        
        # Insert directly into database
        db.log_login_attempt(
            ip_address=ip,
            username=username,
            password="[redacted]",
            port=port,
            session_id=session_id,
            connection_duration=duration,
            brute_force=is_brute_force
        )
        
        if (i + 1) % 50 == 0:
            print(f"  Generated {i + 1}/{num_attempts} attempts...")
    
    print(f"\n✓ Successfully generated {num_attempts} sample attempts!")
    print(f"\nDashboard Statistics:")
    print(f"  Total Attacks: {db.get_total_attempts()}")
    print(f"  Unique IPs: {db.get_unique_ips()}")
    print(f"  Today's Attacks: {db.get_today_attempts()}")
    print(f"\nAccess the dashboard at: http://localhost:5000")


if __name__ == "__main__":
    generate_sample_data(200)
