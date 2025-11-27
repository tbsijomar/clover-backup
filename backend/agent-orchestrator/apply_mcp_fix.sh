#!/bin/bash
# Script to apply MCP and duplicate message fixes

set -e

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

print_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

print_info "=== Applying MCP and Duplicate Message Fixes ==="
echo ""

# Step 1: Copy updated service file
print_info "Step 1: Updating systemd service file..."
sudo cp "$SCRIPT_DIR/clover-agent-orchestrator.service" /etc/systemd/system/
print_info "Service file updated"
echo ""

# Step 2: Reload systemd
print_info "Step 2: Reloading systemd daemon..."
sudo systemctl daemon-reload
print_info "Systemd daemon reloaded"
echo ""

# Step 3: Clear Redis to reset conversation state
print_warn "Step 3: Clearing Redis cache (this will reset all sessions)..."
read -p "Do you want to clear Redis? This will log out all users. (y/N): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    redis-cli -h 127.0.0.1 -p 7030 FLUSHDB
    print_info "Redis cache cleared"
else
    print_warn "Skipped Redis clearing. Old conversation state may persist."
fi
echo ""

# Step 4: Restart the service
print_info "Step 4: Restarting agent-orchestrator service..."
sudo systemctl restart clover-agent-orchestrator
sleep 3
echo ""

# Step 5: Check service status
print_info "Step 5: Checking service status..."
if sudo systemctl is-active --quiet clover-agent-orchestrator; then
    print_info "✓ Service is running"
    echo ""
    print_info "Service status:"
    sudo systemctl status clover-agent-orchestrator --no-pager -l | head -20
else
    print_error "✗ Service failed to start"
    echo ""
    print_error "Service logs:"
    sudo journalctl -u clover-agent-orchestrator -n 50 --no-pager
    exit 1
fi

echo ""
echo "========================================="
print_info "Setup complete!"
echo ""
print_info "Next steps:"
echo "  1. Test by sending 'Hello' to Clover bot in Lark"
echo "  2. You should receive a welcome message"
echo "  3. No duplicate messages should appear"
echo "  4. Profiles will be saved to Lark Base"
echo ""
print_info "To monitor logs:"
echo "  tail -f /home/clover_admin/clover_app/logs/backend/agent-orchestrator/$(date +%Y_%m_%d)_agent_orchestrator.log"
echo ""
print_info "To check for MCP connection:"
echo "  sudo journalctl -u clover-agent-orchestrator | grep -i mcp"
echo "========================================="
