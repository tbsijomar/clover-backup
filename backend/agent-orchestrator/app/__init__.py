"""
Project Clover - Agent Orchestrator
Backend service for LangGraph agent orchestration and webhook handling
"""
import logging
from datetime import datetime
import os
from app.config import settings

# Create log file
log_file = f"{datetime.now().strftime('%Y_%m_%d')}_agent_orchestrator.log"

# Disable logging for external libraries to reduce noise
logging.getLogger("sqlalchemy.engine.Engine").setLevel(logging.WARNING)
logging.getLogger("httpcore.connection").setLevel(logging.WARNING)
logging.getLogger("httpcore.http11").setLevel(logging.WARNING)
logging.getLogger("passlib.utils.compat").setLevel(logging.WARNING)

# Get project root directory (go 3 levels up from this file: app -> agent-orchestrator -> backend -> project_clover)
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(os.path.dirname(current_dir)))

# Path to logs directory 'logs/backend/agent-orchestrator'
logs_dir = os.path.join(project_root, "logs", "backend", "agent-orchestrator")

# Create logs directory if it doesn't exist
os.makedirs(logs_dir, exist_ok=True)

# Configure logger for the package
logging.basicConfig(
    level=logging.INFO if not settings.DEBUG else logging.DEBUG,
    format="[%(asctime)s] %(lineno)d %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(os.path.join(logs_dir, log_file), encoding='utf-8'),
        logging.StreamHandler()  # Also log to console for debugging
    ]
)

__version__ = "3.0.0"