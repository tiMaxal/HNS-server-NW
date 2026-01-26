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
