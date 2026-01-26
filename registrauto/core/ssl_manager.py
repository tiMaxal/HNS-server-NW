"""
SSL Certificate Manager

Handles SSL certificate generation for HNS (self-signed) and ICANN (Let's Encrypt).
Generates TLSA records for HNS domains.
"""

import os
import subprocess
import hashlib
from typing import Dict, Optional
import logging

logger = logging.getLogger('registrAuto.ssl')


class SSLManager:
    """Manages SSL certificate generation and TLSA records"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.nginx_config = config.get('nginx', {})
        self.ssl_path = self.nginx_config.get('ssl_path', '/etc/ssl')
    
    def generate_cert(self, domain: str, domain_type: str) -> Optional[Dict]:
        """Generate SSL certificate
        
        Args:
            domain: Domain name
            domain_type: 'hns' or 'icann'
        
        Returns:
            Dict with cert_path, key_path, and tlsa (for HNS)
        """
        if domain_type == 'hns':
            return self._generate_self_signed(domain)
        else:
            return self._generate_letsencrypt(domain)
    
    def _generate_self_signed(self, domain: str) -> Optional[Dict]:
        """Generate self-signed certificate for HNS domain with wildcard SLD support"""
        
        cert_path = os.path.join(self.ssl_path, f"{domain}.crt")
        key_path = os.path.join(self.ssl_path, f"{domain}.key")
        
        # OpenSSL command to generate self-signed cert with wildcard
        cmd = [
            'openssl', 'req', '-x509',
            '-newkey', 'rsa:4096',
            '-sha256',
            '-days', '365',
            '-nodes',
            '-keyout', key_path,
            '-out', cert_path,
            '-extensions', 'ext',
            '-config', '/dev/stdin',
            '-subj', f'/CN=*.{domain}'
        ]
        
        # OpenSSL configuration for extensions
        config_input = f"""[req]
distinguished_name=req
[ext]
keyUsage=critical,digitalSignature,keyEncipherment
extendedKeyUsage=serverAuth
basicConstraints=critical,CA:FALSE
subjectAltName=DNS:{domain},DNS:*.{domain}
"""
        
        try:
            # Ensure SSL directory exists
            os.makedirs(self.ssl_path, exist_ok=True)
            
            result = subprocess.run(
                cmd,
                input=config_input,
                text=True,
                capture_output=True
            )
            
            if result.returncode != 0:
                logger.error(f"Failed to generate certificate:\n{result.stderr}")
                return None
            
            # Generate TLSA record
            tlsa = self._generate_tlsa(cert_path)
            
            return {
                'cert_path': cert_path,
                'key_path': key_path,
                'tlsa': tlsa,
                'type': 'self-signed',
                'domain': domain
            }
        
        except Exception as e:
            logger.error(f"Certificate generation failed: {e}")
            return None
    
    def _generate_letsencrypt(self, domain: str) -> Optional[Dict]:
        """Generate Let's Encrypt certificate for ICANN domain
        
        Note: Requires certbot to be installed and domain A record to be set
        """
        
        try:
            # Check if certbot is available
            result = subprocess.run(
                ['which', 'certbot'],
                capture_output=True
            )
            
            if result.returncode != 0:
                logger.warning("certbot not found. Falling back to self-signed cert.")
                logger.warning("Install certbot: sudo apt install certbot python3-certbot-nginx")
                return self._generate_self_signed(domain)
            
            # Run certbot
            cmd = [
                'certbot', 'certonly',
                '--nginx',
                '-d', domain,
                '--non-interactive',
                '--agree-tos',
                '--email', self.config.get('email', 'admin@localhost')
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True
            )
            
            if result.returncode != 0:
                logger.error(f"Certbot failed:\n{result.stderr}")
                logger.warning("Falling back to self-signed certificate")
                return self._generate_self_signed(domain)
            
            cert_path = f"/etc/letsencrypt/live/{domain}/fullchain.pem"
            key_path = f"/etc/letsencrypt/live/{domain}/privkey.pem"
            
            return {
                'cert_path': cert_path,
                'key_path': key_path,
                'type': 'letsencrypt',
                'domain': domain
            }
        
        except Exception as e:
            logger.error(f"Let's Encrypt generation failed: {e}")
            logger.warning("Falling back to self-signed certificate")
            return self._generate_self_signed(domain)
    
    def _generate_tlsa(self, cert_path: str) -> str:
        """Generate TLSA record (3 1 1) from certificate public key
        
        TLSA record format: 3 1 1 <SHA256 hash of public key>
        3 = DANE-EE (Domain Issued Certificate)
        1 = Public key
        1 = SHA-256
        """
        try:
            # Extract public key from certificate
            result = subprocess.run(
                ['openssl', 'x509', '-in', cert_path, '-pubkey', '-noout'],
                capture_output=True,
                text=True
            )
            
            if result.returncode != 0:
                logger.error("Failed to extract public key")
                return ""
            
            pubkey_pem = result.stdout
            
            # Convert public key to DER format
            result = subprocess.run(
                ['openssl', 'pkey', '-pubin', '-outform', 'der'],
                input=pubkey_pem,
                capture_output=True,
                text=False
            )
            
            if result.returncode != 0:
                logger.error("Failed to convert public key to DER")
                return ""
            
            pubkey_der = result.stdout
            
            # Calculate SHA-256 hash
            sha256_hash = hashlib.sha256(pubkey_der).hexdigest().upper()
            
            # Format as TLSA record
            tlsa = f"3 1 1 {sha256_hash}"
            
            return tlsa
        
        except Exception as e:
            logger.error(f"TLSA generation failed: {e}")
            return ""
    
    def renew_cert(self, domain: str, domain_type: str) -> bool:
        """Renew SSL certificate (mainly for Let's Encrypt)"""
        
        if domain_type == 'icann':
            try:
                result = subprocess.run(
                    ['certbot', 'renew', '--cert-name', domain],
                    capture_output=True,
                    text=True
                )
                
                if result.returncode == 0:
                    logger.info(f"Certificate renewed for {domain}")
                    return True
                else:
                    logger.error(f"Renewal failed:\n{result.stderr}")
                    return False
            
            except Exception as e:
                logger.error(f"Renewal error: {e}")
                return False
        else:
            # For HNS, regenerate self-signed cert
            logger.info(f"Regenerating self-signed cert for {domain}")
            return self._generate_self_signed(domain) is not None
    
    def get_cert_expiry(self, cert_path: str) -> Optional[str]:
        """Get certificate expiration date"""
        try:
            result = subprocess.run(
                ['openssl', 'x509', '-in', cert_path, '-noout', '-enddate'],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                # Parse output: "notAfter=Jan 26 12:00:00 2027 GMT"
                expiry = result.stdout.strip().split('=')[1]
                return expiry
            
            return None
        
        except Exception as e:
            logger.error(f"Failed to get expiry: {e}")
            return None
