# registrAuto - Development Summary & Next Steps

**Branch:** `registrAuto`  
**Commit:** Initial v0.1-alpha  
**Date:** January 26, 2026

---

## 🎉 What's Been Built

### Core Infrastructure ✅

**1. Unified Python CLI Tool** ([core/deploy.py](registrauto/core/deploy.py))

- Consolidates all bash scripts into single command
- Commands: `init`, `new`, `proxy`, `list`, `tlsa`
- YAML-based configuration
- Inventory tracking in SQLite

**2. NGINX Manager** ([core/nginx_manager.py](registrauto/core/nginx_manager.py))

- Generates server blocks for HNS/ICANN
- Supports static sites + proxy/mirror configs
- Wildcard SLD support for HNS
- HTML extension handling, 404 pages
- HNS wallet address location block

**3. SSL Manager** ([core/ssl_manager.py](registrauto/core/ssl_manager.py))

- Self-signed certs for HNS (with wildcard)
- Let's Encrypt integration for ICANN
- Auto-generates TLSA records (3 1 1)
- Certificate renewal support

**4. Domain Inventory** ([core/inventory.py](registrauto/core/inventory.py))

- SQLite database tracking all deployments
- Stores: domain, type, source/proxy, SSL certs, TLSA
- Deployment history logging
- Statistics and filtering

### ShakeStation Integration ✅

**5. API Client** ([shakestation/api_client.py](registrauto/shakestation/api_client.py))

- Reverse-engineered API wrapper
- Session-based authentication
- Endpoints: offers, listings, accept/reject, list/delist
- Note: Needs official API key from ShakeStation

**6. Auto-Accept Manager** ([shakestation/auto_accept.py](registrauto/shakestation/auto_accept.py))

- **Percentage-based logic** (e.g., accept ≥70% of list price)
- Min price threshold
- Whitelist/blacklist support
- Dry-run mode
- Daemon mode (continuous checking)

**7. ShakeStation CLI** ([shakestation/shakestation_cli.py](registrauto/shakestation/shakestation_cli.py))

- Standalone tool for marketplace
- Commands: `list-domains`, `list-offers`, `auto-accept`, `list`, `delist`, `accept`
- Daemon systemd service support

### Documentation ✅

**8. Comprehensive Guides**

- [README.md](registrauto/README.md) - Project overview, features, roadmap
- [DEPLOYMENT.md](registrauto/DEPLOYMENT.md) - Step-by-step GCP VM setup
- [quickstart.sh](registrauto/quickstart.sh) - Automated setup script

**9. Configuration Templates**

- [config.example.yaml](registrauto/configs/config.example.yaml) - Annotated defaults
- [config.production.yaml](registrauto/configs/config.production.yaml) - GCP optimized
- [config.development.yaml](registrauto/configs/config.development.yaml) - Local testing

---

## 📊 File Structure

```
registrauto/
├── README.md                    # Project overview
├── DEPLOYMENT.md                # Deployment guide
├── quickstart.sh                # Setup automation
├── requirements.txt             # Python dependencies
│
├── core/                        # Core deployment engine
│   ├── __init__.py
│   ├── deploy.py                # Main CLI (370 lines)
│   ├── nginx_manager.py         # NGINX config gen (255 lines)
│   ├── ssl_manager.py           # SSL/TLSA handler (230 lines)
│   └── inventory.py             # SQLite database (185 lines)
│
├── shakestation/                # ShakeStation integration
│   ├── __init__.py
│   ├── api_client.py            # API wrapper (205 lines)
│   ├── auto_accept.py           # Auto-accept logic (275 lines)
│   └── shakestation_cli.py      # CLI tool (255 lines)
│
├── configs/                     # Config templates
│   ├── config.example.yaml
│   ├── config.production.yaml
│   └── config.development.yaml
│
└── templates/                   # Future: GUI templates
```

**Total:** ~2,700 lines of Python code + 1,000 lines of documentation

---

## 🚀 Quick Usage Examples

### Deploy HNS Site

```bash
cd /opt/hns-server/registrauto
source venv/bin/activate
python3 core/deploy.py new timax --source /var/www/timax --type hns
```

### Setup Proxy

```bash
python3 core/deploy.py proxy example --target https://example.com --type hns
```

### Auto-Accept Marketplace Offers

```bash
cd shakestation
python3 shakestation_cli.py auto-accept --dry-run
python3 shakestation_cli.py auto-accept --daemon --interval 60
```

### List All Deployments

```bash
python3 core/deploy.py list
```

---

## 🎯 What's NOT Done Yet (Future Work)

### Phase 2 Tasks

1. **Multi-Server Sync** 🔄
   - Rsync automation between personal ↔ GCP
   - Config replication
   - SSL cert sync
   - Failover logic

2. **FireWallet Plugin** 🔌
   - Bridge registrAuto → FireWallet
   - DNS update automation
   - Transaction signing interface
   - Balance checks + renewal reminders

3. **HSD Wallet Integration** 💰
   - Import existing [hsd/domains.py](../hsd/domains.py)
   - Batch DNS updates
   - Domain expiry monitoring
   - Auto-renewal option

4. **Registrau Integration** 🏗️
   - Replace defunct Varo
   - Simplified installer (vs complex multi-server setup)
   - Docker Compose deployment
   - DNS zone management

5. **Web GUI Dashboard** 🖥️
   - Flask/FastAPI backend
   - Svelte/Vue frontend
   - Visual domain management
   - Real-time status monitoring
   - One-click deployments

6. **James Stevens Components** 🔧
   - Review [handshake-ansible](https://github.com/james-stevens/handshake-ansible)
   - Integrate [powerdns-webui](https://github.com/tiMaxal/powerdns-webui-jamestevens)
   - Study [handshake-volume-resolver](https://github.com/james-stevens/handshake-volume-resolver)
   - Adapt useful patterns (user not familiar with Ansible/Docker yet)

---

## 🐛 Known Limitations

1. **ShakeStation API** - No official API docs; using reverse-engineered endpoints
   - Contact ShakeStation support for official access
   - Session tokens expire; need re-authentication

2. **No GUI** - Command-line only for now
   - Planned for Phase 2

3. **Manual DNS Updates** - Still need to update on-chain records manually
   - FireWallet integration planned

4. **Single-Server Only** - Multi-server sync not implemented
   - Manual rsync workaround documented

5. **No Backup/Restore** - Manual database backups required
   - Automation planned

---

## 📋 Testing Checklist (Before Production)

- [ ] Test on fresh Ubuntu 22.04 VM
- [ ] Verify `quickstart.sh` works end-to-end
- [ ] Deploy test HNS site and confirm TLSA works
- [ ] Test ICANN site with Let's Encrypt
- [ ] Verify proxy configuration
- [ ] Test ShakeStation API with real credentials
- [ ] Run auto-accept in dry-run mode
- [ ] Confirm NGINX reloads correctly
- [ ] Test inventory database queries
- [ ] Verify SSL expiry detection

---

## 🔐 Security Notes

1. **Permissions** - registrAuto needs sudo for:
   - NGINX config writes to `/etc/nginx/`
   - SSL cert generation to `/etc/ssl/`
   - NGINX reload via `systemctl`

2. **Secrets Management**
   - Config file `~/.registrauto/config.yaml` contains:
     - ShakeStation session tokens
     - Email addresses
   - **Ensure proper file permissions:** `chmod 600 ~/.registrauto/config.yaml`

3. **ShakeStation Session Tokens**
   - Extract from browser cookies
   - Expire after ~30 days
   - No password storage needed

4. **Future: FireWallet Plugin**
   - Will NOT have transfer/withdrawal capabilities
   - DNS updates only
   - Requires user approval for each transaction

---

## 🎓 Learning Resources for User

Since you're a "vibe-coder" not familiar with some technologies:

### Ansible (for James Stevens' repos)

- **What:** Infrastructure automation tool
- **Why:** Declares desired server state, applies changes
- **Learning:** Start with [Ansible Quickstart](https://docs.ansible.com/ansible/latest/getting_started.html)
- **For registrAuto:** Could replace bash scripts with playbooks

### Docker (for future components)

- **What:** Containerization platform
- **Why:** Consistent environments, easy deployment
- **Learning:** [Docker Get Started](https://docs.docker.com/get-started/)
- **For registrAuto:** Could package entire stack (NGINX + Python + DB)

### SQLite → PostgreSQL Migration

- **Current:** SQLite (simple, file-based)
- **Future:** PostgreSQL (if multi-user/HA needed)
- **When:** Phase 2+ (multi-server, GUI dashboard)

---

## 💡 Recommended Next Steps

### Immediate (This Week)

1. **Test Deployment** 🧪
   - Spin up GCP VM
   - Run `quickstart.sh`
   - Deploy your [timax.al-githubio](E:\STORE\DOCS\text\personal\tdwebsite\timax.al-githubio) site
   - Verify TLSA record generation

2. **ShakeStation Setup** 🛒
   - Get session token from browser
   - Add to config
   - Test `list-offers` and `auto-accept --dry-run`
   - Sync with your portfolio at [hns-pf.html](E:\STORE\DOCS\text\personal\tdwebsite\timax.al-githubio\HTML\sellhns\hns-tld\hns-pf.html)

3. **Document Findings** 📝
   - Create issue tracker for bugs
   - Note what's confusing in docs
   - Track deployment pain points

### Short-Term (This Month)

4. **HSD Integration** 🔗
   - Adapt [hsd/domains.py](../hsd/domains.py) to work with registrAuto
   - Auto-populate inventory from wallet
   - Cross-reference with ShakeStation listings

2. **Portfolio Integration** 📊
   - Link to [hns-portfolio-maker.py](E:\STORE\DOCS\text\personal\tdwebsite\timax.al-githubio\site-helpers\hns-portfolio\hns-portfolio-maker.py)
   - Auto-update [sellhns page](E:\STORE\DOCS\text\personal\tdwebsite\timax.al-githubio\HTML\sellhns) when listings change
   - Generate static marketplace pages

3. **Multi-Server Setup** 🌐
   - Test personal machine deployment
   - Setup rsync cron job
   - Implement primary/backup failover

### Long-Term (Next 3 Months)

7. **GUI Dashboard** 🎨
   - Design mockups (tools: Figma, Penpot)
   - Flask backend API
   - Svelte frontend
   - WebSocket for real-time updates

2. **Registrau Migration** 🏗️
   - Contact original author for support
   - Document previous failure points
   - Create simplified Docker deployment
   - Test with subset of domains

3. **FireWallet Plugin** 🔌
   - Study FireWallet plugin API
   - Create minimal DNS-only plugin
   - Test with testnet first
   - Integrate with registrAuto

---

## 🤝 Potential Transfer to Dedicated Repo

**When stable:**

- Create new repo: `github.com/yourusername/registrau`
- Port registrAuto code
- Add GitHub Actions CI/CD
- Setup docs site (GitHub Pages)
- Solicit community feedback

**Criteria for "stable":**

- All Phase 1 features tested
- 10+ successful deployments
- Multi-server sync proven
- ShakeStation integration reliable
- FireWallet plugin functional

---

## 📞 Support & Community

- **HNS Discord:** [Handshake Community](https://discord.gg/handshake)
- **ShakeStation:** <support@shakestation.io>
- **Nathan Woodburn:** Original HNS-server author
- **James Stevens:** Ansible playbooks author
- **Eskimo/Jordan:** Varo/hshub author (now at ShakeStation)

---

## 🙏 Credits & Attributions

- **Nathan Woodburn** - Original HNS-server bash scripts
- **Eskimo (Jordan)** - Varo dashboard/mutual (varodomains)
- **James Stevens** - Ansible automation, PowerDNS WebUI
- **ShakeStation Team** - Marketplace platform
- **Namebase** - Original inspiration (RIP 2024)

---

## 📄 License

Same as parent repo: See [LICENSE.txt](../LICENSE.txt)

---

**Status:** ✅ **Phase 1 Complete - Ready for Testing**

Go forth and deploy! 🚀
