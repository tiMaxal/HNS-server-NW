"""
Multi-Wallet Manager for registrAuto

Inspired by FireWallet's multi-wallet plugin functionality.
Detects which wallet owns a domain across multiple connected HSD/FireWallet instances.

Security Note: This tool is designed for LOCAL use only. 
Never expose HSD RPC or FireWallet API to the internet without proper security measures.
See: https://github.com/Nathanwoodburn/firewalletbrowser/blob/main/plugins.md
"""

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import requests
import json
import logging
import threading
import os
import yaml
import base64
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger('registrAuto.WalletManager')


class MultiWalletManager:
    """Manage multiple HSD wallets and detect domain ownership"""
    
    def __init__(self, parent, config, config_path=None):
        self.window = tk.Toplevel(parent)
        self.window.title("Multi-Wallet Manager")
        self.window.geometry("900x850")  # Increased height for instructions
        self.window.transient(parent)
        
        self.config = config
        self.config_path = config_path or os.path.expanduser('~/.registrauto/config.yaml')
        self.wallets = config.get('wallets', {})
        self.result = None
        
        self.setup_ui()
    
    def save_config(self):
        """Save configuration to disk"""
        os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
        with open(self.config_path, 'w') as f:
            yaml.dump(self.config, f, default_flow_style=False)
        os.chmod(self.config_path, 0o600)
        logger.info(f"Wallet config saved to {self.config_path}")
    
    def setup_ui(self):
        """Setup wallet manager UI"""
        
        # Title and security warning
        title_frame = ttk.Frame(self.window, padding=10)
        title_frame.pack(fill=tk.X)
        
        # Title with exit button on same row
        title_row = ttk.Frame(title_frame)
        title_row.pack(fill=tk.X)
        
        ttk.Label(title_row, text="Multi-Wallet Manager", 
                 font=('Arial', 14, 'bold')).pack(side=tk.LEFT)
        
        # Red exit button at top right
        exit_btn = tk.Button(title_row, text="✕ Exit",
                            command=self.window.destroy,
                            bg='#DC143C', fg='white', padx=10, pady=3)
        exit_btn.pack(side=tk.RIGHT)
        
        # Security warning (inspired by FireWallet)
        warning_frame = ttk.Frame(self.window, padding=5)
        warning_frame.pack(fill=tk.X, padx=10)
        
        warning_label = ttk.Label(warning_frame, 
                                 text="⚠️  SECURITY: Never expose HSD RPC or FireWallet API to the internet without proper authentication and encryption!",
                                 foreground='red', font=('Arial', 9, 'bold'),
                                 wraplength=850)
        warning_label.pack(anchor=tk.W)
        
        ttk.Label(warning_frame, 
                 text="This tool is designed for LOCAL wallet management only. Use SSH tunneling for remote access.",
                 foreground='orange', font=('Arial', 8),
                 wraplength=850).pack(anchor=tk.W)
        
        # Notebook for tabs
        notebook = ttk.Notebook(self.window)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Tab 1: Wallet List
        wallet_tab = ttk.Frame(notebook)
        notebook.add(wallet_tab, text="Connected Wallets")
        self.setup_wallet_list_tab(wallet_tab)
        
        # Tab 2: Domain Lookup
        lookup_tab = ttk.Frame(notebook)
        notebook.add(lookup_tab, text="Find Domain Owner")
        self.setup_domain_lookup_tab(lookup_tab)
        
        # Tab 3: Add Wallet
        add_tab = ttk.Frame(notebook)
        notebook.add(add_tab, text="Add Wallet")
        self.setup_add_wallet_tab(add_tab)
        
        # Bottom buttons
        button_frame = ttk.Frame(self.window)
        button_frame.pack(pady=10)
        
        # Green Refresh button
        refresh_btn = tk.Button(button_frame, text="🔄 Refresh All",
                               command=self.refresh_all_wallets,
                               bg='#28a745', fg='white', padx=10, pady=5)
        refresh_btn.pack(side=tk.LEFT, padx=5)
        
        # Red Close button
        close_btn = tk.Button(button_frame, text="Close",
                             command=self.window.destroy,
                             bg='#DC143C', fg='white', padx=15, pady=5)
        close_btn.pack(side=tk.LEFT, padx=5)
    
    def setup_wallet_list_tab(self, parent):
        """Setup wallet list tab"""
        
        info_label = ttk.Label(parent, 
                              text="💡 Configure multiple wallets for different purposes: personal, business, gifts, transfers, etc.",
                              wraplength=850)
        info_label.pack(pady=10)
        
        # Wallet treeview
        columns = ('Name', 'Type', 'Host', 'Status', 'Domains')
        self.wallet_tree = ttk.Treeview(parent, columns=columns, show='tree headings', height=15)
        
        self.wallet_tree.heading('Name', text='Wallet Name')
        self.wallet_tree.heading('Type', text='Type')
        self.wallet_tree.heading('Host', text='Host')
        self.wallet_tree.heading('Status', text='Status')
        self.wallet_tree.heading('Domains', text='# Domains')
        
        self.wallet_tree.column('Name', width=150)
        self.wallet_tree.column('Type', width=100)
        self.wallet_tree.column('Host', width=200)
        self.wallet_tree.column('Status', width=100)
        self.wallet_tree.column('Domains', width=100)
        
        self.wallet_tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(parent, orient=tk.VERTICAL, command=self.wallet_tree.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.wallet_tree.configure(yscrollcommand=scrollbar.set)
        
        # Action buttons
        action_frame = ttk.Frame(parent)
        action_frame.pack(pady=5)
        
        # Blue Test Connection button
        test_btn = tk.Button(action_frame, text="Test Connection",
                            command=self.test_selected_wallet,
                            bg='#4682B4', fg='white', padx=8, pady=4)
        test_btn.pack(side=tk.LEFT, padx=5)
        
        # Green View Domains button
        view_btn = tk.Button(action_frame, text="View Domains",
                            command=self.view_wallet_domains,
                            bg='#28a745', fg='white', padx=8, pady=4)
        view_btn.pack(side=tk.LEFT, padx=5)
        
        # Yellow Edit button
        edit_btn = tk.Button(action_frame, text="Edit Wallet",
                            command=self.edit_selected_wallet,
                            bg='#FFA500', fg='white', padx=8, pady=4)
        edit_btn.pack(side=tk.LEFT, padx=5)
        
        # Orange Remove button
        remove_btn = tk.Button(action_frame, text="Remove Wallet",
                              command=self.remove_wallet,
                              bg='#FF8C00', fg='white', padx=8, pady=4)
        remove_btn.pack(side=tk.LEFT, padx=5)
        
        # Load wallets
        self.refresh_wallet_list()
    
    def setup_domain_lookup_tab(self, parent):
        """Setup domain ownership lookup tab"""
        
        ttk.Label(parent, text="Find Which Wallet Owns a Domain", 
                 font=('Arial', 12, 'bold')).pack(pady=10)
        
        info = ttk.Label(parent, 
                        text="Search across all connected wallets to find which one owns a specific domain.\n"
                             "This is useful when managing multiple wallets for different purposes.",
                        wraplength=850)
        info.pack(pady=5)
        
        # Input frame
        input_frame = ttk.LabelFrame(parent, text="Domain Search", padding=10)
        input_frame.pack(fill=tk.X, padx=20, pady=10)
        
        ttk.Label(input_frame, text="Domain Name:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.domain_search_entry = ttk.Entry(input_frame, width=40)
        self.domain_search_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=5, pady=5)
        
        # Blue Search button
        search_btn = tk.Button(input_frame, text="🔍 Search All Wallets",
                              command=self.search_domain_owner,
                              bg='#007bff', fg='white', padx=15, pady=8)
        search_btn.grid(row=0, column=2, padx=5)
        
        # Results frame
        results_frame = ttk.LabelFrame(parent, text="Search Results", padding=10)
        results_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        self.search_results_text = scrolledtext.ScrolledText(results_frame, height=20, wrap=tk.WORD)
        self.search_results_text.pack(fill=tk.BOTH, expand=True)
    
    def setup_add_wallet_tab(self, parent):
        """Setup add wallet tab"""
        
        ttk.Label(parent, text="Add New Wallet", 
                 font=('Arial', 12, 'bold')).pack(pady=10)
        
        # Instructions header
        instructions = ttk.LabelFrame(parent, text="📖 Quick Guide", padding=10)
        instructions.pack(fill=tk.X, padx=20, pady=5)
        
        guide_text = (
            "HSD Setup:\\n"
            "  • Host: Just IP or hostname (e.g., '127.0.0.1' or '100.101.102.103' for Tailnet)\\n"
            "  • Port: 12039 for mainnet wallet API, 13039 for testnet\\n"
            "  • API Key: Your HSD wallet-api-key (from ~/.hsd/hsd.conf or --wallet-api-key)\\n"
            "  • Wallet ID: HSD wallet name (e.g., 'primary', 'bob', 'personal')\\n"
            "  • Wallet Name: Just for display in this app (e.g., 'My Main Wallet')\\n\\n"
            "FireWallet Setup:\\n"
            "  • Host: FireWallet server IP (usually localhost or Tailnet IP)\\n"
            "  • Port: 5000 (default FireWallet API port)\\n"
            "  • API Key: Leave empty (FireWallet uses cookie-based session auth)\\n"
            "  • Wallet ID: Leave as 'primary' or empty\\n"
            "  • Note: FireWallet API returns ALL wallets, not individual ones.\\n"
            "    Each HSD wallet (bob, primary, etc.) needs its own config entry with type 'hsd'.\\n\\n"
            "Important: Wallet passwords are used by HSD CLI commands, NOT for API connections. "
            "API connections use the API key only. FireWallet manages multiple HSD wallets through "
            "its web interface - connect directly to each HSD wallet's API (port 12039) to query them individually."
        )
        
        guide_label = ttk.Label(instructions, text=guide_text, 
                               font=('Courier', 8), justify=tk.LEFT,
                               foreground='#1e3a8a')
        guide_label.pack(anchor=tk.W)
        
        form_frame = ttk.LabelFrame(parent, text="Wallet Configuration", padding=20)
        form_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        row = 0
        
        # Wallet name
        ttk.Label(form_frame, text="Wallet Name:", 
                 font=('Arial', 9, 'bold')).grid(row=row, column=0, sticky=tk.W, pady=5)
        self.wallet_name_entry = ttk.Entry(form_frame, width=40)
        self.wallet_name_entry.grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        ttk.Label(form_frame, text="Display name for this app only", 
                 foreground='blue', font=('Arial', 8)).grid(row=row, column=2, sticky=tk.W, padx=5)
        row += 1
        
        # Wallet type
        ttk.Label(form_frame, text="Wallet Type:", 
                 font=('Arial', 9, 'bold')).grid(row=row, column=0, sticky=tk.W, pady=5)
        self.wallet_type_var = tk.StringVar(value="hsd")
        type_frame = ttk.Frame(form_frame)
        type_frame.grid(row=row, column=1, sticky=tk.W, pady=5)
        ttk.Radiobutton(type_frame, text="HSD (hsw-rpc)", 
                       variable=self.wallet_type_var, value="hsd").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(type_frame, text="FireWallet API", 
                       variable=self.wallet_type_var, value="firewallet").pack(side=tk.LEFT, padx=5)
        ttk.Label(form_frame, text="HSD: port 12039 | FireWallet: port 5000", 
                 foreground='blue', font=('Arial', 8)).grid(row=row, column=2, sticky=tk.W, padx=5)
        row += 1
        
        # Host
        ttk.Label(form_frame, text="Host:", 
                 font=('Arial', 9, 'bold')).grid(row=row, column=0, sticky=tk.W, pady=5)
        self.wallet_host_entry = ttk.Entry(form_frame, width=40)
        self.wallet_host_entry.insert(0, "127.0.0.1")
        self.wallet_host_entry.grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        ttk.Label(form_frame, text="IP only, no http:// (e.g., 127.0.0.1 or 100.x.x.x)", 
                 foreground='blue', font=('Arial', 8)).grid(row=row, column=2, sticky=tk.W, padx=5)
        row += 1
        
        # Port
        ttk.Label(form_frame, text="Port:", 
                 font=('Arial', 9, 'bold')).grid(row=row, column=0, sticky=tk.W, pady=5)
        self.wallet_port_entry = ttk.Entry(form_frame, width=40)
        self.wallet_port_entry.insert(0, "12039")
        self.wallet_port_entry.grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        ttk.Label(form_frame, text="HSD: 12039 | FireWallet: 5000", 
                 foreground='blue', font=('Arial', 8)).grid(row=row, column=2, sticky=tk.W, padx=5)
        row += 1
        
        # API Key (for HSD)
        ttk.Label(form_frame, text="API Key:", 
                 font=('Arial', 9, 'bold')).grid(row=row, column=0, sticky=tk.W, pady=5)
        self.wallet_apikey_entry = ttk.Entry(form_frame, width=40, show='*')
        self.wallet_apikey_entry.grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        ttk.Label(form_frame, text="HSD only: wallet-api-key (NOT wallet password)", 
                 foreground='blue', font=('Arial', 8)).grid(row=row, column=2, sticky=tk.W, padx=5)
        row += 1
        
        # Wallet ID (for HSD)
        ttk.Label(form_frame, text="Wallet ID:", 
                 font=('Arial', 9, 'bold')).grid(row=row, column=0, sticky=tk.W, pady=5)
        self.wallet_id_entry = ttk.Entry(form_frame, width=40)
        self.wallet_id_entry.insert(0, "primary")
        self.wallet_id_entry.grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        ttk.Label(form_frame, text="HSD wallet name (primary, bob, etc.)", 
                 foreground='blue', font=('Arial', 8)).grid(row=row, column=2, sticky=tk.W, padx=5)
        row += 1
        
        # Purpose/notes
        ttk.Label(form_frame, text="Purpose:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.wallet_purpose_entry = ttk.Entry(form_frame, width=40)
        self.wallet_purpose_entry.grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        ttk.Label(form_frame, text="Optional notes for reference", 
                 foreground='blue', font=('Arial', 8)).grid(row=row, column=2, sticky=tk.W, padx=5)
        row += 1
        
        # Add button
        button_frame = ttk.Frame(form_frame)
        button_frame.grid(row=row, column=0, columnspan=3, pady=20)
        
        # Blue Test button
        test_btn = tk.Button(button_frame, text="Test Connection",
                            command=self.test_new_wallet,
                            bg='#007bff', fg='white', padx=10, pady=5)
        test_btn.pack(side=tk.LEFT, padx=5)
        
        # Green Save button
        save_btn = tk.Button(button_frame, text="Save Wallet",
                            command=self.save_new_wallet,
                            bg='#28a745', fg='white', padx=15, pady=5)
        save_btn.pack(side=tk.LEFT, padx=5)
    
    def refresh_wallet_list(self):
        """Refresh wallet list display"""
        self.wallet_tree.delete(*self.wallet_tree.get_children())
        
        for name, wallet in self.wallets.items():
            wallet_type = wallet.get('type', 'hsd')
            host = f"{wallet.get('host', 'unknown')}:{wallet.get('port', '?')}"
            status = wallet.get('status', 'Unknown')
            domains = wallet.get('domain_count', '?')
            
            self.wallet_tree.insert('', 'end', values=(name, wallet_type, host, status, domains))
    
    def refresh_all_wallets(self):
        """Test connection to all wallets and update status"""
        if not self.wallets:
            messagebox.showinfo("No Wallets", "No wallets configured")
            return
        
        progress_window = tk.Toplevel(self.window)
        progress_window.title("Refreshing Wallets")
        progress_window.geometry("400x200")
        progress_window.transient(self.window)
        
        status_label = ttk.Label(progress_window, text="Testing wallet connections...")
        status_label.pack(pady=20)
        
        progress = ttk.Progressbar(progress_window, mode='determinate', length=300)
        progress.pack(pady=10)
        
        results_text = tk.Text(progress_window, height=5, width=45)
        results_text.pack(pady=10)
        
        def refresh():
            total = len(self.wallets)
            for idx, (name, wallet) in enumerate(self.wallets.items()):
                status_label.config(text=f"Testing {name}...")
                progress['value'] = (idx / total) * 100
                
                success, info = self.test_wallet_connection(wallet)
                wallet['status'] = '✓ Connected' if success else '✗ Offline'
                wallet['domain_count'] = info.get('domain_count', '?') if success else '?'
                
                results_text.insert(tk.END, f"{name}: {wallet['status']}\\n")
                progress_window.update()
            
            progress['value'] = 100
            status_label.config(text="Complete!")
            self.refresh_wallet_list()
            
            ttk.Button(progress_window, text="Close", 
                      command=progress_window.destroy).pack(pady=5)
        
        threading.Thread(target=refresh, daemon=True).start()
    
    def test_wallet_connection(self, wallet) -> Tuple[bool, Dict]:
        """Test connection to a wallet and return status"""
        try:
            wallet_type = wallet.get('type', 'hsd')
            host = wallet.get('host', '127.0.0.1')
            port = wallet.get('port', 12039)
            
            # Longer timeout for remote connections (Tailnet, etc.)
            timeout = 10 if host != '127.0.0.1' and not host.startswith('localhost') else 5
            
            if wallet_type == 'hsd':
                # Test HSD hsw-rpc
                url = f"http://{host}:{port}/wallet/{wallet.get('wallet_id', 'primary')}"
                headers = {}
                if wallet.get('api_key'):
                    # HSD expects "x:<api_key>" base64 encoded
                    api_key = wallet['api_key']
                    credentials = f"x:{api_key}"
                    encoded = base64.b64encode(credentials.encode()).decode()
                    headers['Authorization'] = f"Basic {encoded}"
                
                logger.info(f"Testing HSD connection to {url} (timeout={timeout}s)")
                response = requests.get(url, headers=headers, timeout=timeout)
                logger.info(f"Response status: {response.status_code}")
                if response.status_code == 200:
                    data = response.json()
                    return True, {'domain_count': data.get('nameCount', '?')}
                else:
                    return False, {'error': f"HTTP {response.status_code}: {response.text[:100]}"}
            
            elif wallet_type == 'firewallet':
                # Test FireWallet API - try multiple endpoints
                # FireWallet can have different API structures depending on version
                test_endpoints = [
                    '/api/account',
                    '/api/wallet',
                    '/api/names',
                    '/'  # Root endpoint to check if server is running
                ]
                
                last_error = None
                for endpoint in test_endpoints:
                    url = f"http://{host}:{port}{endpoint}"
                    logger.info(f"Testing FireWallet connection to {url} (timeout={timeout}s)")
                    try:
                        response = requests.get(url, timeout=timeout)
                        logger.info(f"Endpoint {endpoint}: status {response.status_code}, body: {response.text[:200]}")
                        
                        if response.status_code == 200:
                            # Try to parse as JSON
                            try:
                                data = response.json()
                                # If we got JSON, consider it successful
                                if endpoint == '/api/account':
                                    return True, {'domain_count': len(data.get('names', []))}
                                elif endpoint == '/api/names':
                                    return True, {'domain_count': len(data) if isinstance(data, list) else '?'}
                                else:
                                    return True, {'domain_count': '?', 'note': f'Connected via {endpoint}'}
                            except json.JSONDecodeError:
                                # Not JSON but server responded
                                if endpoint == '/':
                                    return True, {'domain_count': '?', 'note': 'Server running but API unavailable'}
                        
                        last_error = f"HTTP {response.status_code} on {endpoint}"
                    except requests.exceptions.Timeout:
                        last_error = f"Timeout on {endpoint}"
                        continue
                    except requests.exceptions.ConnectionError:
                        last_error = f"Connection refused on {endpoint}"
                        continue
                
                return False, {'error': f'All endpoints failed. Last: {last_error}. Check FireWallet is running and API is enabled.'}
            
            return False, {'error': 'Unknown wallet type'}
        
        except requests.exceptions.ConnectionError as e:
            logger.error(f"Connection error: {e}")
            return False, {'error': f'Connection refused - is FireWallet running on {host}:{port}?'}
        except requests.exceptions.Timeout as e:
            logger.error(f"Timeout error: {e}")
            return False, {'error': f'Connection timeout ({timeout}s) - check if {host}:{port} is accessible over network'}
        except Exception as e:
            logger.error(f"Wallet connection test failed: {e}")
            return False, {'error': str(e)}
    
    def search_domain_owner(self):
        """Search for domain owner across all wallets"""
        domain = self.domain_search_entry.get().strip()
        if not domain:
            messagebox.showwarning("Input Required", "Please enter a domain name")
            return
        
        self.search_results_text.delete('1.0', tk.END)
        self.search_results_text.insert(tk.END, f"Searching for '{domain}' across {len(self.wallets)} wallet(s)...\\n\\n")
        
        def search():
            found = False
            for name, wallet in self.wallets.items():
                self.search_results_text.insert(tk.END, f"Checking {name}... ")
                self.search_results_text.update()
                
                try:
                    owns_domain = self.check_domain_ownership(wallet, domain)
                    if owns_domain:
                        self.search_results_text.insert(tk.END, f"✓ FOUND!\\n", 'success')
                        self.search_results_text.insert(tk.END, 
                                                       f"  Wallet: {name}\\n"
                                                       f"  Type: {wallet.get('type', 'hsd')}\\n"
                                                       f"  Host: {wallet.get('host')}:{wallet.get('port')}\\n\\n")
                        found = True
                    else:
                        self.search_results_text.insert(tk.END, "Not found\\n")
                except Exception as e:
                    self.search_results_text.insert(tk.END, f"Error: {str(e)}\\n")
            
            if not found:
                self.search_results_text.insert(tk.END, f"\\n❌ Domain '{domain}' not found in any wallet.\\n")
            else:
                self.search_results_text.insert(tk.END, f"\\n✓ Search complete!\\n")
            
            # Configure tag colors
            self.search_results_text.tag_config('success', foreground='green', font=('Arial', 10, 'bold'))
        
        threading.Thread(target=search, daemon=True).start()
    
    def check_domain_ownership(self, wallet, domain) -> bool:
        """Check if wallet owns the given domain"""
        try:
            wallet_type = wallet.get('type', 'hsd')
            host = wallet.get('host', '127.0.0.1')
            port = wallet.get('port', 12039)
            
            if wallet_type == 'hsd':
                # Check via HSD hsw-rpc
                url = f"http://{host}:{port}/wallet/{wallet.get('wallet_id', 'primary')}/name/{domain}"
                headers = {}
                if wallet.get('api_key'):
                    headers['Authorization'] = f"Basic {wallet['api_key']}"
                
                response = requests.get(url, headers=headers, timeout=5)
                if response.status_code == 200:
                    data = response.json()
                    # Domain exists in wallet if it has any associated data
                    return data is not None and len(data) > 0
            
            elif wallet_type == 'firewallet':
                # Check via FireWallet API
                url = f"http://{host}:{port}/api/names"
                response = requests.get(url, timeout=5)
                if response.status_code == 200:
                    data = response.json()
                    names = data.get('names', [])
                    return domain in names
            
            return False
        
        except Exception as e:
            logger.error(f"Domain ownership check failed: {e}")
            raise
    
    def test_selected_wallet(self):
        """Test connection to selected wallet"""
        selection = self.wallet_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a wallet")
            return
        
        item = self.wallet_tree.item(selection[0])
        wallet_name = item['values'][0]
        wallet = self.wallets.get(wallet_name)
        
        if wallet:
            success, info = self.test_wallet_connection(wallet)
            if success:
                messagebox.showinfo("Success", 
                                   f"Connected to {wallet_name}!\n\n"
                                   f"Domains: {info.get('domain_count', '?')}")
            else:
                error_msg = info.get('error', 'Unknown error')
                messagebox.showerror("Connection Failed", 
                                    f"Could not connect to {wallet_name}\n\n"
                                    f"Error: {error_msg}\n\n"
                                    f"Host: {wallet.get('host')}:{wallet.get('port')}\n"
                                    f"Type: {wallet.get('type', 'hsd')}")
    
    def edit_selected_wallet(self):
        """Edit selected wallet configuration"""
        selection = self.wallet_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a wallet to edit")
            return
        
        item = self.wallet_tree.item(selection[0])
        wallet_name = item['values'][0]
        wallet = self.wallets.get(wallet_name)
        
        if not wallet:
            return
        
        # Pre-fill the add wallet tab with existing data
        # Switch to the add wallet tab
        # This is a simple approach - populate the form fields
        self.wallet_name_entry.delete(0, tk.END)
        self.wallet_name_entry.insert(0, wallet_name)
        
        self.wallet_type_var.set(wallet.get('type', 'hsd'))
        
        self.wallet_host_entry.delete(0, tk.END)
        self.wallet_host_entry.insert(0, wallet.get('host', '127.0.0.1'))
        
        self.wallet_port_entry.delete(0, tk.END)
        self.wallet_port_entry.insert(0, str(wallet.get('port', 12039)))
        
        self.wallet_apikey_entry.delete(0, tk.END)
        if wallet.get('api_key'):
            self.wallet_apikey_entry.insert(0, wallet['api_key'])
        
        self.wallet_id_entry.delete(0, tk.END)
        self.wallet_id_entry.insert(0, wallet.get('wallet_id', 'primary'))
        
        self.wallet_purpose_entry.delete(0, tk.END)
        self.wallet_purpose_entry.insert(0, wallet.get('purpose', ''))
        
        # Focus on the add wallet tab (tab index 2)
        messagebox.showinfo("Edit Mode", f"Editing wallet '{wallet_name}'\n\nModify the fields in the 'Add Wallet' tab and click Save.")
    
    def view_wallet_domains(self):
        """View domains in selected wallet"""
        messagebox.showinfo("Coming Soon", "Domain list viewer in development")
    
    def remove_wallet(self):
        """Remove selected wallet"""
        selection = self.wallet_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a wallet to remove")
            return
        
        item = self.wallet_tree.item(selection[0])
        wallet_name = item['values'][0]
        
        if messagebox.askyesno("Confirm", f"Remove wallet '{wallet_name}'?"):
            del self.wallets[wallet_name]
            self.config['wallets'] = self.wallets
            self.refresh_wallet_list()
    
    def test_new_wallet(self):
        """Test new wallet configuration"""
        wallet = self.build_wallet_config()
        if wallet:
            # Show testing dialog
            test_dialog = tk.Toplevel(self.window)
            test_dialog.title("Testing Connection")
            test_dialog.geometry("600x400")
            test_dialog.transient(self.window)
            test_dialog.grab_set()
            
            ttk.Label(test_dialog, text="Connection Test Results", 
                     font=('Arial', 12, 'bold')).pack(pady=10)
            
            results = scrolledtext.ScrolledText(test_dialog, height=15, wrap=tk.WORD)
            results.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
            
            def run_test():
                results.insert(tk.END, f"Testing {wallet.get('type', 'hsd')} connection...\\n")
                results.insert(tk.END, f"Host: {wallet.get('host')}:{wallet.get('port')}\\n")
                results.insert(tk.END, f"\\n")
                test_dialog.update()
                
                success, info = self.test_wallet_connection(wallet)
                
                if success:
                    results.insert(tk.END, "✓ CONNECTION SUCCESSFUL!\\n", 'success')
                    results.insert(tk.END, f"\\nDomains: {info.get('domain_count', '?')}\\n")
                    if info.get('note'):
                        results.insert(tk.END, f"Note: {info['note']}\\n")
                else:
                    results.insert(tk.END, "✗ CONNECTION FAILED\\n", 'error')
                    results.insert(tk.END, f"\\nError: {info.get('error', 'Unknown error')}\\n", 'error')
                    results.insert(tk.END, f"\\nTroubleshooting Tips:\\n")
                    results.insert(tk.END, f"• Verify {wallet.get('type')} is running\\n")
                    results.insert(tk.END, f"• Check firewall allows port {wallet.get('port')}\\n")
                    results.insert(tk.END, f"• For HSD: verify API key is correct\\n")
                    results.insert(tk.END, f"• For FireWallet: ensure API is enabled\\n")
                    results.insert(tk.END, f"• For remote: verify Tailnet connectivity\\n")
                
                results.tag_config('success', foreground='green', font=('Arial', 10, 'bold'))
                results.tag_config('error', foreground='red', font=('Arial', 10, 'bold'))
                
                tk.Button(test_dialog, text="Close", command=test_dialog.destroy,
                         bg='#DC143C', fg='white', padx=20, pady=5).pack(pady=10)
            
            threading.Thread(target=run_test, daemon=True).start()
    
    def save_new_wallet(self):
        """Save new wallet configuration"""
        wallet = self.build_wallet_config()
        if not wallet:
            return
        
        name = self.wallet_name_entry.get().strip()
        if not name:
            messagebox.showerror("Error", "Please enter a wallet name")
            return
        
        if name in self.wallets:
            if not messagebox.askyesno("Overwrite", f"Wallet '{name}' already exists. Overwrite?"):
                return
        
        self.wallets[name] = wallet
        self.config['wallets'] = self.wallets
        
        # Save config to disk
        self.save_config()
        
        self.refresh_wallet_list()
        messagebox.showinfo("Success", f"Wallet '{name}' saved!")
    
    def build_wallet_config(self) -> Optional[Dict]:
        """Build wallet config from form"""
        return {
            'type': self.wallet_type_var.get(),
            'host': self.wallet_host_entry.get().strip(),
            'port': int(self.wallet_port_entry.get()),
            'api_key': self.wallet_apikey_entry.get().strip(),
            'wallet_id': self.wallet_id_entry.get().strip(),
            'purpose': self.wallet_purpose_entry.get().strip()
        }
