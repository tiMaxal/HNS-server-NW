# registrAuto Desktop GUI - Quick Start

**Version:** v0.2-alpha  
**Updated:** January 26, 2026

---

## 🚀 Launch the GUI

### Windows

Double-click `launch_gui.bat` or:

```powershell
cd E:\STORE\app2MULT\app_hns\HNS-server-NW\registrauto
python launch_gui.py
```

### Linux/Mac

```bash
cd /path/to/registrauto
python3 launch_gui.py
```

---

## 📋 Prerequisites

### Required

- Python 3.10+ with tkinter (usually built-in)
- SSH access to target VM (key or password)

### Install Dependencies

```bash
cd registrauto
pip install -r requirements.txt
```

**Key packages:**
- `paramiko` - SSH client
- `psycopg2-binary` - PostgreSQL (or SQLite fallback)
- `pyyaml` - Configuration
- `keyring` - Secure credential storage

---

## 🎯 First Time Setup

### 1. Add Your First Server

**Via GUI:**

1. Open GUI → **VM menu** → **Add Server**
2. Fill in details:
   - **Server Name:** `my-gcp-vm`
   - **IP Address:** `34.83.10.20` (your static IP)
   - **SSH Port:** `22`
   - **Username:** `root` (or your user)
   - **Authentication:** Choose SSH Key or Password
   - **SSH Key:** `~/.ssh/id_rsa` (browse to your key)
3. Click **Test Connection** (verify it works)
4. Click **Save**

**OR Deploy New GCP VM:**

1. **VM menu** → **Deploy GCP VM**
2. Fill wizard form (project ID, region, etc.)
3. Click **Deploy VM** (uses Terraform)
4. Wait 5-10 minutes for provisioning
5. VM automatically added to server list

---

### 2. Add HSD Wallet (Optional)

If you want automatic DNS updates:

1. **Wallets tab**
2. Click **➕ Add Wallet**
3. Enter:
   - **Wallet Name:** `personal`
   - **Purpose:** Personal domains
   - **HSD API:** Either:
     - Tailscale IP: `100.64.x.x:12037` (your personal server)
     - Public API: `https://api.handshake.org`
   - **Auth:** API key or wallet ID+passphrase
4. Click **Test Connection**
5. Click **Save**

**Multiple Wallets:**

You can add multiple wallets for different use cases:
- `personal` - Your personal domains
- `business` - Business domains
- `gifts` - Domains to gift
- `community` - Community projects

---

## 🌐 Deploy Your First Website

### Quick Deploy Tab

1. **Domain Configuration:**
   - Select: ⦿ HNS Domain
   - Enter: `timax`
   - Type: ⦿ TLD (or ○ SLD if subdomain)

2. **Website Source:**
   - Select: ⦿ Local Files
   - Path: `E:\STORE\DOCS\...\timax.al-githubio`
   - Click **Browse...** to select directory

3. **Target Server:**
   - Select: `my-gcp-vm` (from dropdown)

4. **HSD Wallet (Optional):**
   - Select: `personal` (for auto DNS update)
   - OR: `None (Manual DNS update)` (copy records manually)

5. **Advanced Options ▼** (expand if needed):
   - ☑ Enable .html extension handling
   - ☑ Add 404 error page
   - ☑ Auto-renew SSL certificates

6. Click **Deploy Now**

---

### What Happens During Deployment

**Progress Window Shows:**

1. ✓ Connecting to server (SSH)
2. ✓ Uploading files (with progress bar)
3. ✓ Configuring NGINX
4. ✓ Generating SSL certificate
5. ✓ Creating TLSA record
6. ✓ Complete!

**After Deployment:**

- **A Record:** `34.83.10.20` [Copy button]
- **TLSA Record:** `3 1 1 ABC123...` [Copy button]
- Options:
  - **[Update DNS via FireWallet]** - Automatic (if wallet configured)
  - **[Done]** - Manual (copy records, update DNS yourself)

---

## 🔧 Configuration

### Config File Location

**Automatic:** `~/.registrauto/config.yaml`

**Permissions:** Automatically set to `0600` (owner read/write only)

### Example Config

```yaml
servers:
  my-gcp-vm:
    ip: 34.83.10.20
    port: 22
    username: root
    key_file: ~/.ssh/id_rsa
    type: gcp
    primary: true
  
  my-personal-server:
    ip: 100.64.1.50  # Tailscale IP
    port: 22
    username: registrauto
    key_file: ~/.ssh/id_rsa
    type: personal
    primary: false

database:
  type: postgresql  # or 'sqlite' for testing
  host: localhost
  port: 5432
  name: registrauto
  user: registrauto
  password: changeme  # Will move to keyring

wallets:
  personal:
    name: personal
    purpose: Personal domains
    hsd_api: 100.64.1.50:12037
    auth_type: api_key
    api_key: your-key-here
  
  business:
    name: business
    purpose: Business ventures
    hsd_api: 100.64.1.50:12037
    auth_type: api_key
    api_key: your-key-here

defaults:
  web_root: /var/www
  enable_html_ext: true
  404_page: true
  auto_ssl: true
```

---

## 🛠️ Tools Menu

### SSH Terminal

Opens SSH terminal to selected server (Coming Soon)

### View Logs

Opens log viewer showing:
- Connection attempts
- Deployment successes/failures
- Error traces

**Log Location:** `~/.registrauto/gui.log`

### Database Backup

Manual database backup (Coming Soon)

---

## 🔐 Security Features

### Automatic File Permissions

GUI automatically secures:
- `~/.registrauto/config.yaml` → `0600`
- `~/.ssh/id_rsa` → `0600` (warns if not)
- Database files → `0600`

### Secure Credential Storage

**Future:** Passwords moved to system keyring:
- Windows: Credential Manager
- macOS: Keychain
- Linux: Secret Service / gnome-keyring

**Current:** Config file (ensure 0600 permissions!)

---

## 🌉 ICANN → HNS Bridge Setup

### Using Your hns.im Domain

If you have `hns.im` and want personal bridge:

1. Deploy ICANN site: `timax.al`
2. In **Quick Deploy**, select:
   - Domain: `timax.al`
   - Source: ⦿ Proxy ICANN Site
   - Target URL: `https://timax/` (HNS domain)
3. Advanced:
   - Bridge Method: `personal`
   - Gateway Domain: `hns.im`
4. Deploy

**Result:** `timax.al` → redirects → `timax.hns.im` (your bridge)

### JavaScript Redirect Method (Preferred)

For maximum security (no centralized bridge):

1. Deploy normal ICANN site
2. Add your `redirect.js` script from:  
   `E:\STORE\DOCS\text\personal\tdwebsite\timax.al-githubio\site-helpers\i2h\redirect.js`
3. Script detects HNS capability, redirects if supported

**TODO:** GUI automation for this method (see `i2h/README2.md`)

---

## 📊 Active Deployments Tab

### View All Sites

- Lists all deployed domains
- Filter: All / HNS / ICANN
- Shows: Domain, Type, Server, Status, Created date

### Double-Click Domain

Opens detail view:
- DNS records
- SSL certificate info
- NGINX configuration
- File paths
- Access logs

---

## 🗄️ Database Options

### SQLite (Testing/Development)

**Pros:**
- Zero setup
- Single file
- Fast for single user

**Setup:**

```yaml
database:
  type: sqlite
  path: ~/.registrauto/domains.db
```

### PostgreSQL (Production)

**Pros:**
- Better for multi-user
- Robust features
- Learning transferable skills

**Setup:**

See [`POSTGRESQL-SETUP.md`](../POSTGRESQL-SETUP.md) for full guide.

**Quick:**

```bash
# On VM
sudo apt install postgresql
sudo -u postgres psql
CREATE USER registrauto WITH PASSWORD 'changeme';
CREATE DATABASE registrauto OWNER registrauto;
\q
```

**Config:**

```yaml
database:
  type: postgresql
  host: localhost  # or Tailscale IP
  port: 5432
  name: registrauto
  user: registrauto
  password: changeme
```

---

## 🚨 Troubleshooting

### "Connection timeout"

- Check VM is running: `gcloud compute instances list`
- Verify firewall: Port 22 must be open
- Test manually: `ssh user@ip`

### "Authentication failed"

- Verify SSH key: `ssh -i ~/.ssh/id_rsa user@ip`
- Check key permissions: Should be `0600`
- Try password auth temporarily

### "Permission denied (NGINX config)"

- User needs sudo: `usermod -aG sudo registrauto`
- OR run commands with sudo

### GUI won't start

```bash
# Check Python version
python3 --version  # Must be 3.10+

# Check tkinter
python3 -c "import tkinter"  # Should not error

# Install tkinter if missing (Ubuntu)
sudo apt install python3-tk
```

### View detailed logs

```bash
# GUI logs
tail -f ~/.registrauto/gui.log

# VM startup logs (GCP)
ssh vm
tail -f /var/log/registrauto-startup.log
```

---

## 🔄 Updates & Roadmap

### Current Status (v0.2-alpha)

✅ Tkinter GUI framework  
✅ SSH connection manager  
✅ GCP VM deployment wizard  
✅ Multi-wallet support  
✅ Progress bars & logging  
✅ SQLite/PostgreSQL dual support  
🔨 Deployment execution (connecting GUI → core)  
🔨 FireWallet plugin integration  
🔨 Bridge command (ICANN→HNS)  
🔨 Tailscale HSD connection  

### Coming Soon

- Complete deployment execution
- FireWallet auto DNS update
- Bridge setup wizard
- SSH terminal in GUI
- Web-based GUI (Phase 2)

---

## 📚 Additional Resources

- [`../README.md`](../README.md) - Project overview
- [`../DEPLOYMENT.md`](../DEPLOYMENT.md) - Manual CLI deployment
- [`../CLARIFICATIONS.md`](../CLARIFICATIONS.md) - Architecture Q&A
- [`../POSTGRESQL-SETUP.md`](../POSTGRESQL-SETUP.md) - Database setup

---

## 🆘 Support

**Issues:** Check logs first: `~/.registrauto/gui.log`

**Discuss with Eskimo:** Before production use of ShakeStation features

**Budget Constraints:** Use Tailscale + personal server (free!) instead of public APIs

---

**Happy Deploying! 🚀**
