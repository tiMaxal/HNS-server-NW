"""
NGINX Configuration Manager

Generates and manages NGINX server blocks for HNS and ICANN domains.
Handles both static sites and proxy configurations.
"""

import os
import subprocess
from typing import Dict, Optional
import logging

logger = logging.getLogger('registrAuto.nginx')


class NginxManager:
    """Manages NGINX configuration generation and deployment"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.nginx_config = config.get('nginx', {})
        self.sites_available = self.nginx_config.get('sites_available', '/etc/nginx/sites-available')
        self.sites_enabled = self.nginx_config.get('sites_enabled', '/etc/nginx/sites-enabled')
        self.defaults = config.get('defaults', {})
    
    def create_site_config(self, domain: str, domain_type: str, source_path: str,
                          ssl_cert: str, ssl_key: str) -> bool:
        """Create NGINX config for static website
        
        Args:
            domain: Domain name
            domain_type: 'hns' or 'icann'
            source_path: Path to website files
            ssl_cert: Path to SSL certificate
            ssl_key: Path to SSL private key
        """
        server_name = self._get_server_name(domain, domain_type)
        config_content = self._generate_site_config(
            server_name=server_name,
            root_path=source_path,
            ssl_cert=ssl_cert,
            ssl_key=ssl_key
        )
        
        return self._write_config(domain, config_content)
    
    def create_proxy_config(self, domain: str, domain_type: str, target_url: str,
                           ssl_cert: str, ssl_key: str) -> bool:
        """Create NGINX config for proxy/mirror
        
        Args:
            domain: Source domain
            domain_type: 'hns' or 'icann'
            target_url: Target URL to proxy to
            ssl_cert: Path to SSL certificate
            ssl_key: Path to SSL private key
        """
        server_name = self._get_server_name(domain, domain_type)
        config_content = self._generate_proxy_config(
            server_name=server_name,
            target_url=target_url,
            ssl_cert=ssl_cert,
            ssl_key=ssl_key
        )
        
        return self._write_config(domain, config_content)
    
    def _get_server_name(self, domain: str, domain_type: str) -> str:
        """Generate server_name directive
        
        For HNS: domain and *.domain (wildcard SLD)
        For ICANN: just the domain
        """
        if domain_type == 'hns':
            return f"{domain} *.{domain}"
        else:
            return domain
    
    def _generate_site_config(self, server_name: str, root_path: str,
                             ssl_cert: str, ssl_key: str) -> str:
        """Generate NGINX configuration for static site"""
        
        # Optional features from defaults
        html_ext_handling = ""
        if self.defaults.get('enable_html_ext', True):
            html_ext_handling = """
    location / {
        try_files $uri $uri/ @htmlext;
    }

    location ~ \\.html$ {
        try_files $uri =404;
    }

    location @htmlext {
        rewrite ^(.*)$ $1.html last;
    }"""
        else:
            html_ext_handling = """
    location / {
        try_files $uri $uri/ =404;
    }"""
        
        error_page = ""
        if self.defaults.get('404_page', True):
            error_page = """
    error_page 404 /404.html;
    location = /404.html {
        internal;
    }"""
        
        # HNS wallet address location block (standard)
        hns_wallet = """
    location = /.well-known/wallets/HNS {
        add_header Cache-Control 'must-revalidate';
        add_header Content-Type text/plain;
    }"""
        
        config = f"""server {{
    listen 80;
    listen [::]:80;
    listen 443 ssl;
    listen [::]:443 ssl;
    
    server_name {server_name};
    root {root_path};
    index index.html index.htm;
    
    ssl_certificate {ssl_cert};
    ssl_certificate_key {ssl_key};
{html_ext_handling}
{error_page}
{hns_wallet}
}}
"""
        return config
    
    def _generate_proxy_config(self, server_name: str, target_url: str,
                              ssl_cert: str, ssl_key: str) -> str:
        """Generate NGINX configuration for proxy"""
        
        config = f"""server {{
    listen 80;
    listen [::]:80;
    listen 443 ssl;
    listen [::]:443 ssl;
    
    server_name {server_name};
    
    ssl_certificate {ssl_cert};
    ssl_certificate_key {ssl_key};
    
    location / {{
        proxy_pass {target_url};
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_redirect off;
        
        # Handle WebSocket connections
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }}
    
    # HNS wallet address support
    location = /.well-known/wallets/HNS {{
        add_header Cache-Control 'must-revalidate';
        add_header Content-Type text/plain;
    }}
}}
"""
        return config
    
    def _write_config(self, domain: str, config_content: str) -> bool:
        """Write NGINX config file and create symlink"""
        config_file = os.path.join(self.sites_available, domain)
        enabled_link = os.path.join(self.sites_enabled, domain)
        
        try:
            # Ensure directories exist
            os.makedirs(self.sites_available, exist_ok=True)
            os.makedirs(self.sites_enabled, exist_ok=True)
            
            # Write config file
            with open(config_file, 'w') as f:
                f.write(config_content)
            
            logger.info(f"Wrote NGINX config to {config_file}")
            
            # Create symlink if it doesn't exist
            if not os.path.exists(enabled_link):
                os.symlink(config_file, enabled_link)
                logger.info(f"Created symlink at {enabled_link}")
            
            return True
        
        except PermissionError:
            logger.error(f"Permission denied writing to {config_file}. Run with sudo?")
            return False
        except Exception as e:
            logger.error(f"Failed to write config: {e}")
            return False
    
    def reload_nginx(self) -> bool:
        """Reload NGINX to apply configuration changes"""
        try:
            # Test configuration first
            result = subprocess.run(
                ['nginx', '-t'],
                capture_output=True,
                text=True
            )
            
            if result.returncode != 0:
                logger.error(f"NGINX config test failed:\n{result.stderr}")
                return False
            
            # Reload NGINX
            result = subprocess.run(
                ['systemctl', 'reload', 'nginx'],
                capture_output=True,
                text=True
            )
            
            if result.returncode != 0:
                logger.error(f"NGINX reload failed:\n{result.stderr}")
                return False
            
            return True
        
        except FileNotFoundError:
            logger.warning("nginx or systemctl not found. Cannot reload automatically.")
            return False
        except Exception as e:
            logger.error(f"Failed to reload NGINX: {e}")
            return False
    
    def remove_site(self, domain: str) -> bool:
        """Remove NGINX configuration for a domain"""
        config_file = os.path.join(self.sites_available, domain)
        enabled_link = os.path.join(self.sites_enabled, domain)
        
        try:
            # Remove symlink
            if os.path.islink(enabled_link):
                os.unlink(enabled_link)
                logger.info(f"Removed symlink: {enabled_link}")
            
            # Remove config file
            if os.path.exists(config_file):
                os.remove(config_file)
                logger.info(f"Removed config: {config_file}")
            
            return True
        
        except Exception as e:
            logger.error(f"Failed to remove site config: {e}")
            return False
