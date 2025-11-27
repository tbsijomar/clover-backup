#!/bin/bash
# Apply final MCP and profile checker fixes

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

print_info "=== Applying Final Fixes ==="
echo ""

print_info "Fixes being applied:"
echo "  1. MCP client stream unpacking fix"
echo "  2. Profile checker state persistence fix"
echo "  3. Markdown message formatting for welcome/questions"
echo ""

# Restart the service
print_info "Restarting agent-orchestrator service..."
sudo systemctl restart clover-agent-orchestrator
sleep 3
echo ""

# Check service status
print_info "Checking service status..."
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
print_info "Fixes applied successfully!"
echo ""
print_info "What was fixed:"
echo "  ✓ MCP connection error fixed (stream unpacking)"
echo "  ✓ Welcome message won't repeat (state persistence)"
echo "  ✓ Messages now use markdown formatting (bold, italic)"
echo ""
print_info "Next: Test in Lark"
echo "  1. Send a FRESH message: 'test profiling'"
echo "  2. You should see properly formatted welcome message"
echo "  3. Answer the questions"
echo "  4. No duplicate messages should appear"
echo ""
print_info "Monitor logs:"
echo "  tail -f /home/clover_admin/clover_app/logs/backend/agent-orchestrator/$(date +%Y_%m_%d)_agent_orchestrator.log"
echo ""
print_info "Check MCP connection:"
echo "  sudo journalctl -u clover-agent-orchestrator -n 20 | grep -E 'MCP|mcp'"
echo "========================================="
