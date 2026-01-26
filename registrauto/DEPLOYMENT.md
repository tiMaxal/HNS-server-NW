# registrAuto Deployment Guide

## Quick Start: GCP VM Deployment

### Prerequisites

- GCP account with billing enabled
- Domain(s) you want to host (HNS and/or ICANN)
- SSH access to your VM

### Step 1: Create GCP VM

**Recommended specs:**

- **Machine type**: e2-medium (2 vCPU, 4GB RAM)
- **OS**: Ubuntu 22.04 LTS
- **Disk**: 20GB SSD
- **Firewall**: Allow HTTP (80), HTTPS (443), SSH (22)

```bash
# Using gcloud CLI
gcloud compute instances create hns-server \
  --machine-type=e2-medium \
  --image-family=ubuntu-2204-lts \
  --image-project=ubuntu-os-cloud \
  --boot-disk-size=20GB \
  --tags=http-server,https-server \
  --zone=us-central1-a
```

### Step 2: Initial Server Setup

SSH into your VM:

```bash
gcloud compute ssh hns-server --zone=us-central1-a
```

Update system and install dependencies:

```bash
# Update packages
sudo apt update && sudo apt upgrade -y

# Install essentials
sudo apt install -y git nginx python3-pip python3-venv openssl

# Install certbot for ICANN SSL (optional but recommended)
sudo apt install -y certbot python3-certbot-nginx
```

### Step 3: Clone registrAuto

```bash
# Clone to /opt for system-wide access
cd /opt
sudo git clone <your-repo-url> hns-server
cd hns-server
sudo git checkout registrAuto

# Set permissions
sudo chown -R $USER:$USER /opt/hns-server
```

### Step 4: Setup Python Environment

```bash
cd /opt/hns-server/registrauto

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Step 5: Initialize registrAuto

```bash
# Initialize config
python3 core/deploy.py init

# Edit config with your preferences
nano ~/.registrauto/config.yaml
```

**Example config for GCP:**

```yaml
servers:
  gcp:
    host: <your-vm-external-ip>
    type: cloud
    primary: true

nginx:
  sites_available: /etc/nginx/sites-available
  sites_enabled: /etc/nginx/sites-enabled
  ssl_path: /etc/ssl

defaults:
  web_root: /var/www
  enable_html_ext: true
  404_page: true

shakestation:
  session_token: null  # Add your session token here
  auto_accept:
    enabled: false  # Enable after testing
    threshold_percent: 70
    min_price_hns: 0
```

### Step 6: Deploy Your First Site

#### HNS Static Site

```bash
# Create directory for your site
sudo mkdir -p /var/www/timax
sudo chown $USER:$USER /var/www/timax

# Copy your website files
# (Option 1: Upload via SCP)
scp -r ./my-website/* username@vm-ip:/var/www/timax/

# (Option 2: Clone from Git)
git clone https://github.com/youruser/timax.al-githubio.git /var/www/timax

# Deploy with registrAuto
cd /opt/hns-server/registrauto
source venv/bin/activate
python3 core/deploy.py new timax --source /var/www/timax --type hns
```

**Output will show:**

```
✓ Generated SSL certificate
📝 TLSA Record: 3 1 1 <hash>
   Add this to your HNS domain's DNS records
✓ Created NGINX configuration
✓ Reloaded NGINX
✓ Added to inventory
🎉 Deployment complete for timax

📋 Next steps:
   1. Add A record pointing to your server IP
   2. Add TLSA record (shown above)
   3. Test: https://timax/
```

#### HNS Proxy (mirror ICANN site)

```bash
python3 core/deploy.py proxy example --target https://example.com --type hns
```

### Step 7: Update HNS On-Chain Records

You need to add these DNS records to your HNS domain:

**Using HSD wallet:**

```bash
# Example with hsw-cli
hsw-cli rpc selectwallet primary
hsw-cli rpc sendupdate timax \
  '{"records":[
    {"type":"A","address":"<your-vm-ip>"},
    {"type":"TLSA","usage":3,"selector":1,"matchingType":1,"certificate":"<hash-from-deploy>"}
  ]}'
```

**Or use FireWallet plugin** (future integration).

### Step 8: Test Your Deployment

```bash
# From your local machine with HNS resolver configured
curl https://timax/

# Or use Fingertip browser extension
# Or visit via HNS gateway: https://timax.hns.to/
```

### Step 9: Setup ShakeStation Auto-Accept (Optional)

1. **Get session token** (see [shakestation/api_client.py](../shakestation/api_client.py))

2. **Add to config:**

```yaml
shakestation:
  session_token: 'your_session_token_here'
  auto_accept:
    enabled: true
    threshold_percent: 70  # Accept offers ≥70% of list price
    min_price_hns: 100     # Optional: ignore offers below 100 HNS
    whitelist:             # Optional: always accept for these domains
      - premium-domain
    blacklist:             # Optional: never auto-accept for these
      - personal-domain
```

1. **Test auto-accept:**

```bash
cd /opt/hns-server/registrauto/shakestation
python3 shakestation_cli.py auto-accept --dry-run
```

1. **Run as daemon:**

```bash
# Check every hour
python3 shakestation_cli.py auto-accept --daemon --interval 60

# Or create systemd service (see below)
```

---

## Advanced: Multi-Server Setup (Personal + GCP)

### Architecture

```
Personal Server (192.168.1.100)  <---sync--->  GCP Backup (34.83.xxx.xxx)
      [PRIMARY]                                      [SECONDARY]
```

### Setup

1. **Deploy to personal server** (follow steps above)

2. **Update config on personal server:**

```yaml
servers:
  personal:
    host: 192.168.1.100
    type: personal
    primary: true
    
  gcp:
    host: 34.83.xxx.xxx
    type: cloud
    primary: false
    backup_of: personal
```

1. **Deploy same site to both:**

```bash
# On personal server
python3 core/deploy.py new timax --source /var/www/timax --server personal

# On GCP (point to same source via rsync/git)
python3 core/deploy.py new timax --source /var/www/timax --server gcp
```

1. **Setup sync** (future feature - manual for now):

```bash
# Sync website files
rsync -avz /var/www/timax/ user@gcp-ip:/var/www/timax/

# Sync NGINX configs
scp /etc/nginx/sites-available/timax user@gcp-ip:/etc/nginx/sites-available/
ssh user@gcp-ip "sudo systemctl reload nginx"
```

---

## Systemd Services (Run as Daemon)

### ShakeStation Auto-Accept Service

Create `/etc/systemd/system/shakestation-auto-accept.service`:

```ini
[Unit]
Description=ShakeStation Auto-Accept Daemon
After=network.target

[Service]
Type=simple
User=your-username
WorkingDirectory=/opt/hns-server/registrauto/shakestation
ExecStart=/opt/hns-server/registrauto/venv/bin/python3 shakestation_cli.py auto-accept --daemon --interval 60
Restart=always
RestartSec=60

[Install]
WantedBy=multi-user.target
```

Enable and start:

```bash
sudo systemctl daemon-reload
sudo systemctl enable shakestation-auto-accept
sudo systemctl start shakestation-auto-accept

# Check status
sudo systemctl status shakestation-auto-accept

# View logs
sudo journalctl -u shakestation-auto-accept -f
```

---

## Troubleshooting

### NGINX fails to reload

```bash
# Test config
sudo nginx -t

# Check error log
sudo tail -f /var/log/nginx/error.log

# Check if port 80/443 in use
sudo netstat -tulpn | grep :80
```

### SSL certificate issues

```bash
# Verify certificate
openssl x509 -in /etc/ssl/timax.crt -text -noout

# Regenerate TLSA
cd /opt/hns-server/registrauto
python3 core/deploy.py tlsa timax
```

### Can't access site

1. Check VM firewall rules (allow 80, 443)
2. Verify DNS records are propagated
3. Test with HNS gateway: `https://yourdomain.hns.to/`
4. Check NGINX is running: `sudo systemctl status nginx`

### ShakeStation API errors

- Verify session token is valid (re-login and get new token)
- Check API limits (avoid too frequent requests)
- Contact ShakeStation support for official API access

---

## Maintenance

### Update registrAuto

```bash
cd /opt/hns-server
git pull origin registrAuto
cd registrauto
source venv/bin/activate
pip install -r requirements.txt --upgrade
```

### List all deployments

```bash
python3 core/deploy.py list
```

### Backup inventory

```bash
cp ~/.registrauto/domains.db ~/.registrauto/domains.db.backup.$(date +%Y%m%d)
```

### Monitor SSL expiry

```bash
# Check expiry
python3 core/deploy.py list

# Renew ICANN cert (Let's Encrypt)
sudo certbot renew

# Renew HNS cert (self-signed - regenerate)
python3 core/deploy.py new timax --source /var/www/timax --type hns
```

---

## Next Steps

- [ ] Setup FireWallet plugin for automated DNS updates
- [ ] Configure multi-server sync
- [ ] Build web GUI dashboard
- [ ] Integrate with registrau (self-hosted registrar)
- [ ] Implement automated backups

---

## Support

- **Repo Issues**: <repo-url>/issues
- **HNS Community**: Namebase Discord, Telegram
- **ShakeStation**: <support@shakestation.io>
