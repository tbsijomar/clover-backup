# Celery Worker Service Setup

This guide explains how to set up the Celery worker as a persistent systemd service for document ingestion.

## Prerequisites

- Redis server running and accessible
- ChromaDB server running and accessible
- Python virtual environment activated (`iqs_venv`)
- All dependencies installed from `requirements.txt`

## Quick Start

### 1. Install the Service

```bash
cd /home/clover_admin/clover_app/backend/ingestion-query-service
./manage_celery_service.sh install
```

This will:
- Create necessary directories (`/var/run/clover`, log directories)
- Copy the service file to `/etc/systemd/system/`
- Enable the service to start on boot
- Reload systemd daemon

### 2. Start the Service

```bash
./manage_celery_service.sh start
```

Or using systemctl directly:
```bash
sudo systemctl start clover-celery-worker
```

### 3. Check Status

```bash
./manage_celery_service.sh status
```

Or:
```bash
sudo systemctl status clover-celery-worker
```

### 4. View Logs

**Recent logs:**
```bash
./manage_celery_service.sh logs
```

**Follow logs in real-time:**
```bash
./manage_celery_service.sh follow
```

**View from log file:**
```bash
tail -f /home/clover_admin/clover_app/logs/backend/ingestion-query-service/celery_worker.log
```

## Service Management

### Start Service
```bash
./manage_celery_service.sh start
# or
sudo systemctl start clover-celery-worker
```

### Stop Service
```bash
./manage_celery_service.sh stop
# or
sudo systemctl stop clover-celery-worker
```

### Restart Service
```bash
./manage_celery_service.sh restart
# or
sudo systemctl restart clover-celery-worker
```

### Enable Auto-start on Boot
```bash
sudo systemctl enable clover-celery-worker
```

### Disable Auto-start
```bash
sudo systemctl disable clover-celery-worker
```

### Uninstall Service
```bash
./manage_celery_service.sh uninstall
```

## Service Configuration

The service is configured with the following settings:

- **Concurrency:** 4 workers (adjust based on CPU cores)
- **Log Level:** INFO
- **Log File:** `/home/clover_admin/clover_app/logs/backend/ingestion-query-service/celery_worker.log`
- **PID File:** `/var/run/clover/celery_worker.pid`
- **Restart Policy:** Always restart on failure
- **Dependencies:** Redis, ChromaDB

## Adjusting Worker Settings

To modify worker settings, edit the service file:

```bash
sudo nano /etc/systemd/system/clover-celery-worker.service
```

Key settings to adjust:

**Concurrency (number of workers):**
```
--concurrency=4
```
Recommended: Number of CPU cores or CPU cores - 1

**Log Level:**
```
--loglevel=INFO
```
Options: DEBUG, INFO, WARNING, ERROR, CRITICAL

After making changes:
```bash
sudo systemctl daemon-reload
sudo systemctl restart clover-celery-worker
```

## Troubleshooting

### Service won't start

1. **Check Redis connection:**
   ```bash
   redis-cli -h 127.0.0.1 -p 7030 ping
   ```

2. **Check ChromaDB connection:**
   ```bash
   curl http://localhost:8001/api/v1/heartbeat
   ```

3. **Check environment file:**
   ```bash
   cat .env | grep -E "REDIS|CHROMA"
   ```

4. **View detailed logs:**
   ```bash
   sudo journalctl -u clover-celery-worker -n 100 --no-pager
   ```

### Service crashes frequently

1. **Check memory usage:**
   ```bash
   free -h
   ```

2. **Reduce concurrency:**
   Edit service file and set `--concurrency=2` or `--concurrency=1`

3. **Check for errors in logs:**
   ```bash
   tail -100 /home/clover_admin/clover_app/logs/backend/ingestion-query-service/celery_worker.log
   ```

### Tasks not being processed

1. **Verify worker is running:**
   ```bash
   ps aux | grep celery
   ```

2. **Check Redis queue:**
   ```bash
   redis-cli -h 127.0.0.1 -p 7030
   > KEYS celery*
   > LLEN celery
   ```

3. **Restart the worker:**
   ```bash
   ./manage_celery_service.sh restart
   ```

## Manual Testing

To test Celery worker manually (without systemd):

```bash
cd /home/clover_admin/clover_app/backend/ingestion-query-service
source iqs_venv/bin/activate
celery -A app.tasks.celery_app worker --loglevel=INFO --concurrency=4
```

Press `Ctrl+C` to stop.

## Performance Tuning

### For high-volume ingestion:

1. **Increase concurrency:**
   ```
   --concurrency=8
   ```

2. **Enable autoscaling:**
   ```
   --autoscale=10,3
   ```
   (Max 10 workers, min 3 workers)

3. **Adjust prefetch multiplier:**
   Add to service file:
   ```
   --prefetch-multiplier=4
   ```

### For low-memory systems:

1. **Reduce concurrency:**
   ```
   --concurrency=1
   ```

2. **Enable worker max tasks per child:**
   Add to service file:
   ```
   --max-tasks-per-child=100
   ```
   (Restart worker after 100 tasks to free memory)

## Monitoring

### Check worker health:

```bash
# Via systemctl
sudo systemctl is-active clover-celery-worker

# Via ps
ps aux | grep "celery.*worker"

# Via Celery inspect
celery -A app.tasks.celery_app inspect active
```

### Monitor task queue:

```bash
celery -A app.tasks.celery_app inspect stats
```

### Monitor in real-time with Flower (optional):

```bash
pip install flower
celery -A app.tasks.celery_app flower --port=5555
```

Access at: http://localhost:5555

## Integration with Other Services

The Celery worker service is designed to work alongside:

- **clover-ingestion-service** - FastAPI service for job submission
- **clover-agent-orchestrator** - Main agent service
- **Redis** - Message broker and result backend
- **ChromaDB** - Vector database for embeddings

Ensure all services are running for full functionality.

## Logs Location

- **Service logs (journalctl):** `sudo journalctl -u clover-celery-worker`
- **Worker logs (file):** `/home/clover_admin/clover_app/logs/backend/ingestion-query-service/celery_worker.log`
- **Application logs:** `/home/clover_admin/clover_app/logs/backend/ingestion-query-service/`

## Security Considerations

The service runs with:
- **User:** clover_admin
- **Group:** clover_admin
- **NoNewPrivileges:** Enabled (prevents privilege escalation)
- **Resource Limits:** Set to prevent runaway processes

## Updates and Maintenance

After updating code or dependencies:

```bash
# 1. Stop the worker
./manage_celery_service.sh stop

# 2. Update code (git pull, etc.)
# 3. Update dependencies if needed
source iqs_venv/bin/activate
pip install -r requirements.txt

# 4. Restart the worker
./manage_celery_service.sh restart

# 5. Verify it's running
./manage_celery_service.sh status
```

## Backup and Recovery

The Celery worker is stateless. State is stored in:
- **Redis** - Task queue and results
- **PostgreSQL** - Job metadata and status
- **ChromaDB** - Ingested documents and embeddings

Ensure these services are backed up regularly.
