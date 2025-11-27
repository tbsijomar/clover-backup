#!/bin/bash
#
# Project Clover Agent Orchestrator - Production Deployment Script
# This script sets up the agent-orchestrator service as a standalone production service
#
# Usage: sudo bash deploy.sh
#

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
SERVICE_NAME="clover-agent-orchestrator"
APP_DIR="/home/clover_admin/clover_app/backend/agent-orchestrator"
VENV_DIR="${APP_DIR}/ao_venv"
LOG_DIR="/var/log/clover/agent-orchestrator"
RUN_DIR="/var/run/clover"
USER="clover_admin"
GROUP="clover_admin"

echo -e "${GREEN}======================================${NC}"
echo -e "${GREEN}Project Clover Agent Orchestrator Deployment${NC}"
echo -e "${GREEN}======================================${NC}"
echo ""

# Check if running as root
if [ "$EUID" -ne 0 ]; then
    echo -e "${RED}ERROR: This script must be run as root (use sudo)${NC}"
    exit 1
fi

# Step 1: Check prerequisites
echo -e "${YELLOW}[1/10] Checking prerequisites...${NC}"

# Check if nginx is installed
if ! command -v nginx &> /dev/null; then
    echo -e "${RED}ERROR: nginx is not installed${NC}"
    echo "Install with: sudo apt-get install nginx"
    exit 1
fi

# Check if Python 3.11+ is available
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}ERROR: Python 3 is not installed${NC}"
    exit 1
fi

PYTHON_VERSION=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
echo "  Python version: ${PYTHON_VERSION}"

# Check if PostgreSQL is reachable (optional check)
if command -v pg_isready &> /dev/null; then
    if pg_isready -h 192.168.2.70 -p 5432 &> /dev/null; then
        echo -e "  ${GREEN}PostgreSQL is reachable${NC}"
    else
        echo -e "  ${YELLOW}WARNING: PostgreSQL connection check failed${NC}"
    fi
fi

echo -e "${GREEN}  Prerequisites check passed${NC}"

# Step 2: Create necessary directories
echo -e "${YELLOW}[2/10] Creating directories...${NC}"

mkdir -p ${LOG_DIR}
mkdir -p ${RUN_DIR}
chown -R ${USER}:${GROUP} ${LOG_DIR}
chown -R ${USER}:${GROUP} ${RUN_DIR}
chmod 755 ${LOG_DIR}
chmod 755 ${RUN_DIR}

echo -e "${GREEN}  Directories created${NC}"

# Step 3: Set up virtual environment
echo -e "${YELLOW}[3/10] Setting up Python virtual environment...${NC}"

if [ ! -d "${VENV_DIR}" ]; then
    sudo -u ${USER} python3 -m venv ${VENV_DIR}
    echo -e "${GREEN}  Virtual environment created${NC}"
else
    echo -e "  Virtual environment already exists"
fi

# Step 4: Install dependencies
echo -e "${YELLOW}[4/10] Installing Python dependencies...${NC}"

sudo -u ${USER} ${VENV_DIR}/bin/pip install --upgrade pip
sudo -u ${USER} ${VENV_DIR}/bin/pip install -r ${APP_DIR}/requirements.txt

echo -e "${GREEN}  Dependencies installed${NC}"

# Step 5: Check environment file
echo -e "${YELLOW}[5/10] Checking environment configuration...${NC}"

if [ ! -f "${APP_DIR}/.env" ]; then
    echo -e "${YELLOW}  WARNING: .env file not found${NC}"
    echo "  Copying .env.example to .env"
    sudo -u ${USER} cp ${APP_DIR}/.env.example ${APP_DIR}/.env
    echo -e "${RED}  IMPORTANT: Edit ${APP_DIR}/.env and update configuration${NC}"
    read -p "  Press Enter to continue after editing .env file..."
else
    echo -e "${GREEN}  .env file exists${NC}"
fi

# Step 6: Install systemd service
echo -e "${YELLOW}[6/10] Installing systemd service...${NC}"

if [ -f "${APP_DIR}/clover-agent-orchestrator.service" ]; then
    cp ${APP_DIR}/clover-agent-orchestrator.service /etc/systemd/system/
    systemctl daemon-reload
    echo -e "${GREEN}  Systemd service installed${NC}"
else
    echo -e "${RED}  ERROR: clover-agent-orchestrator.service file not found${NC}"
    exit 1
fi

# Step 7: Configure nginx
echo -e "${YELLOW}[7/10] Configuring nginx...${NC}"

if [ -f "${APP_DIR}/nginx.conf" ]; then
    # Copy to sites-available
    cp ${APP_DIR}/nginx.conf /etc/nginx/sites-available/${SERVICE_NAME}

    # Create symlink in sites-enabled if it doesn't exist
    if [ ! -L "/etc/nginx/sites-enabled/${SERVICE_NAME}" ]; then
        ln -s /etc/nginx/sites-available/${SERVICE_NAME} /etc/nginx/sites-enabled/
        echo -e "${GREEN}  Nginx configuration installed${NC}"
    else
        echo -e "  Nginx configuration already linked"
    fi

    # Test nginx configuration
    if nginx -t &> /dev/null; then
        echo -e "${GREEN}  Nginx configuration is valid${NC}"
    else
        echo -e "${RED}  ERROR: Nginx configuration test failed${NC}"
        nginx -t
        exit 1
    fi
else
    echo -e "${RED}  ERROR: nginx.conf file not found${NC}"
    exit 1
fi

# Step 8: Set file permissions
echo -e "${YELLOW}[8/10] Setting file permissions...${NC}"

chown -R ${USER}:${GROUP} ${APP_DIR}
chmod 644 ${APP_DIR}/gunicorn.conf.py
chmod 644 ${APP_DIR}/.env

echo -e "${GREEN}  Permissions set${NC}"

# Step 9: Enable and start services
echo -e "${YELLOW}[9/10] Starting services...${NC}"

# Enable service to start on boot
systemctl enable ${SERVICE_NAME}

# Start the service
systemctl start ${SERVICE_NAME}

# Wait a moment for service to start
sleep 2

# Check service status
if systemctl is-active --quiet ${SERVICE_NAME}; then
    echo -e "${GREEN}  ${SERVICE_NAME} service is running${NC}"
else
    echo -e "${RED}  ERROR: ${SERVICE_NAME} service failed to start${NC}"
    echo "  Check logs with: sudo journalctl -u ${SERVICE_NAME} -n 50"
    exit 1
fi

# Reload nginx
systemctl reload nginx

if systemctl is-active --quiet nginx; then
    echo -e "${GREEN}  nginx is running${NC}"
else
    echo -e "${RED}  ERROR: nginx failed to start${NC}"
    exit 1
fi

# Step 10: Verify deployment
echo -e "${YELLOW}[10/10] Verifying deployment...${NC}"

# Wait a bit for service to fully initialize
sleep 3

# Test health endpoint
if curl -s http://127.0.0.1:7040/api/v1/health > /dev/null; then
    echo -e "${GREEN}  Health check passed${NC}"
    echo ""
    echo -e "${GREEN}======================================${NC}"
    echo -e "${GREEN}Deployment successful!${NC}"
    echo -e "${GREEN}======================================${NC}"
    echo ""
    echo "Service Status:"
    systemctl status ${SERVICE_NAME} --no-pager -l
    echo ""
    echo "Access the API at: http://127.0.0.1:7040"
    echo "Health endpoint: http://127.0.0.1:7040/api/v1/health"
    echo "Service info: http://127.0.0.1:7040/api/v1/info"
    echo ""
    echo "Useful commands:"
    echo "  - View logs: sudo journalctl -u ${SERVICE_NAME} -f"
    echo "  - Restart service: sudo systemctl restart ${SERVICE_NAME}"
    echo "  - Stop service: sudo systemctl stop ${SERVICE_NAME}"
    echo "  - Check status: sudo systemctl status ${SERVICE_NAME}"
    echo ""
else
    echo -e "${RED}  ERROR: Health check failed${NC}"
    echo "  Service may be starting or there's a configuration issue"
    echo "  Check logs with: sudo journalctl -u ${SERVICE_NAME} -n 50"
    exit 1
fi

echo -e "${YELLOW}Next steps:${NC}"
echo "  1. Review and update .env file if needed"
echo "  2. Configure Lark webhook URL to point to this service"
echo "  3. For SSL/HTTPS, obtain certificates and update nginx.conf"
echo "  4. Monitor logs: sudo journalctl -u ${SERVICE_NAME} -f"
echo "  5. Test webhook endpoints with Lark"
echo ""
echo -e "${YELLOW}Important notes:${NC}"
echo "  - Port 7040 is exposed for Lark webhooks"
echo "  - Update Lark webhook URL in Lark console to: http://your-server:7040/api/v1/webhooks/lark"
echo "  - For production, enable SSL and update Lark webhook URL to HTTPS"
echo ""
