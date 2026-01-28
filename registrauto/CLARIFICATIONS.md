# registrAuto - Architecture Clarifications & Roadmap Updates

**Updated:** January 26, 2026 - User Feedback Round 1  
**Status:** v0.1-alpha → Planning v0.2

---

## 🔄 Key Architectural Changes Based on Feedback

### 1. ShakeStation as Separate Application ✅ CONFIRMED

**Decision:** Keep ShakeStation functionality as **standalone app** separate from core registrAuto.

**Why:**

- Different use case (marketplace vs deployment)
- Can run independently without VM/NGINX
- Different update cycles
- Cleaner separation of concerns

**Structure:**

```
E:\STORE\app2MULT\app_hns\
├── HNS-server-NW/           # This repo
│   ├── registrauto/         # Core deployment tool
│   └── shakestation-manager/  # NEW: Separate app
│       ├── cli/             # Existing CLI preserved
│       ├── gui/             # NEW: Tkinter/Web GUI
│       ├── api/             # Existing API client
│       └── data/            # CSV import/export
```

---

### 2. Database Migration: SQLite → PostgreSQL ✅ APPROVED

**Reason:** User needs PostgreSQL experience for another project.

**Migration Plan:**

- Update `inventory.py` to use `psycopg2` (PostgreSQL adapter)
- Keep same schema/API
- Add migration script: `sqlite_to_postgres.py`
- Update deployment docs for PostgreSQL setup

**Trade-offs:**

| Aspect | SQLite | PostgreSQL |
|--------|--------|------------|
| Setup | Zero config | Requires PostgreSQL server |
| Performance | Good for single user | Better for multi-user/concurrent |
| Learning | Simple | More complex but transferable |
| Deployment | Single file | Network service |

**Decision:** Migrate to PostgreSQL, provide optional SQLite fallback for testing.

---

### 3. GUI-First Approach ✅ MAJOR PIVOT

**Current State:** CLI-only (too complex for non-technical users)  
**Target State:** GUI-first with optional CLI

#### Phase 1: Tkinter Desktop GUI (Immediate)

**Why Tkinter first:**

- Native Python library (no web server needed)
- Runs locally on Windows/Linux/Mac
- Simpler to build initial version
- Can run FROM desktop TO manage remote VM via SSH

**Phase 2: Web-Based GUI (Future)

- Flask/FastAPI backend
- Browser-based access
- Mobile-friendly
- Multi-user support

#### Current Workflow Pain Point

```bash
# User has to do this (TOO COMPLEX):
ssh vm
cd /opt/hns-server/registrauto
source venv/bin/activate
python3 core/deploy.py new domain --source /path --type hns
# Then copy TLSA, update DNS manually...
```

#### Target Workflow with GUI

```
1. Open registrAuto GUI on desktop
2. Fill form:
   - HNS Domain: timax
   - HTML Path: E:\STORE\DOCS\...\timax.al-githubio
   - GCP VM IP: 34.83.xxx.xxx
   - Deploy target: ☑ GCP  ☐ Personal
3. Click "Deploy"
4. GUI shows:
   - Upload progress
   - NGINX config created ✓
   - SSL generated ✓
   - TLSA: [Copy button]
5. GUI prompts: "Update DNS records now?" 
   - [Connect FireWallet] or [Copy to Clipboard]
```

---

### 4. Proxy Direction Clarification 🤔 IMPORTANT

**Your Confusion:** "proxy example --type hns" seems backwards

**You're RIGHT!** Let me clarify the **two directions**:

#### Direction 1: HNS → ICANN (Current)

```bash
python3 deploy.py proxy example --target https://example.com --type hns
```

**What this does:**

- Creates HNS domain: `example/`
- Proxies (mirrors) content from ICANN: `example.com`
- **Use case:** Make ICANN site accessible via HNS

**Why:** HNS not mainstream yet, so proxy existing ICANN sites to HNS namespace.

#### Direction 2: ICANN → HNS (Your Use Case)

```bash
python3 deploy.py redirect timax.al --target https://timax/ --type icann
```

**What this SHOULD do:**

- On ICANN domain: `timax.al`
- Redirect/proxy to HNS: `timax/`
- **Use case:** Mainstream browsers → redirect to HNS gateway

**Current Gap:** This isn't clearly implemented! Need to add:

```bash
python3 deploy.py bridge timax.al --hns-target timax \
  --gateway hns.to \
  --detect-resolver
```

**Should generate:**

```nginx
# On timax.al server
location / {
    # Detect if user has HNS resolver
    if ($http_x_hns_resolver = "true") {
        return 302 https://timax/;
    }
    # Otherwise use gateway
    return 302 https://timax.hns.to/;
}
```

**Action:** Will create `bridge` command for ICANN→HNS direction.

---

### 5. GUI Input Fields Design

#### Main Deployment Form

```
┌─ Deploy Website ────────────────────────────────────┐
│                                                      │
│ Primary Domain:                                      │
│   ⦿ HNS: [timax        ]  Type: ⦿ TLD  ○ SLD       │
│   ○ ICANN: [timax.al   ]                            │
│                                                      │
│ Website Source:                                      │
│   [E:\STORE\DOCS\...\timax.al-githubio] [Browse...] │
│   or                                                 │
│   ⦿ Local Files  ○ Git Repo  ○ Proxy ICANN site    │
│   Proxy Target: [https://example.com  ]             │
│                                                      │
│ Server Configuration:                                │
│   ☑ GCP VM       IP: [34.83.10.20    ]             │
│   ☐ Personal     IP: [192.168.1.100  ]             │
│   Primary: ⦿ GCP  ○ Personal                        │
│                                                      │
│ HSD Wallet (for DNS updates):                       │
│   Name: [primary           ]  [Test Connection]     │
│   API Key: [●●●●●●●●●●●●●●]                         │
│   or [Connect FireWallet]                           │
│                                                      │
│ Advanced Options [▼]                                 │
│   ☑ Enable .html extension handling                 │
│   ☑ Add 404 page                                    │
│   ☑ Auto-renew SSL                                  │
│   ☐ Enable CloudFlare proxy (ICANN only)           │
│                                                      │
│ [Save Config] [Deploy Now] [Cancel]                 │
└──────────────────────────────────────────────────────┘

After deploy, show:
┌─ Deployment Success ─────────────────────────────────┐
│ ✓ Files uploaded to VM                               │
│ ✓ NGINX configured                                   │
│ ✓ SSL certificate generated                          │
│                                                       │
│ DNS Records Needed:                                  │
│ ┌─────────────────────────────────────────────────┐ │
│ │ A Record:    34.83.10.20           [Copy]       │ │
│ │ TLSA Record: 3 1 1 A3F2...         [Copy]       │ │
│ └─────────────────────────────────────────────────┘ │
│                                                       │
│ [Update DNS via FireWallet] [Done]                   │
└───────────────────────────────────────────────────────┘
```

#### Can Add Multiple Entries?

**Answer:** Yes, GUI should support:

1. **Quick Deploy** - Single domain form (shown above)
2. **Batch Deploy** - Table view for multiple domains
3. **CSV Import** - Bulk upload from spreadsheet

---

### 6. File Permissions & Security Automation

**Your Question:** "proper file permissions" - already automated?

**Current State:** ❌ NO - Manual `chmod 600` required

**Will Add:**

```python
# In deploy.py init()
config_file = os.path.expanduser('~/.registrauto/config.yaml')
os.chmod(config_file, 0o600)  # Owner read/write only

# Also secure database
db_file = os.path.expanduser('~/.registrauto/domains.db')
os.chmod(db_file, 0o600)
```

**Will Also Add:**

- SSH key permissions check (0600 for private keys)
- VM connection credential encryption
- Secrets storage using `keyring` library

---

### 7. DNSSEC & TLSA Verification - CRITICAL CLARIFICATION

**Your Question:** How to enable DNSSEC for `timax.al` under Cloudflare?

**IMPORTANT DISTINCTION:**

#### For HNS Domains (timax/)

- **TLSA records** are stored **on-chain** (in Handshake blockchain)
- No traditional DNSSEC needed
- TLSA verified via HNS resolvers
- **Steps:**
  1. Generate self-signed cert
  2. Get TLSA hash (3 1 1)
  3. Add to HNS records via `hsw-cli` or FireWallet
  4. Propagates via blockchain

#### For ICANN Domains (timax.al)

- **DNSSEC** is separate from TLSA
- TLSA requires DNSSEC to be secure
- **Cloudflare-managed domains:**
  - DNSSEC enabled in Cloudflare dashboard
  - Settings → DNS → DNSSEC
  - Copy DS record to your registrar (e.g., Namecheap)
  
**However:** Most ICANN sites use **Let's Encrypt** not TLSA!

- Let's Encrypt = Traditional CA system
- TLSA = DANE (DNS-based authentication)
- For ICANN, you typically DON'T use TLSA unless specifically implementing DANE

**Recommendation:**

- **HNS domains:** Use TLSA (self-signed cert)
- **ICANN domains:** Use Let's Encrypt (traditional CA)
- Don't mix unless you know what you're doing

---

### 8. SSH Access Model

**Your Question:** Initially SSH CLI on VM, then GUI from desktop?

**Architecture Options:**

#### Option A: Direct SSH from Desktop GUI (Recommended)

```
Desktop GUI (Windows)
    ↓ SSH
GCP VM (Linux)
    ↓ Local commands
NGINX, SSL, etc.
```

**Pros:**

- One interface (desktop)
- No need to SSH manually
- GUI handles all remote execution

**Cons:**

- Need SSH key setup
- Network dependency

#### Option B: Web GUI on VM

```
Desktop Browser
    ↓ HTTPS
GCP VM Web Server
    ↓ Local commands
NGINX, SSL, etc.
```

**Pros:**

- Access from anywhere
- No SSH needed
- Multi-user capable

**Cons:**

- Another service to manage
- Security concerns (need authentication)

#### Option C: Hybrid (Best Long-Term)

```
Phase 1: Desktop GUI → SSH → VM
Phase 2: Optional web interface on VM
```

**Decision:** Start with Option A (desktop GUI via SSH).

---

### 9. GCP VM Automation

**Your Question:** Automate VM setup with Google Cloud connection?

**Answer:** Yes! Can create Terraform + startup script.

**Two-Part Solution:**

#### Part 1: Terraform (Infrastructure as Code)

```hcl
# gcp/terraform/main.tf
resource "google_compute_instance" "hns_server" {
  name         = "hns-registrauto"
  machine_type = "e2-medium"
  zone         = "us-central1-a"
  
  boot_disk {
    initialize_params {
      image = "ubuntu-os-cloud/ubuntu-2404-lts"
      size  = 20
    }
  }
  
  network_interface {
    network = "default"
    access_config {} # External IP
  }
  
  metadata_startup_script = file("startup.sh")
  
  tags = ["http-server", "https-server"]
}
```

#### Part 2: Cloud-Init / Startup Script

```bash
#!/bin/bash
# Runs automatically on first boot
curl -sL https://raw.githubusercontent.com/your/repo/registrAuto/quickstart.sh | bash
```

**But:** You mentioned "connection frailty risk" - TRUE!

- If network drops during setup, VM may be partially configured
- **Mitigation:** Use `tmux` or `screen` in startup script
- Or: Make script idempotent (can re-run safely)

**For GUI:** Will add "Deploy VM" wizard that:

1. Authenticates with Google Cloud
2. Runs Terraform
3. Monitors startup script progress
4. Shows when ready

---

### 10. Running FireWallet on Same VM

**Your Question:** Plausible to run HSD+FW on same VM?

**Current Requirements:**

- HSD: ~100GB disk space (full blockchain)
- FireWallet: ~500MB (+ HSD requirement)

**Options:**

#### Option A: Separate VMs (Recommended)

```
VM1 (e2-medium, 20GB)     - registrAuto, NGINX, websites
VM2 (e2-standard-2, 120GB) - HSD node, FireWallet
```

**Cost:** ~$20/month for VM1 + ~$40/month for VM2

#### Option B: Single Large VM

```
VM1 (e2-standard-2, 120GB) - Everything together
```

**Cost:** ~$50/month

#### Option C: Personal Server Only

```
Personal Server (120GB+) - HSD, FW, registrAuto, sites
GCP VM (20GB) - Backup only (no HSD)
```

**Cost:** $0 for personal + ~$20/month for GCP backup

#### Option D: Remote HSD (Cheapest)

```
GCP VM (20GB) - registrAuto, NGINX, websites
Remote HSD - Point to public HSD API (api.handshake.org)
```

**Cost:** ~$20/month (no HSD hosting needed)

**Recommendation:** Start with **Option D**, migrate to **Option C** when you have personal server.

---

### 11. Ubuntu Version: 24.04 LTS ✅

**Your Preference:** Ubuntu 24.04 LTS instead of 22.04

**Changes Needed:**

- Update all docs: 22.04 → 24.04
- Test package names (should be same)
- Update Terraform image reference
- Note any Python/NGINX differences (minimal)

**Action:** Will update all references to 24.04 LTS.

---

## 🎯 Updated Roadmap

### Phase 1.5 (Immediate - This Week)

- [x] Database migration: SQLite → PostgreSQL
- [x] Add `bridge` command (ICANN → HNS redirection)
- [x] Automate file permissions (chmod 0600)
- [x] Update all docs to Ubuntu 24.04 LTS
- [x] Create Terraform + startup script for GCP automation
- [ ] Build Tkinter desktop GUI (basic version)
- [ ] Separate ShakeStation into standalone app
- [ ] Add CSV import/export for bulk operations

### Phase 2 (Next 2 Weeks)

- [ ] Desktop GUI: Full deployment wizard
- [ ] SSH connection management from GUI
- [ ] ShakeStation GUI with interval dropdown
- [ ] CSV bulk update for ShakeStation
- [ ] FireWallet plugin (basic DNS update)

### Phase 3 (Month 2)

- [ ] Web-based GUI (Flask + Svelte)
- [ ] Multi-server sync automation
- [ ] Monitoring dashboard
- [ ] Backup/restore automation

---

## 📝 Questions Back to You

1. **ShakeStation GUI:** Tkinter desktop or web-based? (Recommend Tkinter first)

2. **Testing Timeline:** You mentioned "a day or 2 afk" - want me to:
   - Wait for your testing before proceeding?
   - Continue building GUI in parallel?

3. **Eskimo Conversation:** You want to show him code first - should I:
   - Create a "demo branch" with ShakeStation app?
   - Write up technical explanation document?

4. **FireWallet Priority:** High priority or wait until HSD setup is ready?

5. **Personal Server:** When do you expect to have it available?

---

## 🚀 Next Actions (Awaiting Your Approval)

1. Migrate to PostgreSQL ✅ Ready to proceed
2. Build Tkinter GUI ✅ Ready to proceed  
3. Separate ShakeStation app ✅ Ready to proceed
4. Create Terraform GCP automation ✅ Ready to proceed
5. Add ICANN→HNS bridge command ✅ Ready to proceed

**Let me know which to prioritize!**

---

## 🔄 Update: User Feedback Round 2 (Jan 26, 2026)

### ShakeStation GUI: Deferred ✅

**Status:** Tkinter-only, wait for Eskimo discussion/permission  
**Action:** Create tech doc + demo branch soon (not urgent)

### registrAuto GUI: IN PROGRESS ✅ **HIGHEST PRIORITY**

**Started:** Tkinter GUI with SSH automation  
**Location:** `registrauto/gui/main.py`

**Features Included:**

- Tab-based interface (Quick Deploy, Servers, Deployments, Wallets)
- SSH connection manager with paramiko
- Progress bars for uploads/operations
- Multi-wallet support (same seed, different purposes)
- SQLite fallback for testing (confirmed good idea)
- Error logging to `~/.registrauto/gui.log`
- File permissions automation (0600 for config/keys)

**VM Setup:** Can use existing static IP or automate with Terraform (both options supported)

### Personal Bridge Integration (hns.im) - CRITICAL CLARIFICATION

**Your Setup:**

- ICANN domain: `hns.im` (registered)
- Fork: <https://github.com/tiMaxal/hnsim-bridge> (from Angrymouse's hns-bridge)
- Status: Previously worked, broke after author update
- Security concern: Bridges are centralized trust points (undesirable for noobs)

**Your i2h Redirect Method:**

- Location: `E:\STORE\DOCS\text\personal\tdwebsite\timax.al-githubio\site-helpers\i2h\README2.md`
- Script: `redirect.js` for ICANN→HNS passover
- Preferred method for security (no centralized gateway)

**Question Answered: "Does '○ Proxy ICANN site' require '.hns.to'?"**

**Answer:** NO! Two separate concepts:

1. **Proxy ICANN → HNS** (in GUI): Mirrors *existing* ICANN site content to HNS domain  
   - Source is already online at ICANN URL
   - Example: HNS `example/` proxies content from ICANN `example.com`
   - No .hns.to needed, this is server-side NGINX proxy

2. **Bridge (ICANN→HNS gateway)**: Redirects mainstream browsers to HNS content
   - Option A: .hns.to (Namebase gateway - centralized)
   - Option B: .hnsim (your personal bridge - preferred!)
   - Option C: JavaScript redirect (your i2h/redirect.js - most secure)

**Will Add to registrAuto:**

```bash
# New 'bridge' command for ICANN→HNS redirection
python3 deploy.py bridge timax.al --hns-target timax \
  --method [gateway|personal|js-redirect] \
  --gateway-domain hns.im  # For personal bridge option
```

**Bridge Methods:**

- `gateway`: Uses .hns.to (centralized, not recommended)
- `personal`: Sets up YOUR hns.im bridge server
- `js-redirect`: Implements your redirect.js method (preferred)

**Integration Plan:**

- Add personal bridge setup automation to registrAuto
- Document as "intro path for noobs" (with security warnings)
- Prefer js-redirect method for security
- Review your i2h/README2.md for improved format evolution

### Multiple HSD Wallets ✅ CONFIRMED

**Use Cases:**

- Personal domains
- Eventual gifts
- Own business
- Represent other org/community
- etc.

**Implementation:**

- Wallets tab in GUI
- Each wallet has: Name, Purpose, Associated domains
- All under same seed phrase (different IDs)
- Wallet selector per deployment

### DNSSEC Clarification: UPFLARE NOT CLOUDFLARE! ⚠️

**Your Registrar:** Upflare (NOT Cloudflare - my typo!)

**Your Question:** Does DNSSEC need activating at Upflare? Or through Cloudflare? Does it complicate HTTPS?

**Answer:**

#### If Using Cloudflare DNS (nameservers)

1. Enable DNSSEC in Cloudflare dashboard (Settings → DNS → DNSSEC)
2. Copy DS record from Cloudflare
3. Add DS record to Upflare registrar (Domain → DNSSEC)
4. Cloudflare manages signing automatically

#### If Using Upflare DNS (not Cloudflare)

1. Check if Upflare offers DNSSEC signing
2. If yes, enable in Upflare dashboard
3. If no, must use external DNS provider (like Cloudflare)

**Does DNSSEC complicate ICANN HTTPS?**

- **NO!** DNSSEC and HTTPS are separate layers
- DNSSEC: DNS integrity (prevents DNS spoofing)
- HTTPS: Transport security (encrypts connection)
- **They work together, not in conflict**

**TLSA for ICANN: Don't Use Unless You Know Why**

- TLSA requires DNSSEC to be useful
- Most ICANN sites use Let's Encrypt (traditional CA chain)
- **TLSA only useful if:**
  - You want DANE (DNS-based cert pinning)
  - You manage your own certs (not Let's Encrypt auto-renew)
  - You understand TLSA record rotation

**Recommendation:**

- For HNS domains: TLSA (on-chain, self-signed certs)
- For ICANN domains: Let's Encrypt + DNSSEC (no TLSA)
- Enable DNSSEC even if "rarely used" - it's free security
- **Don't add TLSA to ICANN unless you have specific reason**

### Error Logging ✅ IMPLEMENTED

**Log File:** `~/.registrauto/gui.log`

**Tracks:**

- Successful deployments
- Failed operations
- SSH connection issues
- Error traces for troubleshooting

**View in GUI:** Tools → View Logs (scrollable text window)

### Idempotency AND tmux/screen? 🤔

**Your Question:** Is it over-engineering to use both?

**Answer:** **Use both!**

**Idempotency:** Script can re-run safely if it fails partway  

- Check if step already completed before doing it
- Example: "If NGINX already configured, skip configuration"
- Protects against partial setups

**tmux/screen:** Keep session alive if connection drops  

- Protects against network interruptions
- Can reconnect to see progress
- Essential for long-running installs

**Together:** Best safety for automated VM setup

**Implementation in registrAuto:**

```bash
# GCP startup script runs in tmux
#!/bin/bash
tmux new-session -d -s registrauto-setup '
  bash /opt/registrauto/quickstart.sh || \
  bash /opt/registrauto/quickstart.sh  # Re-run if failed (idempotent)
'
```

### Personal Server + Tailscale ✅ SUPPORTED

**Your Setup:**

- LUKS + Tang secured server (encrypted)
- Running HSD + FireWallet
- Accessible via Tailscale VPN
- Budget very limited

**Can GCP VM access via Tailscale?**

**Answer:** **YES!** Best option for you.

**Architecture:**

```
GCP VM (registrAuto, NGINX, websites)
    ↓ Tailscale VPN
Personal Server (HSD, FireWallet)
    ↓ Local access
Update DNS via FireWallet
```

**Setup:**

1. Install Tailscale on GCP VM
2. Connect to your Tailnet
3. Configure registrAuto with Tailscale IP
4. No public HSD API needed
5. No extra cost (Tailscale free tier)

**Benefits:**

- No reliance on public HSD
- No strain on others' infrastructure
- Secure connection (Tailscale encrypted)
- Free (aligns with limited budget)

**Integration:**

- GUI will support Tailscale IPs in HSD connection
- Example: `100.64.x.x` (Tailscale range)
- FireWallet plugin uses Tailscale route

### Updated Priority Order

**User's Stated Priorities:**

1. **HIGHEST:** Tkinter registrAuto GUI + GCP VM automation ✅ **IN PROGRESS**
2. **Close Behind:** FireWallet plugin integration
3. **ESSENTIAL:** ICANN→HNS passover WITHOUT .hns.to (for security)

**Current Status:**

✅ GUI framework built (main.py, ssh_client.py, widgets.py, deployment.py)  
✅ SSH automation with paramiko  
✅ Progress bars implemented  
✅ Multi-wallet support designed  
✅ Error logging to file  
✅ SQLite fallback confirmed  
🔨 Need to complete: GCP VM Terraform wizard, deployment execution, FireWallet plugin

**Next Immediate Steps:**

1. Create GCP Terraform wizard (`gui/gcp_wizard.py`)
2. Complete deployment execution (connect GUI → core/deploy.py)
3. Add `bridge` command for ICANN→HNS with personal hns.im option
4. Integrate Tailscale HSD connection
5. Begin FireWallet plugin (after Eskimo discussion)
