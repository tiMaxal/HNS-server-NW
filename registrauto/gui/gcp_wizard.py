"""
GCP VM Deployment Wizard

Automates Google Cloud VM creation with Terraform.
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog, scrolledtext
import subprocess
import os
import json
import logging
import shutil
import platform
import sys
import ctypes
import tempfile
import threading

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
    
    def _show_manual_command_dialog(self, title, message, command):
        """Show dialog with copyable command"""
        dialog = tk.Toplevel(self.window)
        dialog.title(title)
        dialog.geometry("600x300")
        dialog.transient(self.window)
        dialog.grab_set()
        
        # Message
        msg_frame = ttk.Frame(dialog, padding=10)
        msg_frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(msg_frame, text=message, wraplength=560).pack(pady=10)
        
        # Command box (read-only, selectable)
        ttk.Label(msg_frame, text="Command:", font=('Arial', 10, 'bold')).pack(anchor=tk.W)
        cmd_text = tk.Text(msg_frame, height=2, wrap=tk.WORD, bg='#f0f0f0', 
                          relief=tk.SUNKEN, borderwidth=2)
        cmd_text.pack(fill=tk.X, pady=5)
        cmd_text.insert('1.0', command)
        cmd_text.config(state='normal')  # Keep editable so user can select/copy
        
        # Copy button
        def copy_to_clipboard():
            dialog.clipboard_clear()
            dialog.clipboard_append(command)
            copy_btn.config(text="✓ Copied!", bg='#90EE90')
            dialog.after(2000, lambda: copy_btn.config(text="Copy to Clipboard", bg='#4682B4'))
        
        copy_btn = tk.Button(msg_frame, text="Copy to Clipboard", command=copy_to_clipboard,
                            bg='#4682B4', fg='white', relief=tk.RAISED, padx=15, pady=5)
        copy_btn.pack(pady=10)
        
        # Close button
        close_btn = tk.Button(dialog, text="Close", command=dialog.destroy,
                             bg='#DC143C', fg='white', relief=tk.RAISED, padx=20, pady=5)
        close_btn.pack(pady=10)
        
        # ESC to close
        dialog.bind('<Escape>', lambda e: dialog.destroy())
    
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
        
        # Button frame for SSH key actions
        key_btn_frame = ttk.Frame(key_frame)
        key_btn_frame.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(key_btn_frame, text="Browse...", 
                  command=self.browse_ssh_key).pack(side=tk.LEFT, padx=2)
        
        # Green Generate button
        gen_btn = tk.Button(key_btn_frame, text="Generate",
                           command=self.generate_ssh_key,
                           bg='#28a745', fg='white', padx=8, pady=2)
        gen_btn.pack(side=tk.LEFT, padx=2)
        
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
        
        # Red cancel button
        cancel_btn = tk.Button(button_frame, text="Cancel", 
                  command=self.window.destroy, bg='#DC143C', fg='white',
                  relief=tk.RAISED, padx=10, pady=5)
        cancel_btn.pack(side=tk.LEFT, padx=5)
    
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
    
    def generate_ssh_key(self):
        """Generate SSH key pair with guided wizard"""
        gen_dialog = tk.Toplevel(self.window)
        gen_dialog.title("Generate SSH Key")
        gen_dialog.geometry("650x550")
        gen_dialog.transient(self.window)
        gen_dialog.grab_set()
        
        ttk.Label(gen_dialog, text="Generate SSH Key Pair", 
                 font=('Arial', 14, 'bold')).pack(pady=10)
        
        info_frame = ttk.Frame(gen_dialog, padding=10)
        info_frame.pack(fill=tk.X, padx=20)
        
        ttk.Label(info_frame, 
                 text="This will create a new SSH key pair for authenticating to your GCP VM.\n"
                      "The private key stays on your computer, the public key goes to the VM.",
                 wraplength=600).pack(anchor=tk.W)
        
        # Form
        form_frame = ttk.LabelFrame(gen_dialog, text="Key Configuration", padding=15)
        form_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # Key name
        ttk.Label(form_frame, text="Key Name:").grid(row=0, column=0, sticky=tk.W, pady=5)
        key_name_entry = ttk.Entry(form_frame, width=40)
        key_name_entry.insert(0, "id_rsa_gcp")
        key_name_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), pady=5)
        ttk.Label(form_frame, text="e.g., 'id_rsa_gcp', 'gcp_deploy'", 
                 foreground='gray', font=('Arial', 8)).grid(row=0, column=2, sticky=tk.W, padx=5)
        
        # Save location
        ttk.Label(form_frame, text="Save Location:").grid(row=1, column=0, sticky=tk.W, pady=5)
        location_var = tk.StringVar(value=os.path.expanduser("~/.ssh"))
        location_entry = ttk.Entry(form_frame, textvariable=location_var, width=40)
        location_entry.grid(row=1, column=1, sticky=(tk.W, tk.E), pady=5)
        ttk.Button(form_frame, text="Browse...",
                  command=lambda: self.browse_directory(location_var)).grid(row=1, column=2, padx=5)
        
        # Key type
        ttk.Label(form_frame, text="Key Type:").grid(row=2, column=0, sticky=tk.W, pady=5)
        key_type_var = tk.StringVar(value="rsa")
        type_frame = ttk.Frame(form_frame)
        type_frame.grid(row=2, column=1, sticky=tk.W, pady=5)
        ttk.Radiobutton(type_frame, text="RSA (recommended)", variable=key_type_var, 
                       value="rsa").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(type_frame, text="ED25519", variable=key_type_var, 
                       value="ed25519").pack(side=tk.LEFT, padx=5)
        
        # Key size (only for RSA)
        ttk.Label(form_frame, text="Key Size:").grid(row=3, column=0, sticky=tk.W, pady=5)
        key_size_var = tk.StringVar(value="4096")
        size_combo = ttk.Combobox(form_frame, textvariable=key_size_var, 
                                  values=['2048', '4096'], width=15, state='readonly')
        size_combo.grid(row=3, column=1, sticky=tk.W, pady=5)
        ttk.Label(form_frame, text="RSA only (4096 recommended)", 
                 foreground='gray', font=('Arial', 8)).grid(row=3, column=2, sticky=tk.W, padx=5)
        
        # Comment (email)
        ttk.Label(form_frame, text="Comment (optional):").grid(row=4, column=0, sticky=tk.W, pady=5)
        comment_entry = ttk.Entry(form_frame, width=40)
        comment_entry.insert(0, "gcp-vm-key")
        comment_entry.grid(row=4, column=1, sticky=(tk.W, tk.E), pady=5)
        ttk.Label(form_frame, text="Usually your email", 
                 foreground='gray', font=('Arial', 8)).grid(row=4, column=2, sticky=tk.W, padx=5)
        
        # Passphrase
        ttk.Label(form_frame, text="Passphrase (optional):").grid(row=5, column=0, sticky=tk.W, pady=5)
        passphrase_entry = ttk.Entry(form_frame, width=40, show='*')
        passphrase_entry.grid(row=5, column=1, sticky=(tk.W, tk.E), pady=5)
        ttk.Label(form_frame, text="Leave empty for no passphrase", 
                 foreground='gray', font=('Arial', 8)).grid(row=5, column=2, sticky=tk.W, padx=5)
        
        # Output preview
        output_frame = ttk.LabelFrame(gen_dialog, text="Generated Files", padding=10)
        output_frame.pack(fill=tk.X, padx=20, pady=5)
        
        preview_text = tk.Text(output_frame, height=3, width=70, wrap=tk.WORD, 
                              bg='#f0f0f0', relief=tk.FLAT)
        preview_text.pack(fill=tk.X)
        
        def update_preview(*args):
            location = location_var.get()
            name = key_name_entry.get()
            preview_text.delete('1.0', tk.END)
            preview_text.insert('1.0', 
                              f"Private key: {os.path.join(location, name)}\\n"
                              f"Public key:  {os.path.join(location, name)}.pub")
        
        location_var.trace('w', update_preview)
        key_name_entry.bind('<KeyRelease>', update_preview)
        update_preview()
        
        # Buttons
        button_frame = ttk.Frame(gen_dialog)
        button_frame.pack(pady=15)
        
        # Blue Generate button
        generate_btn = tk.Button(button_frame, text="🔑 Generate Key Pair",
                                command=lambda: self.execute_ssh_keygen(
                                    gen_dialog, location_var.get(), key_name_entry.get(),
                                    key_type_var.get(), key_size_var.get(),
                                    comment_entry.get(), passphrase_entry.get()),
                                bg='#007bff', fg='white', padx=15, pady=8)
        generate_btn.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(button_frame, text="Cancel",
                  command=gen_dialog.destroy).pack(side=tk.LEFT, padx=5)
        
        # Bind ESC
        gen_dialog.bind('<Escape>', lambda e: gen_dialog.destroy())
    
    def browse_directory(self, var):
        """Browse for directory"""
        directory = filedialog.askdirectory(
            title="Select Directory",
            initialdir=var.get()
        )
        if directory:
            var.set(directory)
    
    def execute_ssh_keygen(self, dialog, location, name, key_type, key_size, comment, passphrase):
        """Execute ssh-keygen command"""
        if not name:
            messagebox.showerror("Error", "Please enter a key name", parent=dialog)
            return
        
        # Ensure .ssh directory exists
        os.makedirs(location, exist_ok=True)
        
        # Build key path
        key_path = os.path.join(location, name)
        
        # Check if key already exists
        if os.path.exists(key_path) or os.path.exists(f"{key_path}.pub"):
            if not messagebox.askyesno("Overwrite", 
                                       f"Key '{name}' already exists. Overwrite?",
                                       parent=dialog):
                return
        
        # Create progress dialog
        progress = tk.Toplevel(dialog)
        progress.title("Generating SSH Key")
        progress.geometry("500x250")
        progress.transient(dialog)
        progress.grab_set()
        
        status_label = ttk.Label(progress, text="Generating SSH key pair...", 
                                font=('Arial', 10))
        status_label.pack(pady=20)
        
        progress_bar = ttk.Progressbar(progress, mode='indeterminate', length=400)
        progress_bar.pack(pady=10)
        progress_bar.start()
        
        output_text = tk.Text(progress, height=8, width=60, wrap=tk.WORD)
        output_text.pack(pady=10, padx=20)
        
        def generate():
            try:
                # Build ssh-keygen command
                cmd = ['ssh-keygen', '-t', key_type, '-f', key_path]
                
                if key_type == 'rsa':
                    cmd.extend(['-b', key_size])
                
                if comment:
                    cmd.extend(['-C', comment])
                
                # Add passphrase (empty string for no passphrase)
                cmd.extend(['-N', passphrase if passphrase else ''])
                
                output_text.insert(tk.END, f"Running: {' '.join(cmd)}\\n\\n")
                progress.update()
                
                # Execute ssh-keygen
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
                
                logger.info(f"ssh-keygen stdout: {result.stdout}")
                logger.info(f"ssh-keygen stderr: {result.stderr}")
                
                if result.returncode == 0:
                    output_text.insert(tk.END, "✓ Key pair generated successfully!\\n\\n")
                    output_text.insert(tk.END, f"Private key: {key_path}\\n")
                    output_text.insert(tk.END, f"Public key:  {key_path}.pub\\n\\n")
                    output_text.insert(tk.END, "▶ Press any key to close...\\n", 'success')
                    
                    output_text.tag_config('success', foreground='green', font=('Arial', 10, 'bold'))
                    
                    progress_bar.stop()
                    status_label.config(text="Generation Complete!")
                    
                    # Update the main dialog's SSH key entry
                    self.ssh_key_entry.delete(0, tk.END)
                    self.ssh_key_entry.insert(0, f"{key_path}.pub")
                    
                    # Bind any key to close
                    progress.bind('<Key>', lambda e: [progress.destroy(), dialog.destroy()])
                    progress.focus_set()
                    
                    logger.info(f"SSH key generated: {key_path}")
                else:
                    output_text.insert(tk.END, f"✗ Error generating key:\\n{result.stderr}\\n")
                    output_text.insert(tk.END, "\\n▶ Press any key to close...\\n", 'error')
                    
                    output_text.tag_config('error', foreground='red', font=('Arial', 10, 'bold'))
                    
                    progress_bar.stop()
                    status_label.config(text="Generation Failed")
                    
                    progress.bind('<Key>', lambda e: progress.destroy())
                    progress.focus_set()
                    
                    logger.error(f"SSH key generation failed: {result.stderr}")
            
            except FileNotFoundError:
                output_text.insert(tk.END, "✗ Error: ssh-keygen not found.\\n\\n")
                output_text.insert(tk.END, "Please install OpenSSH:\\n")
                output_text.insert(tk.END, "Windows: Install via Settings > Apps > Optional Features\\n")
                output_text.insert(tk.END, "Or download from: https://www.openssh.com/\\n")
                progress_bar.stop()
                status_label.config(text="ssh-keygen not found")
                
            except Exception as e:
                output_text.insert(tk.END, f"✗ Error: {str(e)}\\n")
                progress_bar.stop()
                status_label.config(text="Generation Failed")
                logger.error(f"SSH key generation exception: {str(e)}")
        
        threading.Thread(target=generate, daemon=True).start()
    
    def check_prereqs(self):
        """Check if gcloud and terraform are installed, offer to install if missing"""
        
        # Check gcloud - try multiple methods
        gcloud_ok = False
        gcloud_version = "Not installed"
        
        # Method 1: Direct command (works if in PATH)
        try:
            result = subprocess.run(['gcloud', '--version'], 
                                   capture_output=True, text=True, timeout=5,
                                   shell=True)  # Use shell for Windows PATH refresh
            if result.returncode == 0:
                gcloud_ok = True
                gcloud_version = result.stdout.split('\n')[0]
        except Exception as e:
            logger.debug(f"gcloud direct check failed: {e}")
        
        # Method 2: Check common Windows install locations
        if not gcloud_ok and platform.system() == "Windows":
            common_paths = [
                os.path.expandvars(r"%LOCALAPPDATA%\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd"),
                os.path.expandvars(r"%ProgramFiles(x86)%\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd"),
                os.path.expandvars(r"%ProgramFiles%\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd"),
            ]
            
            for gcloud_path in common_paths:
                if os.path.exists(gcloud_path):
                    try:
                        result = subprocess.run([gcloud_path, '--version'], 
                                               capture_output=True, text=True, timeout=5)
                        if result.returncode == 0:
                            gcloud_ok = True
                            gcloud_version = result.stdout.split('\n')[0] + " (detected at " + gcloud_path + ")"
                            logger.info(f"Found gcloud at: {gcloud_path}")
                            break
                    except Exception as e:
                        logger.debug(f"Failed to run gcloud at {gcloud_path}: {e}")
        
        # Check terraform
        terraform_ok = False
        terraform_version = "Not installed"
        try:
            result = subprocess.run(['terraform', '--version'], 
                                   capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                terraform_ok = True
                # Extract version from first line
                terraform_version = result.stdout.split('\n')[0].replace('Terraform ', '')
        except FileNotFoundError:
            terraform_ok = False
        except Exception as e:
            logger.error(f"Error checking terraform: {e}")
        
        # Create results dialog
        result_dialog = tk.Toplevel(self.window)
        result_dialog.title("Prerequisites Check")
        result_dialog.geometry("600x400")
        result_dialog.transient(self.window)
        result_dialog.grab_set()
        
        # Title
        ttk.Label(result_dialog, text="Prerequisites Status", 
                 font=('Arial', 14, 'bold')).pack(pady=10)
        
        # Results frame
        results_frame = ttk.Frame(result_dialog, padding=20)
        results_frame.pack(fill=tk.BOTH, expand=True)
        
        # gcloud CLI status
        gcloud_frame = ttk.LabelFrame(results_frame, text="Google Cloud CLI", padding=10)
        gcloud_frame.pack(fill=tk.X, pady=5)
        
        status_icon = "✅" if gcloud_ok else "❌"
        ttk.Label(gcloud_frame, text=f"{status_icon} Status: {gcloud_version}", 
                 font=('Arial', 10, 'bold')).pack(anchor=tk.W)
        
        if not gcloud_ok:
            ttk.Label(gcloud_frame, text="Required for deploying to Google Cloud Platform", 
                     wraplength=500).pack(anchor=tk.W, pady=5)
            
            btn_frame = ttk.Frame(gcloud_frame)
            btn_frame.pack(anchor=tk.W, pady=5)
            
            # Install button
            install_btn = tk.Button(btn_frame, text="📥 Install gcloud CLI",
                                   command=lambda: self.install_gcloud(result_dialog),
                                   bg='#4285f4', fg='white', padx=10, pady=5)
            install_btn.pack(side=tk.LEFT, padx=5)
            
            # Manual link button
            manual_btn = ttk.Button(btn_frame, text="Open Download Page",
                                   command=lambda: self.open_url("https://cloud.google.com/sdk/docs/install"))
            manual_btn.pack(side=tk.LEFT, padx=5)
        
        # Terraform status
        tf_frame = ttk.LabelFrame(results_frame, text="Terraform", padding=10)
        tf_frame.pack(fill=tk.X, pady=5)
        
        status_icon = "✅" if terraform_ok else "❌"
        ttk.Label(tf_frame, text=f"{status_icon} Status: {terraform_version}", 
                 font=('Arial', 10, 'bold')).pack(anchor=tk.W)
        
        if not terraform_ok:
            ttk.Label(tf_frame, text="Required for infrastructure provisioning", 
                     wraplength=500).pack(anchor=tk.W, pady=5)
            
            btn_frame = ttk.Frame(tf_frame)
            btn_frame.pack(anchor=tk.W, pady=5)
            
            # Install button
            install_btn = tk.Button(btn_frame, text="📥 Install Terraform",
                                   command=lambda: self.install_terraform(result_dialog),
                                   bg='#7B42BC', fg='white', padx=10, pady=5)
            install_btn.pack(side=tk.LEFT, padx=5)
            
            # Manual link button
            manual_btn = ttk.Button(btn_frame, text="Open Download Page",
                                   command=lambda: self.open_url("https://www.terraform.io/downloads"))
            manual_btn.pack(side=tk.LEFT, padx=5)
        
        # Summary
        if gcloud_ok and terraform_ok:
            summary_text = "✅ All prerequisites are installed! You're ready to deploy."
            summary_color = 'green'
        else:
            summary_text = "⚠️  Some prerequisites are missing. Install them to continue."
            summary_color = 'orange'
        
        summary_label = ttk.Label(results_frame, text=summary_text, 
                                 font=('Arial', 11, 'bold'), foreground=summary_color)
        summary_label.pack(pady=20)
        
        # Button frame
        button_frame = ttk.Frame(result_dialog)
        button_frame.pack(pady=10)
        
        # Blue Re-check button
        def do_recheck():
            result_dialog.destroy()
            self.window.update()  # Process the destroy event
            self.check_prereqs()
        
        recheck_btn = tk.Button(button_frame, text="🔄 Re-check", 
                  command=do_recheck,
                  bg='#007bff', fg='white', relief=tk.RAISED, padx=15, pady=8)
        recheck_btn.pack(side=tk.LEFT, padx=5)
        
        # Red Exit button
        exit_btn = tk.Button(button_frame, text="Exit", 
                  command=result_dialog.destroy, bg='#DC143C', fg='white',
                  relief=tk.RAISED, padx=20, pady=8)
        exit_btn.pack(side=tk.LEFT, padx=5)
        
        # Bind ESC key to close
        result_dialog.bind('<Escape>', lambda e: result_dialog.destroy())
    
    def install_gcloud(self, parent):
        """Install Google Cloud CLI"""
        system = platform.system()
        logger.info(f"Initiating gcloud CLI installation for {system}...")
        
        if system == "Windows":
            msg = ("To install gcloud CLI on Windows:\n\n"
                   "1. Download the installer from the link below\n"
                   "2. Run GoogleCloudSDKInstaller.exe\n"
                   "3. Follow the installation wizard\n"
                   "4. Restart this application (and possibly PC)\n\n"
                   "Note: You may need to restart your PC for PATH changes to take effect.\n\n"
                   "Would you like to open the download page?")
            
            if messagebox.askyesno("Install gcloud CLI", msg, parent=parent):
                logger.info("Opening gcloud CLI download page for Windows")
                self.open_url("https://cloud.google.com/sdk/docs/install-sdk#windows")
        
        elif system == "Darwin":  # macOS
            msg = ("To install gcloud CLI on macOS:\n\n"
                   "Run this command in Terminal:\n"
                   "brew install --cask google-cloud-sdk\n\n"
                   "Or download the installer from the link.\n\n"
                   "Would you like to open the instructions?")
            
            if messagebox.askyesno("Install gcloud CLI", msg, parent=parent):
                self.open_url("https://cloud.google.com/sdk/docs/install-sdk#mac")
        
        else:  # Linux
            msg = ("To install gcloud CLI on Linux:\n\n"
                   "Run these commands:\n"
                   "curl -O https://dl.google.com/dl/cloudsdk/channels/rapid/downloads/google-cloud-cli-linux-x86_64.tar.gz\n"
                   "tar -xf google-cloud-cli-linux-x86_64.tar.gz\n"
                   "./google-cloud-sdk/install.sh\n\n"
                   "Would you like to open the instructions?")
            
            if messagebox.askyesno("Install gcloud CLI", msg, parent=parent):
                self.open_url("https://cloud.google.com/sdk/docs/install-sdk#linux")
    
    def install_terraform(self, parent):
        """Install Terraform with multiple methods"""
        system = platform.system()
        
        if system == "Windows":
            # Check if running as admin
            is_admin = self.is_admin()
            has_choco = shutil.which("choco") is not None
            
            logger.info(f"Admin status: {is_admin}, Chocolatey available: {has_choco}")
            
            # Create choice dialog
            choice_dialog = tk.Toplevel(parent)
            choice_dialog.title("Install Terraform")
            choice_dialog.geometry("600x580")
            choice_dialog.transient(parent)
            choice_dialog.grab_set()
            
            ttk.Label(choice_dialog, text="Choose Installation Method", 
                     font=('Arial', 12, 'bold')).pack(pady=10)
            
            # Method 1: Chocolatey with UAC elevation
            if has_choco:
                method1_frame = ttk.LabelFrame(choice_dialog, text="Method 1: Chocolatey (Recommended)", 
                                              padding=15)
                method1_frame.pack(fill=tk.X, padx=20, pady=10)
                
                if is_admin:
                    status_text = "✓ Running as Administrator - can install directly"
                    status_color = 'green'
                else:
                    status_text = "⚠ Not running as Administrator - will prompt for elevation"
                    status_color = 'orange'
                
                ttk.Label(method1_frame, text=status_text, 
                         foreground=status_color, font=('Arial', 9)).pack(anchor=tk.W)
                
                ttk.Label(method1_frame, 
                         text="\nThis will run:\nchoco install terraform -y\n\n"
                              "You will see a UAC prompt to grant Administrator privileges.",
                         wraplength=500).pack(anchor=tk.W, pady=5)
                
                install_btn = tk.Button(method1_frame, text="📦 Install via Chocolatey",
                                       command=lambda: self.install_terraform_choco(choice_dialog),
                                       bg='#7B42BC', fg='white', padx=15, pady=8)
                install_btn.pack(pady=10)
            
            # Method 2: Portable installation (no admin needed)
            method2_frame = ttk.LabelFrame(choice_dialog, text="Method 2: Portable Install (No Admin Required)", 
                                          padding=15)
            method2_frame.pack(fill=tk.X, padx=20, pady=10)
            
            ttk.Label(method2_frame, 
                     text="✓ No administrator privileges required\n\n"
                          "Downloads Terraform and installs to your user folder.\n"
                          "Automatically adds to PATH for this session.",
                     wraplength=500).pack(anchor=tk.W)
            
            portable_btn = tk.Button(method2_frame, text="📥 Portable Install",
                                    command=lambda: self.install_terraform_portable(choice_dialog),
                                    bg='#28a745', fg='white', padx=15, pady=8)
            portable_btn.pack(pady=10)
            
            # Method 3: Manual download
            method3_frame = ttk.LabelFrame(choice_dialog, text="Method 3: Manual Download", 
                                          padding=15)
            method3_frame.pack(fill=tk.X, padx=20, pady=10)
            
            ttk.Label(method3_frame, 
                     text="Download and install manually from HashiCorp.",
                     wraplength=500).pack(anchor=tk.W)
            
            manual_btn = ttk.Button(method3_frame, text="🌐 Open Download Page",
                                   command=lambda: self.open_url("https://www.terraform.io/downloads"))
            manual_btn.pack(pady=5)
            
            # Close button
            ttk.Button(choice_dialog, text="Cancel",
                      command=choice_dialog.destroy).pack(pady=10)
            
            # Bind ESC key to close
            choice_dialog.bind('<Escape>', lambda e: choice_dialog.destroy())
        
        elif system == "Darwin":  # macOS
            msg = ("To install Terraform on macOS:\n\n"
                   "Run this command in Terminal:\n"
                   "brew install terraform\n\n"
                   "Note: You may be prompted for your password (sudo).\n\n"
                   "Would you like to open the instructions?")
            
            if messagebox.askyesno("Install Terraform", msg, parent=parent):
                self.open_url("https://www.terraform.io/downloads")
        
        else:  # Linux
            msg = ("To install Terraform on Linux:\n\n"
                   "Run these commands:\n"
                   "wget -O- https://apt.releases.hashicorp.com/gpg | sudo gpg --dearmor -o /usr/share/keyrings/hashicorp-archive-keyring.gpg\n"
                   "echo \"deb [signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com $(lsb_release -cs) main\" | sudo tee /etc/apt/sources.list.d/hashicorp.list\n"
                   "sudo apt update && sudo apt install terraform\n\n"
                   "Note: The 'sudo' commands will prompt for your password to elevate privileges.\n\n"
                   "Would you like to open the instructions?")
            
            if messagebox.askyesno("Install Terraform", msg, parent=parent):
                self.open_url("https://www.terraform.io/install")
    
    def is_admin(self) -> bool:
        """Check if running with administrator privileges on Windows"""
        try:
            return ctypes.windll.shell32.IsUserAnAdmin() != 0
        except:
            return False
    
    def install_terraform_choco(self, parent_dialog):
        """Install Terraform via Chocolatey with UAC elevation"""
        logger.info("Starting Terraform installation via Chocolatey with UAC elevation...")
        
        try:
            if self.is_admin():
                # Already admin, run directly
                logger.info("Running as admin, executing choco directly")
                result = subprocess.run(['choco', 'install', 'terraform', '-y'],
                                      capture_output=True, text=True)
            else:
                # Not admin, trigger UAC elevation via PowerShell
                logger.info("Not admin, requesting UAC elevation")
                
                # Create PowerShell command that will run elevated
                ps_command = "Start-Process -FilePath 'choco' -ArgumentList 'install', 'terraform', '-y' -Verb RunAs -Wait"
                
                result = subprocess.run(['powershell', '-Command', ps_command],
                                      capture_output=True, text=True)
            
            # Log the output
            logger.info(f"Installation stdout: {result.stdout}")
            logger.info(f"Installation stderr: {result.stderr}")
            logger.info(f"Installation return code: {result.returncode}")
            
            if result.returncode == 0:
                logger.info("Terraform installation successful")
                parent_dialog.destroy()
                messagebox.showinfo("Success", 
                                   "Terraform installed successfully!\n\n"
                                   "Please restart this application to use Terraform.")
            else:
                logger.error(f"Terraform installation failed: {result.stderr}")
                error_msg = result.stderr if result.stderr else "Installation failed. Check if Chocolatey is working properly."
                messagebox.showerror("Error", f"Installation failed:\n\n{error_msg}")
        
        except Exception as e:
            logger.error(f"Terraform installation exception: {str(e)}")
            messagebox.showerror("Error", f"Installation failed:\n\n{str(e)}")
    
    def install_terraform_portable(self, parent_dialog):
        """Install Terraform portable (no admin required)"""
        logger.info("Starting Terraform portable installation...")
        
        progress = tk.Toplevel(parent_dialog)
        progress.title("Installing Terraform")
        progress.geometry("500x250")
        progress.transient(parent_dialog)
        progress.grab_set()
        
        status_label = ttk.Label(progress, text="Downloading Terraform...", font=('Arial', 10))
        status_label.pack(pady=20)
        
        progress_bar = ttk.Progressbar(progress, mode='indeterminate', length=400)
        progress_bar.pack(pady=10)
        progress_bar.start()
        
        detail_text = tk.Text(progress, height=8, width=60, wrap=tk.WORD)
        detail_text.pack(pady=10, padx=20)
        
        def install():
            try:
                detail_text.insert(tk.END, "Determining latest Terraform version...\n")
                progress.update()
                
                # Get latest version from HashiCorp releases
                import urllib.request
                import zipfile
                
                # For simplicity, use a known recent version
                # In production, you'd query the HashiCorp API
                tf_version = "1.7.0"
                
                detail_text.insert(tk.END, f"Downloading Terraform {tf_version}...\n")
                progress.update()
                
                # Download URL
                download_url = f"https://releases.hashicorp.com/terraform/{tf_version}/terraform_{tf_version}_windows_amd64.zip"
                
                # Install location (user folder, no admin needed)
                install_dir = os.path.expanduser("~/.registrauto/bin")
                os.makedirs(install_dir, exist_ok=True)
                
                zip_path = os.path.join(tempfile.gettempdir(), "terraform.zip")
                
                detail_text.insert(tk.END, "Downloading... (this may take a minute)\n")
                progress.update()
                
                urllib.request.urlretrieve(download_url, zip_path)
                
                detail_text.insert(tk.END, "Extracting...\n")
                progress.update()
                
                with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                    zip_ref.extractall(install_dir)
                
                # Clean up
                os.remove(zip_path)
                
                detail_text.insert(tk.END, f"Installed to: {install_dir}\n")
                detail_text.insert(tk.END, "\nAdding to PATH for this session...\n")
                progress.update()
                
                # Add to PATH for current process
                current_path = os.environ.get('PATH', '')
                if install_dir not in current_path:
                    os.environ['PATH'] = f"{install_dir};{current_path}"
                
                detail_text.insert(tk.END, "\n✓ Installation complete!\n")
                detail_text.insert(tk.END, f"\nNote: Added {install_dir} to PATH for this session.\n")
                detail_text.insert(tk.END, "To make permanent, add to Windows Environment Variables.\n\n")
                detail_text.insert(tk.END, "▶ Press any key to close this window...\n", 'highlight')
                
                # Configure tag colors
                detail_text.tag_config('highlight', foreground='blue', font=('Arial', 10, 'bold'))
                
                # Scroll to end to ensure message is visible
                detail_text.see(tk.END)
                
                progress_bar.stop()
                status_label.config(text="Installation Complete!")
                
                logger.info(f"Terraform portable installation successful: {install_dir}")
                
                # Bind any key to close
                progress.bind('<Key>', lambda e: [progress.destroy(), parent_dialog.destroy()])
                progress.focus_set()  # Set focus so keypresses are captured
                
                # Close buttons (still available for mouse users)
                btn_frame = ttk.Frame(progress)
                btn_frame.pack(pady=10)
                
                ttk.Button(btn_frame, text="Open Install Folder",
                          command=lambda: os.startfile(install_dir)).pack(side=tk.LEFT, padx=5)
                
                close_btn = tk.Button(btn_frame, text="Done",
                                     command=lambda: [progress.destroy(), parent_dialog.destroy()],
                                     bg='#28a745', fg='white', padx=15, pady=5)
                close_btn.pack(side=tk.LEFT, padx=5)
                
            except Exception as e:
                logger.error(f"Portable installation failed: {str(e)}")
                detail_text.insert(tk.END, f"\n✗ Error: {str(e)}\n")
                detail_text.insert(tk.END, "\n▶ Press any key to close this window...\n", 'error_highlight')
                
                # Configure tag colors
                detail_text.tag_config('error_highlight', foreground='red', font=('Arial', 10, 'bold'))
                
                progress_bar.stop()
                status_label.config(text="Installation Failed")
                
                # Bind any key to close on error too
                progress.bind('<Key>', lambda e: progress.destroy())
                progress.focus_set()
                
                messagebox.showerror("Error", f"Installation failed:\n\n{str(e)}")
        
        threading.Thread(target=install, daemon=True).start()
    
    def open_url(self, url):
        """Open URL in default browser"""
        import webbrowser
        webbrowser.open(url)
    
    def check_gcloud_auth(self) -> bool:
        """Check if gcloud is authenticated with application-default credentials"""
        try:
            # Check if the credentials file exists
            # This is more reliable than trying to print access token (which requires quota project)
            if platform.system() == "Windows":
                # Windows: %APPDATA%\gcloud\application_default_credentials.json
                cred_path = os.path.join(os.environ.get('APPDATA', ''), 
                                        'gcloud', 'application_default_credentials.json')
            else:
                # Linux/Mac: ~/.config/gcloud/application_default_credentials.json
                cred_path = os.path.expanduser('~/.config/gcloud/application_default_credentials.json')
            
            if os.path.exists(cred_path):
                # Verify it's valid JSON with credentials
                try:
                    with open(cred_path, 'r') as f:
                        creds = json.load(f)
                        if 'client_id' in creds or 'type' in creds:
                            logger.info(f"GCloud authentication verified: {cred_path}")
                            return True
                except json.JSONDecodeError:
                    logger.warning(f"Credentials file exists but is invalid JSON: {cred_path}")
                    return False
            
            logger.warning("GCloud application-default credentials not found")
            return False
        except Exception as e:
            logger.error(f"Failed to check gcloud auth: {e}")
            return False
    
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
        
        # Check gcloud authentication before proceeding
        auth_check = self.check_gcloud_auth()
        if not auth_check:
            # Offer to authenticate
            msg = ("GCloud authentication required!\n\n"
                   "To deploy to GCP, you need to authenticate with:\n"
                   "gcloud auth application-default login\n\n"
                   "Would you like to run this command now?")
            
            if messagebox.askyesno("Authentication Required", msg):
                # Run auth command - this will open a browser
                try:
                    # On Windows, gcloud is gcloud.cmd and needs shell=True
                    use_shell = platform.system() == "Windows"
                    
                    result = subprocess.run(['gcloud', 'auth', 'application-default', 'login'],
                                          check=True, shell=use_shell)
                    
                    # Verify authentication worked
                    if self.check_gcloud_auth():
                        messagebox.showinfo("Success", "Authentication complete! You can now proceed with deployment.")
                    else:
                        messagebox.showwarning("Warning", 
                                              "Authentication command completed, but credentials may not be set up correctly.\n\n"
                                              "Please run manually in terminal if issues persist.")
                except subprocess.CalledProcessError as e:
                    self._show_manual_command_dialog(
                        "Authentication Failed",
                        f"Authentication failed with exit code {e.returncode}\n\n"
                        "Please run this command manually:",
                        "gcloud auth application-default login"
                    )
                    return
                except FileNotFoundError:
                    self._show_manual_command_dialog(
                        "GCloud Not Found",
                        "gcloud command not found!\n\n"
                        "Please ensure Google Cloud SDK is installed and in your PATH.\n\n"
                        "You can install it from: https://cloud.google.com/sdk/docs/install\n\n"
                        "After installation, run this command:",
                        "gcloud auth application-default login"
                    )
                    return
                except Exception as e:
                    self._show_manual_command_dialog(
                        "Authentication Error",
                        f"Authentication failed:\n{str(e)}\n\n"
                        "Please run this command manually:",
                        "gcloud auth application-default login"
                    )
                    return
            else:
                messagebox.showinfo("Cancelled", "Deployment cancelled. Please authenticate manually and try again.")
                return
        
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
        
        # Create progress window that stays visible
        progress = tk.Toplevel(self.window)
        progress.title("Deploying GCP VM")
        progress.geometry("600x400")
        progress.transient(self.window)
        progress.grab_set()
        
        status_label = ttk.Label(progress, text="Starting VM deployment...", 
                                font=('Arial', 11, 'bold'))
        status_label.pack(pady=20)
        
        progress_bar = ttk.Progressbar(progress, mode='indeterminate', length=500)
        progress_bar.pack(pady=10)
        progress_bar.start()
        
        detail_text = scrolledtext.ScrolledText(progress, height=15, width=70, wrap=tk.WORD)
        detail_text.pack(pady=10, padx=20, fill=tk.BOTH, expand=True)
        
        detail_text.insert(tk.END, "VM Deployment Progress\n")
        detail_text.insert(tk.END, "=" * 60 + "\n\n")
        detail_text.insert(tk.END, f"VM Name: {vm_name}\n")
        detail_text.insert(tk.END, f"Project: {vm_config['project_id']}\n")
        detail_text.insert(tk.END, f"Zone: {vm_config['zone']}\n")
        detail_text.insert(tk.END, f"Machine Type: {vm_config['machine_type']}\n\n")
        detail_text.insert(tk.END, "This will take 5-10 minutes. Please wait...\n\n")
        
        def deploy_vm():
            try:
                detail_text.insert(tk.END, "[1/5] Generating Terraform configuration...\n")
                progress.update()
                
                # Create Terraform config (already called above, but log it)
                detail_text.insert(tk.END, f"      Configuration saved to: {tf_dir}\n\n")
                progress.update()
                
                detail_text.insert(tk.END, "[2/5] Initializing Terraform...\n")
                progress.update()
                
                # Run terraform init
                # On Windows, terraform.exe needs shell=True
                use_shell = platform.system() == "Windows"
                result = subprocess.run(['terraform', 'init'], 
                                      cwd=tf_dir, capture_output=True, text=True, timeout=60, shell=use_shell)
                if result.returncode == 0:
                    detail_text.insert(tk.END, "      ✓ Terraform initialized\n\n")
                else:
                    raise Exception(f"Terraform init failed: {result.stderr}")
                progress.update()
                
                detail_text.insert(tk.END, "[3/5] Planning deployment...\n")
                progress.update()
                
                # Run terraform plan
                result = subprocess.run(['terraform', 'plan'], 
                                      cwd=tf_dir, capture_output=True, text=True, timeout=120, shell=use_shell)
                if result.returncode == 0:
                    detail_text.insert(tk.END, "      ✓ Deployment plan created\n\n")
                else:
                    # Show full error output
                    error_msg = result.stderr if result.stderr else result.stdout
                    detail_text.insert(tk.END, f"\n✗ Terraform plan failed:\n\n", 'error')
                    detail_text.insert(tk.END, error_msg + "\n\n")
                    
                    # Check if it's an auth error
                    if "application-default login" in error_msg or "credentials" in error_msg.lower():
                        detail_text.insert(tk.END, "Authentication Issue Detected!\n\n", 'error')
                        detail_text.insert(tk.END, "To fix, run this command:\n")
                        detail_text.insert(tk.END, "gcloud auth application-default login\n\n", 'command')
                        detail_text.tag_config('command', foreground='blue', font=('Courier', 10, 'bold'))
                    
                    raise Exception(f"Terraform plan failed - see details above")
                progress.update()
                
                detail_text.insert(tk.END, "[4/5] Applying configuration (creating VM)...\n")
                detail_text.insert(tk.END, "      This is the longest step (5-8 minutes)...\n")
                progress.update()
                
                # Run terraform apply
                result = subprocess.run(['terraform', 'apply', '-auto-approve'], 
                                      cwd=tf_dir, capture_output=True, text=True, timeout=600, shell=use_shell)
                if result.returncode == 0:
                    detail_text.insert(tk.END, "      ✓ VM created successfully!\n\n")
                else:
                    # Show full error output
                    error_msg = result.stderr if result.stderr else result.stdout
                    detail_text.insert(tk.END, f"\n✗ Terraform apply failed:\n\n", 'error')
                    detail_text.insert(tk.END, error_msg + "\n\n")
                    raise Exception(f"Terraform apply failed - see details above")
                progress.update()
                
                detail_text.insert(tk.END, "[5/5] Finalizing...\n")
                progress.update()
                
                # Extract VM IP from terraform output
                result = subprocess.run(['terraform', 'output', '-json'], 
                                      cwd=tf_dir, capture_output=True, text=True, timeout=30)
                if result.returncode == 0:
                    outputs = json.loads(result.stdout)
                    vm_ip = outputs.get('vm_ip', {}).get('value', 'Check GCP Console')
                    detail_text.insert(tk.END, f"      VM IP: {vm_ip}\n\n")
                
                detail_text.insert(tk.END, "\n" + "=" * 60 + "\n")
                detail_text.insert(tk.END, "✓ Deployment Complete!\n\n", 'success')
                detail_text.insert(tk.END, "You can now SSH to your VM using:\n")
                detail_text.insert(tk.END, f"ssh -i {ssh_key_path.replace('.pub', '')} registrauto@{vm_ip}\n\n")
                detail_text.insert(tk.END, "▶ Press ESC to close (or use button below)\n", 'highlight')
                
                detail_text.tag_config('success', foreground='green', font=('Arial', 11, 'bold'))
                detail_text.tag_config('highlight', foreground='blue', font=('Arial', 10, 'bold'))
                detail_text.see(tk.END)
                
                progress_bar.stop()
                status_label.config(text="Deployment Successful!")
                
                # Save result
                self.result = {
                    'name': vm_name,
                    'ip': vm_ip if 'vm_ip' in locals() else self.existing_ip_entry.get() or "Check GCP Console",
                    'type': 'gcp',
                    'username': 'registrauto',
                    'key_file': ssh_key_path.replace('.pub', ''),
                    'primary': True
                }
                
                # Add Close button
                btn_frame = ttk.Frame(progress)
                btn_frame.pack(pady=10)
                
                close_btn = tk.Button(btn_frame, text="Close",
                                     command=lambda: [progress.destroy(), self.window.destroy()],
                                     bg='#28a745', fg='white', padx=20, pady=8)
                close_btn.pack()
                
                # Bind ESC key only (not any key) to close
                progress.bind('<Escape>', lambda e: [progress.destroy(), self.window.destroy()])
                progress.focus_set()
                
                logger.info(f"VM deployment successful: {vm_name}")
                
            except subprocess.TimeoutExpired:
                detail_text.insert(tk.END, "\n✗ Error: Operation timed out\n", 'error')
                detail_text.insert(tk.END, "The deployment may still be running. Check GCP Console.\n\n")
                detail_text.insert(tk.END, "▶ Press ESC to close (or use button below)\n", 'error_highlight')
                detail_text.tag_config('error', foreground='red', font=('Arial', 10, 'bold'))
                detail_text.tag_config('error_highlight', foreground='blue', font=('Arial', 10, 'bold'))
                detail_text.see(tk.END)
                progress_bar.stop()
                status_label.config(text="Timeout - Check GCP Console")
                
                # Add Close button
                btn_frame = ttk.Frame(progress)
                btn_frame.pack(pady=10)
                close_btn = tk.Button(btn_frame, text="Close",
                                     command=progress.destroy,
                                     bg='#DC143C', fg='white', padx=20, pady=8)
                close_btn.pack()
                
                progress.bind('<Escape>', lambda e: progress.destroy())
                progress.focus_set()
                logger.error("VM deployment timed out")
                
            except Exception as e:
                detail_text.insert(tk.END, f"\n✗ Error: {str(e)}\n\n", 'error')
                detail_text.insert(tk.END, "Check GCP Console for current status.\n\n")
                detail_text.insert(tk.END, "▶ Press ESC to close (or use button below)\n", 'error_highlight')
                detail_text.tag_config('error', foreground='red', font=('Arial', 10, 'bold'))
                detail_text.tag_config('error_highlight', foreground='blue', font=('Arial', 10, 'bold'))
                detail_text.see(tk.END)
                progress_bar.stop()
                status_label.config(text="Deployment Failed")
                
                # Add Close button
                btn_frame = ttk.Frame(progress)
                btn_frame.pack(pady=10)
                close_btn = tk.Button(btn_frame, text="Close",
                                     command=progress.destroy,
                                     bg='#DC143C', fg='white', padx=20, pady=8)
                close_btn.pack()
                
                progress.bind('<Escape>', lambda e: progress.destroy())
                progress.focus_set()
                logger.error(f"VM deployment failed: {str(e)}")
        
        # Run deployment in background thread
        threading.Thread(target=deploy_vm, daemon=True).start()
    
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
