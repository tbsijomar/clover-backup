#!/bin/bash
#
# Project Clover Admin Console - Production Deployment Script
# This script sets up the admin-console frontend as a standalone production service
#
# Usage: bash deploy.sh (will prompt for sudo when needed)
#

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
SERVICE_NAME="clover-admin-console"
APP_DIR="/home/clover_admin/clover_app/frontend/admin-console"
BUILD_DIR="${APP_DIR}/dist"
LOG_DIR="/var/log/clover/admin-console"
RUN_DIR="/var/run/clover"
USER="clover_admin"
GROUP="clover_admin"

echo -e "${GREEN}======================================${NC}"
echo -e "${GREEN}Project Clover Admin Console Deployment${NC}"
echo -e "${GREEN}======================================${NC}"
echo ""

# Check if running as root - we DON'T want to run as root for npm operations
if [ "$EUID" -eq 0 ]; then
    echo -e "${RED}ERROR: Do not run this script with sudo${NC}"
    echo "This script will prompt for sudo password when needed for nginx configuration"
    echo "Usage: bash deploy.sh"
    exit 1
fi

# Step 1: Check prerequisites
echo -e "${YELLOW}[1/9] Checking prerequisites...${NC}"

# Check if Node.js is installed (should work since we're running as user)
if ! command -v node &> /dev/null; then
    echo -e "${RED}ERROR: Node.js is not installed${NC}"
    echo "Install Node.js 18+ (consider using fnm, nvm, or from https://nodejs.org/)"
    exit 1
fi

NODE_VERSION=$(node -v)
echo "  Node.js version: ${NODE_VERSION}"

# Check if npm is installed
if ! command -v npm &> /dev/null; then
    echo -e "${RED}ERROR: npm is not installed${NC}"
    exit 1
fi

NPM_VERSION=$(npm -v)
echo "  npm version: ${NPM_VERSION}"

# Check if nginx is installed (will need sudo later)
if ! command -v nginx &> /dev/null; then
    echo -e "${RED}ERROR: nginx is not installed${NC}"
    echo "Install with: sudo apt-get install nginx"
    exit 1
fi

echo -e "${GREEN}  Prerequisites check passed${NC}"

# Step 2: Create necessary directories (needs sudo)
echo -e "${YELLOW}[2/9] Creating directories...${NC}"

sudo mkdir -p ${LOG_DIR}
sudo mkdir -p ${RUN_DIR}
sudo chown -R ${USER}:${GROUP} ${LOG_DIR}
sudo chown -R ${USER}:${GROUP} ${RUN_DIR}
sudo chmod 755 ${LOG_DIR}
sudo chmod 755 ${RUN_DIR}

echo -e "${GREEN}  Directories created${NC}"

# Step 3: Check environment file
echo -e "${YELLOW}[3/9] Checking environment configuration...${NC}"

if [ ! -f "${APP_DIR}/.env" ]; then
    echo -e "${YELLOW}  WARNING: .env file not found${NC}"
    echo "  Copying .env.example to .env"
    cp ${APP_DIR}/.env.example ${APP_DIR}/.env
    echo -e "${RED}  IMPORTANT: Edit ${APP_DIR}/.env and update configuration${NC}"
    read -p "  Press Enter to continue after editing .env file..."
else
    echo -e "${GREEN}  .env file exists${NC}"
fi

# Step 4: Install dependencies
echo -e "${YELLOW}[4/9] Installing npm dependencies...${NC}"

cd ${APP_DIR}
npm install

echo -e "${GREEN}  Dependencies installed${NC}"

# Step 5: Build the application
echo -e "${YELLOW}[5/9] Building production bundle...${NC}"

cd ${APP_DIR}
npm run build

if [ ! -d "${BUILD_DIR}" ]; then
    echo -e "${RED}  ERROR: Build directory not found after build${NC}"
    exit 1
fi

echo -e "${GREEN}  Build completed${NC}"

# Step 6: Configure nginx (needs sudo)
echo -e "${YELLOW}[6/9] Configuring nginx...${NC}"

if [ -f "${APP_DIR}/nginx.conf" ]; then
    # Copy to sites-available
    sudo cp ${APP_DIR}/nginx.conf /etc/nginx/sites-available/${SERVICE_NAME}

    # Create symlink in sites-enabled if it doesn't exist
    if [ ! -L "/etc/nginx/sites-enabled/${SERVICE_NAME}" ]; then
        sudo ln -s /etc/nginx/sites-available/${SERVICE_NAME} /etc/nginx/sites-enabled/
        echo -e "${GREEN}  Nginx configuration installed${NC}"
    else
        echo -e "  Nginx configuration already linked"
    fi

    # Test nginx configuration
    if sudo nginx -t &> /dev/null; then
        echo -e "${GREEN}  Nginx configuration is valid${NC}"
    else
        echo -e "${RED}  ERROR: Nginx configuration test failed${NC}"
        sudo nginx -t
        exit 1
    fi
else
    echo -e "${RED}  ERROR: nginx.conf file not found${NC}"
    exit 1
fi

# Step 7: Set file permissions
echo -e "${YELLOW}[7/9] Setting file permissions...${NC}"

# Nginx needs to read the dist directory and all parent directories
# Make sure the directory structure is readable
chmod 755 ${APP_DIR}
chmod -R 755 ${BUILD_DIR}

# Also ensure parent directories are accessible
sudo chmod a+x /home/clover_admin
sudo chmod a+x /home/clover_admin/clover_app
sudo chmod a+x /home/clover_admin/clover_app/frontend

echo -e "${GREEN}  Permissions set${NC}"

# Step 8: Reload nginx (needs sudo)
echo -e "${YELLOW}[8/9] Reloading nginx...${NC}"

sudo systemctl reload nginx

if sudo systemctl is-active --quiet nginx; then
    echo -e "${GREEN}  nginx is running${NC}"
else
    echo -e "${RED}  ERROR: nginx failed to start${NC}"
    exit 1
fi

# Step 9: Verify deployment
echo -e "${YELLOW}[9/9] Verifying deployment...${NC}"

# Wait a bit for service to fully initialize
sleep 2

# Test if we can reach the service
if curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8050 | grep -q "200\|301\|302"; then
    echo -e "${GREEN}  Service is accessible${NC}"
    echo ""
    echo -e "${GREEN}======================================${NC}"
    echo -e "${GREEN}Deployment successful!${NC}"
    echo -e "${GREEN}======================================${NC}"
    echo ""
    echo "Access the Admin Console at:"
    echo "  - Local: http://127.0.0.1:8050"
    echo "  - Network: http://192.168.2.70:8050 (if configured)"
    echo ""
    echo "Build location: ${BUILD_DIR}"
    echo "Logs location: ${LOG_DIR}"
    echo ""
    echo "Useful commands:"
    echo "  - View nginx logs: sudo tail -f ${LOG_DIR}/access.log"
    echo "  - View nginx error logs: sudo tail -f ${LOG_DIR}/error.log"
    echo "  - Reload nginx: sudo systemctl reload nginx"
    echo "  - Test nginx config: sudo nginx -t"
    echo "  - Rebuild app: cd ${APP_DIR} && npm run build"
    echo ""
else
    echo -e "${RED}  ERROR: Service is not accessible${NC}"
    echo "  Check nginx logs: sudo tail -n 50 /var/log/nginx/error.log"
    exit 1
fi

echo -e "${YELLOW}Next steps:${NC}"
echo "  1. Verify API endpoints in .env are correct"
echo "  2. Test the application in your browser"
echo "  3. For SSL/HTTPS, obtain certificates and update nginx.conf"
echo "  4. Monitor nginx logs for any errors"
echo "  5. Set up automatic deployments if needed"
echo ""
echo -e "${YELLOW}Important notes:${NC}"
echo "  - The app is served as static files via nginx on port 8050"
echo "  - To update the app, rebuild with: npm run build"
echo "  - After rebuilding, nginx will automatically serve the new files"
echo "  - No application restart needed for content updates"
echo ""
