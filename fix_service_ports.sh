#!/bin/bash
##############################################################################
# Project Clover - Fix Service Ports
#
# This script configures and restarts services to use correct ports.
# Must be run with sudo privileges.
#
# Usage: sudo ./fix_service_ports.sh
##############################################################################

set -e

# Color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log_info() { echo -e "${BLUE}[INFO]${NC} $1"; }
log_success() { echo -e "${GREEN}[SUCCESS]${NC} $1"; }
log_warning() { echo -e "${YELLOW}[WARNING]${NC} $1"; }
log_error() { echo -e "${RED}[ERROR]${NC} $1"; }

# Check if running as root or with sudo
if [ "$EUID" -ne 0 ]; then
    log_error "This script must be run with sudo"
    echo "Usage: sudo $0"
    exit 1
fi

echo -e "${BLUE}================================${NC}"
echo -e "${BLUE}Project Clover - Fix Service Ports${NC}"
echo -e "${BLUE}================================${NC}"
echo ""

# Check current status
log_info "Checking current port status..."
echo ""

NEEDS_FIX=false

# Check Gunicorn ports
if ! ss -tuln | grep -q ":7010 "; then
    log_warning "Port 7010 (admin-api gunicorn) not in use"
    NEEDS_FIX=true
fi

if ! ss -tuln | grep -q ":7020 "; then
    log_warning "Port 7020 (agent-orchestrator gunicorn) not in use"
    NEEDS_FIX=true
fi

if ! ss -tuln | grep -q ":7040 "; then
    log_warning "Port 7040 (ingestion-service gunicorn) not in use"
    NEEDS_FIX=true
fi

# Check Nginx ports
if ! ss -tuln | grep -q ":8010 "; then
    log_warning "Port 8010 (admin-api nginx) not in use"
    NEEDS_FIX=true
fi

if ! ss -tuln | grep -q ":8020 "; then
    log_warning "Port 8020 (agent-orchestrator nginx) not in use"
    NEEDS_FIX=true
fi

if ! ss -tuln | grep -q ":8040 "; then
    log_warning "Port 8040 (ingestion-service nginx) not in use"
    NEEDS_FIX=true
fi

echo ""

if [ "$NEEDS_FIX" = false ]; then
    log_success "All ports are correctly configured!"
    exit 0
fi

# Ask for confirmation
log_warning "The following actions will be performed:"
echo "  1. Test Nginx configuration"
echo "  2. Reload Nginx to apply any config changes"
echo "  3. Restart systemd services if needed"
echo ""

read -p "Proceed? (y/N): " -n 1 -r
echo ""

if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    log_info "Operation cancelled"
    exit 0
fi

echo ""
log_info "Starting port configuration fix..."
echo ""

# Step 1: Check Nginx configuration
log_info "Testing Nginx configuration..."
if nginx -t 2>&1 | grep -q "successful"; then
    log_success "Nginx configuration is valid"
else
    log_error "Nginx configuration test failed!"
    nginx -t
    exit 1
fi

# Step 2: Reload Nginx
log_info "Reloading Nginx..."
if systemctl reload nginx; then
    log_success "Nginx reloaded successfully"
    sleep 2
else
    log_error "Failed to reload Nginx"
    exit 1
fi

# Step 3: Check if services need restart
log_info "Checking systemd services..."
echo ""

RESTART_SERVICES=()

if ! systemctl is-active --quiet clover-admin-api || ! ss -tuln | grep -q ":7010 "; then
    RESTART_SERVICES+=("clover-admin-api")
fi

if ! systemctl is-active --quiet clover-agent-orchestrator || ! ss -tuln | grep -q ":7020 "; then
    RESTART_SERVICES+=("clover-agent-orchestrator")
fi

if ! systemctl is-active --quiet clover-ingestion-service || ! ss -tuln | grep -q ":7040 "; then
    RESTART_SERVICES+=("clover-ingestion-service")
fi

# Restart services if needed
if [ ${#RESTART_SERVICES[@]} -gt 0 ]; then
    log_info "Restarting ${#RESTART_SERVICES[@]} service(s)..."
    echo ""

    for service in "${RESTART_SERVICES[@]}"; do
        log_info "Restarting ${service}..."
        systemctl restart ${service}
        sleep 3

        if systemctl is-active --quiet ${service}; then
            log_success "✓ ${service} restarted successfully"
        else
            log_error "✗ ${service} failed to restart"
            echo "Check logs with: journalctl -u ${service} -n 50"
        fi
        echo ""
    done
else
    log_info "No service restarts needed"
fi

# Final verification
echo ""
log_info "Final verification..."
echo ""

echo "Port Status:"
echo "------------"

for port in 7010 7020 7040 8010 8020 8040; do
    if ss -tuln | grep -q ":${port} "; then
        echo -e "  ${GREEN}✓${NC} Port ${port}"
    else
        echo -e "  ${RED}✗${NC} Port ${port}"
    fi
done

echo ""

# Count successes
SUCCESS_COUNT=0
for port in 7010 7020 7040 8010 8020 8040; do
    if ss -tuln | grep -q ":${port} "; then
        ((SUCCESS_COUNT++))
    fi
done

if [ $SUCCESS_COUNT -eq 6 ]; then
    echo -e "${GREEN}================================${NC}"
    echo -e "${GREEN}✓ All ports configured correctly!${NC}"
    echo -e "${GREEN}================================${NC}"
else
    echo -e "${YELLOW}================================${NC}"
    echo -e "${YELLOW}⚠ ${SUCCESS_COUNT}/6 ports configured${NC}"
    echo -e "${YELLOW}================================${NC}"
    echo ""
    log_info "Some ports are still not configured correctly."
    log_info "Check service logs with: journalctl -u <service-name> -n 50"
fi

echo ""
