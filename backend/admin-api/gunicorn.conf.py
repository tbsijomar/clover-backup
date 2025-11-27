"""
Gunicorn configuration for Project Clover Admin API
Production-ready settings for concurrent request handling
"""
import multiprocessing
import os

# Server socket
bind = "127.0.0.1:7010"  # Internal-only access (nginx reverse proxy on port 8010)
backlog = 2048

# Worker processes
# Formula: (2 x CPU cores) + 1 for I/O bound applications
workers = multiprocessing.cpu_count() * 2 + 1
worker_class = "uvicorn.workers.UvicornWorker"  # ASGI worker for FastAPI
worker_connections = 1000
max_requests = 1000  # Restart workers after this many requests (prevents memory leaks)
max_requests_jitter = 50  # Add randomness to prevent all workers restarting simultaneously
timeout = 120  # Worker timeout (seconds) - increased for long-running requests
keepalive = 5  # Keep-alive connections timeout

# Threading
threads = 2  # Threads per worker

# Process naming
proc_name = "clover-admin-api"

# Logging
accesslog = "/var/log/clover/admin-api/access.log"
errorlog = "/var/log/clover/admin-api/error.log"
loglevel = os.getenv("LOG_LEVEL", "info").lower()
access_log_format = '%(h)s %(l)s %(u)s %(t)s "%(r)s" %(s)s %(b)s "%(f)s" "%(a)s" %(D)s'

# Security
limit_request_line = 4096
limit_request_fields = 100
limit_request_field_size = 8190

# Server mechanics
daemon = False  # Run in foreground (systemd will manage daemonization)
pidfile = "/var/run/clover/admin-api.pid"
user = None  # Will be set by systemd
group = None  # Will be set by systemd
umask = 0o007
tmp_upload_dir = None

# SSL (for future HTTPS direct binding - currently handled by nginx)
# keyfile = "/etc/ssl/private/clover-admin-api.key"
# certfile = "/etc/ssl/certs/clover-admin-api.crt"
# ssl_version = 2  # TLS 1.2+
# cert_reqs = 0  # No client certificate required
# do_handshake_on_connect = False
# ciphers = "TLSv1.2:!aNULL:!eNULL:!EXPORT:!DES:!RC4:!MD5:!PSK:!aECDH:!EDH-DSS-DES-CBC3-SHA:!EDH-RSA-DES-CBC3-SHA:!KRB5-DES-CBC3-SHA"

# Hooks for custom behavior
def on_starting(server):
    """Called just before the master process is initialized."""
    server.log.info("Starting Gunicorn server for Clover Admin API")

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
