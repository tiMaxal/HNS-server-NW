"""
SSH Client for remote VM management

Handles SSH connections, command execution, and file transfers.
"""

import paramiko
import socket
import logging
from pathlib import Path
import os

logger = logging.getLogger('registrAuto.SSH')


class SSHManager:
    """Manage SSH connections to remote VMs"""
    
    def __init__(self, config):
        self.config = config
        self.connections = {}  # Cache open connections
    
    def get_connection(self, server_name):
        """Get or create SSH connection to server"""
        
        if server_name in self.connections:
            conn = self.connections[server_name]
            if conn.get_transport() and conn.get_transport().is_active():
                return conn
        
        # Create new connection
        server = self.config['servers'].get(server_name)
        if not server:
            raise ValueError(f"Server '{server_name}' not found in config")
        
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        
        # Connection parameters
        conn_params = {
            'hostname': server['ip'],
            'port': server.get('port', 22),
            'username': server.get('username', 'root'),
            'timeout': 30
        }
        
        # Authentication
        if 'key_file' in server:
            key_path = os.path.expanduser(server['key_file'])
            
            # Check key permissions (warn if not 0600)
            try:
                key_stat = os.stat(key_path)
                if key_stat.st_mode & 0o777 != 0o600:
                    logger.warning(f"SSH key {key_path} has insecure permissions. Should be 0600.")
            except:
                pass
            
            conn_params['key_filename'] = key_path
        elif 'password' in server:
            conn_params['password'] = server['password']
        else:
            raise ValueError(f"No authentication method for server '{server_name}'")
        
        try:
            client.connect(**conn_params)
            self.connections[server_name] = client
            logger.info(f"Connected to {server_name} ({server['ip']})")
            return client
        
        except socket.timeout:
            raise ConnectionError(f"Connection timeout to {server['ip']}")
        except paramiko.AuthenticationException:
            raise ConnectionError(f"Authentication failed for {server_name}")
        except Exception as e:
            raise ConnectionError(f"Failed to connect to {server_name}: {e}")
    
    def execute_command(self, server_name, command, sudo=False, progress_callback=None):
        """
        Execute command on remote server
        
        Args:
            server_name: Name of server in config
            command: Command to execute
            sudo: Whether to use sudo
            progress_callback: Function(line) to call for each output line
        
        Returns:
            (stdout, stderr, exit_code)
        """
        
        client = self.get_connection(server_name)
        
        if sudo:
            command = f"sudo {command}"
        
        logger.debug(f"Executing on {server_name}: {command}")
        
        stdin, stdout, stderr = client.exec_command(command)
        
        # Stream output
        stdout_lines = []
        stderr_lines = []
        
        # Read stdout line by line
        for line in iter(stdout.readline, ''):
            if not line:
                break
            stdout_lines.append(line)
            if progress_callback:
                progress_callback(line.rstrip())
        
        # Read stderr
        stderr_lines = stderr.readlines()
        
        exit_code = stdout.channel.recv_exit_status()
        
        stdout_str = ''.join(stdout_lines)
        stderr_str = ''.join(stderr_lines)
        
        if exit_code != 0:
            logger.error(f"Command failed (exit {exit_code}): {command}\n{stderr_str}")
        else:
            logger.debug(f"Command successful: {command}")
        
        return stdout_str, stderr_str, exit_code
    
    def upload_file(self, server_name, local_path, remote_path, progress_callback=None):
        """
        Upload file to remote server
        
        Args:
            server_name: Name of server
            local_path: Local file path
            remote_path: Remote destination path
            progress_callback: Function(bytes_transferred, total_bytes) for progress
        """
        
        client = self.get_connection(server_name)
        sftp = client.open_sftp()
        
        try:
            # Create remote directory if needed
            remote_dir = os.path.dirname(remote_path)
            try:
                sftp.stat(remote_dir)
            except IOError:
                # Directory doesn't exist, create it
                self.execute_command(server_name, f"mkdir -p {remote_dir}", sudo=True)
            
            # Get file size
            local_size = os.path.getsize(local_path)
            
            # Upload with progress
            def progress_wrapper(transferred, total):
                if progress_callback:
                    progress_callback(transferred, total)
            
            logger.info(f"Uploading {local_path} -> {server_name}:{remote_path}")
            sftp.put(local_path, remote_path, callback=progress_wrapper)
            logger.info(f"Upload complete: {local_size} bytes")
            
        finally:
            sftp.close()
    
    def upload_directory(self, server_name, local_dir, remote_dir, progress_callback=None):
        """
        Upload entire directory to remote server
        
        Args:
            server_name: Name of server
            local_dir: Local directory path
            remote_dir: Remote destination directory
            progress_callback: Function(filename, progress_percent) for progress
        """
        
        local_dir = Path(local_dir)
        
        # Get list of all files
        all_files = list(local_dir.rglob('*'))
        file_list = [f for f in all_files if f.is_file()]
        
        total_files = len(file_list)
        total_size = sum(f.stat().st_size for f in file_list)
        
        logger.info(f"Uploading directory: {total_files} files, {total_size} bytes")
        
        # Create remote directory
        self.execute_command(server_name, f"mkdir -p {remote_dir}", sudo=True)
        
        # Upload each file
        for idx, local_file in enumerate(file_list):
            relative_path = local_file.relative_to(local_dir)
            remote_file = os.path.join(remote_dir, str(relative_path).replace('\\', '/'))
            
            if progress_callback:
                progress_callback(str(relative_path), int((idx / total_files) * 100))
            
            self.upload_file(server_name, str(local_file), remote_file)
        
        if progress_callback:
            progress_callback("Complete", 100)
        
        logger.info(f"Directory upload complete")
    
    def download_file(self, server_name, remote_path, local_path, progress_callback=None):
        """Download file from remote server"""
        
        client = self.get_connection(server_name)
        sftp = client.open_sftp()
        
        try:
            # Create local directory if needed
            os.makedirs(os.path.dirname(local_path), exist_ok=True)
            
            # Download with progress
            def progress_wrapper(transferred, total):
                if progress_callback:
                    progress_callback(transferred, total)
            
            logger.info(f"Downloading {server_name}:{remote_path} -> {local_path}")
            sftp.get(remote_path, local_path, callback=progress_wrapper)
            logger.info(f"Download complete")
            
        finally:
            sftp.close()
    
    def test_connection(self, server_name):
        """Test if connection is working"""
        
        try:
            stdout, stderr, exit_code = self.execute_command(server_name, "echo 'registrAuto test'")
            return exit_code == 0 and 'registrAuto test' in stdout
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            return False
    
    def close_connection(self, server_name):
        """Close connection to server"""
        
        if server_name in self.connections:
            self.connections[server_name].close()
            del self.connections[server_name]
            logger.info(f"Closed connection to {server_name}")
    
    def close_all(self):
        """Close all open connections"""
        
        for server_name in list(self.connections.keys()):
            self.close_connection(server_name)
