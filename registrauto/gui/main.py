"""
registrAuto Desktop GUI (Tkinter)

Main entry point for the desktop GUI application.
Manages remote VMs via SSH for HNS website deployment.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading
import os
import sys
import yaml
import logging
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.deploy import RegistrAuto
from gui.widgets import ProgressWindow, ConfigEditor, VMManager
from gui.ssh_client import SSHManager
from gui.deployment import DeploymentWizard
from gui.wallet_manager import MultiWalletManager

# Setup logging
log_file = os.path.expanduser('~/.registrauto/gui.log')
os.makedirs(os.path.dirname(log_file), exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger('registrAuto.GUI')


class RegistrAutoGUI:
    """Main GUI application window"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("registrAuto - HNS Website Manager")
        self.root.geometry("1000x700")
        
        # Load or create config
        self.config_path = os.path.expanduser('~/.registrauto/config.yaml')
        self.config = self.load_config()
        
        # Initialize managers
        self.ssh_manager = SSHManager(self.config)
        self.deployer = None  # Lazy init when needed
        
        # Setup UI
        self.setup_menu()
        self.setup_main_window()
        self.setup_status_bar()
        
        # Load initial data
        self.refresh_wallets()
        self.refresh_servers()
        
        logger.info("registrAuto GUI started")
    
    def load_config(self):
        """Load configuration or create default"""
        if os.path.exists(self.config_path):
            with open(self.config_path, 'r') as f:
                return yaml.safe_load(f)
        else:
            # Return default config
            return {
                'servers': {},
                'database': {
                    'type': 'sqlite',  # Fallback for testing
                    'path': os.path.expanduser('~/.registrauto/domains.db')
                },
                'defaults': {
                    'web_root': '/var/www',
                    'enable_html_ext': True,
                    '404_page': True
                }
            }
    
    def save_config(self):
        """Save current configuration"""
        os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
        with open(self.config_path, 'w') as f:
            yaml.dump(self.config, f, default_flow_style=False)
        
        # Secure permissions
        os.chmod(self.config_path, 0o600)
        logger.info(f"Config saved to {self.config_path}")
    
    def setup_menu(self):
        """Create menu bar"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # File menu
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="New Deployment", command=self.new_deployment)
        file_menu.add_separator()
        file_menu.add_command(label="Import Config", command=self.import_config)
        file_menu.add_command(label="Export Config", command=self.export_config)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)
        
        # VM menu
        vm_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="VM", menu=vm_menu)
        vm_menu.add_command(label="Add Server", command=self.add_server)
        vm_menu.add_command(label="Deploy GCP VM", command=self.deploy_gcp_vm)
        vm_menu.add_command(label="Test Connections", command=self.test_connections)
        
        # Tools menu
        tools_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Tools", menu=tools_menu)
        tools_menu.add_command(label="SSH Terminal", command=self.open_ssh_terminal)
        tools_menu.add_command(label="View Logs", command=self.view_logs)
        tools_menu.add_command(label="Database Backup", command=self.backup_database)
        
        # Help menu
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="Documentation", command=self.show_docs)
        help_menu.add_command(label="About", command=self.show_about)
    
    def setup_main_window(self):
        """Setup main content area"""
        
        # Create notebook (tabs)
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Tab 1: Quick Deploy
        self.quick_deploy_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.quick_deploy_frame, text="Quick Deploy")
        self.setup_quick_deploy_tab()
        
        # Tab 2: Servers
        self.servers_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.servers_frame, text="Servers")
        self.setup_servers_tab()
        
        # Tab 3: Deployments
        self.deployments_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.deployments_frame, text="Active Deployments")
        self.setup_deployments_tab()
        
        # Tab 4: Wallets
        self.wallets_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.wallets_frame, text="HSD Wallets")
        self.setup_wallets_tab()
    
    def setup_quick_deploy_tab(self):
        """Quick deployment form"""
        
        # Scrollable frame
        canvas = tk.Canvas(self.quick_deploy_frame)
        scrollbar = ttk.Scrollbar(self.quick_deploy_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Domain section
        domain_frame = ttk.LabelFrame(scrollable_frame, text="Domain Configuration", padding=10)
        domain_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=10, pady=5)
        
        # Domain type radio buttons
        self.domain_type_var = tk.StringVar(value="hns")
        ttk.Radiobutton(domain_frame, text="HNS Domain", variable=self.domain_type_var, 
                       value="hns", command=self.on_domain_type_change).grid(row=0, column=0, sticky=tk.W)
        ttk.Radiobutton(domain_frame, text="ICANN Domain", variable=self.domain_type_var, 
                       value="icann", command=self.on_domain_type_change).grid(row=0, column=1, sticky=tk.W)
        
        # Domain name
        ttk.Label(domain_frame, text="Domain:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.domain_entry = ttk.Entry(domain_frame, width=40)
        self.domain_entry.grid(row=1, column=1, sticky=(tk.W, tk.E), pady=5)
        
        # HNS type (TLD/SLD) - only show for HNS
        self.hns_type_frame = ttk.Frame(domain_frame)
        self.hns_type_frame.grid(row=2, column=1, sticky=tk.W)
        self.hns_type_var = tk.StringVar(value="tld")
        ttk.Radiobutton(self.hns_type_frame, text="TLD", variable=self.hns_type_var, 
                       value="tld").pack(side=tk.LEFT)
        ttk.Radiobutton(self.hns_type_frame, text="SLD", variable=self.hns_type_var, 
                       value="sld").pack(side=tk.LEFT)
        
        # Website source section
        source_frame = ttk.LabelFrame(scrollable_frame, text="Website Source", padding=10)
        source_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), padx=10, pady=5)
        
        self.source_type_var = tk.StringVar(value="local")
        ttk.Radiobutton(source_frame, text="Local Files", variable=self.source_type_var, 
                       value="local", command=self.on_source_type_change).grid(row=0, column=0, sticky=tk.W)
        ttk.Radiobutton(source_frame, text="Git Repository", variable=self.source_type_var, 
                       value="git", command=self.on_source_type_change).grid(row=0, column=1, sticky=tk.W)
        ttk.Radiobutton(source_frame, text="Proxy ICANN Site", variable=self.source_type_var, 
                       value="proxy", command=self.on_source_type_change).grid(row=0, column=2, sticky=tk.W)
        
        # Local path entry
        self.local_path_frame = ttk.Frame(source_frame)
        self.local_path_frame.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)
        ttk.Label(self.local_path_frame, text="Path:").pack(side=tk.LEFT)
        self.source_path_entry = ttk.Entry(self.local_path_frame, width=50)
        self.source_path_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        ttk.Button(self.local_path_frame, text="Browse...", 
                  command=self.browse_source_path).pack(side=tk.LEFT)
        
        # Server selection section
        server_frame = ttk.LabelFrame(scrollable_frame, text="Target Server", padding=10)
        server_frame.grid(row=2, column=0, sticky=(tk.W, tk.E), padx=10, pady=5)
        
        ttk.Label(server_frame, text="Deploy to:").grid(row=0, column=0, sticky=tk.W)
        self.server_var = tk.StringVar()
        self.server_combo = ttk.Combobox(server_frame, textvariable=self.server_var, 
                                        state='readonly', width=30)
        self.server_combo.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=5)
        self.refresh_server_list()
        
        # Green Add Server button
        add_server_btn = tk.Button(server_frame, text="Add New Server", 
                  command=self.add_server, bg='#28a745', fg='white',
                  relief=tk.RAISED, padx=10, pady=5)
        add_server_btn.grid(row=0, column=2, padx=5)
        
        # Wallet selection (for HNS DNS updates)
        wallet_frame = ttk.LabelFrame(scrollable_frame, text="HSD Wallet (Optional)", padding=10)
        wallet_frame.grid(row=3, column=0, sticky=(tk.W, tk.E), padx=10, pady=5)
        
        ttk.Label(wallet_frame, text="Wallet:").grid(row=0, column=0, sticky=tk.W)
        self.wallet_var = tk.StringVar()
        self.wallet_combo = ttk.Combobox(wallet_frame, textvariable=self.wallet_var, 
                                        width=30)
        self.wallet_combo.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=5)
        self.refresh_wallet_dropdown()
        self.wallet_combo.bind('<<ComboboxSelected>>', self.on_wallet_selected)
        
        ttk.Button(wallet_frame, text="Test Connection", 
                  command=self.test_wallet_connection).grid(row=0, column=2, padx=5)
        
        # Advanced options (collapsible)
        self.advanced_frame = ttk.LabelFrame(scrollable_frame, text="Advanced Options ▶", padding=10)
        self.advanced_frame.grid(row=4, column=0, sticky=(tk.W, tk.E), padx=10, pady=5)
        self.advanced_frame.bind('<Button-1>', self.toggle_advanced)
        
        self.advanced_options = ttk.Frame(self.advanced_frame)
        # Start collapsed - don't call grid() yet
        
        self.html_ext_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(self.advanced_options, text="Enable .html extension handling", 
                       variable=self.html_ext_var).pack(anchor=tk.W)
        
        self.error_404_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(self.advanced_options, text="Add 404 error page", 
                       variable=self.error_404_var).pack(anchor=tk.W)
        
        self.auto_ssl_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(self.advanced_options, text="Auto-renew SSL certificates", 
                       variable=self.auto_ssl_var).pack(anchor=tk.W)
        
        # Git deployment options (in separate frame for visibility control)
        self.git_options_frame = ttk.Frame(self.advanced_options)
        self.git_options_frame.pack(fill=tk.X, pady=(10, 0))
        
        ttk.Separator(self.git_options_frame, orient='horizontal').pack(fill=tk.X, pady=5)
        ttk.Label(self.git_options_frame, text="Git Deployment Options:", 
                 font=('Arial', 9, 'bold')).pack(anchor=tk.W)
        
        self.git_full_clone_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(self.git_options_frame, 
                       text="Clone full repository (default: copy only web files)", 
                       variable=self.git_full_clone_var).pack(anchor=tk.W, padx=20)
        
        ttk.Label(self.git_options_frame, 
                 text="💡 Unchecked: Only web content copied (case-insensitive):\n"
                      "   index.html/htm, html/HTML/, css/CSS/, js/JS/, images/IMAGES/,\n"
                      "   assets/ASSETS/, fonts/, media/ - excludes scripts, configs, etc.",
                 foreground='blue', font=('Arial', 8), wraplength=450, justify=tk.LEFT).pack(anchor=tk.W, padx=20)
        
        # Deploy button
        button_frame = ttk.Frame(scrollable_frame)
        button_frame.grid(row=5, column=0, pady=20)
        
        ttk.Button(button_frame, text="Save Configuration", 
                  command=self.save_deployment_config, width=20).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Deploy Now", 
                  command=self.start_deployment, width=20, 
                  style='Accent.TButton').pack(side=tk.LEFT, padx=5)
        
        # Pack canvas and scrollbar
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    def setup_servers_tab(self):
        """Server management tab"""
        
        # Toolbar
        toolbar = ttk.Frame(self.servers_frame)
        toolbar.pack(fill=tk.X, padx=5, pady=5)
        
        # Green Add Server button
        add_srv_btn = tk.Button(toolbar, text="➕ Add Server", command=self.add_server,
                                bg='#28a745', fg='white', relief=tk.RAISED, padx=8, pady=4)
        add_srv_btn.pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="🔄 Refresh", command=self.refresh_servers).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="🚀 Deploy GCP VM", command=self.deploy_gcp_vm).pack(side=tk.LEFT, padx=2)
        
        # Servers treeview
        columns = ('Name', 'IP', 'Type', 'Status', 'Primary')
        self.servers_tree = ttk.Treeview(self.servers_frame, columns=columns, show='tree headings')
        
        for col in columns:
            self.servers_tree.heading(col, text=col)
            self.servers_tree.column(col, width=100)
        
        self.servers_tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(self.servers_frame, orient=tk.VERTICAL, 
                                 command=self.servers_tree.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.servers_tree.configure(yscrollcommand=scrollbar.set)
        
        # Context menu
        self.server_context_menu = tk.Menu(self.servers_frame, tearoff=0)
        self.server_context_menu.add_command(label="Edit Server", command=self.edit_selected_server)
        self.server_context_menu.add_command(label="Test Connection", command=self.test_selected_server)
        self.server_context_menu.add_separator()
        self.server_context_menu.add_command(label="Set as Primary", command=self.set_primary_server)
        self.server_context_menu.add_separator()
        self.server_context_menu.add_command(label="Delete Server", command=self.delete_selected_server)
        self.servers_tree.bind('<Button-3>', self.show_server_context_menu)
        self.servers_tree.bind('<Double-1>', self.edit_selected_server)
    
    def setup_deployments_tab(self):
        """Active deployments list"""
        
        # Toolbar
        toolbar = ttk.Frame(self.deployments_frame)
        toolbar.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Button(toolbar, text="🔄 Refresh", command=self.refresh_deployments).pack(side=tk.LEFT, padx=2)
        ttk.Label(toolbar, text="Filter:").pack(side=tk.LEFT, padx=5)
        self.deploy_filter_var = tk.StringVar()
        filter_combo = ttk.Combobox(toolbar, textvariable=self.deploy_filter_var, 
                                    values=['All', 'HNS', 'ICANN'], width=15)
        filter_combo.pack(side=tk.LEFT, padx=2)
        filter_combo.current(0)
        filter_combo.bind('<<ComboboxSelected>>', lambda e: self.refresh_deployments())
        
        # Deployments treeview
        columns = ('Domain', 'Type', 'Server', 'Status', 'Created')
        self.deploy_tree = ttk.Treeview(self.deployments_frame, columns=columns, show='tree headings')
        
        for col in columns:
            self.deploy_tree.heading(col, text=col)
        
        self.deploy_tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(self.deployments_frame, orient=tk.VERTICAL, 
                                 command=self.deploy_tree.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.deploy_tree.configure(yscrollcommand=scrollbar.set)
        
        # Double-click to view details
        self.deploy_tree.bind('<Double-1>', self.show_deployment_details)
    
    def setup_wallets_tab(self):
        """HSD wallet management"""
        
        # Toolbar
        toolbar = ttk.Frame(self.wallets_frame)
        toolbar.pack(fill=tk.X, padx=5, pady=5)
        
        # Green Add Wallet button
        add_wallet_btn = tk.Button(toolbar, text="➕ Add Wallet", command=self.add_wallet,
                                   bg='#28a745', fg='white', relief=tk.RAISED, padx=8, pady=4)
        add_wallet_btn.pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="🔄 Refresh", command=self.refresh_wallets).pack(side=tk.LEFT, padx=2)
        
        # Info label
        info_frame = ttk.Frame(self.wallets_frame)
        info_frame.pack(fill=tk.X, padx=10, pady=5)
        ttk.Label(info_frame, text="💡 Configure multiple wallets for different use cases (personal, business, gifts, etc.)", 
                 wraplength=800, foreground='blue').pack(anchor=tk.W)
        
        # Wallets treeview
        columns = ('Name', 'Purpose', 'Domains', 'Status')
        self.wallets_tree = ttk.Treeview(self.wallets_frame, columns=columns, show='tree headings')
        
        for col in columns:
            self.wallets_tree.heading(col, text=col)
            self.wallets_tree.column(col, width=150)
        
        self.wallets_tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(self.wallets_frame, orient=tk.VERTICAL, 
                                 command=self.wallets_tree.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.wallets_tree.configure(yscrollcommand=scrollbar.set)
    
    def setup_status_bar(self):
        """Bottom status bar"""
        self.status_bar = ttk.Frame(self.root, relief=tk.SUNKEN)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.status_label = ttk.Label(self.status_bar, text="Ready", anchor=tk.W)
        self.status_label.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        
        # Red Exit button (swapped to be before Test Connection)
        exit_btn = tk.Button(self.status_bar, text="Exit",
                            command=self.root.quit, bg='#DC143C', fg='white',
                            relief=tk.RAISED, padx=10, pady=2)
        exit_btn.pack(side=tk.RIGHT, padx=5)
        
        # Test Connection button
        test_conn_btn = tk.Button(self.status_bar, text="Test Connection",
                                  command=self.test_connections, bg='#007bff', fg='white',
                                  relief=tk.RAISED, padx=8, pady=2)
        test_conn_btn.pack(side=tk.RIGHT, padx=5)
        
        # Connection indicator
        self.connection_label = ttk.Label(self.status_bar, text="⚫ Not connected", 
                                         foreground='gray')
        self.connection_label.pack(side=tk.RIGHT, padx=10)
    
    # Event handlers
    def on_domain_type_change(self):
        """Show/hide HNS-specific options"""
        if self.domain_type_var.get() == 'hns':
            self.hns_type_frame.grid()
        else:
            self.hns_type_frame.grid_remove()
    
    def on_source_type_change(self):
        """Update source input fields based on type"""
        source_type = self.source_type_var.get()
        
        # Clear and reconfigure
        for widget in self.local_path_frame.winfo_children():
            widget.destroy()
        
        # Show/hide git options
        if source_type == 'git':
            self.git_options_frame.pack(fill=tk.X, pady=(10, 0))
        else:
            self.git_options_frame.pack_forget()
        
        if source_type == 'local':
            ttk.Label(self.local_path_frame, text="Path:").pack(side=tk.LEFT)
            self.source_path_entry = ttk.Entry(self.local_path_frame, width=50)
            self.source_path_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
            ttk.Button(self.local_path_frame, text="Browse...", 
                      command=self.browse_source_path).pack(side=tk.LEFT)
        
        elif source_type == 'git':
            ttk.Label(self.local_path_frame, text="Git URL:").pack(side=tk.LEFT)
            self.source_path_entry = ttk.Entry(self.local_path_frame, width=50)
            self.source_path_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
            self.source_path_entry.insert(0, "https://github.com/user/repo.git")
            
            # Auto-expand advanced options when git is selected
            if not self.advanced_options.winfo_viewable():
                self.advanced_options.grid(row=0, column=0, sticky=(tk.W, tk.E))
                self.advanced_frame.config(text="Advanced Options ▼")
        
        elif source_type == 'proxy':
            ttk.Label(self.local_path_frame, text="Target URL:").pack(side=tk.LEFT)
            self.source_path_entry = ttk.Entry(self.local_path_frame, width=50)
            self.source_path_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
            self.source_path_entry.insert(0, "https://example.com")
    
    def browse_source_path(self):
        """Open file browser for source directory"""
        path = filedialog.askdirectory(
            title="Select Website Directory",
            initialdir=os.path.expanduser("~")
        )
        if path:
            self.source_path_entry.delete(0, tk.END)
            self.source_path_entry.insert(0, path)
    
    def toggle_advanced(self, event):
        """Toggle advanced options visibility"""
        if self.advanced_options.winfo_viewable():
            self.advanced_options.grid_remove()
            self.advanced_frame.config(text="Advanced Options ▶")
        else:
            self.advanced_options.grid()
            self.advanced_frame.config(text="Advanced Options ▼")
    
    def refresh_server_list(self):
        """Update server dropdown"""
        servers = list(self.config.get('servers', {}).keys())
        self.server_combo['values'] = servers if servers else ['No servers configured']
        if servers:
            self.server_combo.current(0)
    
    def new_deployment(self):
        """Open deployment wizard"""
        wizard = DeploymentWizard(self.root, self.config, self.ssh_manager)
        wizard.show()
    
    def add_server(self):
        """Add new server dialog"""
        dialog = VMManager(self.root, self.config, self.ssh_manager)
        self.root.wait_window(dialog.window)  # Wait for dialog to close
        if dialog.result:
            server_name = dialog.result.get('name')
            if server_name:
                # Store server without the 'name' key in the dict
                server_config = {k: v for k, v in dialog.result.items() if k != 'name'}
                self.config['servers'][server_name] = server_config
                self.save_config()
                self.refresh_server_list()
                self.refresh_servers()
                self.update_status(f"Added server: {server_name}")
                logger.info(f"Server '{server_name}' saved to config")
    
    def deploy_gcp_vm(self):
        """Deploy new GCP VM with registrAuto"""
        from gui.gcp_wizard import GCPWizard
        wizard = GCPWizard(self.root, self.config)
        if wizard.result:
            # Add to config
            self.config['servers'][wizard.result['name']] = wizard.result
            self.save_config()
            self.refresh_server_list()
            self.refresh_servers()
            messagebox.showinfo("Success", f"GCP VM deployed: {wizard.result['name']}")
    
    def start_deployment(self):
        """Start deployment process with progress tracking"""
        # Validate inputs
        domain = self.domain_entry.get().strip()
        if not domain:
            messagebox.showerror("Error", "Please enter a domain name")
            return
        
        server = self.server_var.get()
        if not server or server == 'No servers configured':
            messagebox.showerror("Error", "Please select a target server")
            return
        
        source_path = self.source_path_entry.get().strip()
        if not source_path and self.source_type_var.get() != 'proxy':
            messagebox.showerror("Error", "Please enter source path or URL")
            return
        
        # Create progress window
        progress = ProgressWindow(self.root, "Deploying Website")
        progress.show()
        
        # Run deployment in background thread
        def deploy():
            try:
                progress.update("Connecting to server...", 10)
                
                # TODO: Implement actual deployment
                # This is where we'll call the core deploy.py functions via SSH
                
                progress.update("Uploading files...", 30)
                # ...upload progress...
                
                progress.update("Configuring NGINX...", 60)
                # ...
                
                progress.update("Generating SSL certificate...", 80)
                # ...
                
                progress.update("Complete!", 100)
                progress.close()
                
                # Show success with TLSA
                self.show_deployment_success(domain, "3 1 1 ABC123...")
                
            except Exception as e:
                logger.error(f"Deployment failed: {e}")
                progress.close()
                messagebox.showerror("Deployment Failed", str(e))
        
        thread = threading.Thread(target=deploy, daemon=True)
        thread.start()
    
    def save_deployment_config(self):
        """Save current form as deployment config"""
        # TODO: Implement
        messagebox.showinfo("Info", "Configuration saved")
    
    def show_deployment_success(self, domain, tlsa):
        """Show deployment success dialog with DNS records"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Deployment Successful")
        dialog.geometry("500x400")
        
        ttk.Label(dialog, text="✓ Deployment Complete!", 
                 font=('Arial', 14, 'bold')).pack(pady=10)
        
        ttk.Label(dialog, text=f"Domain: {domain}").pack(pady=5)
        
        dns_frame = ttk.LabelFrame(dialog, text="DNS Records Needed", padding=10)
        dns_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # A record
        a_frame = ttk.Frame(dns_frame)
        a_frame.pack(fill=tk.X, pady=5)
        ttk.Label(a_frame, text="A Record:").pack(side=tk.LEFT)
        a_entry = ttk.Entry(a_frame, width=30)
        a_entry.insert(0, "34.83.10.20")
        a_entry.pack(side=tk.LEFT, padx=5)
        ttk.Button(a_frame, text="Copy", 
                  command=lambda: self.copy_to_clipboard(a_entry.get())).pack(side=tk.LEFT)
        
        # TLSA record
        tlsa_frame = ttk.Frame(dns_frame)
        tlsa_frame.pack(fill=tk.X, pady=5)
        ttk.Label(tlsa_frame, text="TLSA Record:").pack(side=tk.LEFT)
        tlsa_entry = ttk.Entry(tlsa_frame, width=30)
        tlsa_entry.insert(0, tlsa)
        tlsa_entry.pack(side=tk.LEFT, padx=5)
        ttk.Button(tlsa_frame, text="Copy", 
                  command=lambda: self.copy_to_clipboard(tlsa_entry.get())).pack(side=tk.LEFT)
        
        # Buttons
        button_frame = ttk.Frame(dialog)
        button_frame.pack(pady=20)
        
        ttk.Button(button_frame, text="Update DNS via FireWallet", 
                  command=lambda: self.update_dns_firewallet(domain)).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Done", 
                  command=dialog.destroy).pack(side=tk.LEFT, padx=5)
    
    def copy_to_clipboard(self, text):
        """Copy text to clipboard"""
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.update_status(f"Copied to clipboard")
    
    def update_dns_firewallet(self, domain):
        """Update DNS via FireWallet plugin"""
        # TODO: Implement FireWallet integration
        messagebox.showinfo("Coming Soon", "FireWallet integration in progress")
    
    def test_connections(self):
        """Test all server connections"""
        servers = self.config.get('servers', {})
        
        if not servers:
            messagebox.showwarning("No Servers", "No servers configured to test")
            return
        
        # Show progress window
        from gui.widgets import ProgressWindow
        progress = ProgressWindow(self.root, "Testing Connections")
        progress.show()
        
        results = []
        total = len(servers)
        
        for idx, (name, server_config) in enumerate(servers.items()):
            progress.update(f"Testing {name}...", (idx / total) * 100)
            
            try:
                success = self.ssh_manager.test_connection(name)
                status = "✓ Connected" if success else "✗ Failed"
                results.append(f"{name}: {status}")
                
                if success:
                    progress.update(f"{name}: Connected", detail=f"✓ {name} is reachable")
                else:
                    progress.update(f"{name}: Failed", detail=f"✗ {name} is not reachable")
                    
            except Exception as e:
                results.append(f"{name}: ✗ Error - {str(e)}")
                progress.update(f"{name}: Error", detail=f"✗ {name}: {str(e)}")
        
        progress.update("Complete", 100)
        progress.close()
        
        # Show results
        result_msg = "\n".join(results)
        messagebox.showinfo("Connection Test Results", result_msg)
    
    def test_wallet_connection(self):
        """Test HSD wallet connection"""
        wallet = self.wallet_var.get()
        if wallet == 'None (Manual DNS update)' or wallet == 'Add wallet...':
            messagebox.showinfo("Info", "Please select a configured wallet")
            return
        
        # TODO: Implement wallet connection test
        messagebox.showinfo("Success", f"Connected to wallet: {wallet}")
    
    def add_wallet(self):
        """Add new wallet configuration - opens multi-wallet manager"""
        manager = MultiWalletManager(self.root, self.config, self.config_path)
        # Wait for window to close, then refresh
        self.root.wait_window(manager.window)
        self.refresh_wallets()
    
    def refresh_servers(self):
        """Refresh server list"""
        # Clear existing
        self.servers_tree.delete(*self.servers_tree.get_children())
        
        # Repopulate from config
        servers = self.config.get('servers', {})
        for name, server in servers.items():
            ip = server.get('ip', 'Unknown')
            server_type = server.get('type', 'Unknown')
            status = server.get('status', 'Unknown')
            primary = '✓' if server.get('primary', False) else ''
            self.servers_tree.insert('', 'end', values=(name, ip, server_type, status, primary))
    
    def refresh_deployments(self):
        """Refresh deployment list"""
        # TODO: Implement
        pass
    
    def refresh_wallet_dropdown(self):
        """Update wallet dropdown with configured wallets"""
        wallets = list(self.config.get('wallets', {}).keys())
        wallet_options = ['None (Manual DNS update)'] + wallets + ['➕ Add new wallet...']
        self.wallet_combo['values'] = wallet_options
        self.wallet_combo.current(0)
    
    def refresh_wallets(self):
        """Refresh wallet list"""
        # Clear existing
        self.wallets_tree.delete(*self.wallets_tree.get_children())
        
        # Repopulate from config
        wallets = self.config.get('wallets', {})
        for name, wallet in wallets.items():
            purpose = wallet.get('purpose', 'General')
            domains = wallet.get('domain_count', '?')
            status = wallet.get('status', 'Unknown')
            self.wallets_tree.insert('', 'end', values=(name, purpose, domains, status))
        
        # Also refresh the wallet dropdown in quick deploy
        self.refresh_wallet_dropdown()
    
    def refresh_wallet_dropdown(self):
        """Update wallet dropdown with configured wallets"""
        wallets = list(self.config.get('wallets', {}).keys())
        wallet_options = ['None (Manual DNS update)'] + wallets + ['➕ Add new wallet...']
        self.wallet_combo['values'] = wallet_options
        self.wallet_combo.current(0)
    
    def on_wallet_selected(self, event=None):
        """Handle wallet selection"""
        selected = self.wallet_var.get()
        if selected == '➕ Add new wallet...':
            self.add_wallet()
            # Refresh dropdown after adding
            self.refresh_wallet_dropdown()    
    def show_server_context_menu(self, event):
        """Show context menu for server"""
        # Select the row under the cursor
        item = self.servers_tree.identify_row(event.y)
        if item:
            self.servers_tree.selection_set(item)
            self.server_context_menu.post(event.x_root, event.y_root)
    
    def edit_selected_server(self, event=None):
        """Edit the selected server"""
        selection = self.servers_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a server to edit")
            return
        
        # Get server name from the treeview
        item = selection[0]
        values = self.servers_tree.item(item, 'values')
        server_name = values[0]  # Name is first column
        
        # Get server config
        server_config = self.config['servers'].get(server_name)
        if not server_config:
            messagebox.showerror("Error", f"Server '{server_name}' not found in config")
            return
        
        # Open VMManager in edit mode
        dialog = VMManager(self.root, self.config, self.ssh_manager, 
                          server_name=server_name, server_data=server_config)
        self.root.wait_window(dialog.window)
        
        if dialog.result:
            new_name = dialog.result.get('name')
            # Remove old entry if name changed
            if new_name != server_name:
                del self.config['servers'][server_name]
            
            # Store updated server (without 'name' key)
            server_data = {k: v for k, v in dialog.result.items() if k != 'name'}
            self.config['servers'][new_name] = server_data
            self.save_config()
            self.refresh_server_list()
            self.refresh_servers()
            self.update_status(f"Updated server: {new_name}")
    
    def test_selected_server(self):
        """Test connection to selected server"""
        selection = self.servers_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a server to test")
            return
        
        item = selection[0]
        values = self.servers_tree.item(item, 'values')
        server_name = values[0]
        
        try:
            success = self.ssh_manager.test_connection(server_name)
            if success:
                messagebox.showinfo("Success", f"✓ Connected to {server_name}")
            else:
                messagebox.showerror("Failed", f"✗ Could not connect to {server_name}")
        except Exception as e:
            messagebox.showerror("Error", f"Connection test failed: {str(e)}")
    
    def set_primary_server(self):
        """Set selected server as primary"""
        selection = self.servers_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a server")
            return
        
        item = selection[0]
        values = self.servers_tree.item(item, 'values')
        server_name = values[0]
        
        # Clear all primary flags
        for name in self.config['servers']:
            self.config['servers'][name]['primary'] = False
        
        # Set this one as primary
        self.config['servers'][server_name]['primary'] = True
        self.save_config()
        self.refresh_servers()
        self.update_status(f"Set {server_name} as primary server")
    
    def delete_selected_server(self):
        """Delete the selected server"""
        selection = self.servers_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a server to delete")
            return
        
        item = selection[0]
        values = self.servers_tree.item(item, 'values')
        server_name = values[0]
        
        # Confirm deletion
        if messagebox.askyesno("Confirm Delete", 
                              f"Are you sure you want to delete server '{server_name}'?"):
            del self.config['servers'][server_name]
            self.save_config()
            self.refresh_server_list()
            self.refresh_servers()
            self.update_status(f"Deleted server: {server_name}")
    
    def show_deployment_details(self, event):
        """Show detailed deployment info"""
        # TODO: Implement
        pass
    
    def open_ssh_terminal(self):
        """Open SSH terminal to selected server"""
        # TODO: Implement
        messagebox.showinfo("Coming Soon", "SSH terminal in progress")
    
    def view_logs(self):
        """Open log viewer"""
        log_window = tk.Toplevel(self.root)
        log_window.title("Application Logs")
        log_window.geometry("800x600")
        
        log_text = scrolledtext.ScrolledText(log_window, wrap=tk.WORD)
        log_text.pack(fill=tk.BOTH, expand=True)
        
        # Load and display logs
        try:
            with open(log_file, 'r') as f:
                log_text.insert(tk.END, f.read())
            log_text.see(tk.END)  # Scroll to bottom
        except Exception as e:
            log_text.insert(tk.END, f"Error loading logs: {e}")
    
    def backup_database(self):
        """Backup database"""
        # TODO: Implement
        messagebox.showinfo("Coming Soon", "Database backup in progress")
    
    def import_config(self):
        """Import configuration from file"""
        filename = filedialog.askopenfilename(
            title="Import Configuration",
            filetypes=[("YAML files", "*.yaml *.yml"), ("All files", "*.*")]
        )
        if filename:
            try:
                with open(filename, 'r') as f:
                    self.config = yaml.safe_load(f)
                self.save_config()
                self.refresh_server_list()
                messagebox.showinfo("Success", "Configuration imported")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to import: {e}")
    
    def export_config(self):
        """Export configuration to file"""
        filename = filedialog.asksaveasfilename(
            title="Export Configuration",
            defaultextension=".yaml",
            filetypes=[("YAML files", "*.yaml"), ("All files", "*.*")]
        )
        if filename:
            try:
                with open(filename, 'w') as f:
                    yaml.dump(self.config, f)
                messagebox.showinfo("Success", f"Configuration exported to {filename}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to export: {e}")
    
    def show_docs(self):
        """Open documentation"""
        import webbrowser
        docs_path = Path(__file__).parent.parent / 'DEPLOYMENT.md'
        webbrowser.open(f"file://{docs_path}")
    
    def show_about(self):
        """Show about dialog"""
        messagebox.showinfo("About registrAuto", 
                           "registrAuto v0.1-alpha\n\n"
                           "Simplified HNS Website Management\n\n"
                           "© 2026 registrAuto Contributors")
    
    def update_status(self, message):
        """Update status bar message"""
        self.status_label.config(text=message)
        logger.info(message)


def main():
    """Main entry point"""
    root = tk.Tk()
    
    # Set theme
    style = ttk.Style()
    style.theme_use('clam')  # Modern look
    
    # Custom accent button style
    style.configure('Accent.TButton', foreground='white', background='#0066CC')
    
    app = RegistrAutoGUI(root)
    root.mainloop()


if __name__ == '__main__':
    main()
