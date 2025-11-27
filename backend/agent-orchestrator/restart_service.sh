#!/bin/bash
#
# Restart Agent Orchestrator Service
# This script restarts the clover-agent-orchestrator systemd service
#

echo "Restarting clover-agent-orchestrator service..."
echo "You may need to provide your sudo password."
echo ""

sudo systemctl restart clover-agent-orchestrator

if [ $? -eq 0 ]; then
    echo "✓ Service restarted successfully"
    echo ""
    echo "Checking service status..."
    sudo systemctl status clover-agent-orchestrator --no-pager
else
    echo "✗ Failed to restart service"
    exit 1
fi
