"""
Custom widgets for registrAuto GUI
"""

import tkinter as tk
from tkinter import ttk, messagebox
import threading


class ProgressWindow:
    """Modal progress window with progress bar"""
    
    def __init__(self, parent, title="Progress"):
        self.window = tk.Toplevel(parent)
        self.window.title(title)
        self.window.geometry("500x200")
        self.window.transient(parent)
        self.window.grab_set()
        
        # Center window
        self.window.update_idletasks()
        x = (self.window.winfo_screenwidth() // 2) - (self.window.winfo_width() // 2)
        y = (self.window.winfo_screenheight() // 2) - (self.window.winfo_height() // 2)
        self.window.geometry(f"+{x}+{y}")
        
        # Status label
        self.status_label = ttk.Label(self.window, text="Initializing...", 
                                     font=('Arial', 10))
        self.status_label.pack(pady=20)
        
        # Progress bar
        self.progress = ttk.Progressbar(self.window, mode='determinate', length=400)
        self.progress.pack(pady=10)
        
        # Detail text
        self.detail_text = tk.Text(self.window, height=5, width=60, wrap=tk.WORD)
        self.detail_text.pack(pady=10, padx=20)
        
        # Cancel button (optional)
        self.cancel_button = ttk.Button(self.window, text="Cancel", 
                                       command=self.cancel)
        self.cancel_button.pack(pady=10)
        
        self.cancelled = False
    
    def update(self, message, percent=None, detail=None):
        """Update progress window"""
        self.status_label.config(text=message)
        
        if percent is not None:
            self.progress['value'] = percent
        
        if detail:
            self.detail_text.insert(tk.END, detail + '\n')
            self.detail_text.see(tk.END)
        
        self.window.update()
    
    def show(self):
        """Show the window"""
        self.window.deiconify()
    
    def close(self):
        """Close the window"""
        self.window.grab_release()
        self.window.destroy()
    
    def cancel(self):
        """Cancel operation"""
        self.cancelled = True
        self.close()


class ConfigEditor:
    """Configuration editor dialog"""
    
    def __init__(self, parent, config):
        self.window = tk.Toplevel(parent)
        self.window.title("Edit Configuration")
        self.window.geometry("600x500")
        self.config = config
        self.result = None
        
        # TODO: Implement config editor
        ttk.Label(self.window, text="Configuration Editor (Coming Soon)").pack(pady=20)
        
        ttk.Button(self.window, text="Close", command=self.window.destroy).pack()


class VMManager:
    """VM/Server management dialog"""
    
    def __init__(self, parent, config, ssh_manager):
        self.window = tk.Toplevel(parent)
        self.window.title("Add Server")
        self.window.geometry("500x600")
        self.window.transient(parent)
        self.window.grab_set()
        
        self.config = config
        self.ssh_manager = ssh_manager
        self.result = None
        
        # Server name
        ttk.Label(self.window, text="Server Name:").pack(pady=5)
        self.name_entry = ttk.Entry(self.window, width=40)
        self.name_entry.pack(pady=5)
        
        # Server type
        ttk.Label(self.window, text="Server Type:").pack(pady=5)
        self.type_var = tk.StringVar(value="gcp")
        type_frame = ttk.Frame(self.window)
        type_frame.pack(pady=5)
        ttk.Radiobutton(type_frame, text="GCP", variable=self.type_var, 
                       value="gcp").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(type_frame, text="Personal", variable=self.type_var, 
                       value="personal").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(type_frame, text="Other", variable=self.type_var, 
                       value="other").pack(side=tk.LEFT, padx=5)
        
        # IP address
        ttk.Label(self.window, text="IP Address:").pack(pady=5)
        self.ip_entry = ttk.Entry(self.window, width=40)
        self.ip_entry.pack(pady=5)
        
        # SSH port
        ttk.Label(self.window, text="SSH Port:").pack(pady=5)
        self.port_entry = ttk.Entry(self.window, width=40)
        self.port_entry.insert(0, "22")
        self.port_entry.pack(pady=5)
        
        # Username
        ttk.Label(self.window, text="Username:").pack(pady=5)
        self.username_entry = ttk.Entry(self.window, width=40)
        self.username_entry.insert(0, "root")
        self.username_entry.pack(pady=5)
        
        # Authentication
        ttk.Label(self.window, text="Authentication:").pack(pady=5)
        self.auth_var = tk.StringVar(value="key")
        auth_frame = ttk.Frame(self.window)
        auth_frame.pack(pady=5)
        ttk.Radiobutton(auth_frame, text="SSH Key", variable=self.auth_var, 
                       value="key", command=self.on_auth_change).pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(auth_frame, text="Password", variable=self.auth_var, 
                       value="password", command=self.on_auth_change).pack(side=tk.LEFT, padx=5)
        
        # Key file / password frame
        self.auth_frame = ttk.Frame(self.window)
        self.auth_frame.pack(pady=5, fill=tk.X, padx=20)
        self.update_auth_frame()
        
        # Primary server checkbox
        self.primary_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(self.window, text="Set as primary server", 
                       variable=self.primary_var).pack(pady=10)
        
        # Buttons
        button_frame = ttk.Frame(self.window)
        button_frame.pack(pady=20)
        
        ttk.Button(button_frame, text="Test Connection", 
                  command=self.test_connection).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Save", 
                  command=self.save).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Cancel", 
                  command=self.window.destroy).pack(side=tk.LEFT, padx=5)
    
    def on_auth_change(self):
        """Update auth frame based on selection"""
        self.update_auth_frame()
    
    def update_auth_frame(self):
        """Update authentication input frame"""
        for widget in self.auth_frame.winfo_children():
            widget.destroy()
        
        if self.auth_var.get() == 'key':
            ttk.Label(self.auth_frame, text="SSH Key File:").pack(side=tk.LEFT)
            self.auth_entry = ttk.Entry(self.auth_frame, width=30)
            self.auth_entry.insert(0, "~/.ssh/id_rsa")
            self.auth_entry.pack(side=tk.LEFT, padx=5)
            ttk.Button(self.auth_frame, text="Browse...", 
                      command=self.browse_key).pack(side=tk.LEFT)
        else:
            ttk.Label(self.auth_frame, text="Password:").pack(side=tk.LEFT)
            self.auth_entry = ttk.Entry(self.auth_frame, width=30, show='*')
            self.auth_entry.pack(side=tk.LEFT, padx=5)
    
    def browse_key(self):
        """Browse for SSH key file"""
        from tkinter import filedialog
        filename = filedialog.askopenfilename(
            title="Select SSH Key",
            initialdir="~/.ssh",
            filetypes=[("All files", "*")]
        )
        if filename:
            self.auth_entry.delete(0, tk.END)
            self.auth_entry.insert(0, filename)
    
    def test_connection(self):
        """Test SSH connection"""
        # Build temp config
        temp_config = {
            'ip': self.ip_entry.get(),
            'port': int(self.port_entry.get()),
            'username': self.username_entry.get()
        }
        
        if self.auth_var.get() == 'key':
            temp_config['key_file'] = self.auth_entry.get()
        else:
            temp_config['password'] = self.auth_entry.get()
        
        # Test connection in background
        progress = ProgressWindow(self.window, "Testing Connection")
        progress.show()
        
        def test():
            try:
                progress.update("Connecting...", 50)
                
                # Save to temp and test
                temp_name = '__test__'
                self.config['servers'][temp_name] = temp_config
                
                result = self.ssh_manager.test_connection(temp_name)
                
                # Cleanup
                del self.config['servers'][temp_name]
                self.ssh_manager.close_connection(temp_name)
                
                progress.close()
                
                if result:
                    messagebox.showinfo("Success", "Connection successful!")
                else:
                    messagebox.showerror("Failed", "Connection failed")
            
            except Exception as e:
                progress.close()
                messagebox.showerror("Error", f"Connection failed:\n{e}")
        
        thread = threading.Thread(target=test, daemon=True)
        thread.start()
    
    def save(self):
        """Save server configuration"""
        name = self.name_entry.get().strip()
        if not name:
            messagebox.showerror("Error", "Please enter a server name")
            return
        
        ip = self.ip_entry.get().strip()
        if not ip:
            messagebox.showerror("Error", "Please enter an IP address")
            return
        
        self.result = {
            'name': name,
            'ip': ip,
            'port': int(self.port_entry.get()),
            'username': self.username_entry.get(),
            'type': self.type_var.get(),
            'primary': self.primary_var.get()
        }
        
        if self.auth_var.get() == 'key':
            self.result['key_file'] = self.auth_entry.get()
        else:
            self.result['password'] = self.auth_entry.get()
        
        self.window.destroy()
