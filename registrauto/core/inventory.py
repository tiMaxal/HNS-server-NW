"""
Domain Inventory Manager

Tracks deployed domains in SQLite database.
Stores configuration, SSL info, TLSA records, and deployment metadata.
"""

import sqlite3
import os
from typing import Dict, List, Optional
from datetime import datetime
import logging

logger = logging.getLogger('registrAuto.inventory')


class DomainInventory:
    """Manages domain deployment inventory in SQLite"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.db_path = os.path.expanduser('~/.registrauto/domains.db')
        
        # Ensure directory exists
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
    
    def init_db(self):
        """Initialize database schema"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS domains (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                domain TEXT UNIQUE NOT NULL,
                domain_type TEXT NOT NULL,
                source_path TEXT,
                proxy_target TEXT,
                server TEXT NOT NULL,
                ssl_cert TEXT,
                ssl_key TEXT,
                tlsa TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                status TEXT DEFAULT 'active'
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS deployments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                domain_id INTEGER NOT NULL,
                action TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                details TEXT,
                FOREIGN KEY (domain_id) REFERENCES domains(id)
            )
        ''')
        
        conn.commit()
        conn.close()
        
        logger.info(f"Database initialized at {self.db_path}")
    
    def add_domain(self, domain: str, domain_type: str, server: str,
                   source_path: Optional[str] = None,
                   proxy_target: Optional[str] = None,
                   ssl_cert: Optional[str] = None,
                   ssl_key: Optional[str] = None,
                   tlsa: Optional[str] = None) -> bool:
        """Add or update domain in inventory"""
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        now = datetime.utcnow().isoformat()
        
        try:
            # Check if domain exists
            cursor.execute('SELECT id FROM domains WHERE domain = ?', (domain,))
            existing = cursor.fetchone()
            
            if existing:
                # Update existing domain
                cursor.execute('''
                    UPDATE domains
                    SET domain_type = ?,
                        source_path = ?,
                        proxy_target = ?,
                        server = ?,
                        ssl_cert = ?,
                        ssl_key = ?,
                        tlsa = ?,
                        updated_at = ?
                    WHERE domain = ?
                ''', (domain_type, source_path, proxy_target, server,
                      ssl_cert, ssl_key, tlsa, now, domain))
                
                domain_id = existing[0]
                action = 'updated'
            else:
                # Insert new domain
                cursor.execute('''
                    INSERT INTO domains (
                        domain, domain_type, source_path, proxy_target,
                        server, ssl_cert, ssl_key, tlsa,
                        created_at, updated_at, status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'active')
                ''', (domain, domain_type, source_path, proxy_target,
                      server, ssl_cert, ssl_key, tlsa, now, now))
                
                domain_id = cursor.lastrowid
                action = 'deployed'
            
            # Log deployment action
            cursor.execute('''
                INSERT INTO deployments (domain_id, action, timestamp, details)
                VALUES (?, ?, ?, ?)
            ''', (domain_id, action, now, 
                  f"type={domain_type}, server={server}"))
            
            conn.commit()
            conn.close()
            
            return True
        
        except Exception as e:
            logger.error(f"Failed to add domain to inventory: {e}")
            conn.close()
            return False
    
    def get_domain(self, domain: str) -> Optional[Dict]:
        """Get domain information"""
        
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM domains WHERE domain = ?', (domain,))
        row = cursor.fetchone()
        
        conn.close()
        
        if row:
            return dict(row)
        return None
    
    def list_all(self, server: Optional[str] = None,
                 domain_type: Optional[str] = None,
                 status: str = 'active') -> List[Dict]:
        """List all domains with optional filters"""
        
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        query = 'SELECT * FROM domains WHERE status = ?'
        params = [status]
        
        if server:
            query += ' AND server = ?'
            params.append(server)
        
        if domain_type:
            query += ' AND domain_type = ?'
            params.append(domain_type)
        
        query += ' ORDER BY domain'
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        
        conn.close()
        
        return [dict(row) for row in rows]
    
    def remove_domain(self, domain: str) -> bool:
        """Mark domain as inactive (soft delete)"""
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            now = datetime.utcnow().isoformat()
            
            cursor.execute('''
                UPDATE domains
                SET status = 'inactive', updated_at = ?
                WHERE domain = ?
            ''', (now, domain))
            
            # Get domain_id for logging
            cursor.execute('SELECT id FROM domains WHERE domain = ?', (domain,))
            domain_id = cursor.fetchone()
            
            if domain_id:
                cursor.execute('''
                    INSERT INTO deployments (domain_id, action, timestamp, details)
                    VALUES (?, 'removed', ?, '')
                ''', (domain_id[0], now))
            
            conn.commit()
            conn.close()
            
            return True
        
        except Exception as e:
            logger.error(f"Failed to remove domain: {e}")
            conn.close()
            return False
    
    def get_deployment_history(self, domain: str) -> List[Dict]:
        """Get deployment history for a domain"""
        
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT d.* FROM deployments d
            JOIN domains dom ON d.domain_id = dom.id
            WHERE dom.domain = ?
            ORDER BY d.timestamp DESC
        ''', (domain,))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]
    
    def get_stats(self) -> Dict:
        """Get inventory statistics"""
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        stats = {}
        
        # Total domains
        cursor.execute("SELECT COUNT(*) FROM domains WHERE status = 'active'")
        stats['total'] = cursor.fetchone()[0]
        
        # By type
        cursor.execute('''
            SELECT domain_type, COUNT(*) as count
            FROM domains
            WHERE status = 'active'
            GROUP BY domain_type
        ''')
        stats['by_type'] = {row[0]: row[1] for row in cursor.fetchall()}
        
        # By server
        cursor.execute('''
            SELECT server, COUNT(*) as count
            FROM domains
            WHERE status = 'active'
            GROUP BY server
        ''')
        stats['by_server'] = {row[0]: row[1] for row in cursor.fetchall()}
        
        conn.close()
        
        return stats
