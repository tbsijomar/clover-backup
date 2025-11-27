#!/bin/bash
#
# Development Start Script for Agent Orchestrator
# This script starts the agent-orchestrator service in development mode
#
# Usage: bash start_dev.sh
#

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Configuration
APP_DIR="/home/clover_admin/clover_app/backend/agent-orchestrator"
VENV_DIR="${APP_DIR}/ao_venv"

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}Agent Orchestrator - Development Mode${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""

# Check if virtual environment exists
if [ ! -d "${VENV_DIR}" ]; then
    echo -e "${YELLOW}Virtual environment not found. Creating...${NC}"
    python3 -m venv ${VENV_DIR}
    ${VENV_DIR}/bin/pip install --upgrade pip
    ${VENV_DIR}/bin/pip install -r ${APP_DIR}/requirements.txt
    echo -e "${GREEN}Virtual environment created and dependencies installed${NC}"
fi

# Check if .env file exists
if [ ! -f "${APP_DIR}/.env" ]; then
    echo -e "${YELLOW}WARNING: .env file not found${NC}"
    echo -e "${YELLOW}Copying .env.example to .env${NC}"
    cp ${APP_DIR}/.env.example ${APP_DIR}/.env
    echo -e "${RED}IMPORTANT: Update ${APP_DIR}/.env with your configuration${NC}"
    echo ""
    read -p "Press Enter to continue after updating .env file..."
fi

# Activate virtual environment and start the server
echo -e "${GREEN}Starting Agent Orchestrator in development mode...${NC}"
echo ""
echo "Configuration:"
echo "  - Host: 0.0.0.0"
echo "  - Port: 8020"
echo "  - Reload: Enabled (auto-restart on file changes)"
echo "  - Debug: Enabled"
echo ""
echo "API Documentation: http://127.0.0.1:8020/docs"
echo "Health Check: http://127.0.0.1:8020/api/v1/health"
echo "Service Info: http://127.0.0.1:8020/api/v1/info"
echo ""
echo -e "${YELLOW}Press Ctrl+C to stop the server${NC}"
echo ""

# Change to app directory
cd ${APP_DIR}

# Start uvicorn in development mode with hot reload
${VENV_DIR}/bin/uvicorn app.main:app \
    --host 0.0.0.0 \
    --port 8020 \
    --reload \
    --log-level debug
