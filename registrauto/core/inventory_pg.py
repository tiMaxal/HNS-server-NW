"""
Domain Inventory Manager - PostgreSQL Version

Tracks deployed domains in PostgreSQL database.
Stores configuration, SSL info, TLSA records, and deployment metadata.

Migrated from SQLite to PostgreSQL for production use and multi-server support.
"""

import psycopg2
from psycopg2 import sql, extras
import os
from typing import Dict, List, Optional
from datetime import datetime
import logging

logger = logging.getLogger('registrAuto.inventory')


class DomainInventory:
    """Manages domain deployment inventory in PostgreSQL"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.db_config = config.get('database', {})
        
        # PostgreSQL connection parameters
        self.db_host = self.db_config.get('host', 'localhost')
        self.db_port = self.db_config.get('port', 5432)
        self.db_name = self.db_config.get('database', 'registrauto')
        self.db_user = self.db_config.get('user', 'registrauto')
        self.db_password = self.db_config.get('password')
        
        # Connection pool (for future multi-threading)
        self._connection = None
    
    def _get_connection(self):
        """Get or create database connection"""
        if self._connection is None or self._connection.closed:
            self._connection = psycopg2.connect(
                host=self.db_host,
                port=self.db_port,
                database=self.db_name,
                user=self.db_user,
                password=self.db_password
            )
        return self._connection
    
    def _close_connection(self):
        """Close database connection"""
        if self._connection and not self._connection.closed:
            self._connection.close()
    
    def init_db(self):
        """Initialize database schema"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            # Create domains table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS domains (
                    id SERIAL PRIMARY KEY,
                    domain TEXT UNIQUE NOT NULL,
                    domain_type TEXT NOT NULL,
                    source_path TEXT,
                    proxy_target TEXT,
                    server TEXT NOT NULL,
                    ssl_cert TEXT,
                    ssl_key TEXT,
                    tlsa TEXT,
                    created_at TIMESTAMP NOT NULL,
                    updated_at TIMESTAMP NOT NULL,
                    status TEXT DEFAULT 'active'
                )
            ''')
            
            # Create deployments table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS deployments (
                    id SERIAL PRIMARY KEY,
                    domain_id INTEGER NOT NULL,
                    action TEXT NOT NULL,
                    timestamp TIMESTAMP NOT NULL,
                    details TEXT,
                    FOREIGN KEY (domain_id) REFERENCES domains(id) ON DELETE CASCADE
                )
            ''')
            
            # Create indexes for performance
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_domains_domain 
                ON domains(domain)
            ''')
            
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_domains_status 
                ON domains(status)
            ''')
            
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_domains_server 
                ON domains(server)
            ''')
            
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_deployments_domain_id 
                ON deployments(domain_id)
            ''')
            
            conn.commit()
            logger.info(f"Database initialized: {self.db_name}")
        
        except Exception as e:
            conn.rollback()
            logger.error(f"Failed to initialize database: {e}")
            raise
        finally:
            cursor.close()
    
    def add_domain(self, domain: str, domain_type: str, server: str,
                   source_path: Optional[str] = None,
                   proxy_target: Optional[str] = None,
                   ssl_cert: Optional[str] = None,
                   ssl_key: Optional[str] = None,
                   tlsa: Optional[str] = None) -> bool:
        """Add or update domain in inventory"""
        
        conn = self._get_connection()
        cursor = conn.cursor()
        
        now = datetime.utcnow()
        
        try:
            # Check if domain exists
            cursor.execute('SELECT id FROM domains WHERE domain = %s', (domain,))
            existing = cursor.fetchone()
            
            if existing:
                # Update existing domain
                cursor.execute('''
                    UPDATE domains
                    SET domain_type = %s,
                        source_path = %s,
                        proxy_target = %s,
                        server = %s,
                        ssl_cert = %s,
                        ssl_key = %s,
                        tlsa = %s,
                        updated_at = %s
                    WHERE domain = %s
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
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'active')
                    RETURNING id
                ''', (domain, domain_type, source_path, proxy_target,
                      server, ssl_cert, ssl_key, tlsa, now, now))
                
                domain_id = cursor.fetchone()[0]
                action = 'deployed'
            
            # Log deployment action
            cursor.execute('''
                INSERT INTO deployments (domain_id, action, timestamp, details)
                VALUES (%s, %s, %s, %s)
            ''', (domain_id, action, now, 
                  f"type={domain_type}, server={server}"))
            
            conn.commit()
            return True
        
        except Exception as e:
            conn.rollback()
            logger.error(f"Failed to add domain to inventory: {e}")
            return False
        finally:
            cursor.close()
    
    def get_domain(self, domain: str) -> Optional[Dict]:
        """Get domain information"""
        
        conn = self._get_connection()
        cursor = conn.cursor(cursor_factory=extras.RealDictCursor)
        
        try:
            cursor.execute('SELECT * FROM domains WHERE domain = %s', (domain,))
            row = cursor.fetchone()
            
            if row:
                return dict(row)
            return None
        
        finally:
            cursor.close()
    
    def list_all(self, server: Optional[str] = None,
                 domain_type: Optional[str] = None,
                 status: str = 'active') -> List[Dict]:
        """List all domains with optional filters"""
        
        conn = self._get_connection()
        cursor = conn.cursor(cursor_factory=extras.RealDictCursor)
        
        try:
            query = 'SELECT * FROM domains WHERE status = %s'
            params = [status]
            
            if server:
                query += ' AND server = %s'
                params.append(server)
            
            if domain_type:
                query += ' AND domain_type = %s'
                params.append(domain_type)
            
            query += ' ORDER BY domain'
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            return [dict(row) for row in rows]
        
        finally:
            cursor.close()
    
    def remove_domain(self, domain: str) -> bool:
        """Mark domain as inactive (soft delete)"""
        
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            now = datetime.utcnow()
            
            cursor.execute('''
                UPDATE domains
                SET status = 'inactive', updated_at = %s
                WHERE domain = %s
                RETURNING id
            ''', (now, domain))
            
            domain_id_row = cursor.fetchone()
            
            if domain_id_row:
                domain_id = domain_id_row[0]
                cursor.execute('''
                    INSERT INTO deployments (domain_id, action, timestamp, details)
                    VALUES (%s, 'removed', %s, '')
                ''', (domain_id, now))
            
            conn.commit()
            return True
        
        except Exception as e:
            conn.rollback()
            logger.error(f"Failed to remove domain: {e}")
            return False
        finally:
            cursor.close()
    
    def get_deployment_history(self, domain: str) -> List[Dict]:
        """Get deployment history for a domain"""
        
        conn = self._get_connection()
        cursor = conn.cursor(cursor_factory=extras.RealDictCursor)
        
        try:
            cursor.execute('''
                SELECT d.* FROM deployments d
                JOIN domains dom ON d.domain_id = dom.id
                WHERE dom.domain = %s
                ORDER BY d.timestamp DESC
            ''', (domain,))
            
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        
        finally:
            cursor.close()
    
    def get_stats(self) -> Dict:
        """Get inventory statistics"""
        
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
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
            
            return stats
        
        finally:
            cursor.close()
    
    def __del__(self):
        """Cleanup: close connection on deletion"""
        self._close_connection()


# Migration utility
def migrate_from_sqlite(sqlite_path: str, postgres_config: Dict) -> bool:
    """
    Migrate data from SQLite to PostgreSQL
    
    Args:
        sqlite_path: Path to SQLite database file
        postgres_config: PostgreSQL connection config
    
    Returns:
        True if successful
    """
    import sqlite3
    
    logger.info(f"Starting migration from {sqlite_path}")
    
    try:
        # Connect to SQLite
        sqlite_conn = sqlite3.connect(sqlite_path)
        sqlite_conn.row_factory = sqlite3.Row
        sqlite_cursor = sqlite_conn.cursor()
        
        # Initialize PostgreSQL
        pg_inventory = DomainInventory({'database': postgres_config})
        pg_inventory.init_db()
        
        # Migrate domains
        sqlite_cursor.execute('SELECT * FROM domains')
        domains = sqlite_cursor.fetchall()
        
        for domain in domains:
            pg_inventory.add_domain(
                domain=domain['domain'],
                domain_type=domain['domain_type'],
                server=domain['server'],
                source_path=domain['source_path'],
                proxy_target=domain['proxy_target'],
                ssl_cert=domain['ssl_cert'],
                ssl_key=domain['ssl_key'],
                tlsa=domain['tlsa']
            )
        
        logger.info(f"✓ Migrated {len(domains)} domains")
        
        sqlite_conn.close()
        return True
    
    except Exception as e:
        logger.error(f"Migration failed: {e}")
        return False


if __name__ == '__main__':
    # Test mode - check PostgreSQL connection
    import sys
    
    test_config = {
        'database': {
            'host': 'localhost',
            'port': 5432,
            'database': 'registrauto_test',
            'user': 'registrauto',
            'password': 'changeme'
        }
    }
    
    try:
        inventory = DomainInventory(test_config)
        inventory.init_db()
        print("✓ PostgreSQL connection successful")
        print(f"  Database: {inventory.db_name}@{inventory.db_host}")
    except Exception as e:
        print(f"✗ PostgreSQL connection failed: {e}")
        print("\nMake sure PostgreSQL is running and credentials are correct.")
        sys.exit(1)
