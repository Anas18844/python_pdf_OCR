# 🚀 Production Deployment Guide

This comprehensive guide covers deploying the Python PDF OCR with AI Analysis service to production environments.

## 📋 Table of Contents

- [Server Requirements](#-server-requirements)
- [Pre-deployment Checklist](#-pre-deployment-checklist)
- [Installation Methods](#-installation-methods)
- [Configuration](#-configuration)
- [Process Management](#-process-management)
- [Reverse Proxy Setup](#-reverse-proxy-setup)
- [SSL Certificate Setup](#-ssl-certificate-setup)
- [Monitoring & Logging](#-monitoring--logging)
- [Security Hardening](#-security-hardening)
- [Performance Optimization](#-performance-optimization)
- [Backup & Recovery](#-backup--recovery)
- [Troubleshooting](#-troubleshooting)

## 🖥️ Server Requirements

### Minimum Requirements
- **OS:** Ubuntu 20.04+ / CentOS 8+ / Amazon Linux 2
- **CPU:** 2 vCPUs (4+ recommended for production)
- **RAM:** 4GB (8GB+ recommended for production)
- **Storage:** 20GB SSD (50GB+ for production with logs)
- **Network:** 100Mbps+ bandwidth
- **Python:** 3.9+ (3.11+ recommended)

### Recommended Production Specs
- **CPU:** 4-8 vCPUs
- **RAM:** 16GB+  
- **Storage:** 100GB+ SSD with fast I/O
- **Network:** 1Gbps+ dedicated bandwidth
- **Load Balancer:** For high availability setups

### Port Requirements
| Port | Purpose | Access |
|------|---------|--------|
| 22 | SSH | Restricted to admin IPs |
| 80 | HTTP (redirect to HTTPS) | Public |
| 443 | HTTPS | Public |
| 5000 | Flask app (behind proxy) | Internal only |

## ✅ Pre-deployment Checklist

### 1. API Keys & Credentials
- [ ] Mistral AI API key obtained and validated
- [ ] Google Gemini AI API key obtained and validated  
- [ ] API keys tested with sample requests
- [ ] Production API quotas and billing configured

### 2. Environment Preparation
- [ ] Server provisioned with required specs
- [ ] Firewall configured (UFW/iptables/Security Groups)
- [ ] Domain/subdomain DNS configured
- [ ] SSL certificate ready (Let's Encrypt/commercial)
- [ ] Monitoring tools configured

### 3. Security Setup
- [ ] Non-root user created for application
- [ ] SSH key-based authentication configured
- [ ] Password authentication disabled
- [ ] Fail2ban or similar intrusion prevention
- [ ] Log rotation configured

## 🔧 Installation Methods

### Method 1: Manual Installation (Recommended)

#### Step 1: System Preparation
```bash
# Update system packages
sudo apt update && sudo apt upgrade -y

# Install required system packages
sudo apt install -y \
    python3 \
    python3-pip \
    python3-venv \
    nginx \
    supervisor \
    git \
    curl \
    htop \
    ufw \
    fail2ban

# Create application user
sudo useradd -m -s /bin/bash ocrapp
sudo mkdir -p /home/ocrapp/{app,logs}
sudo chown ocrapp:ocrapp /home/ocrapp/{app,logs}
```

#### Step 2: Application Setup
```bash
# Switch to application user
sudo -u ocrapp -i

# Clone repository
git clone https://github.com/Anas18844/python_pdf_OCR.git /home/ocrapp/app
cd /home/ocrapp/app

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install Python dependencies
pip install --upgrade pip
pip install -r requirements.txt

# Install production WSGI server
pip install gunicorn gevent
```

#### Step 3: Configuration
```bash
# Configure environment variables
sudo -u ocrapp nano /home/ocrapp/app/.env

# Create required directories
sudo -u ocrapp mkdir -p /home/ocrapp/app/{logs,temp_uploads}
sudo -u ocrapp chmod 755 /home/ocrapp/app/{logs,temp_uploads}
```

#### Step 4: Test Installation
```bash
# Test the application
sudo -u ocrapp -i
cd /home/ocrapp/app
source venv/bin/activate
python app.py &
curl http://localhost:5000/health
kill %1  # Stop test instance
```

### Method 2: Docker Deployment

#### Dockerfile
```dockerfile
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create non-root user
RUN useradd -m -u 1000 ocrapp && \
    chown -R ocrapp:ocrapp /app && \
    mkdir -p /app/{logs,temp_uploads} && \
    chown -R ocrapp:ocrapp /app/{logs,temp_uploads}

USER ocrapp

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:5000/health || exit 1

# Expose port
EXPOSE 5000

# Run application
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "4", "--worker-class", "gevent", "--worker-connections", "1000", "--timeout", "120", "app:app"]
```

#### Docker Compose
```yaml
version: '3.8'

services:
  ocr-api:
    build: .
    ports:
      - "5000:5000"
    environment:
      - FLASK_ENV=production
      - FLASK_DEBUG=false
    env_file:
      - .env
    volumes:
      - ./logs:/app/logs
      - ./temp_uploads:/app/temp_uploads
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:5000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
      - ./ssl:/etc/nginx/ssl
    depends_on:
      - ocr-api
    restart: unless-stopped
```

## ⚙️ Configuration

### Environment Variables (.env)
```bash
# Production Environment Configuration
FLASK_ENV=production
FLASK_DEBUG=false
FLASK_PORT=5000

# API Keys - Update with production values
MISTRAL_API_KEY="your_production_mistral_key"
GEMINI_API_KEY="your_production_gemini_key"

# AI Configuration for production
GEMINI_MODEL="gemini-1.5-pro"  # Use Pro model for production
GEMINI_TEMPERATURE=0.2         # Lower temperature for consistency
GEMINI_MAX_TOKENS=2048

# File handling
MAX_FILE_SIZE=52428800         # 50MB for production
UPLOAD_FOLDER=/home/ocrapp/app/temp_uploads

# Logging
LOG_LEVEL=INFO
LOG_FILE=/home/ocrapp/logs/flask_ocr.log

# Performance settings
AI_ANALYSIS_ENABLED=true
AI_TIMEOUT=60                  # Higher timeout for production
AI_RETRY_ATTEMPTS=3
AI_CACHE_RESULTS=true
REQUEST_TIMEOUT=180

# Security
CORS_ENABLED=true
```

### Application Configuration (app.py)
Ensure these production settings are applied:
```python
# Production-specific configurations
if os.getenv('FLASK_ENV') == 'production':
    app.config['DEBUG'] = False
    app.config['TESTING'] = False
    app.config['PROPAGATE_EXCEPTIONS'] = True
```

## 🔄 Process Management

### Systemd Service (Recommended)

Create service file:
```bash
sudo nano /etc/systemd/system/ocr-api.service
```

```ini
[Unit]
Description=OCR API Service
After=network.target

[Service]
Type=notify
User=ocrapp
Group=ocrapp
WorkingDirectory=/home/ocrapp/app
ExecStart=/home/ocrapp/app/venv/bin/gunicorn \
    --bind 127.0.0.1:5000 \
    --workers 4 \
    --worker-class gevent \
    --worker-connections 1000 \
    --timeout 120 \
    --keepalive 2 \
    --preload \
    --max-requests 1000 \
    --max-requests-jitter 50 \
    app:app
ExecReload=/bin/kill -s HUP $MAINPID
Restart=always
RestartSec=3
KillMode=mixed
TimeoutStopSec=5
PrivateTmp=true
ProtectSystem=strict
ReadWritePaths=/home/ocrapp/app/logs /home/ocrapp/app/temp_uploads
NoNewPrivileges=true

# Environment
Environment=PATH=/home/ocrapp/app/venv/bin:/usr/local/bin:/usr/bin:/bin
EnvironmentFile=/home/ocrapp/app/.env

# Logging
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

Enable and start service:
```bash
sudo systemctl daemon-reload
sudo systemctl enable ocr-api
sudo systemctl start ocr-api
sudo systemctl status ocr-api
```

### Supervisor Alternative

```ini
# /etc/supervisor/conf.d/ocr-api.conf
[program:ocr-api]
command=/home/ocrapp/app/venv/bin/gunicorn --bind 127.0.0.1:5000 --workers 4 --worker-class gevent app:app
directory=/home/ocrapp/app
user=ocrapp
autostart=true
autorestart=true
stdout_logfile=/home/ocrapp/logs/gunicorn.log
stderr_logfile=/home/ocrapp/logs/gunicorn_error.log
environment=PATH="/home/ocrapp/app/venv/bin"
```

## 🌐 Reverse Proxy Setup

### Nginx Configuration

Create main config:
```bash
sudo nano /etc/nginx/sites-available/ocr-api
```

```nginx
# Rate limiting
limit_req_zone $binary_remote_addr zone=api:10m rate=10r/s;

# Upstream backend
upstream ocr_backend {
    server 127.0.0.1:5000 max_fails=3 fail_timeout=30s;
    keepalive 32;
}

server {
    listen 80;
    server_name your-domain.com www.your-domain.com;
    
    # Redirect HTTP to HTTPS
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name your-domain.com www.your-domain.com;
    
    # SSL Configuration
    ssl_certificate /etc/letsencrypt/live/your-domain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/your-domain.com/privkey.pem;
    ssl_session_timeout 1d;
    ssl_session_cache shared:MozTLS:10m;
    ssl_session_tickets off;
    
    # Modern configuration
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384;
    ssl_prefer_server_ciphers off;
    
    # HSTS
    add_header Strict-Transport-Security "max-age=63072000" always;
    
    # Security headers
    add_header X-Frame-Options DENY;
    add_header X-Content-Type-Options nosniff;
    add_header X-XSS-Protection "1; mode=block";
    add_header Referrer-Policy "strict-origin-when-cross-origin";
    
    # File upload size
    client_max_body_size 100M;
    client_body_timeout 60;
    client_header_timeout 60;
    
    # Logging
    access_log /var/log/nginx/ocr-api.access.log;
    error_log /var/log/nginx/ocr-api.error.log;
    
    # Health check endpoint (no auth required)
    location /health {
        limit_req zone=api burst=20 nodelay;
        proxy_pass http://ocr_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_connect_timeout 5s;
        proxy_read_timeout 10s;
    }
    
    # API endpoints
    location /ocr/ {
        limit_req zone=api burst=10 nodelay;
        
        # CORS headers
        add_header 'Access-Control-Allow-Origin' '*' always;
        add_header 'Access-Control-Allow-Methods' 'GET, POST, OPTIONS' always;
        add_header 'Access-Control-Allow-Headers' 'DNT,User-Agent,X-Requested-With,If-Modified-Since,Cache-Control,Content-Type,Range,Authorization' always;
        
        # Handle preflight requests
        if ($request_method = 'OPTIONS') {
            add_header 'Access-Control-Allow-Origin' '*';
            add_header 'Access-Control-Allow-Methods' 'GET, POST, OPTIONS';
            add_header 'Access-Control-Allow-Headers' 'DNT,User-Agent,X-Requested-With,If-Modified-Since,Cache-Control,Content-Type,Range,Authorization';
            add_header 'Access-Control-Max-Age' 1728000;
            add_header 'Content-Type' 'text/plain; charset=utf-8';
            add_header 'Content-Length' 0;
            return 204;
        }
        
        proxy_pass http://ocr_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_connect_timeout 10s;
        proxy_read_timeout 300s;  # Extended timeout for OCR processing
        proxy_send_timeout 300s;
        
        # Buffering settings for large files
        proxy_buffering off;
        proxy_request_buffering off;
    }
    
    # All other endpoints
    location / {
        limit_req zone=api burst=20 nodelay;
        proxy_pass http://ocr_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_connect_timeout 5s;
        proxy_read_timeout 60s;
    }
}
```

Enable site:
```bash
sudo ln -s /etc/nginx/sites-available/ocr-api /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

## 🔒 SSL Certificate Setup

### Let's Encrypt (Recommended)

```bash
# Install Certbot
sudo apt install certbot python3-certbot-nginx

# Obtain certificate
sudo certbot --nginx -d your-domain.com -d www.your-domain.com

# Test auto-renewal
sudo certbot renew --dry-run

# Set up auto-renewal cron job
echo "0 12 * * * /usr/bin/certbot renew --quiet" | sudo crontab -
```

### Commercial Certificate

1. Generate CSR:
```bash
sudo openssl req -new -newkey rsa:2048 -nodes -keyout /etc/ssl/private/your-domain.key -out your-domain.csr
```

2. Submit CSR to certificate authority
3. Install certificate files in `/etc/ssl/certs/`
4. Update Nginx configuration with certificate paths

## 📊 Monitoring & Logging

### Log Configuration

#### Logrotate Setup
```bash
sudo nano /etc/logrotate.d/ocr-api
```

```
/home/ocrapp/logs/*.log {
    daily
    missingok
    rotate 14
    compress
    delaycompress
    notifempty
    create 0644 ocrapp ocrapp
    postrotate
        sudo systemctl reload ocr-api
    endscript
}

/var/log/nginx/ocr-api.*.log {
    daily
    missingok
    rotate 14
    compress
    delaycompress
    notifempty
    sharedscripts
    postrotate
        sudo systemctl reload nginx
    endscript
}
```

### Monitoring Setup

#### System Monitoring (Prometheus + Node Exporter)
```bash
# Install Node Exporter
wget https://github.com/prometheus/node_exporter/releases/latest/download/node_exporter-*-amd64.tar.gz
tar xzf node_exporter-*-amd64.tar.gz
sudo cp node_exporter*/node_exporter /usr/local/bin/
sudo useradd -rs /bin/false node_exporter

# Create systemd service
sudo nano /etc/systemd/system/node_exporter.service
```

```ini
[Unit]
Description=Node Exporter
After=network.target

[Service]
User=node_exporter
Group=node_exporter
Type=simple
ExecStart=/usr/local/bin/node_exporter

[Install]
WantedBy=multi-user.target
```

#### Application Monitoring
Add to app.py:
```python
from prometheus_flask_exporter import PrometheusMetrics

metrics = PrometheusMetrics(app)
metrics.info('app_info', 'OCR API', version='1.0.0')
```

### Health Monitoring Script
```bash
#!/bin/bash
# /home/ocrapp/health_check.sh

HEALTH_URL="http://localhost:5000/health"
LOG_FILE="/home/ocrapp/logs/health_check.log"

response=$(curl -s -w "%{http_code}" $HEALTH_URL)
http_code="${response: -3}"

if [ "$http_code" != "200" ]; then
    echo "$(date): Health check failed with HTTP $http_code" >> $LOG_FILE
    # Send alert (email, Slack, etc.)
else
    echo "$(date): Health check passed" >> $LOG_FILE
fi
```

Set up cron job:
```bash
# Run health check every 5 minutes
*/5 * * * * /home/ocrapp/health_check.sh
```

## 🔐 Security Hardening

### Firewall Configuration
```bash
# Configure UFW
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow ssh
sudo ufw allow 'Nginx Full'
sudo ufw enable
```

### Fail2Ban Setup
```bash
sudo nano /etc/fail2ban/jail.local
```

```ini
[nginx-http-auth]
enabled = true
filter = nginx-http-auth
logpath = /var/log/nginx/ocr-api.error.log
maxretry = 3
bantime = 3600

[nginx-req-limit]
enabled = true
filter = nginx-req-limit
logpath = /var/log/nginx/ocr-api.error.log
maxretry = 10
bantime = 600
```

### System Hardening
```bash
# Disable unnecessary services
sudo systemctl disable apache2 2>/dev/null || true
sudo systemctl disable sendmail 2>/dev/null || true

# Set up automatic security updates
sudo apt install unattended-upgrades
sudo dpkg-reconfigure unattended-upgrades

# Secure shared memory
echo "tmpfs /run/shm tmpfs defaults,noexec,nosuid 0 0" | sudo tee -a /etc/fstab

# Disable root login
sudo passwd -l root
```

## ⚡ Performance Optimization

### Gunicorn Configuration
```python
# gunicorn.conf.py
import multiprocessing

bind = "127.0.0.1:5000"
workers = multiprocessing.cpu_count() * 2 + 1
worker_class = "gevent"
worker_connections = 1000
max_requests = 1000
max_requests_jitter = 50
preload_app = True
timeout = 120
keepalive = 2
```

### System Optimization
```bash
# Increase file descriptors
echo "* soft nofile 65535" | sudo tee -a /etc/security/limits.conf
echo "* hard nofile 65535" | sudo tee -a /etc/security/limits.conf

# Optimize kernel parameters
sudo nano /etc/sysctl.d/99-ocr-api.conf
```

```
# Network optimization
net.core.somaxconn = 1024
net.core.netdev_max_backlog = 5000
net.core.rmem_default = 262144
net.core.wmem_default = 262144
net.ipv4.tcp_rmem = 4096 65536 16777216
net.ipv4.tcp_wmem = 4096 65536 16777216

# File system optimization
fs.file-max = 2097152
```

Apply changes:
```bash
sudo sysctl -p /etc/sysctl.d/99-ocr-api.conf
```

## 💾 Backup & Recovery

### Database Backup (if applicable)
```bash
#!/bin/bash
# /home/ocrapp/backup.sh

BACKUP_DIR="/home/ocrapp/backups"
DATE=$(date +%Y%m%d_%H%M%S)

mkdir -p $BACKUP_DIR

# Backup application data
tar -czf $BACKUP_DIR/app_backup_$DATE.tar.gz \
    --exclude='/home/ocrapp/app/temp_uploads/*' \
    --exclude='/home/ocrapp/app/logs/*.log' \
    /home/ocrapp/app

# Backup logs (last 7 days)
find /home/ocrapp/app/logs -name "*.log" -mtime -7 -exec tar -czf $BACKUP_DIR/logs_backup_$DATE.tar.gz {} +

# Clean old backups (keep 30 days)
find $BACKUP_DIR -name "*.tar.gz" -mtime +30 -delete

echo "Backup completed: $DATE"
```

### Disaster Recovery Procedures
```bash
#!/bin/bash
# /home/ocrapp/restore.sh

BACKUP_FILE=$1
TEMP_DIR="/tmp/ocr_restore"

if [ -z "$BACKUP_FILE" ]; then
    echo "Usage: $0 <backup_file.tar.gz>"
    exit 1
fi

# Stop service
sudo systemctl stop ocr-api

# Create temporary restore directory
mkdir -p $TEMP_DIR

# Extract backup
tar -xzf $BACKUP_FILE -C $TEMP_DIR

# Restore application files
sudo -u ocrapp cp -r $TEMP_DIR/home/ocrapp/app/* /home/ocrapp/app/

# Restore permissions
sudo chown -R ocrapp:ocrapp /home/ocrapp/app

# Start service
sudo systemctl start ocr-api

# Clean up
rm -rf $TEMP_DIR

echo "Restore completed from: $BACKUP_FILE"
```

## 🔧 Troubleshooting

### Common Production Issues

#### High Memory Usage
```bash
# Monitor memory usage
htop
ps aux --sort=-%mem | head

# Check for memory leaks
sudo -u ocrapp -i
cd /home/ocrapp/app
source venv/bin/activate
python -c "
import psutil
import os
process = psutil.Process(os.getpid())
print(f'Memory usage: {process.memory_info().rss / 1024 / 1024:.2f} MB')
"
```

#### Slow Response Times
```bash
# Check API response times
curl -w "@curl-format.txt" -o /dev/null -s "http://localhost:5000/health"

# curl-format.txt content:
#      time_namelookup:  %{time_namelookup}\n
#         time_connect:  %{time_connect}\n
#      time_appconnect:  %{time_appconnect}\n
#     time_pretransfer:  %{time_pretransfer}\n
#        time_redirect:  %{time_redirect}\n
#   time_starttransfer:  %{time_starttransfer}\n
#                     ----------\n
#           time_total:  %{time_total}\n
```

#### Service Won't Start
```bash
# Check service status
sudo systemctl status ocr-api
sudo journalctl -u ocr-api -n 50

# Check port conflicts
sudo netstat -tlnp | grep :5000
sudo ss -tlnp | grep :5000

# Check file permissions
ls -la /home/ocrapp/app/
sudo -u ocrapp test -r /home/ocrapp/app/.env && echo "Readable" || echo "Not readable"
```

#### SSL Certificate Issues
```bash
# Test SSL configuration
echo | openssl s_client -servername your-domain.com -connect your-domain.com:443

# Check certificate expiry
echo | openssl s_client -servername your-domain.com -connect your-domain.com:443 2>/dev/null | openssl x509 -noout -dates
```

### Log Analysis Commands
```bash
# Monitor real-time logs
sudo tail -f /home/ocrapp/logs/flask_ocr.log
sudo tail -f /var/log/nginx/ocr-api.access.log

# Analyze error patterns
grep -i error /home/ocrapp/logs/flask_ocr.log | tail -20
grep " 5[0-9][0-9] " /var/log/nginx/ocr-api.access.log | tail -20

# Check API response times
awk '$9 ~ /^2/ {print $1, $4, $7, $9, $10}' /var/log/nginx/ocr-api.access.log | tail -20

# Monitor resource usage
sar -u 1 10  # CPU usage
sar -r 1 10  # Memory usage
sar -d 1 10  # Disk I/O
```

## 🔄 Maintenance Procedures

### Regular Maintenance Tasks

#### Weekly
- Review logs for errors and performance issues
- Check disk space usage
- Verify backup completion
- Update security patches

#### Monthly  
- Rotate and archive logs
- Review and optimize database
- Update SSL certificates if needed
- Performance tuning review

#### Quarterly
- Full system update
- Security audit
- Disaster recovery test
- Capacity planning review

### Update Procedures
```bash
# Update application code
sudo systemctl stop ocr-api
sudo -u ocrapp -i
cd /home/ocrapp/app
git pull origin main
source venv/bin/activate
pip install -r requirements.txt --upgrade
sudo systemctl start ocr-api

# Verify deployment
curl http://localhost:5000/health
sudo systemctl status ocr-api
```

---

**For additional support or custom deployment assistance, please contact the development team.**