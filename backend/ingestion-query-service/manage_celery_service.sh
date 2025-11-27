#!/bin/bash
# Celery Worker Service Management Script
# This script helps install, start, stop, and manage the Celery worker service

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SERVICE_FILE="clover-celery-worker.service"
SERVICE_NAME="clover-celery-worker"
SERVICE_PATH="/etc/systemd/system/${SERVICE_NAME}.service"
LOG_DIR="/home/clover_admin/clover_app/logs/backend/ingestion-query-service"

# Colors for output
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

create_directories() {
    print_info "Creating necessary directories..."

    # Create log directory
    if [ ! -d "$LOG_DIR" ]; then
        mkdir -p "$LOG_DIR"
        print_info "Created log directory: $LOG_DIR"
    fi
}

install_service() {
    print_info "Installing Celery worker service..."

    # Create directories
    create_directories

    # Copy service file
    if [ -f "$SCRIPT_DIR/$SERVICE_FILE" ]; then
        sudo cp "$SCRIPT_DIR/$SERVICE_FILE" "$SERVICE_PATH"
        print_info "Copied service file to $SERVICE_PATH"
    else
        print_error "Service file not found: $SCRIPT_DIR/$SERVICE_FILE"
        exit 1
    fi

    # Reload systemd
    sudo systemctl daemon-reload
    print_info "Reloaded systemd daemon"

    # Enable service
    sudo systemctl enable "$SERVICE_NAME"
    print_info "Enabled $SERVICE_NAME to start on boot"

    print_info "Service installed successfully!"
    print_info "Use 'sudo systemctl start $SERVICE_NAME' to start the worker"
}

uninstall_service() {
    print_info "Uninstalling Celery worker service..."

    # Stop service
    if systemctl is-active --quiet "$SERVICE_NAME"; then
        sudo systemctl stop "$SERVICE_NAME"
        print_info "Stopped $SERVICE_NAME"
    fi

    # Disable service
    if systemctl is-enabled --quiet "$SERVICE_NAME" 2>/dev/null; then
        sudo systemctl disable "$SERVICE_NAME"
        print_info "Disabled $SERVICE_NAME"
    fi

    # Remove service file
    if [ -f "$SERVICE_PATH" ]; then
        sudo rm "$SERVICE_PATH"
        print_info "Removed service file: $SERVICE_PATH"
    fi

    # Reload systemd
    sudo systemctl daemon-reload
    print_info "Reloaded systemd daemon"

    print_info "Service uninstalled successfully!"
}

start_service() {
    print_info "Starting Celery worker service..."
    create_directories
    sudo systemctl start "$SERVICE_NAME"
    print_info "Service started"
    sleep 2
    show_status
}

stop_service() {
    print_info "Stopping Celery worker service..."
    sudo systemctl stop "$SERVICE_NAME"
    print_info "Service stopped"
}

restart_service() {
    print_info "Restarting Celery worker service..."
    sudo systemctl restart "$SERVICE_NAME"
    print_info "Service restarted"
    sleep 2
    show_status
}

show_status() {
    print_info "Service status:"
    sudo systemctl status "$SERVICE_NAME" --no-pager -l
}

show_logs() {
    print_info "Showing recent logs..."
    sudo journalctl -u "$SERVICE_NAME" -n 50 --no-pager
}

follow_logs() {
    print_info "Following logs (Ctrl+C to exit)..."
    sudo journalctl -u "$SERVICE_NAME" -f
}

show_usage() {
    cat << EOF
Celery Worker Service Management Script

Usage: $0 [command]

Commands:
    install     Install the Celery worker service
    uninstall   Uninstall the Celery worker service
    start       Start the service
    stop        Stop the service
    restart     Restart the service
    status      Show service status
    logs        Show recent logs
    follow      Follow logs in real-time
    help        Show this help message

Examples:
    $0 install          # Install and enable the service
    $0 start            # Start the worker
    $0 status           # Check if worker is running
    $0 logs             # View recent logs
    $0 follow           # Watch logs in real-time

EOF
}

# Main command handler
case "${1:-}" in
    install)
        install_service
        ;;
    uninstall)
        uninstall_service
        ;;
    start)
        start_service
        ;;
    stop)
        stop_service
        ;;
    restart)
        restart_service
        ;;
    status)
        show_status
        ;;
    logs)
        show_logs
        ;;
    follow)
        follow_logs
        ;;
    help|--help|-h)
        show_usage
        ;;
    *)
        print_error "Unknown command: ${1:-}"
        echo ""
        show_usage
        exit 1
        ;;
esac
