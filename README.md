# Kodi REST API

## Install

### Create service user

```bash
sudo adduser --system --group --no-create-home --disabled-login kodi
```

### Git clone

```bash
sudo git clone https://github.com/.../kodi-api.git /opt/kodi-api
sudo chown -R root:root /opt/kodi-api
```

### Release

```bash
cd /opt
sudo wget https://.../kodi-api-0.1.0.tar.gz
sudo tar -xzf kodi-api-0.1.0.tar.gz
sudo mv kodi-api-0.1.0 kodi-api
sudo chown -R root:root /opt/kodi-api
```

### Install environment

```bash
cd /opt/kodi-api

sudo python3 -m venv .venv
sudo .venv/bin/pip install --upgrade pip
sudo .venv/bin/pip install .
```

## ReInstall / Update

The application can be updated by installing a new release over the existing installation. The existing Python virtual environment (`.venv`) is preserved.

```bash
# Stop service
sudo systemctl stop kodi-api

# Backup current installation (optional)
sudo cp -a /opt/kodi-api /opt/kodi-api.bak

# Extract new release
cd /opt
sudo tar -xzf kodi-api-<version>.tar.gz

# Replace application files, preserving .venv
sudo rsync -a --delete --exclude='.venv/' \
    /opt/kodi-api-<version>/ /opt/kodi-api/

# Set ownership
sudo chown -R root:root /opt/kodi-api

# Reinstall application
cd /opt/kodi-api
sudo .venv/bin/pip install --force-reinstall .

# Start service
sudo systemctl start kodi-api

# Check status and logs
sudo systemctl status kodi-api
sudo journalctl -u kodi-api -f
```

**Note:** The existing virtual environment is preserved during the update. Configuration files, certificates and log files are stored outside the application directory and are not affected by the update.

## Setup

### Config

```bash
sudo mkdir -p /etc/kodi-api/certs
sudo mkdir -p /etc/kodi-api/mappings

sudo cp install/config/kodi_api.config /etc/kodi-api/kodi_api.config
sudo cp -r install/config/mappings /etc/kodi-api/

sudo chown -R root:kodi /etc/kodi-api
sudo chmod 750 /etc/kodi-api
sudo chmod 750 /etc/kodi-api/certs
sudo chmod 750 /etc/kodi-api/mappings
sudo chmod 640 /etc/kodi-api/kodi_api.config
sudo find /etc/kodi-api/mappings -type f -exec chmod 640 {} \;

sudo touch /var/log/kodi_api.log
sudo chown root:kodi /var/log/kodi_api.log
sudo chmod 660 /var/log/kodi_api.log
```

### Certificates

```bash
sudo openssl req -x509 -nodes -days 3650 \
    -newkey rsa:4096 \
    -keyout /etc/kodi-api/certs/kodi-api.key \
    -out /etc/kodi-api/certs/kodi-api.pem \
    -subj "/CN=kodi-api" \
    -addext "subjectAltName=DNS:kodi-api,IP:192.168.1.100"

sudo chown root:kodi /etc/kodi-api/certs/kodi-api.key
sudo chown root:kodi /etc/kodi-api/certs/kodi-api.pem
sudo chmod 600 /etc/kodi-api/certs/kodi-api.key
sudo chmod 640 /etc/kodi-api/certs/kodi-api.pem
```

### Systemd

```bash
sudo cp install/systemd/kodi-api.service /etc/systemd/system/kodi-api.service
sudo chown root:root /etc/systemd/system/kodi-api.service
sudo chmod 644 /etc/systemd/system/kodi-api.service

# Reload systemd configuration
sudo systemctl daemon-reload

# Enable Kodi API
sudo systemctl enable kodi-api

# Start Kodi API
sudo systemctl start kodi-api
```

## Maintenance

```bash
# Check status
sudo systemctl status kodi-api

# Show live logs
sudo journalctl -u kodi-api -f

# Restart
sudo systemctl restart kodi-api

# Stop
sudo systemctl stop kodi-api
```

## LogRotate (optional)
```
sudo cp install/logrotated/kodi-api etc/logrotate.d/kodi-api
```