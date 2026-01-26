# PostgreSQL Setup Guide for registrAuto

## Why PostgreSQL?

- **Multi-user support:** Better than SQLite for concurrent access
- **Production-ready:** Industry standard for web applications
- **Transferable skills:** Knowledge applies to other projects
- **Better performance:** Optimized for complex queries
- **Remote access:** Can connect from multiple servers

---

## Installation

### Ubuntu 24.04 LTS (On GCP VM)

```bash
# Update package list
sudo apt update

# Install PostgreSQL
sudo apt install -y postgresql postgresql-contrib

# Start and enable service
sudo systemctl start postgresql
sudo systemctl enable postgresql

# Check status
sudo systemctl status postgresql
```

### Windows (For Local Development)

**Option A: WSL2 (Recommended)**
```powershell
# Install WSL2 if not already
wsl --install

# Then follow Ubuntu instructions above in WSL
```

**Option B: Native Windows**
1. Download from [postgresql.org/download/windows](https://www.postgresql.org/download/windows/)
2. Run installer (PostgreSQL 16)
3. Remember the password you set for `postgres` user

---

## Initial Configuration

### 1. Create Database & User

```bash
# Switch to postgres user
sudo -u postgres psql

# In PostgreSQL prompt:
CREATE DATABASE registrauto;
CREATE USER registrauto WITH ENCRYPTED PASSWORD 'your_secure_password_here';
GRANT ALL PRIVILEGES ON DATABASE registrauto TO registrauto;

# Grant schema permissions (PostgreSQL 15+)
\c registrauto
GRANT ALL ON SCHEMA public TO registrauto;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO registrauto;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO registrauto;

# Exit
\q
```

### 2. Configure Remote Access (If Needed)

Edit PostgreSQL config:
```bash
sudo nano /etc/postgresql/16/main/postgresql.conf
```

Find and change:
```
listen_addresses = 'localhost'  # Change to '*' for remote access
```

Edit client authentication:
```bash
sudo nano /etc/postgresql/16/main/pg_hba.conf
```

Add line (for specific IP or network):
```
host    registrauto    registrauto    192.168.1.0/24    md5
# Or for GCP internal network:
host    registrauto    registrauto    10.128.0.0/20     md5
```

Restart PostgreSQL:
```bash
sudo systemctl restart postgresql
```

### 3. Test Connection

```bash
# Local test
psql -U registrauto -d registrauto -h localhost

# Remote test (from another machine)
psql -U registrauto -d registrauto -h YOUR_VM_IP
```

---

## registrAuto Configuration

### Update ~/.registrauto/config.yaml

```yaml
# Add database section
database:
  type: postgresql  # or 'sqlite' for testing
  
  # PostgreSQL settings
  host: localhost  # Or VM IP for remote
  port: 5432
  database: registrauto
  user: registrauto
  password: 'your_secure_password_here'  # Store securely!
  
  # Connection pool (advanced)
  min_connections: 1
  max_connections: 10

# Rest of config...
servers:
  gcp:
    host: 34.83.xxx.xxx
    type: cloud
    primary: true
```

### Secure Password Storage

**Option 1: Environment Variable**
```bash
export REGISTRAUTO_DB_PASSWORD='your_password'
```

In config.yaml:
```yaml
database:
  password: ${REGISTRAUTO_DB_PASSWORD}
```

**Option 2: Keyring (Most Secure)**
```python
# Run once to store password
import keyring
keyring.set_password('registrauto', 'database', 'your_password')
```

Then in config:
```yaml
database:
  password: keyring://registrauto/database
```

---

## Migration from SQLite

If you already have data in SQLite:

```bash
cd /opt/hns-server/registrauto/core

# Run migration script
python3 -c "
from inventory_pg import migrate_from_sqlite

sqlite_path = '~/.registrauto/domains.db'
postgres_config = {
    'host': 'localhost',
    'port': 5432,
    'database': 'registrauto',
    'user': 'registrauto',
    'password': 'your_password'
}

migrate_from_sqlite(sqlite_path, postgres_config)
"
```

---

## Common Commands

### PostgreSQL Management

```bash
# List databases
sudo -u postgres psql -c "\l"

# List users
sudo -u postgres psql -c "\du"

# Connect to database
psql -U registrauto -d registrauto

# Backup database
pg_dump -U registrauto registrauto > backup_$(date +%Y%m%d).sql

# Restore from backup
psql -U registrauto registrauto < backup_20260126.sql

# View table structure
\d domains
\d deployments

# View all tables
\dt

# Count records
SELECT COUNT(*) FROM domains;

# View recent deployments
SELECT domain, action, timestamp FROM deployments ORDER BY timestamp DESC LIMIT 10;
```

### From registrAuto

```bash
# Test connection
cd /opt/hns-server/registrauto/core
python3 inventory_pg.py

# Initialize database (creates tables)
python3 deploy.py init

# View inventory
python3 deploy.py list
```

---

## Troubleshooting

### Connection Refused

**Problem:** `psql: error: connection to server at "localhost", port 5432 failed`

**Solutions:**
```bash
# Check if PostgreSQL is running
sudo systemctl status postgresql

# Start if stopped
sudo systemctl start postgresql

# Check if listening on correct port
sudo netstat -tulpn | grep 5432
```

### Authentication Failed

**Problem:** `FATAL: password authentication failed for user "registrauto"`

**Solutions:**
```bash
# Reset password
sudo -u postgres psql
ALTER USER registrauto WITH PASSWORD 'new_password';
\q

# Check pg_hba.conf has correct auth method
sudo nano /etc/postgresql/16/main/pg_hba.conf
# Should have: local   all   registrauto   md5
sudo systemctl restart postgresql
```

### Permission Denied on Tables

**Problem:** `ERROR: permission denied for table domains`

**Solutions:**
```sql
-- Connect as postgres user
sudo -u postgres psql registrauto

-- Grant all permissions
GRANT ALL ON SCHEMA public TO registrauto;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO registrauto;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO registrauto;

-- For future tables
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO registrauto;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO registrauto;
```

### Can't Connect Remotely

**Problem:** Connection times out from remote machine

**Solutions:**
```bash
# 1. Check firewall
sudo ufw allow 5432/tcp

# 2. Check GCP firewall rules
# Add rule allowing port 5432 from your IP

# 3. Verify PostgreSQL is listening
sudo netstat -tulpn | grep 5432
# Should show 0.0.0.0:5432 (not 127.0.0.1:5432)

# 4. Check pg_hba.conf allows your IP
sudo nano /etc/postgresql/16/main/pg_hba.conf
# Add: host  registrauto  registrauto  YOUR_IP/32  md5
```

---

## Performance Optimization

### For Production Use

```sql
-- Connect as postgres
sudo -u postgres psql registrauto

-- Analyze tables for better query plans
ANALYZE;

-- Create additional indexes if needed
CREATE INDEX idx_domains_created_at ON domains(created_at);
CREATE INDEX idx_deployments_timestamp ON deployments(timestamp);

-- Enable query logging (for debugging)
ALTER DATABASE registrauto SET log_statement = 'all';
```

### Monitoring

```bash
# Check database size
sudo -u postgres psql -c "SELECT pg_size_pretty(pg_database_size('registrauto'));"

# Check table sizes
sudo -u postgres psql registrauto -c "\dt+"

# Check active connections
sudo -u postgres psql -c "SELECT count(*) FROM pg_stat_activity WHERE datname='registrauto';"
```

---

## Backup Strategy

### Automated Daily Backups

Create `/opt/registrauto-backup.sh`:
```bash
#!/bin/bash
BACKUP_DIR="/opt/backups/registrauto"
DATE=$(date +%Y%m%d_%H%M%S)

mkdir -p $BACKUP_DIR

# Dump database
pg_dump -U registrauto registrauto | gzip > $BACKUP_DIR/registrauto_$DATE.sql.gz

# Keep only last 30 days
find $BACKUP_DIR -name "registrauto_*.sql.gz" -mtime +30 -delete

echo "Backup completed: $DATE"
```

Make executable and add to cron:
```bash
chmod +x /opt/registrauto-backup.sh

# Add to crontab (daily at 2 AM)
(crontab -l 2>/dev/null; echo "0 2 * * * /opt/registrauto-backup.sh") | crontab -
```

---

## Security Best Practices

1. **Strong Password:** Use 16+ character password with mixed characters
2. **Limited Access:** Only allow connections from trusted IPs
3. **SSL/TLS:** Enable SSL for remote connections (see PostgreSQL docs)
4. **Regular Updates:** Keep PostgreSQL updated
5. **Backups:** Automate and test restores
6. **Monitoring:** Set up alerts for failed login attempts

---

## Comparison: SQLite vs PostgreSQL

| Feature | SQLite | PostgreSQL |
|---------|--------|------------|
| Setup | Zero config | Requires server install |
| Concurrent writes | Limited | Excellent |
| Max database size | 281 TB (theoretical) | Unlimited |
| Remote access | No | Yes |
| User management | No | Full RBAC |
| Performance (small) | Fast | Fast |
| Performance (large) | Slower | Faster |
| Backup | Copy file | pg_dump |
| Use case | Single user, embedded | Multi-user, production |

**Recommendation:** 
- **Development:** SQLite OK for testing
- **Production:** Always use PostgreSQL

---

## Next Steps

1. ✅ Install PostgreSQL
2. ✅ Create database and user
3. ✅ Update config.yaml
4. ✅ Run `python3 deploy.py init`
5. ✅ Migrate data (if applicable)
6. ✅ Test deployment: `python3 deploy.py new test --source /tmp/test`
7. ✅ Set up automated backups

---

## Resources

- [Official PostgreSQL Docs](https://www.postgresql.org/docs/)
- [PostgreSQL Tutorial](https://www.postgresqltutorial.com/)
- [psycopg2 Documentation](https://www.psycopg.org/docs/)
