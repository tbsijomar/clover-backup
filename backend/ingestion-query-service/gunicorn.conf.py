"""
Gunicorn configuration for Project Clover Ingestion Service
Production-ready settings for document processing and query operations
"""
import multiprocessing
import os

# Server socket
bind = "127.0.0.1:7040"  # Internal-only access (70xx series, nginx reverse proxy on 8040)
backlog = 2048

# Worker processes
workers = multiprocessing.cpu_count() * 2 + 1
worker_class = "uvicorn.workers.UvicornWorker"  # ASGI worker for FastAPI
worker_connections = 1000
max_requests = 1000
max_requests_jitter = 50
timeout = 300  # Increased for document processing
keepalive = 5

# Threading
threads = 2

# Process naming
proc_name = "clover-ingestion-service"

# Logging
accesslog = "/var/log/clover/ingestion-service/access.log"
errorlog = "/var/log/clover/ingestion-service/error.log"
loglevel = os.getenv("LOG_LEVEL", "info").lower()
access_log_format = '%(h)s %(l)s %(u)s %(t)s "%(r)s" %(s)s %(b)s "%(f)s" "%(a)s" %(D)s'

# Security
limit_request_line = 8190
limit_request_fields = 100
limit_request_field_size = 8190

# Server mechanics
daemon = False
pidfile = "/var/run/clover/ingestion-service.pid"
user = None
group = None
umask = 0o007
tmp_upload_dir = None

# Preload app
preload_app = True
graceful_timeout = 30

raw_env = [
    "ENV=production",
]
