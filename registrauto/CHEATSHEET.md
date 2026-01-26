# registrAuto - Quick Reference Cheat Sheet

## Installation (One-Time Setup)

```bash
# On Ubuntu server
sudo bash quickstart.sh

# Or manually
cd /opt
sudo git clone <repo> hns-server
cd hns-server && git checkout registrAuto
cd registrauto
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python3 core/deploy.py init
```

## Core Commands

### Deploy New HNS Site
```bash
python3 core/deploy.py new <domain> \
  --source /var/www/<domain> \
  --type hns
```

### Deploy HNS Proxy (Mirror ICANN)
```bash
python3 core/deploy.py proxy <hns-domain> \
  --target https://icann-site.com \
  --type hns
```

### List All Deployments
```bash
python3 core/deploy.py list
```

### Show TLSA Record
```bash
python3 core/deploy.py tlsa <domain>
```

## ShakeStation Commands

### List Your Domains
```bash
cd shakestation
python3 shakestation_cli.py list-domains
```

### List Offers Received
```bash
python3 shakestation_cli.py list-offers
```

### Auto-Accept Offers (Test)
```bash
python3 shakestation_cli.py auto-accept --dry-run
```

### Auto-Accept (Live)
```bash
python3 shakestation_cli.py auto-accept
```

### Auto-Accept Daemon (Background)
```bash
python3 shakestation_cli.py auto-accept --daemon --interval 60
```

### List Domain for Sale
```bash
python3 shakestation_cli.py list <domain> <price-in-hns>
```

### Remove from Marketplace
```bash
python3 shakestation_cli.py delist <domain>
```

## Config Locations

- **Main config:** `~/.registrauto/config.yaml`
- **Database:** `~/.registrauto/domains.db`
- **NGINX configs:** `/etc/nginx/sites-available/`
- **SSL certs:** `/etc/ssl/`
- **Logs:** Use `journalctl -u nginx -f` or `tail -f /var/log/nginx/error.log`

## Quick Config Edit

```bash
nano ~/.registrauto/config.yaml
```

### Essential Config Sections

```yaml
# Server setup
servers:
  gcp:
    host: YOUR_VM_IP
    type: cloud
    primary: true

# ShakeStation credentials
shakestation:
  session_token: 'GET_FROM_BROWSER_COOKIES'
  auto_accept:
    enabled: true
    threshold_percent: 70  # Accept ≥70% of list price
```

## HNS DNS Records (Add to Blockchain)

### Required Records for Each Domain
```
Type: A
Value: YOUR_SERVER_IP

Type: TLSA
Usage: 3
Selector: 1
Matching Type: 1
Certificate: <from deploy.py output>
```

### Using HSD Wallet
```bash
hsw-cli rpc selectwallet <wallet-name>
hsw-cli rpc sendupdate <domain> \
  '{"records":[
    {"type":"A","address":"YOUR_IP"},
    {"type":"TLSA","usage":3,"selector":1,"matchingType":1,"certificate":"HASH"}
  ]}'
```

## Troubleshooting

### NGINX Won't Start
```bash
sudo nginx -t                    # Test config
sudo systemctl status nginx      # Check status
sudo journalctl -u nginx -n 50   # View logs
```

### Site Not Accessible
```bash
# Check firewall
sudo ufw status
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp

# Test locally
curl -k https://localhost/

# Check DNS
dig @8.8.8.8 yourdomain.com
```

### SSL Issues
```bash
# Regenerate cert
python3 core/deploy.py new <domain> --source <path> --type hns

# Check cert validity
openssl x509 -in /etc/ssl/<domain>.crt -text -noout
```

### ShakeStation API Errors
```bash
# Get new session token from browser
# Chrome: F12 -> Application -> Cookies -> shakestation.io -> 'session'
# Firefox: F12 -> Storage -> Cookies -> shakestation.io -> 'session'

# Update config
nano ~/.registrauto/config.yaml
# Set: shakestation.session_token: 'NEW_TOKEN'
```

## Common Workflows

### Deploy timax.al Static Site
```bash
# 1. Upload files
scp -r ./timax.al-githubio/* user@vm:/var/www/timax/

# 2. Deploy
python3 core/deploy.py new timax --source /var/www/timax --type hns

# 3. Copy TLSA from output

# 4. Update HNS records (via wallet or FireWallet)

# 5. Test
curl -k https://timax.hns.to/
```

### Update Existing Site
```bash
# 1. Update files
cd /var/www/timax
git pull  # or rsync, scp, etc.

# 2. No need to re-deploy (NGINX serves from /var/www/timax)
# Unless you need new SSL cert or config changes
```

### Mirror ICANN Site to HNS
```bash
# Example: mirror example.com to example/ (HNS)
python3 core/deploy.py proxy example \
  --target https://example.com \
  --type hns
```

### Bulk Operations (via config)
```yaml
# Add to ~/.registrauto/config.yaml
domains:
  domain1:
    type: hns
    path: /var/www/domain1
    server: gcp
  
  domain2:
    type: hns
    proxy_target: https://example.com
    server: gcp
```
```bash
# Then deploy all (future feature)
python3 core/deploy.py batch
```

## Maintenance

### Backup Inventory
```bash
cp ~/.registrauto/domains.db ~/.registrauto/backup-$(date +%Y%m%d).db
```

### Update registrAuto
```bash
cd /opt/hns-server
git pull origin registrAuto
cd registrauto
source venv/bin/activate
pip install -r requirements.txt --upgrade
```

### View All Domains
```bash
sqlite3 ~/.registrauto/domains.db "SELECT domain, domain_type, server FROM domains WHERE status='active';"
```

### Check SSL Expiry
```bash
for cert in /etc/ssl/*.crt; do
  echo "=== $(basename $cert) ==="
  openssl x509 -in "$cert" -noout -enddate
done
```

## Systemd Service (Auto-Accept Daemon)

### Create Service
```bash
sudo nano /etc/systemd/system/shakestation-auto-accept.service
```

```ini
[Unit]
Description=ShakeStation Auto-Accept
After=network.target

[Service]
Type=simple
User=YOUR_USERNAME
WorkingDirectory=/opt/hns-server/registrauto/shakestation
ExecStart=/opt/hns-server/registrauto/venv/bin/python3 shakestation_cli.py auto-accept --daemon --interval 60
Restart=always

[Install]
WantedBy=multi-user.target
```

### Enable & Start
```bash
sudo systemctl daemon-reload
sudo systemctl enable shakestation-auto-accept
sudo systemctl start shakestation-auto-accept
sudo systemctl status shakestation-auto-accept
```

### View Logs
```bash
sudo journalctl -u shakestation-auto-accept -f
```

## Aliases (Add to ~/.bashrc)

```bash
alias ra='cd /opt/hns-server/registrauto && source venv/bin/activate'
alias ra-deploy='ra && python3 core/deploy.py'
alias ra-ss='ra && cd shakestation && python3 shakestation_cli.py'
alias ra-list='ra-deploy list'
alias ra-offers='ra-ss list-offers'
```

Then: `source ~/.bashrc`

Usage:
```bash
ra-list              # List all deployments
ra-offers            # List marketplace offers
ra-deploy new ...    # Deploy site
```

## Need Help?

- **Docs:** [DEPLOYMENT.md](DEPLOYMENT.md) | [STATUS.md](STATUS.md)
- **Config:** [configs/config.example.yaml](configs/config.example.yaml)
- **Issues:** GitHub Issues (when repo created)
- **Community:** HNS Discord

---

**Tip:** Keep this file open in a terminal while working!

```bash
less registrauto/CHEATSHEET.md
# Or
bat registrauto/CHEATSHEET.md  # if bat installed
```
