#!/bin/bash
#
# Restart ingestion service with fixed configuration
#

set -e

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo -e "${GREEN}Restarting Ingestion Service${NC}"
echo ""

echo -e "${YELLOW}1. Copying updated service file...${NC}"
sudo cp /home/clover_admin/clover_app/backend/ingestion-query-service/clover-ingestion-service.service \
    /etc/systemd/system/

echo -e "${YELLOW}2. Reloading systemd...${NC}"
sudo systemctl daemon-reload

echo -e "${YELLOW}3. Restarting service...${NC}"
sudo systemctl restart clover-ingestion-service

echo -e "${YELLOW}4. Waiting for service to start...${NC}"
sleep 3

echo ""
echo -e "${YELLOW}Service Status:${NC}"
sudo systemctl status clover-ingestion-service --no-pager -l | head -20

echo ""
if systemctl is-active --quiet clover-ingestion-service; then
    echo -e "${GREEN}✓ Ingestion Service is running!${NC}"

    echo ""
    echo -e "${YELLOW}Testing health endpoint...${NC}"
    curl -s http://localhost:7040/api/v1/health 2>/dev/null && echo -e "${GREEN}✓ Health check passed${NC}" || echo -e "${RED}✗ Health check failed${NC}"
else
    echo -e "${RED}✗ Service failed to start${NC}"
    echo ""
    echo "Check logs with: sudo journalctl -xeu clover-ingestion-service -n 50"
fi

echo ""
