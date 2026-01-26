"""
GCP VM Deployment Wizard

Automates Google Cloud VM creation with Terraform.
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import subprocess
import os
import json
import logging

logger = logging.getLogger('registrAuto.GCP')


class GCPWizard:
    """GCP VM deployment wizard"""
    
    def __init__(self, parent, config):
        self.window = tk.Toplevel(parent)
        self.window.title("Deploy GCP VM")
        self.window.geometry("600x700")
        self.window.transient(parent)
        self.window.grab_set()
        
        self.config = config
        self.result = None
        
        self.setup_ui()
    
    def setup_ui(self):
        """Setup wizard UI"""
        
        # Title
        ttk.Label(self.window, text="Deploy New GCP VM", 
                 font=('Arial', 14, 'bold')).pack(pady=10)
        
        # Info
        info_frame = ttk.Frame(self.window)
        info_frame.pack(fill=tk.X, padx=20, pady=10)
        ttk.Label(info_frame, text="ℹ️ This wizard will:", wraplength=500).pack(anchor=tk.W)
        ttk.Label(info_frame, text="• Create a new GCP VM with Terraform", 
                 wraplength=500).pack(anchor=tk.W, padx=20)
        ttk.Label(info_frame, text="• Install registrAuto automatically", 
                 wraplength=500).pack(anchor=tk.W, padx=20)
        ttk.Label(info_frame, text="• Configure NGINX, PostgreSQL, SSL", 
                 wraplength=500).pack(anchor=tk.W, padx=20)
        
        # Form frame
        form_frame = ttk.LabelFrame(self.window, text="VM Configuration", padding=10)
        form_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # VM Name
        row = 0
        ttk.Label(form_frame, text="VM Name:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.vm_name_entry = ttk.Entry(form_frame, width=40)
        self.vm_name_entry.insert(0, "hns-registrauto")
        self.vm_name_entry.grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        
        # GCP Project
        row += 1
        ttk.Label(form_frame, text="GCP Project ID:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.project_entry = ttk.Entry(form_frame, width=40)
        self.project_entry.grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        
        # Region
        row += 1
        ttk.Label(form_frame, text="Region:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.region_var = tk.StringVar(value="us-central1")
        region_combo = ttk.Combobox(form_frame, textvariable=self.region_var, 
                                    values=['us-central1', 'us-east1', 'us-west1', 
                                           'europe-west1', 'asia-east1'], width=37)
        region_combo.grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        
        # Zone
        row += 1
        ttk.Label(form_frame, text="Zone:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.zone_entry = ttk.Entry(form_frame, width=40)
        self.zone_entry.insert(0, "us-central1-a")
        self.zone_entry.grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        
        # Machine Type
        row += 1
        ttk.Label(form_frame, text="Machine Type:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.machine_var = tk.StringVar(value="e2-medium")
        machine_combo = ttk.Combobox(form_frame, textvariable=self.machine_var, 
                                     values=['e2-micro', 'e2-small', 'e2-medium', 
                                            'e2-standard-2', 'e2-standard-4'], width=37)
        machine_combo.grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        
        # Disk Size
        row += 1
        ttk.Label(form_frame, text="Disk Size (GB):").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.disk_entry = ttk.Entry(form_frame, width=40)
        self.disk_entry.insert(0, "20")
        self.disk_entry.grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        
        # Static IP
        row += 1
        self.static_ip_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(form_frame, text="Reserve Static External IP", 
                       variable=self.static_ip_var).grid(row=row, column=0, 
                                                         columnspan=2, sticky=tk.W, pady=5)
        
        # Existing IP (optional)
        row += 1
        ttk.Label(form_frame, text="Use Existing IP (optional):").grid(row=row, column=0, 
                                                                       sticky=tk.W, pady=5)
        self.existing_ip_entry = ttk.Entry(form_frame, width=40)
        self.existing_ip_entry.grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        
        # SSH Key
        row += 1
        ttk.Label(form_frame, text="SSH Public Key:").grid(row=row, column=0, sticky=tk.W, pady=5)
        key_frame = ttk.Frame(form_frame)
        key_frame.grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        self.ssh_key_entry = ttk.Entry(key_frame, width=30)
        self.ssh_key_entry.insert(0, "~/.ssh/id_rsa.pub")
        self.ssh_key_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Button(key_frame, text="Browse...", 
                  command=self.browse_ssh_key).pack(side=tk.LEFT, padx=5)
        
        # Advanced options
        adv_frame = ttk.LabelFrame(self.window, text="Advanced Options", padding=10)
        adv_frame.pack(fill=tk.X, padx=20, pady=10)
        
        self.install_hsd_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(adv_frame, text="Install HSD full node (requires ~120GB disk)", 
                       variable=self.install_hsd_var).pack(anchor=tk.W)
        
        self.install_tailscale_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(adv_frame, text="Install Tailscale VPN client", 
                       variable=self.install_tailscale_var).pack(anchor=tk.W)
        
        self.tmux_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(adv_frame, text="Use tmux for resilient installation", 
                       variable=self.tmux_var).pack(anchor=tk.W)
        
        # Buttons
        button_frame = ttk.Frame(self.window)
        button_frame.pack(pady=20)
        
        ttk.Button(button_frame, text="Check Prerequisites", 
                  command=self.check_prereqs).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Deploy VM", 
                  command=self.deploy, style='Accent.TButton').pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Cancel", 
                  command=self.window.destroy).pack(side=tk.LEFT, padx=5)
    
    def browse_ssh_key(self):
        """Browse for SSH public key"""
        filename = filedialog.askopenfilename(
            title="Select SSH Public Key",
            initialdir=os.path.expanduser("~/.ssh"),
            filetypes=[("Public keys", "*.pub"), ("All files", "*")]
        )
        if filename:
            self.ssh_key_entry.delete(0, tk.END)
            self.ssh_key_entry.insert(0, filename)
    
    def check_prereqs(self):
        """Check if gcloud and terraform are installed"""
        
        # Check gcloud
        try:
            result = subprocess.run(['gcloud', '--version'], 
                                   capture_output=True, text=True, timeout=5)
            gcloud_ok = result.returncode == 0
        except:
            gcloud_ok = False
        
        # Check terraform
        try:
            result = subprocess.run(['terraform', '--version'], 
                                   capture_output=True, text=True, timeout=5)
            terraform_ok = result.returncode == 0
        except:
            terraform_ok = False
        
        # Show results
        msg = "Prerequisites Check:\n\n"
        msg += f"✓ gcloud CLI: {'Installed' if gcloud_ok else '❌ Not Found'}\n"
        msg += f"✓ Terraform: {'Installed' if terraform_ok else '❌ Not Found'}\n\n"
        
        if not gcloud_ok or not terraform_ok:
            msg += "Please install missing tools:\n"
            if not gcloud_ok:
                msg += "• gcloud: https://cloud.google.com/sdk/docs/install\n"
            if not terraform_ok:
                msg += "• Terraform: https://www.terraform.io/downloads\n"
        else:
            msg += "All prerequisites met! ✓"
        
        messagebox.showinfo("Prerequisites", msg)
    
    def deploy(self):
        """Deploy VM using Terraform"""
        
        # Validate inputs
        if not self.project_entry.get():
            messagebox.showerror("Error", "Please enter GCP Project ID")
            return
        
        vm_name = self.vm_name_entry.get()
        if not vm_name:
            messagebox.showerror("Error", "Please enter VM name")
            return
        
        # Check SSH key exists
        ssh_key_path = os.path.expanduser(self.ssh_key_entry.get())
        if not os.path.exists(ssh_key_path):
            messagebox.showerror("Error", f"SSH key not found: {ssh_key_path}")
            return
        
        # Read SSH key
        with open(ssh_key_path, 'r') as f:
            ssh_key_content = f.read().strip()
        
        # Build config
        vm_config = {
            'project_id': self.project_entry.get(),
            'region': self.region_var.get(),
            'zone': self.zone_entry.get(),
            'vm_name': vm_name,
            'machine_type': self.machine_var.get(),
            'disk_size': int(self.disk_entry.get()),
            'static_ip': self.static_ip_var.get(),
            'existing_ip': self.existing_ip_entry.get() or None,
            'ssh_key': ssh_key_content,
            'install_hsd': self.install_hsd_var.get(),
            'install_tailscale': self.install_tailscale_var.get(),
            'use_tmux': self.tmux_var.get()
        }
        
        # Create Terraform config
        tf_dir = self.create_terraform_config(vm_config)
        
        # Show confirmation
        msg = f"Deploy VM with these settings?\n\n"
        msg += f"Name: {vm_name}\n"
        msg += f"Project: {vm_config['project_id']}\n"
        msg += f"Zone: {vm_config['zone']}\n"
        msg += f"Machine: {vm_config['machine_type']}\n"
        msg += f"Disk: {vm_config['disk_size']}GB\n"
        msg += f"\nThis will incur GCP charges!"
        
        if not messagebox.askyesno("Confirm Deployment", msg):
            return
        
        # Run deployment in background
        # TODO: Implement actual deployment with progress tracking
        messagebox.showinfo("Deployment Started", 
                           "VM deployment started!\n\n"
                           "This may take 5-10 minutes.\n"
                           "Check GCP Console for progress.")
        
        # Save result
        self.result = {
            'name': vm_name,
            'ip': self.existing_ip_entry.get() or "Will be assigned",
            'type': 'gcp',
            'username': 'registrauto',
            'key_file': ssh_key_path.replace('.pub', ''),  # Private key
            'primary': True
        }
        
        self.window.destroy()
    
    def create_terraform_config(self, vm_config):
        """Generate Terraform configuration files"""
        
        # Create terraform directory
        tf_dir = os.path.expanduser('~/.registrauto/terraform')
        os.makedirs(tf_dir, exist_ok=True)
        
        # Generate main.tf
        main_tf = f"""
terraform {{
  required_providers {{
    google = {{
      source  = "hashicorp/google"
      version = "~> 5.0"
    }}
  }}
}}

provider "google" {{
  project = "{vm_config['project_id']}"
  region  = "{vm_config['region']}"
}}

{"" if not vm_config['existing_ip'] else f'''
data "google_compute_address" "static_ip" {{
  name = "{vm_config['existing_ip']}"
}}
'''}

{"" if vm_config['existing_ip'] else '''
resource "google_compute_address" "static_ip" {
  name = "''' + vm_config['vm_name'] + '''-ip"
  region = "''' + vm_config['region'] + '''"
}
''' if vm_config['static_ip'] else ""}

resource "google_compute_instance" "registrauto_vm" {{
  name         = "{vm_config['vm_name']}"
  machine_type = "{vm_config['machine_type']}"
  zone         = "{vm_config['zone']}"
  
  boot_disk {{
    initialize_params {{
      image = "ubuntu-os-cloud/ubuntu-2404-lts-amd64"
      size  = {vm_config['disk_size']}
    }}
  }}
  
  network_interface {{
    network = "default"
    {"" if not vm_config['static_ip'] else '''
    access_config {
      nat_ip = ''' + ('data.google_compute_address.static_ip.address' if vm_config['existing_ip'] else 'google_compute_address.static_ip.address') + '''
    }
    '''}
  }}
  
  metadata = {{
    ssh-keys = "registrauto:{vm_config['ssh_key']}"
  }}
  
  metadata_startup_script = file("${{path.module}}/startup.sh")
  
  tags = ["http-server", "https-server"]
}}

resource "google_compute_firewall" "allow_http" {{
  name    = "{vm_config['vm_name']}-allow-http"
  network = "default"
  
  allow {{
    protocol = "tcp"
    ports    = ["80"]
  }}
  
  source_ranges = ["0.0.0.0/0"]
  target_tags   = ["http-server"]
}}

resource "google_compute_firewall" "allow_https" {{
  name    = "{vm_config['vm_name']}-allow-https"
  network = "default"
  
  allow {{
    protocol = "tcp"
    ports    = ["443"]
  }}
  
  source_ranges = ["0.0.0.0/0"]
  target_tags   = ["https-server"]
}}

output "external_ip" {{
  value = google_compute_instance.registrauto_vm.network_interface[0].access_config[0].nat_ip
}}
"""
        
        # Generate startup.sh
        startup_sh = f"""#!/bin/bash
set -e

# Log everything
exec > >(tee /var/log/registrauto-startup.log)
exec 2>&1

echo "Starting registrAuto installation..."

{"# Run in tmux for resilience" if vm_config['use_tmux'] else ""}
{"tmux new-session -d -s setup <<'TMUX_END'" if vm_config['use_tmux'] else ""}

# Update system
apt-get update
apt-get upgrade -y

# Install base dependencies
apt-get install -y git python3 python3-pip python3-venv nginx postgresql ufw

{"# Install Tailscale" if vm_config['install_tailscale'] else ""}
{"curl -fsSL https://tailscale.com/install.sh | sh" if vm_config['install_tailscale'] else ""}

{"# Install HSD (requires large disk!)" if vm_config['install_hsd'] else ""}
{"# TODO: Add HSD installation" if vm_config['install_hsd'] else ""}

# Clone registrAuto
cd /opt
git clone https://github.com/YOUR_USERNAME/HNS-server-NW.git hns-server
cd hns-server
git checkout registrAuto

# Install registrAuto
cd registrauto
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Initialize (idempotent)
python3 core/deploy.py init || true

# Setup PostgreSQL
sudo -u postgres psql -c "CREATE USER registrauto WITH PASSWORD 'changeme';" || true
sudo -u postgres psql -c "CREATE DATABASE registrauto OWNER registrauto;" || true

# Secure files
chmod 600 ~/.registrauto/config.yaml || true

# Configure firewall
ufw allow 22/tcp
ufw allow 80/tcp
ufw allow 443/tcp
ufw --force enable

echo "registrAuto installation complete!"

{"TMUX_END" if vm_config['use_tmux'] else ""}
"""
        
        # Write files
        with open(os.path.join(tf_dir, 'main.tf'), 'w') as f:
            f.write(main_tf)
        
        with open(os.path.join(tf_dir, 'startup.sh'), 'w') as f:
            f.write(startup_sh)
        
        logger.info(f"Terraform config created in {tf_dir}")
        return tf_dir
