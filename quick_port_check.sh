#!/bin/bash
##############################################################################
# Project Clover - Quick Port Check (No sudo required)
#
# This script quickly verifies service ports without requiring sudo
##############################################################################

# Color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}================================${NC}"
echo -e "${BLUE}Project Clover - Port Status${NC}"
echo -e "${BLUE}================================${NC}"
echo ""

# Check Gunicorn ports
echo -e "${BLUE}Gunicorn (Internal - 70xx series):${NC}"
echo "-----------------------------------"

for port in 7010 7020 7040; do
    if ss -tuln | grep -q ":${port} "; then
        echo -e "  ${GREEN}✓${NC} Port ${port} is in use"
    else
        echo -e "  ${RED}✗${NC} Port ${port} is NOT in use"
    fi
done

echo ""

# Check Nginx ports
echo -e "${BLUE}Nginx (External - 80xx series):${NC}"
echo "-----------------------------------"

for port in 8010 8020 8040; do
    if ss -tuln | grep -q ":${port} "; then
        echo -e "  ${GREEN}✓${NC} Port ${port} is in use"
    else
        echo -e "  ${RED}✗${NC} Port ${port} is NOT in use"
    fi
done

echo ""

# Check systemd services
echo -e "${BLUE}Systemd Services:${NC}"
echo "-----------------------------------"

for service in clover-admin-api clover-agent-orchestrator clover-ingestion-service; do
    if systemctl is-active --quiet ${service}; then
        echo -e "  ${GREEN}✓${NC} ${service} is running"
    else
        echo -e "  ${RED}✗${NC} ${service} is NOT running"
    fi
done

echo ""

# Summary
echo -e "${BLUE}Expected Configuration:${NC}"
echo "-----------------------------------"
echo "Admin API:          7010 (Gunicorn) -> 8010 (Nginx)"
echo "Agent Orchestrator: 7020 (Gunicorn) -> 8020 (Nginx)"
echo "Ingestion Service:  7040 (Gunicorn) -> 8040 (Nginx)"
echo ""

# Check for issues
ISSUES=0

if ! ss -tuln | grep -q ":7010 "; then ((ISSUES++)); fi
if ! ss -tuln | grep -q ":7020 "; then ((ISSUES++)); fi
if ! ss -tuln | grep -q ":7040 "; then ((ISSUES++)); fi
if ! ss -tuln | grep -q ":8010 "; then ((ISSUES++)); fi
if ! ss -tuln | grep -q ":8020 "; then ((ISSUES++)); fi
if ! ss -tuln | grep -q ":8040 "; then ((ISSUES++)); fi

if [ $ISSUES -eq 0 ]; then
    echo -e "${GREEN}✓ All services running on correct ports!${NC}"
else
    echo -e "${YELLOW}⚠ Found ${ISSUES} port issue(s)${NC}"
    echo ""
    echo "To fix, run as sudo or with appropriate permissions:"
    echo "  sudo ./fix_service_ports.sh"
fi

echo ""
