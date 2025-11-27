"""
Gunicorn configuration for Project Clover Agent Orchestrator
Production-ready settings optimized for Lark webhook handling and concurrent requests
"""
import multiprocessing
import os

# Server socket
bind = "127.0.0.1:7020"  # Internal-only access (70xx series, nginx reverse proxy on 8020)
backlog = 2048

# Honor proxy headers for HTTPS detection
forwarded_allow_ips = "*"
secure_scheme_headers = {"X-Forwarded-Proto": "https"}

# Worker processes
# Formula: (2 x CPU cores) + 1 for I/O bound applications
# Increased for webhook concurrency handling
workers = multiprocessing.cpu_count() * 2 + 1
worker_class = "uvicorn.workers.UvicornWorker"  # ASGI worker for FastAPI
worker_connections = 1000  # Max simultaneous connections per worker
max_requests = 1000  # Restart workers after this many requests (prevents memory leaks)
max_requests_jitter = 50  # Add randomness to prevent all workers restarting simultaneously
timeout = 300  # Worker timeout (seconds) - increased for LangGraph agent processing
keepalive = 5  # Keep-alive connections timeout

# Threading
threads = 2  # Threads per worker for additional concurrency

# Process naming
proc_name = "clover-agent-orchestrator"

# Logging
accesslog = "/var/log/clover/agent-orchestrator/access.log"
errorlog = "/var/log/clover/agent-orchestrator/error.log"
loglevel = os.getenv("LOG_LEVEL", "info").lower()
access_log_format = '%(h)s %(l)s %(u)s %(t)s "%(r)s" %(s)s %(b)s "%(f)s" "%(a)s" %(D)s'

# Security
limit_request_line = 8190  # Increased for Lark webhook payloads
limit_request_fields = 100
limit_request_field_size = 8190

# Server mechanics
daemon = False  # Run in foreground (systemd will manage daemonization)
pidfile = "/var/run/clover/agent-orchestrator.pid"
user = None  # Will be set by systemd
group = None  # Will be set by systemd
umask = 0o007
tmp_upload_dir = None

# SSL (for future HTTPS direct binding - currently handled by nginx)
# Uncomment and configure when ready to use SSL directly
# keyfile = "/etc/ssl/clover/clover.agent.com.key"
# certfile = "/etc/ssl/clover/fullchain.pem"
# ssl_version = 2  # TLS 1.2+
# cert_reqs = 0  # No client certificate required
# do_handshake_on_connect = False
# ciphers = "TLSv1.2:!aNULL:!eNULL:!EXPORT:!DES:!RC4:!MD5:!PSK:!aECDH:!EDH-DSS-DES-CBC3-SHA:!EDH-RSA-DES-CBC3-SHA:!KRB5-DES-CBC3-SHA"

# Hooks for custom behavior
def on_starting(server):
    """Called just before the master process is initialized."""
    server.log.info("Starting Gunicorn server for Clover Agent Orchestrator")

def on_reload(server):
    """Called to recycle workers during a reload via SIGHUP."""
    server.log.info("Reloading Gunicorn workers")

def when_ready(server):
    """Called just after the server is started."""
    server.log.info(f"Gunicorn server is ready. Listening on: {bind}")

def worker_int(worker):
    """Called when a worker receives the INT or QUIT signal."""
    worker.log.info(f"Worker {worker.pid} received INT/QUIT signal")

def worker_abort(worker):
    """Called when a worker receives the SIGABRT signal."""
    worker.log.warning(f"Worker {worker.pid} received SIGABRT (worker timeout)")

# Preload app for faster worker spawn (shares code memory)
preload_app = True

# Restart workers gracefully
graceful_timeout = 30

# Environment variables
raw_env = [
    "ENV=production",
]
