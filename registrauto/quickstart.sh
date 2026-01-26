#!/bin/bash
# registrAuto Quick Setup Script
# Run on fresh Ubuntu server to setup everything

set -e

echo "================================"
echo "registrAuto Quick Setup"
echo "================================"
echo ""

# Check if running as root
if [ "$EUID" -ne 0 ]; then 
  echo "Please run as root (sudo)"
  exit 1
fi

# Get user info
SETUP_USER=${SUDO_USER:-$USER}
echo "Setting up for user: $SETUP_USER"

# Update system
echo "→ Updating system packages..."
apt update && apt upgrade -y

# Install dependencies
echo "→ Installing dependencies..."
apt install -y \
  git \
  nginx \
  python3 \
  python3-pip \
  python3-venv \
  openssl \
  certbot \
  python3-certbot-nginx \
  curl \
  wget

# Enable and start NGINX
echo "→ Starting NGINX..."
systemctl enable nginx
systemctl start nginx

# Clone repo if not already present
if [ ! -d "/opt/hns-server" ]; then
  echo "→ Cloning repository to /opt/hns-server..."
  cd /opt
  # Replace with actual repo URL
  git clone <REPO_URL> hns-server || echo "Manual git clone needed"
  cd hns-server
  git checkout registrAuto || echo "Branch checkout needed"
else
  echo "→ Repository already exists at /opt/hns-server"
  cd /opt/hns-server
  git pull origin registrAuto || echo "Update skipped"
fi

# Set permissions
chown -R $SETUP_USER:$SETUP_USER /opt/hns-server

# Setup Python environment
echo "→ Setting up Python virtual environment..."
cd /opt/hns-server/registrauto
sudo -u $SETUP_USER python3 -m venv venv
sudo -u $SETUP_USER venv/bin/pip install -r requirements.txt

# Create web root directory
echo "→ Creating /var/www directory..."
mkdir -p /var/www
chown -R www-data:www-data /var/www
chmod -R 755 /var/www

# Initialize registrAuto config
echo "→ Initializing registrAuto configuration..."
sudo -u $SETUP_USER venv/bin/python3 core/deploy.py init

# Create alias for easy access
echo "→ Adding alias to .bashrc..."
ALIAS_LINE="alias registrauto='cd /opt/hns-server/registrauto && source venv/bin/activate'"
grep -qxF "$ALIAS_LINE" /home/$SETUP_USER/.bashrc || echo "$ALIAS_LINE" >> /home/$SETUP_USER/.bashrc

echo ""
echo "================================"
echo "✓ Setup Complete!"
echo "================================"
echo ""
echo "Next steps:"
echo "  1. Edit config: nano ~/.registrauto/config.yaml"
echo "  2. Deploy a site: registrauto && python3 core/deploy.py new <domain> --source <path>"
echo "  3. See deployment guide: cat DEPLOYMENT.md"
echo ""
echo "Reload shell or run: source ~/.bashrc"
echo ""
