"""
registrAuto - Core Deployment CLI

Unified tool for deploying and managing HNS/ICANN websites.
Consolidates functionality from bash scripts: new, addsld, proxy, redirect, etc.

Usage:
    python deploy.py init                           # Initialize config
    python deploy.py new <domain> [options]         # Deploy new HNS site
    python deploy.py proxy <domain> <target> [opts] # Setup proxy
    python deploy.py list                           # Show all deployments
    python deploy.py sync <domain>                  # Sync to backup server
"""

import argparse
import sys
import os
import yaml
import subprocess
import shutil
import fnmatch
from pathlib import Path
from typing import Dict, Optional, List
import logging

# Import local modules
from .nginx_manager import NginxManager
from .ssl_manager import SSLManager
from .inventory import DomainInventory

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('registrAuto')


def filter_web_files(source_dir: str, dest_dir: str, full_clone: bool = False) -> int:
    """
    Copy only web content files from source to destination (case-insensitive).
    
    This handles Windows (case-insensitive) to Linux (case-sensitive) deployments.
    
    Args:
        source_dir: Source directory path
        dest_dir: Destination directory path
        full_clone: If True, copy everything. If False, only copy web files
        
    Returns:
        Number of files copied
    """
    if full_clone:
        shutil.copytree(source_dir, dest_dir, dirs_exist_ok=True)
        return sum(1 for _ in Path(dest_dir).rglob('*') if _.is_file())
    
    # Web content patterns (case-insensitive)
    web_patterns = [
        'index.html', 'index.htm',
        'html/*', 'HTML/*',
        'css/*', 'CSS/*',
        'js/*', 'JS/*', 'javascript/*', 'JAVASCRIPT/*',
        'images/*', 'IMAGES/*', 'img/*', 'IMG/*',
        'assets/*', 'ASSETS/*',
        'fonts/*', 'FONTS/*',
        'media/*', 'MEDIA/*',
        '*.html', '*.htm', '*.css', '*.js',
        '*.png', '*.jpg', '*.jpeg', '*.gif', '*.svg', '*.webp', '*.ico',
        '*.woff', '*.woff2', '*.ttf', '*.eot',
        '*.mp4', '*.webm', '*.mp3', '*.wav'
    ]
    
    files_copied = 0
    source_path = Path(source_dir)
    dest_path = Path(dest_dir)
    dest_path.mkdir(parents=True, exist_ok=True)
    
    # Walk through source directory
    for root, dirs, files in os.walk(source_dir):
        rel_path = Path(root).relative_to(source_path)
        
        # Check if this directory matches web patterns
        dir_matches = False
        for pattern in web_patterns:
            if '/' in pattern:
                dir_pattern = pattern.split('/')[0]
                if fnmatch.fnmatch(str(rel_path).lower(), dir_pattern.lower()):
                    dir_matches = True
                    break
        
        # If we're in a non-matching subdirectory, skip it
        if rel_path != Path('.') and not dir_matches:
            # Check if any parent directory matches
            parent_matches = False
            for parent in rel_path.parents:
                if parent == Path('.'):
                    continue
                for pattern in web_patterns:
                    if '/' in pattern:
                        dir_pattern = pattern.split('/')[0]
                        if fnmatch.fnmatch(str(parent).lower(), dir_pattern.lower()):
                            parent_matches = True
                            break
                if parent_matches:
                    break
            
            if not parent_matches and rel_path != Path('.'):
                continue
        
        # Copy matching files
        for file in files:
            file_lower = file.lower()
            should_copy = False
            
            # Check against patterns
            for pattern in web_patterns:
                if '/' not in pattern:  # File pattern
                    if fnmatch.fnmatch(file_lower, pattern.lower()):
                        should_copy = True
                        break
            
            # Special case: index files in root
            if rel_path == Path('.') and file_lower in ['index.html', 'index.htm']:
                should_copy = True
            
            if should_copy:
                src_file = Path(root) / file
                dst_file = dest_path / rel_path / file
                dst_file.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_file, dst_file)
                files_copied += 1
                logger.debug(f"Copied: {rel_path / file}")
    
    return files_copied


class RegistrAuto:
    """Main deployment orchestrator"""
    
    def __init__(self, config_path: Optional[str] = None):
        self.config_path = config_path or os.path.expanduser('~/.registrauto/config.yaml')
        self.config = self.load_config()
        self.nginx_mgr = NginxManager(self.config)
        self.ssl_mgr = SSLManager(self.config)
        self.inventory = DomainInventory(self.config)
    
    def load_config(self) -> Dict:
        """Load configuration from YAML file"""
        if not os.path.exists(self.config_path):
            logger.warning(f"Config not found at {self.config_path}. Run 'init' first.")
            return self.get_default_config()
        
        with open(self.config_path, 'r') as f:
            return yaml.safe_load(f)
    
    def get_default_config(self) -> Dict:
        """Return default configuration"""
        return {
            'servers': {
                'local': {
                    'host': 'localhost',
                    'type': 'local',
                    'primary': True
                }
            },
            'nginx': {
                'sites_available': '/etc/nginx/sites-available',
                'sites_enabled': '/etc/nginx/sites-enabled',
                'ssl_path': '/etc/ssl'
            },
            'defaults': {
                'web_root': '/var/www',
                'enable_html_ext': True,
                '404_page': True
            },
            'shakestation': {
                'api_key': None,
                'auto_accept': {
                    'enabled': False,
                    'threshold_percent': 70
                }
            }
        }
    
    def init(self) -> bool:
        """Initialize configuration directory and files"""
        config_dir = os.path.dirname(self.config_path)
        os.makedirs(config_dir, exist_ok=True)
        
        if os.path.exists(self.config_path):
            logger.warning(f"Config already exists at {self.config_path}")
            response = input("Overwrite? (y/N): ")
            if response.lower() != 'y':
                return False
        
        config = self.get_default_config()
        
        with open(self.config_path, 'w') as f:
            yaml.dump(config, f, default_flow_style=False, sort_keys=False)
        
        logger.info(f"✓ Created config at {self.config_path}")
        logger.info(f"✓ Edit this file to customize your setup")
        
        # Initialize inventory database
        self.inventory.init_db()
        logger.info(f"✓ Initialized domain inventory")
        
        return True
    
    def deploy_new(self, domain: str, source_path: str, 
                   server: str = 'local', domain_type: str = 'hns') -> bool:
        """Deploy a new static website
        
        Args:
            domain: Domain name (e.g., 'timax' for HNS, 'example.com' for ICANN)
            source_path: Path to website files
            server: Server name from config
            domain_type: 'hns' or 'icann'
        """
        logger.info(f"Deploying {domain_type.upper()} domain: {domain}")
        
        # Validate source path
        if not os.path.exists(source_path):
            logger.error(f"Source path does not exist: {source_path}")
            return False
        
        # Generate SSL certificate
        ssl_info = self.ssl_mgr.generate_cert(domain, domain_type)
        if not ssl_info:
            logger.error("Failed to generate SSL certificate")
            return False
        
        logger.info(f"✓ Generated SSL certificate")
        if domain_type == 'hns':
            logger.info(f"📝 TLSA Record: {ssl_info['tlsa']}")
            logger.info(f"   Add this to your HNS domain's DNS records")
        
        # Generate NGINX config
        config_created = self.nginx_mgr.create_site_config(
            domain=domain,
            domain_type=domain_type,
            source_path=source_path,
            ssl_cert=ssl_info['cert_path'],
            ssl_key=ssl_info['key_path']
        )
        
        if not config_created:
            logger.error("Failed to create NGINX configuration")
            return False
        
        logger.info(f"✓ Created NGINX configuration")
        
        # Reload NGINX
        if self.nginx_mgr.reload_nginx():
            logger.info(f"✓ Reloaded NGINX")
        else:
            logger.warning("Failed to reload NGINX - you may need to do this manually")
        
        # Add to inventory
        self.inventory.add_domain(
            domain=domain,
            domain_type=domain_type,
            source_path=source_path,
            server=server,
            ssl_cert=ssl_info['cert_path'],
            tlsa=ssl_info.get('tlsa')
        )
        
        logger.info(f"✓ Added to inventory")
        logger.info(f"🎉 Deployment complete for {domain}")
        
        if domain_type == 'hns':
            logger.info(f"\n📋 Next steps:")
            logger.info(f"   1. Add A record pointing to your server IP")
            logger.info(f"   2. Add TLSA record (shown above)")
            logger.info(f"   3. Test: https://{domain}/")
        
        return True
    
    def deploy_proxy(self, domain: str, target_url: str,
                    server: str = 'local', domain_type: str = 'hns') -> bool:
        """Deploy a proxy (mirror) configuration
        
        Args:
            domain: Source domain (HNS or ICANN)
            target_url: Target URL to proxy to
            server: Server name from config
            domain_type: 'hns' or 'icann'
        """
        logger.info(f"Setting up proxy: {domain} -> {target_url}")
        
        # Generate SSL certificate
        ssl_info = self.ssl_mgr.generate_cert(domain, domain_type)
        if not ssl_info:
            logger.error("Failed to generate SSL certificate")
            return False
        
        logger.info(f"✓ Generated SSL certificate")
        if domain_type == 'hns':
            logger.info(f"📝 TLSA Record: {ssl_info['tlsa']}")
        
        # Generate NGINX proxy config
        config_created = self.nginx_mgr.create_proxy_config(
            domain=domain,
            domain_type=domain_type,
            target_url=target_url,
            ssl_cert=ssl_info['cert_path'],
            ssl_key=ssl_info['key_path']
        )
        
        if not config_created:
            logger.error("Failed to create NGINX proxy configuration")
            return False
        
        logger.info(f"✓ Created NGINX proxy configuration")
        
        # Reload NGINX
        if self.nginx_mgr.reload_nginx():
            logger.info(f"✓ Reloaded NGINX")
        else:
            logger.warning("Failed to reload NGINX")
        
        # Add to inventory
        self.inventory.add_domain(
            domain=domain,
            domain_type=domain_type,
            proxy_target=target_url,
            server=server,
            ssl_cert=ssl_info['cert_path'],
            tlsa=ssl_info.get('tlsa')
        )
        
        logger.info(f"🎉 Proxy setup complete: {domain} -> {target_url}")
        return True
    
    def list_domains(self) -> List[Dict]:
        """List all deployed domains"""
        domains = self.inventory.list_all()
        
        if not domains:
            logger.info("No domains found. Deploy your first site with 'deploy.py new'")
            return []
        
        logger.info(f"\n{'='*80}")
        logger.info(f"{'DOMAIN':<20} {'TYPE':<8} {'SERVER':<12} {'STATUS':<10} {'PATH/TARGET'}")
        logger.info(f"{'='*80}")
        
        for domain in domains:
            path_or_target = domain.get('source_path') or domain.get('proxy_target', 'N/A')
            logger.info(
                f"{domain['domain']:<20} "
                f"{domain['domain_type']:<8} "
                f"{domain['server']:<12} "
                f"{'Active':<10} "
                f"{path_or_target}"
            )
        
        logger.info(f"{'='*80}\n")
        logger.info(f"Total: {len(domains)} domain(s)")
        
        return domains
    
    def show_tlsa(self, domain: str) -> Optional[str]:
        """Show TLSA record for a domain"""
        domain_info = self.inventory.get_domain(domain)
        
        if not domain_info:
            logger.error(f"Domain not found: {domain}")
            return None
        
        tlsa = domain_info.get('tlsa')
        if not tlsa:
            logger.warning(f"No TLSA record found for {domain}")
            return None
        
        logger.info(f"\nTLSA Record for {domain}:")
        logger.info(f"  {tlsa}")
        logger.info(f"\nAdd this to your HNS domain's DNS records\n")
        
        return tlsa


def main():
    """Main CLI entry point"""
    parser = argparse.ArgumentParser(
        description='registrAuto - Simplified HNS Website Management',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Commands')
    
    # init command
    subparsers.add_parser('init', help='Initialize configuration')
    
    # new command
    new_parser = subparsers.add_parser('new', help='Deploy new static website')
    new_parser.add_argument('domain', help='Domain name')
    new_parser.add_argument('--source', '-s', required=True, help='Path to website files')
    new_parser.add_argument('--server', default='local', help='Server name (default: local)')
    new_parser.add_argument('--type', choices=['hns', 'icann'], default='hns', 
                          help='Domain type (default: hns)')
    
    # proxy command
    proxy_parser = subparsers.add_parser('proxy', help='Setup proxy/mirror')
    proxy_parser.add_argument('domain', help='Source domain')
    proxy_parser.add_argument('target', help='Target URL to proxy to')
    proxy_parser.add_argument('--server', default='local', help='Server name')
    proxy_parser.add_argument('--type', choices=['hns', 'icann'], default='hns',
                            help='Domain type (default: hns)')
    
    # list command
    subparsers.add_parser('list', help='List all deployed domains')
    
    # tlsa command
    tlsa_parser = subparsers.add_parser('tlsa', help='Show TLSA record for domain')
    tlsa_parser.add_argument('domain', help='Domain name')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    # Initialize registrAuto
    app = RegistrAuto()
    
    # Execute command
    try:
        if args.command == 'init':
            success = app.init()
            sys.exit(0 if success else 1)
        
        elif args.command == 'new':
            success = app.deploy_new(
                domain=args.domain,
                source_path=args.source,
                server=args.server,
                domain_type=args.type
            )
            sys.exit(0 if success else 1)
        
        elif args.command == 'proxy':
            success = app.deploy_proxy(
                domain=args.domain,
                target_url=args.target,
                server=args.server,
                domain_type=args.type
            )
            sys.exit(0 if success else 1)
        
        elif args.command == 'list':
            app.list_domains()
            sys.exit(0)
        
        elif args.command == 'tlsa':
            tlsa = app.show_tlsa(args.domain)
            sys.exit(0 if tlsa else 1)
    
    except KeyboardInterrupt:
        logger.info("\nOperation cancelled by user")
        sys.exit(130)
    except Exception as e:
        logger.error(f"Error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
