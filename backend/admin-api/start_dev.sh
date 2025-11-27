#!/bin/bash
# Development server startup script with proper cleanup
# Usage: ./start_dev.sh

PORT=7010
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Function to cleanup processes on exit
cleanup() {
    echo "Shutting down server..."
    # Find and kill all processes using the port
    PIDS=$(lsof -ti:$PORT 2>/dev/null)
    if [ ! -z "$PIDS" ]; then
        echo "Killing processes: $PIDS"
        kill -9 $PIDS 2>/dev/null
    fi
    exit 0
}

# Trap SIGINT (Ctrl+C) and SIGTERM
trap cleanup SIGINT SIGTERM

# Check if port is already in use
if lsof -Pi :$PORT -sTCP:LISTEN -t >/dev/null 2>&1 ; then
    echo "Port $PORT is already in use. Cleaning up..."
    PIDS=$(lsof -ti:$PORT)
    echo "Found processes using port $PORT: $PIDS"
    kill -9 $PIDS 2>/dev/null
    sleep 1
fi

# Activate virtual environment if it exists
if [ -d "$SCRIPT_DIR/aa_venv" ]; then
    source "$SCRIPT_DIR/aa_venv/bin/activate"
fi

# Start the server
cd "$SCRIPT_DIR"
echo "Starting Admin API on port $PORT..."
python -m app.main

# Cleanup on normal exit
cleanup
