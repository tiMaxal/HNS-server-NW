# registrAuto - Simplified HNS Website Management Hub

**Branch:** registrAuto  
**Status:** Initial Development (v0.1-alpha)  
**Target:** GCP VM deployment (migrate to personal server later)

## Overview

registrAuto is a Python-based automation hub that simplifies the deployment and management of Handshake (HNS) websites. It consolidates the scattered bash scripts from HNS-server into a unified, configuration-driven workflow.

### Core Philosophy: KISS (Keep It Simple, Stupid)

- **Single config file** for all deployments
- **One-command deploys** - no manual script chaining
- **Plug-and-play** - sensible defaults, minimal decisions
- **Multi-server ready** - sync between personal machine ↔ GCP

## Project Structure

```
registrauto/
├── core/                   # Core deployment engine
│   ├── deploy.py           # Main CLI tool
│   ├── nginx_manager.py    # NGINX config generation
│   ├── ssl_manager.py      # Certificate automation
│   └── inventory.py        # Domain tracking
│
├── shakestation/          # ShakeStation.io API integration
│   ├── api_client.py      # API wrapper
│   ├── auto_accept.py     # Offer auto-acceptance (% of list price)
│   └── marketplace.py     # Listing management
│
├── configs/               # Configuration templates
│   ├── deploy.yaml        # Deployment config
│   ├── servers.yaml       # Server definitions
│   └── domains.db         # SQLite inventory
│
└── templates/             # NGINX/system templates
    ├── hns_site.conf      # HNS domain template
    ├── icann_site.conf    # ICANN domain template
    └── proxy.conf         # Proxy/redirect template
```

## Quick Start

### 1. Installation (on target server)

```bash
cd /opt
git clone <repo> hns-server
cd hns-server
git checkout registrAuto
cd registrauto
pip3 install -r requirements.txt
```

### 2. Initial Configuration

```bash
python3 core/deploy.py init
# Creates ~/.registrauto/config.yaml with defaults
```

### 3. Deploy Your First Site

```bash
# Deploy static HNS site
python3 core/deploy.py new \
  --domain timax \
  --source /var/www/timax \
  --server personal

# Deploy proxy (HNS → ICANN)
python3 core/deploy.py proxy \
  --domain example \
  --target https://example.com \
  --server gcp
```

## Features

### Current (v0.1)

- ✅ Unified deployment CLI
- ✅ NGINX config generation
- ✅ Self-signed SSL for HNS
- ✅ Let's Encrypt for ICANN
- ✅ Domain inventory tracking
- ✅ Server profiles (personal/GCP)

### In Progress (v0.2)

- 🔨 ShakeStation API integration
- 🔨 Auto-accept offers (percentage-based)
- 🔨 Multi-server sync
- 🔨 FireWallet plugin bridge

### Planned (v0.3+)

- 📋 Web GUI dashboard
- 📋 HSD wallet integration
- 📋 Automated DNS updates
- 📋 Backup/restore workflows

## Differences from Original HNS-server

| Feature | Original | registrAuto |
|---------|----------|-------------|
| **Deployment** | Individual bash scripts | Single Python CLI |
| **Config** | Command-line args | YAML config files |
| **SSL** | Manual TLSA copying | Auto-saved to inventory |
| **Multi-site** | Run script N times | Batch deploy from config |
| **Marketplace** | Namebase (defunct) | ShakeStation API |
| **Registrar** | Varo (complex setup) | TBD: Registrau integration |

## Configuration Example

**~/.registrauto/config.yaml**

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

domains:
  timax:
    type: hns
    path: /var/www/timax
    server: personal
    ssl_auto: true
    
shakestation:
  api_key: "your_api_key_here"
  auto_accept:
    enabled: true
    threshold_percent: 70  # Accept offers ≥70% of list price
```

## Migration Path

1. **Phase 1 (Now)**: Build core Python wrapper, deploy to GCP
2. **Phase 2**: Add ShakeStation integration for marketplace management
3. **Phase 3**: Implement multi-server sync (personal ↔ GCP)
4. **Phase 4**: Create web GUI for non-technical management
5. **Phase 5**: Integrate with registrau (self-hosted registrar)

## Contributing to Registrau Repo

This work may be transferred to a dedicated `registrau` repository once:

- Core functionality is stable
- Multi-server sync is proven
- GUI is functional
- Documentation is complete

## Credits

- **Original HNS-server**: [Nathanwoodburn](https://github.com/Nathanwoodburn/HNS-server)
- **Varo/Dashboard**: [varodomains](https://github.com/varodomains) (Eskimo/Jordan)
- **ShakeStation**: Integrated marketplace
- **James Stevens**: Ansible playbooks & PowerDNS WebUI inspiration

## License

Same as parent repo (see [LICENSE.txt](../LICENSE.txt))
