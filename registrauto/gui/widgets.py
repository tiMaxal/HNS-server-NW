"""
Custom widgets for registrAuto GUI
"""

import tkinter as tk
from tkinter import ttk, messagebox
import threading
import os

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
        
        # Red Cancel button
        self.cancel_button = tk.Button(self.window, text="Cancel", 
                                       command=self.cancel, bg='#DC143C', fg='white',
                                       relief=tk.RAISED, padx=10, pady=5)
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
    
    def __init__(self, parent, config, ssh_manager, server_name=None, server_data=None):
        self.window = tk.Toplevel(parent)
        self.edit_mode = server_name is not None
        self.window.title("Edit Server" if self.edit_mode else "Add Server")
        self.window.geometry("560x920")
        self.window.transient(parent)
        self.window.grab_set()
        
        self.config = config
        self.ssh_manager = ssh_manager
        self.result = None
        self.original_server_name = server_name
        self.server_data = server_data or {}
        
        # Store references for dynamic width updates
        self.dynamic_labels = []
        
        # Create main canvas with scrollbar for content that exceeds window
        main_canvas = tk.Canvas(self.window, highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.window, orient="vertical", command=main_canvas.yview)
        self.scrollable_content = ttk.Frame(main_canvas)
        
        # Configure canvas to update scrollregion
        self.scrollable_content.bind(
            "<Configure>",
            lambda e: main_canvas.configure(scrollregion=main_canvas.bbox("all"))
        )
        
        # Create window with width binding to canvas
        canvas_window = main_canvas.create_window((0, 0), window=self.scrollable_content, anchor="nw")
        
        # Make scrollable content expand to canvas width and update text wrapping
        def _configure_canvas(event):
            canvas_width = event.width
            main_canvas.itemconfig(canvas_window, width=canvas_width)
            # Update wraplength for all dynamic labels
            new_wraplength = max(300, canvas_width - 100)
            for label in self.dynamic_labels:
                try:
                    label.configure(wraplength=new_wraplength)
                except:
                    pass
        
        main_canvas.bind("<Configure>", _configure_canvas)
        main_canvas.configure(yscrollcommand=scrollbar.set)
        
        main_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Enable mousewheel scrolling
        def _on_mousewheel(event):
            main_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        main_canvas.bind_all("<MouseWheel>", _on_mousewheel)
        
        # Server name
        ttk.Label(self.scrollable_content, text="Server Name:").pack(pady=5)
        self.name_entry = ttk.Entry(self.scrollable_content, width=40)
        if self.edit_mode:
            self.name_entry.insert(0, server_name)
        self.name_entry.pack(pady=5)
        
        # Server type
        ttk.Label(self.scrollable_content, text="Server Type:").pack(pady=5)
        self.type_var = tk.StringVar(value=self.server_data.get('type', 'gcp'))
        type_frame = ttk.Frame(self.scrollable_content)
        type_frame.pack(pady=5)
        ttk.Radiobutton(type_frame, text="GCP", variable=self.type_var, 
                       value="gcp").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(type_frame, text="Personal", variable=self.type_var, 
                       value="personal").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(type_frame, text="Other", variable=self.type_var, 
                       value="other").pack(side=tk.LEFT, padx=5)
        
        # IP address
        ttk.Label(self.scrollable_content, text="IP Address:").pack(pady=5)
        self.ip_entry = ttk.Entry(self.scrollable_content, width=40)
        if self.edit_mode:
            self.ip_entry.insert(0, self.server_data.get('ip', ''))
        self.ip_entry.pack(pady=5)
        
        # SSH port
        ttk.Label(self.scrollable_content, text="SSH Port:").pack(pady=5)
        self.port_entry = ttk.Entry(self.scrollable_content, width=40)
        self.port_entry.insert(0, str(self.server_data.get('port', 22)))
        self.port_entry.pack(pady=5)
        
        # Username with GCP warning
        username_label_frame = ttk.Frame(self.scrollable_content)
        username_label_frame.pack(pady=5)
        ttk.Label(username_label_frame, text="Username:").pack(side=tk.LEFT)
        ttk.Label(username_label_frame, text="⚠️ GCP: Use SSH KEY username, NOT 'root'", 
                 foreground='orange', font=('Arial', 8)).pack(side=tk.LEFT, padx=10)
        
        self.username_entry = ttk.Entry(self.scrollable_content, width=40)
        # Only default to 'root' for non-GCP servers
        default_user = self.server_data.get('username', '')
        if not default_user and not self.edit_mode:
            default_user = '' if self.type_var.get() == 'gcp' else 'root'
        self.username_entry.insert(0, default_user)
        self.username_entry.pack(pady=5)
        
        # GCP username help
        gcp_help = ttk.Frame(self.scrollable_content)
        gcp_help.pack(fill=tk.X, padx=20, expand=True)
        gcp_help_label = ttk.Label(gcp_help, 
                 text="💡 GCP: Username MUST match the username in your SSH key!\n"
                      "   When you generate an SSH key, GCP uses the username from the key.\n"
                      "   Check your public key file (.pub) - username is at the end (user@host).",
                 foreground='blue', font=('Arial', 8), wraplength=480, justify=tk.LEFT)
        gcp_help_label.pack(anchor=tk.W, fill=tk.X)
        self.dynamic_labels.append(gcp_help_label)
        
        # Authentication
        ttk.Label(self.scrollable_content, text="Authentication:").pack(pady=5)
        auth_method = self.server_data.get('auth_method', 'key')
        self.auth_var = tk.StringVar(value=auth_method)
        auth_frame = ttk.Frame(self.scrollable_content)
        auth_frame.pack(pady=5)
        ttk.Radiobutton(auth_frame, text="SSH Key", variable=self.auth_var, 
                       value="key", command=self.on_auth_change).pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(auth_frame, text="Password", variable=self.auth_var, 
                       value="password", command=self.on_auth_change).pack(side=tk.LEFT, padx=5)
        
        # Key file / password frame
        self.auth_frame = ttk.Frame(self.scrollable_content)
        self.auth_frame.pack(pady=5, fill=tk.X, padx=20)
        self.update_auth_frame()
        
        # SSH key info with detailed instructions
        info_frame = ttk.LabelFrame(self.scrollable_content, text="SSH Key Setup Instructions", padding=5)
        info_frame.pack(fill=tk.X, padx=20, pady=5, expand=True)
        
        instructions_text = (
            "📝 How to add your public key to the server:\n"
            "\n"
            "1. Click 'Show Public Key' below to display your public SSH key\n"
            "2. Copy the key to your clipboard\n"
            "3. Note the username at the END of the key (user@hostname)\n"
            "4. Add to server:\n"
            "   • GCP Method 1: VM metadata (Console → VM → Edit → SSH Keys)\n"
            "   • GCP Method 2: SSH via browser, then:\n"
            "     - echo 'YOUR_PUBLIC_KEY' >> ~/.ssh/authorized_keys\n"
            "     - chmod 600 ~/.ssh/authorized_keys\n"
            "   • Non-GCP: SSH to server and run above commands\n"
            "\n"
            "⚠️  IMPORTANT: GCP uses the username from your SSH KEY,\n"
            "    NOT your GCP account name! Check the end of your .pub file.\n"
            "    Example: if key ends with 'john@laptop', use 'john' as username.\n"
            "\n"
            "5. Test connection using the 'Test Connection' button"
        )
        
        instructions_label = ttk.Label(info_frame, text=instructions_text,
                 foreground='blue', font=('Arial', 8), justify=tk.LEFT, wraplength=480)
        instructions_label.pack(anchor=tk.W, fill=tk.X)
        self.dynamic_labels.append(instructions_label)
        
        # Show public key button
        show_key_btn = tk.Button(info_frame, text="📋 Show Public Key",
                                command=self.show_public_key,
                                bg='#17a2b8', fg='white', relief=tk.RAISED, padx=8, pady=3)
        show_key_btn.pack(anchor=tk.W, pady=5)
        
        # Primary server checkbox
        self.primary_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(self.scrollable_content, text="Set as primary server", 
                       variable=self.primary_var).pack(pady=10)
        
        # Buttons
        button_frame = ttk.Frame(self.scrollable_content)
        button_frame.pack(pady=20)
        
        # Blue Test Connection button
        test_btn = tk.Button(button_frame, text="Test Connection", 
                  command=self.test_connection, bg='#007bff', fg='white',
                  relief=tk.RAISED, padx=10, pady=5)
        test_btn.pack(side=tk.LEFT, padx=5)
        
        # Green Save button
        save_btn = tk.Button(button_frame, text="Save", 
                  command=self.save, bg='#28a745', fg='white',
                  relief=tk.RAISED, padx=10, pady=5)
        save_btn.pack(side=tk.LEFT, padx=5)
        
        # Red Cancel button
        cancel_btn = tk.Button(button_frame, text="Cancel", 
                  command=self.window.destroy, bg='#DC143C', fg='white',
                  relief=tk.RAISED, padx=10, pady=5)
        cancel_btn.pack(side=tk.LEFT, padx=5)
    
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
            default_key = self.server_data.get('key_file', '~/.ssh/id_rsa')
            self.auth_entry.insert(0, default_key)
            self.auth_entry.pack(side=tk.LEFT, padx=5)
            ttk.Button(self.auth_frame, text="Browse...", 
                      command=self.browse_key).pack(side=tk.LEFT)
        else:
            ttk.Label(self.auth_frame, text="Password:").pack(side=tk.LEFT)
            self.auth_entry = ttk.Entry(self.auth_frame, width=30, show='*')
            if self.edit_mode and self.server_data.get('password'):
                self.auth_entry.insert(0, self.server_data.get('password', ''))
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
    
    def show_public_key(self):
        """Show public key for the selected private key"""
        if self.auth_var.get() != 'key':
            messagebox.showinfo("Info", "Public key display is only available for SSH key authentication")
            return
        
        key_file = os.path.expanduser(self.auth_entry.get())
        pub_key_file = key_file + '.pub'
        
        if not os.path.exists(pub_key_file):
            messagebox.showerror("Error", f"Public key not found: {pub_key_file}\n\nMake sure the .pub file exists next to your private key.")
            return
        
        try:
            with open(pub_key_file, 'r') as f:
                pub_key = f.read().strip()
            
            # Show in copyable dialog
            dialog = tk.Toplevel(self.window)
            dialog.title("Public SSH Key")
            dialog.geometry("700x300")
            dialog.transient(self.window)
            dialog.grab_set()
            
            ttk.Label(dialog, text="Copy this public key and add it to your server:",
                     font=('Arial', 10, 'bold')).pack(pady=10)
            
            # Instructions
            instructions = ttk.Label(dialog, 
                                    text="For GCP: Add to VM metadata or ~/.ssh/authorized_keys\n"
                                         "For other servers: Append to ~/.ssh/authorized_keys",
                                    foreground='blue')
            instructions.pack(pady=5)
            
            # Key display
            key_text = tk.Text(dialog, height=4, wrap=tk.WORD, bg='#f0f0f0')
            key_text.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
            key_text.insert('1.0', pub_key)
            key_text.config(state='normal')  # Keep editable for selection
            
            # Copy button
            def copy():
                dialog.clipboard_clear()
                dialog.clipboard_append(pub_key)
                copy_btn.config(text="✓ Copied!", bg='#90EE90')
                dialog.after(2000, lambda: copy_btn.config(text="Copy to Clipboard", bg='#4682B4'))
            
            copy_btn = tk.Button(dialog, text="Copy to Clipboard", command=copy,
                                bg='#4682B4', fg='white', padx=15, pady=5)
            copy_btn.pack(pady=10)
            
            # Close
            tk.Button(dialog, text="Close", command=dialog.destroy,
                     bg='#DC143C', fg='white', padx=20, pady=5).pack(pady=5)
            
            dialog.bind('<Escape>', lambda e: dialog.destroy())
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to read public key:\n{e}")
    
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
