# Ingestion Service Production Deployment Guide

This guide covers deploying the Project Clover Ingestion & Query Service as a standalone production service with proper concurrency handling, document processing capabilities, and vector database integration.

## Architecture Overview

```
┌──────────────────────────────────────────────────────────────┐
│                        Same Server Only                       │
├──────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌─────────────────┐         ┌──────────────────────┐       │
│  │     Nginx       │         │   Gunicorn Manager   │       │
│  │   Port 8040     │────────▶│   (Process Manager)  │       │
│  │  Reverse Proxy  │         └──────────┬───────────┘       │
│  └─────────────────┘                    │                   │
│         │                                │                   │
│         │                         ┌──────┴──────┐           │
│    HTTP (now)                     │             │           │
│   HTTPS (future)            ┌─────▼────┐  ┌────▼─────┐     │
│                             │ Uvicorn  │  │ Uvicorn  │     │
│                             │ Worker 1 │  │ Worker N │     │
│                             │ :7040    │  │ :7040    │     │
│                             └──────────┘  └──────────┘     │
│                                                             │
│                       FastAPI Application                   │
│                    (Document Processing & Query)            │
└─────────────────────────────────────────────────────────────┘

External Dependencies:
┌────────────────┐  ┌────────────┐  ┌──────────────┐
│  PostgreSQL    │  │   Redis    │  │   ChromaDB   │
│  192.168.2.70  │  │ 192.168.2  │  │ 192.168.2.70 │
│    :5432       │  │  .70:7030  │  │    :7000     │
└────────────────┘  └────────────┘  └──────────────┘
```

## Port Configuration

Following Project Clover Port Standardization:

- **Backend (Gunicorn)**: `127.0.0.1:7040` (internal only, 70xx series)
- **Frontend (Nginx)**: `127.0.0.1:8040` (accepts requests, 80xx series)
- **Access**: Only from localhost/same server (no external firewall rules needed)

### Port Standardization Reference
- **Admin-API**: Internal 7010, External 8010
- **Agent-Orchestrator**: Internal 7020, External 8020
- **Ingestion Service**: Internal 7040, External 8040

## Components

1. **Gunicorn**: Production-grade ASGI server
   - Process manager with worker lifecycle management
   - Automatic worker restart on failure
   - Graceful reload without downtime
   - Worker count: `(2 × CPU cores) + 1`
   - Timeout: 300s (increased for document processing)

2. **Uvicorn Workers**: ASGI workers for FastAPI
   - Async request handling
   - High concurrency support for multiple ingestion/query requests
   - Document processing pipeline support

3. **Nginx**: Reverse proxy
   - Request buffering and load balancing
   - Large file upload support (100MB limit)
   - Extended timeouts for document processing
   - Security headers

4. **Systemd**: Service management
   - Automatic startup on boot
   - Process monitoring and restart
   - Resource limits and security hardening
   - Centralized logging via journald

## Prerequisites

- Ubuntu Linux (18.04+)
- Python 3.11+
- Nginx installed
- PostgreSQL database accessible at 192.168.2.70:5432
- Redis accessible at 192.168.2.70:7030
- ChromaDB accessible at 192.168.2.70:7000
- User: `clover_admin` with sudo privileges
- Sufficient disk space for document processing temp files

## Quick Deployment

### Automated Deployment

```bash
# Navigate to ingestion-query-service directory
cd /home/clover_admin/clover_app/backend/ingestion-query-service

# Run deployment script
sudo bash deploy.sh
```

The script will:
1. Check prerequisites (nginx, Python, PostgreSQL, Redis, ChromaDB)
2. Create log, runtime, and upload directories
3. Set up Python virtual environment
4. Install dependencies from requirements.txt (including docling, langchain, etc.)
5. Configure environment variables
6. Install systemd service
7. Configure nginx reverse proxy
8. Start and enable the service
9. Verify deployment with health check

### Manual Deployment

If you prefer manual control:

```bash
# 1. Create directories
sudo mkdir -p /var/log/clover/ingestion-service
sudo mkdir -p /var/run/clover
sudo mkdir -p /tmp/clover_uploads
sudo chown -R clover_admin:clover_admin /var/log/clover /var/run/clover /tmp/clover_uploads

# 2. Set up virtual environment
python3 -m venv iqs_venv
source iqs_venv/bin/activate

# 3. Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
nano .env  # Edit configuration

# 5. Install systemd service
sudo cp clover-ingestion-service.service /etc/systemd/system/
sudo systemctl daemon-reload

# 6. Configure nginx
sudo cp nginx.conf /etc/nginx/sites-available/clover-ingestion-service
sudo ln -s /etc/nginx/sites-available/clover-ingestion-service /etc/nginx/sites-enabled/
sudo nginx -t  # Test configuration

# 7. Start services
sudo systemctl enable clover-ingestion-service
sudo systemctl start clover-ingestion-service
sudo systemctl reload nginx

# 8. Verify
curl http://127.0.0.1:8040/health
```

## Configuration

### Environment Variables (.env)

Critical variables to configure:

```bash
# Application
ENV=production
DEBUG=False
LOG_LEVEL=INFO
HOST=0.0.0.0
PORT=7040  # Internal port

# OpenAI Configuration (Required for embeddings and metadata extraction)
OPENAI_API_KEY=<your-openai-api-key>
OPENAI_MODEL_METADATA=gpt-4o-mini
OPENAI_MODEL_EMBEDDING=text-embedding-3-large
OPENAI_TEMPERATURE=0.0

# Database (Pre-configured)
DATABASE_HOST=192.168.2.70
DATABASE_PORT=5432
DATABASE_NAME=project_clover
DATABASE_USER=cloverdb_admin
DATABASE_PASSWORD=cL0v3rDB@Adm!n

# Redis Configuration (for caching and Celery)
REDIS_HOST=192.168.2.70
REDIS_PORT=7030
REDIS_PASSWORD=<if-configured>

# ChromaDB Configuration (Vector Database)
CHROMADB_HOST=192.168.2.70
CHROMADB_PORT=7000
CHROMADB_SSL=False
CHROMADB_COLLECTION_MAIN=clover_docs
CHROMADB_COLLECTION_PNX=direc_docs_pnx_v1
CHROMADB_COLLECTION_SAP=direc_docs_sap_v1

# Document Processing
MAX_FILE_SIZE_MB=100
UPLOAD_DIR=/tmp/clover_uploads

# Query Service
DEFAULT_SEARCH_LIMIT=10
ENABLE_RERANKING=true
RERANKER_MODEL=jina
```

### Gunicorn Configuration (gunicorn.conf.py)

Key settings:

```python
# Worker configuration
workers = multiprocessing.cpu_count() * 2 + 1  # Auto-calculated
worker_class = "uvicorn.workers.UvicornWorker"  # ASGI support
worker_connections = 1000  # Concurrent connections per worker
timeout = 300  # Extended timeout for document processing
max_requests = 1000  # Restart workers after N requests
max_requests_jitter = 50  # Prevent thundering herd

# Binding
bind = "127.0.0.1:7040"  # Internal only (70xx series)

# Logging
accesslog = "/var/log/clover/ingestion-service/access.log"
errorlog = "/var/log/clover/ingestion-service/error.log"
loglevel = "info"
```

### Nginx Configuration (nginx.conf)

Key settings:

```nginx
# Upstream
upstream clover_ingestion_service {
    server 127.0.0.1:7040 fail_timeout=10s max_fails=3;
    keepalive 32;
}

server {
    listen 127.0.0.1:8040;  # External port (80xx series)
    
    # Large file uploads
    client_max_body_size 100M;
    
    # Extended timeouts for document processing
    client_body_timeout 300s;
    proxy_read_timeout 300s;
    proxy_send_timeout 300s;
    
    location / {
        proxy_pass http://clover_ingestion_service;
        # ... proxy headers ...
    }
}
```

## Service Management

### Systemd Commands

```bash
# Start service
sudo systemctl start clover-ingestion-service

# Stop service
sudo systemctl stop clover-ingestion-service

# Restart service
sudo systemctl restart clover-ingestion-service

# Reload (graceful restart)
sudo systemctl reload clover-ingestion-service

# Check status
sudo systemctl status clover-ingestion-service

# Enable auto-start on boot
sudo systemctl enable clover-ingestion-service

# Disable auto-start
sudo systemctl disable clover-ingestion-service

# View logs
sudo journalctl -u clover-ingestion-service -f

# View recent logs
sudo journalctl -u clover-ingestion-service -n 100

# View logs since boot
sudo journalctl -u clover-ingestion-service -b
```

### Service Status Checks

```bash
# Check if service is running
systemctl is-active clover-ingestion-service

# Check if service is enabled
systemctl is-enabled clover-ingestion-service

# View service details
systemctl show clover-ingestion-service

# Test health endpoint
curl http://127.0.0.1:8040/health
```

## API Endpoints

### Health Check

```bash
GET http://127.0.0.1:8040/health
```

Response:
```json
{
  "status": "healthy",
  "timestamp": "2025-11-08T10:30:00Z",
  "version": "3.0.0",
  "dependencies": {
    "database": "connected",
    "redis": "connected",
    "chromadb": "connected"
  }
}
```

### Document Ingestion

```bash
POST http://127.0.0.1:8040/api/v1/ingest/document
Content-Type: multipart/form-data

file: <document-file>
metadata: {...}
```

### Query Service

```bash
POST http://127.0.0.1:8040/api/v1/query
Content-Type: application/json

{
  "query": "your search query",
  "limit": 10,
  "filters": {...}
}
```

### API Documentation

```bash
# OpenAPI/Swagger UI
http://127.0.0.1:8040/docs

# ReDoc
http://127.0.0.1:8040/redoc
```

## Monitoring & Troubleshooting

### Check Service Logs

```bash
# Real-time logs
sudo journalctl -u clover-ingestion-service -f

# Last 100 lines
sudo journalctl -u clover-ingestion-service -n 100

# Logs from specific time
sudo journalctl -u clover-ingestion-service --since "2025-11-08 10:00:00"

# Logs with priority (errors only)
sudo journalctl -u clover-ingestion-service -p err
```

### Check Nginx Logs

```bash
# Access logs
sudo tail -f /var/log/nginx/clover-ingestion-service-access.log

# Error logs
sudo tail -f /var/log/nginx/clover-ingestion-service-error.log
```

### Check Port Bindings

```bash
# Check if ports are in use
sudo ss -tulpn | grep -E '(7040|8040)'

# Expected output:
# tcp   LISTEN 0  2048  127.0.0.1:7040  0.0.0.0:*  users:(("gunicorn",pid=...))
# tcp   LISTEN 0  511   127.0.0.1:8040  0.0.0.0:*  users:(("nginx",pid=...))
```

### Test Database Connectivity

```bash
# PostgreSQL
psql -h 192.168.2.70 -p 5432 -U cloverdb_admin -d project_clover -c "SELECT 1;"

# Redis
redis-cli -h 192.168.2.70 -p 7030 ping

# ChromaDB
curl http://192.168.2.70:7000/api/v1/heartbeat
```

### Common Issues

#### Service won't start

```bash
# Check for configuration errors
sudo journalctl -u clover-ingestion-service -n 50

# Test Python app directly
cd /home/clover_admin/clover_app/backend/ingestion-query-service
source iqs_venv/bin/activate
python -c "from app.main import app; print('Import successful')"
```

#### Port already in use

```bash
# Find process using port
sudo lsof -i :7040
sudo lsof -i :8040

# Kill process if needed
sudo kill -9 <pid>
```

#### Permission errors

```bash
# Fix log directory permissions
sudo chown -R clover_admin:clover_admin /var/log/clover/ingestion-service
sudo chmod 755 /var/log/clover/ingestion-service

# Fix upload directory permissions
sudo chown -R clover_admin:clover_admin /tmp/clover_uploads
sudo chmod 755 /tmp/clover_uploads
```

#### High memory usage

```bash
# Check worker count
ps aux | grep gunicorn | grep ingestion-service

# Consider reducing workers in gunicorn.conf.py if memory constrained
# workers = 4  # Fixed number instead of auto-calculated
```

## Performance Tuning

### Worker Configuration

For document-heavy workloads:

```python
# gunicorn.conf.py
workers = 4  # Lower count for memory-intensive operations
timeout = 600  # Increase for very large documents
worker_connections = 500  # Lower if processing large files
```

For query-heavy workloads:

```python
# gunicorn.conf.py
workers = multiprocessing.cpu_count() * 2 + 1  # Higher count
timeout = 120  # Lower timeout
worker_connections = 1000  # Higher concurrency
```

### Nginx Tuning

```nginx
# For large document uploads
client_max_body_size 500M;  # Increase if needed
client_body_buffer_size 512k;

# For high concurrency
worker_connections 2048;
keepalive_timeout 30;
```

## Backup & Recovery

### Database Backup

```bash
# Backup ingestion metadata
pg_dump -h 192.168.2.70 -U cloverdb_admin -d project_clover \
  -t ingested_documents -t document_chunks \
  > ingestion_backup_$(date +%Y%m%d).sql
```

### Configuration Backup

```bash
# Backup all config files
tar -czf ingestion-service-config-$(date +%Y%m%d).tar.gz \
  /home/clover_admin/clover_app/backend/ingestion-query-service/.env \
  /home/clover_admin/clover_app/backend/ingestion-query-service/gunicorn.conf.py \
  /etc/nginx/sites-available/clover-ingestion-service \
  /etc/systemd/system/clover-ingestion-service.service
```

## Security Considerations

1. **API Access**: Currently localhost-only. For external access:
   - Change nginx `listen` to `0.0.0.0:8040` or specific IP
   - Configure firewall rules
   - Add authentication middleware

2. **File Upload Security**:
   - Validate file types before processing
   - Scan for malware if accepting untrusted uploads
   - Limit file sizes appropriately

3. **API Keys**: Store sensitive keys in `.env` only
   - Never commit `.env` to git
   - Use environment-specific keys
   - Rotate keys regularly

4. **HTTPS**: For production external access:
   - Obtain SSL certificate (Let's Encrypt)
   - Configure nginx SSL termination
   - Enforce HTTPS redirects

## Integration with Other Services

### Agent Orchestrator Integration

Update agent-orchestrator `.env`:

```bash
INGESTION_SERVICE_URL=http://localhost:8040
```

### Admin Console Integration

For admin panel document management:

```bash
# Admin Console .env
VITE_INGESTION_SERVICE_URL=http://127.0.0.1:8040
```

## Scaling Considerations

### Horizontal Scaling

To scale across multiple servers:

1. Deploy service on multiple machines
2. Use load balancer (HAProxy, AWS ALB, etc.)
3. Share ChromaDB and Redis across instances
4. Ensure database connection pooling

### Vertical Scaling

To optimize single-server performance:

1. Increase worker count based on CPU cores
2. Allocate more memory for document processing
3. Use SSD storage for temp file processing
4. Optimize PostgreSQL and ChromaDB performance

## Maintenance

### Regular Tasks

```bash
# Weekly: Check logs for errors
sudo journalctl -u clover-ingestion-service --since "7 days ago" -p err

# Monthly: Review and rotate logs
sudo journalctl --vacuum-time=30d

# As needed: Update dependencies
source iqs_venv/bin/activate
pip install --upgrade -r requirements.txt
sudo systemctl restart clover-ingestion-service
```

### Updates and Rollback

```bash
# Before update: Stop service
sudo systemctl stop clover-ingestion-service

# Apply updates
git pull
source iqs_venv/bin/activate
pip install -r requirements.txt

# Restart service
sudo systemctl start clover-ingestion-service

# If issues: Rollback code
git checkout <previous-commit>
pip install -r requirements.txt
sudo systemctl restart clover-ingestion-service
```

## Support & Resources

- **Documentation**: `/home/clover_admin/clover_app/backend/ingestion-query-service/README.md`
- **Architecture**: `/home/clover_admin/clover_app/backend/ingestion-query-service/ARCHITECTURE.md`
- **Logs**: `/var/log/clover/ingestion-service/`
- **Service File**: `/etc/systemd/system/clover-ingestion-service.service`
- **Nginx Config**: `/etc/nginx/sites-available/clover-ingestion-service`

---

**Deployment Date**: 2025-11-08  
**Service Version**: 3.0.0  
**Port Configuration**: Internal 7040, External 8040
