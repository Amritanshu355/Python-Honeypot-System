"""
SSH Honeypot Server Module.

Creates a fake SSH server that:
- Accepts any username/password combination
- Logs all login attempts
- Never grants shell access
- Detects brute force attacks
"""

import socket
import threading
import time
import uuid
from datetime import datetime
from typing import Optional

import paramiko
from paramiko import RSAKey

import config
from database import db
from logger import logger


class HoneypotServer(paramiko.ServerInterface):
    """
    Fake SSH server implementation.
    
    Accepts all authentication attempts and logs them.
    Never grants actual shell access.
    """
    
    def __init__(self, client_address: tuple, session_id: str):
        """
        Initialize the honeypot server for a connection.
        
        Args:
            client_address: Tuple of (ip, port) of the client
            session_id: Unique identifier for this session
        """
        self.client_ip = client_address[0]
        self.client_port = client_address[1]
        self.session_id = session_id
        self.start_time = time.time()
        self.event = threading.Event()
    
    def check_channel_request(self, kind: str, chanid: int) -> int:
        """
        Handle channel requests.
        
        Deny all channel requests except 'session' which we accept
        but never actually provide a shell.
        """
        if kind == 'session':
            return paramiko.OPEN_SUCCEEDED
        return paramiko.OPEN_FAILED_ADMINISTRATIVELY_PROHIBITED
    
    def get_allowed_auths(self, username: str) -> str:
        """Return allowed authentication methods."""
        return 'password'
    
    def check_auth_password(self, username: str, password: str) -> int:
        """
        Handle password authentication.
        
        Always accepts the credentials and logs the attempt.
        Returns success but connection will be dropped.
        
        Args:
            username: Attempted username
            password: Attempted password
            
        Returns:
            paramiko.AUTH_SUCCESSFUL: Always succeeds
        """
        # Calculate connection duration
        duration = time.time() - self.start_time
        
        # Check for brute force
        is_brute_force = db.check_brute_force(
            self.client_ip,
            timeframe=config.BRUTE_FORCE_TIMEFRAME,
            threshold=config.BRUTE_FORCE_THRESHOLD
        )
        
        # Log to database
        db.log_login_attempt(
            ip_address=self.client_ip,
            username=username,
            password=password,
            port=self.client_port,
            session_id=self.session_id,
            connection_duration=duration,
            brute_force=is_brute_force
        )
        
        # Log to file
        logger.login_attempt(
            ip=self.client_ip,
            username=username,
            password=password,
            session_id=self.session_id,
            brute_force=is_brute_force
        )
        
        if is_brute_force:
            logger.brute_force_detected(
                self.client_ip,
                config.BRUTE_FORCE_THRESHOLD
            )
        
        # Accept authentication to keep attacker engaged
        # They will be dropped when requesting shell
        return paramiko.AUTH_SUCCESSFUL
    
    def check_auth_publickey(self, username: str, key: paramiko.PKey) -> int:
        """Reject public key authentication."""
        return paramiko.AUTH_FAILED
    
    def check_shell_request(self, chanid: int) -> bool:
        """
        Handle shell request.
        
        Never grant shell access - this is a honeypot.
        """
        logger.warning(
            f"[{self.session_id[:8]}] Shell request denied from {self.client_ip}"
        )
        return False  # Never grant shell
    
    def check_pty_request(
        self,
        chanid: int,
        term: bytes,
        width: int,
        height: int,
        pixelwidth: int,
        pixelheight: int,
        modes: bytes
    ) -> bool:
        """
        Handle PTY (pseudo-terminal) request.
        
        Accept PTY to make it look realistic, but no shell will be provided.
        """
        return True  # Accept PTY to keep connection alive
    
    def check_exec_request(self, chanid: int, command: bytes) -> bool:
        """
        Handle exec request.
        
        Log and deny all execution requests.
        """
        logger.warning(
            f"[{self.session_id[:8]}] Exec request from {self.client_ip}: "
            f"{command.decode('utf-8', errors='replace')}"
        )
        return False  # Never execute commands


def generate_host_key(key_path: str = "host_key") -> RSAKey:
    """
    Generate or load the SSH host key.
    
    Args:
        key_path: Path to store/load the key
        
    Returns:
        RSAKey: The host key
    """
    import os
    
    if os.path.exists(key_path):
        return RSAKey.from_private_key_file(key_path)
    
    key = RSAKey.generate(2048)
    key.write_private_key_file(key_path)
    return key


class SSHHoneypot:
    """
    SSH Honeypot Server Manager.
    
    Handles:
    - Server socket creation
    - Connection acceptance
    - Client handling threads
    """
    
    def __init__(self, host: str = None, port: int = None):
        """
        Initialize the SSH honeypot server.
        
        Args:
            host: IP address to bind to
            port: Port to listen on
        """
        self.host = host or config.SSH_HOST
        self.port = port or config.SSH_PORT
        self.host_key = None
        self.socket = None
        self.running = False
        self.active_connections = 0
        self._lock = threading.Lock()
    
    def start(self):
        """Start the SSH honeypot server."""
        # Generate or load host key
        self.host_key = generate_host_key()
        
        # Create socket
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.socket.bind((self.host, self.port))
        self.socket.listen(config.MAX_CONNECTIONS)
        
        self.running = True
        
        logger.server_started(self.host, self.port)
        print(f"\n{'='*60}")
        print(f"SSH Honeypot Server Started")
        print(f"{'='*60}")
        print(f"Listening on: {self.host}:{self.port}")
        print(f"Banner: {config.SSH_BANNER}")
        print(f"Max Connections: {config.MAX_CONNECTIONS}")
        print(f"{'='*60}\n")
        
        # Accept connections
        self._accept_loop()
    
    def _accept_loop(self):
        """Main connection acceptance loop."""
        while self.running:
            try:
                client_sock, client_addr = self.socket.accept()
                
                with self._lock:
                    if self.active_connections >= config.MAX_CONNECTIONS:
                        client_sock.close()
                        logger.warning(
                            f"Connection rejected from {client_addr[0]} - max connections reached"
                        )
                        continue
                    
                    self.active_connections += 1
                
                # Start client handler thread
                session_id = str(uuid.uuid4())
                thread = threading.Thread(
                    target=self._handle_client,
                    args=(client_sock, client_addr, session_id)
                )
                thread.daemon = True
                thread.start()
                
            except socket.timeout:
                continue
            except Exception as e:
                if self.running:
                    logger.error("Error accepting connection", e)
    
    def _handle_client(
        self,
        client_sock: socket.socket,
        client_addr: tuple,
        session_id: str
    ):
        """
        Handle a single client connection.
        
        Args:
            client_sock: Client socket
            client_addr: Client address tuple (ip, port)
            session_id: Unique session identifier
        """
        start_time = time.time()
        
        logger.new_connection(
            ip=client_addr[0],
            port=client_addr[1],
            session_id=session_id
        )
        
        transport = None
        
        try:
            # Set timeout
            client_sock.settimeout(config.CONNECTION_TIMEOUT)
            
            # Create Paramiko transport
            transport = paramiko.Transport(client_sock)
            transport.add_server_key(self.host_key)
            transport.local_version = config.SSH_BANNER
            
            # Create server instance
            server = HoneypotServer(client_addr, session_id)
            
            # Start SSH server
            transport.start_server(server=server)
            
            # Wait for authentication and channel request
            # The server will log the attempt and handle accordingly
            chan = transport.accept(timeout=config.CONNECTION_TIMEOUT)
            
            if chan:
                # Keep connection alive for a bit to simulate real server
                time.sleep(2)
                chan.close()
        
        except paramiko.SSHException as e:
            logger.error("SSH protocol error", e)
        except socket.timeout:
            logger.debug(f"Connection timeout from {client_addr[0]}")
        except Exception as e:
            logger.error("Client handling error", e)
        finally:
            # Clean up
            duration = time.time() - start_time
            
            if transport:
                try:
                    transport.close()
                except:
                    pass
            
            logger.client_disconnected(
                ip=client_addr[0],
                session_id=session_id,
                duration=duration
            )
            
            with self._lock:
                self.active_connections -= 1
    
    def stop(self):
        """Stop the SSH honeypot server."""
        self.running = False
        
        if self.socket:
            try:
                self.socket.close()
            except:
                pass
        
        logger.server_stopped()
    
    def get_active_connections(self) -> int:
        """Get number of active connections."""
        with self._lock:
            return self.active_connections


# For running standalone
if __name__ == "__main__":
    honeypot = SSHHoneypot()
    
    try:
        honeypot.start()
    except KeyboardInterrupt:
        print("\nShutting down...")
        honeypot.stop()
