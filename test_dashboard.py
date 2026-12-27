import os
import tempfile
import unittest
from pathlib import Path

# Initialize all mutable application state outside the checkout.
tmp = tempfile.TemporaryDirectory()
import config
config.DATABASE_PATH = str(Path(tmp.name) / 'db' / 'events.db')
config.LOG_FILE = str(Path(tmp.name) / 'log' / 'lab.log')
from app import app, db
from ssh_server import HoneypotServer
import paramiko


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        with db._get_connection() as conn:
            conn.execute('DELETE FROM login_attempts')
            conn.execute('DELETE FROM ip_statistics')
            conn.commit()

    def record(self):
        server = HoneypotServer(('192.0.2.2', 1234), 'test')
        return server.check_auth_password('sample', 'synthetic-marker')

    def test_defaults(self):
        self.assertFalse(config.FLASK_DEBUG)
        self.assertEqual(config.SSH_HOST, '127.0.0.1')
        self.assertEqual(config.FLASK_HOST, '127.0.0.1')

    def test_denied(self):
        self.assertEqual(self.record(), paramiko.AUTH_FAILED)

    def test_redacted(self):
        self.record()
        self.assertEqual(db.get_recent_attempts()[0]['password'], '[redacted]')
        self.assertNotIn('synthetic-marker', Path(config.LOG_FILE).read_text())

    def test_feed(self):
        self.assertEqual(self.client.get('/api/events').json, [])
        self.record()
        row = self.client.get('/api/events').json[0]
        self.assertEqual(set(row), {'time', 'source', 'level', 'region'})
        self.assertEqual(row['level'], 'Low')

    def test_threshold(self):
        for _ in range(5):
            self.record()
        rows = self.client.get('/api/events').json
        self.assertEqual([r['level'] for r in rows], ['High'] + ['Low'] * 4)

    def test_host(self):
        self.assertEqual(self.client.get('/', headers={'Host': 'other.test'}).status_code, 400)

    def test_overview(self):
        self.record()
        for url in ['/', '/overview', '/analytics', '/attacks', '/api/stats', '/settings']:
            with self.subTest(url=url), self.client.get(url) as response:
                self.assertEqual(response.status_code, 200)
                self.assertNotIn(b'synthetic-marker', response.data)

    def test_web_mode(self):
        response = self.client.get('/')
        self.assertIn(b'<meta name=local-lab>', response.data)
        self.assertNotIn(b'<meta name=local-lab>', Path('demo/index.html').read_bytes())
        self.assertIn(b'SSH Honeypot: Off', self.client.get('/settings').data)

    def test_channel_denied(self):
        server = HoneypotServer(('192.0.2.1', 1234), 'test')
        self.assertEqual(server.check_channel_request('session', 0),
                         paramiko.OPEN_FAILED_ADMINISTRATIVELY_PROHIBITED)
