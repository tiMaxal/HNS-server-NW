# FireWallet Integration & Multi-Wallet Management

## Overview

registrAuto includes multi-wallet management capabilities inspired by [FireWallet's multi-wallet plugin](https://git.woodburn.au/nathanwoodburn/multi-wallet-plugin/commit/1705e474768c35ca2b35f70eafd36c2c99547480).

This feature allows you to:
- Connect to multiple HSD wallets simultaneously
- Search across all wallets to find which one owns a specific domain
- Manage domains across different wallets (personal, business, gifts, etc.)
- Integrate with FireWallet Browser for DNS updates

## 🔴 CRITICAL SECURITY WARNING

### Never Expose HSD RPC or FireWallet API to the Internet!

As stated in the [FireWallet Browser documentation](https://github.com/Nathanwoodburn/firewalletbrowser/blob/main/plugins.md):

> **"I am not responsible if you expose this frontend to the internet (please don't do this unless you know what you are doing)"**

### Why This Matters

- **HSD RPC**: Provides full control over your wallet, including sending funds
- **FireWallet API**: Can update DNS records and manage your domains
- **No Built-in Authentication**: By default, these services are designed for LOCAL use only
- **Risk**: Exposing them to the internet can lead to theft of domains and funds

### Safe Usage Practices

✅ **DO:**
- Use only on `localhost` (127.0.0.1)
- Use SSH tunneling for remote access
- Use VPN (like Tailscale) to access from other devices
- Configure firewall rules to block external access
- Use strong API keys when available

❌ **DON'T:**
- Expose ports 12039, 12040, or FireWallet ports to the internet
- Use weak or no authentication
- Run on public/shared networks without VPN
- Trust untrusted networks

### SSH Tunneling Example

To safely access a remote HSD wallet:

```bash
# Create SSH tunnel
ssh -L 12039:localhost:12039 user@your-server.com

# Now access via localhost:12039 in registrAuto
```

### Tailscale VPN (Recommended)

```bash
# Install Tailscale on both machines
curl -fsSL https://tailscale.com/install.sh | sh

# Connect to your Tailscale network
tailscale up

# Access via Tailscale IP (100.x.x.x)
```

## Multi-Wallet Features

### 1. Wallet Management

Add and manage multiple wallets:
- **HSD wallets**: Direct hsw-rpc connection
- **FireWallet instances**: Via FireWallet API

Each wallet can be labeled by purpose:
- Personal domains
- Business domains
- Gift domains
- Transfer/sale domains

### 2. Domain Ownership Search

Find which wallet owns a specific domain across all connected wallets:

1. Go to "Find Domain Owner" tab
2. Enter the domain name
3. Click "Search All Wallets"
4. registrAuto will check each wallet and report which one owns the domain

This is especially useful when:
- Managing domains across multiple wallets
- Preparing to transfer/sell a domain
- Organizing your portfolio

### 3. Automatic Wallet Selection

When deploying a site, registrAuto can:
- Detect which wallet owns the domain
- Automatically connect to that wallet for DNS updates
- Facilitate one-click DNS configuration

## Configuration

### HSD Wallet Example

```yaml
wallets:
  personal:
    type: hsd
    host: 127.0.0.1
    port: 12039
    api_key: your_api_key_here
    wallet_id: primary
    purpose: Personal domains
  
  business:
    type: hsd
    host: 127.0.0.1
    port: 12039
    api_key: your_api_key_here
    wallet_id: business
    purpose: Business domains
```

### FireWallet Example

```yaml
wallets:
  firewallet_main:
    type: firewallet
    host: 127.0.0.1
    port: 5000
    purpose: Main FireWallet instance
```

## FireWallet Plugin Development

To create registrAuto plugins for FireWallet:

See: [FireWallet Plugin Documentation](https://github.com/Nathanwoodburn/firewalletbrowser/blob/main/plugins.md)

Example plugin structure:
```
plugins/
  registrauto/
    __init__.py
    plugin.json
    templates/
    static/
```

## Roadmap

- [ ] Direct FireWallet plugin implementation
- [ ] One-click DNS updates via FireWallet API
- [ ] Bulk domain management across wallets
- [ ] Domain portfolio analytics
- [ ] Transfer domain between wallets
- [ ] Integration with Namebase transfers

## Support

For issues or questions:
- registrAuto: See main README
- FireWallet: https://github.com/Nathanwoodburn/firewalletbrowser
- HSD: https://hsd-dev.org

## Credits

- Multi-wallet concept inspired by [Nathan Woodburn's multi-wallet plugin](https://git.woodburn.au/nathanwoodburn/multi-wallet-plugin)
- FireWallet Browser by Nathan Woodburn
- Handshake (HNS) community

---

**Remember: Security first! Keep your wallets local or behind proper VPN/SSH tunneling.**
