# Project Clover - Port Management Scripts

This document describes the port management and verification scripts for Project Clover backend services.

## Port Configuration Standard

All Project Clover backend services follow this port numbering scheme:

| Service            | Gunicorn (Internal) | Nginx (External) | Access Level             |
|--------------------|---------------------|------------------|--------------------------|
| Admin API          | 127.0.0.1:7010      | 127.0.0.1:8010   | Internal only            |
| Agent Orchestrator | 127.0.0.1:7020      | 0.0.0.0:8020     | External (Lark webhooks) |
| Ingestion Service  | 127.0.0.1:7040      | 127.0.0.1:8040   | Internal only            |

**Port Series:**
- **70xx**: Internal Gunicorn bindings (127.0.0.1 only - not accessible from outside)
- **80xx**: External Nginx proxies (network accessible based on listen directive)

## Available Scripts

### 1. quick_port_check.sh (No sudo required)

Quick diagnostic script to check if all services are running on correct ports.

**Usage:**
```bash
./quick_port_check.sh
```

**Features:**
- No sudo required
- Checks Gunicorn ports (7010, 7020, 7040)
- Checks Nginx ports (8010, 8020, 8040)
- Checks systemd service status
- Color-coded output for easy reading

**Output Example:**
```
================================
Project Clover - Port Status
================================

Gunicorn (Internal - 70xx series):
-----------------------------------
  ✓ Port 7010 is in use
  ✓ Port 7020 is in use
  ✓ Port 7040 is in use

Nginx (External - 80xx series):
-----------------------------------
  ✓ Port 8010 is in use
  ✓ Port 8020 is in use
  ✗ Port 8040 is NOT in use
```

### 2. fix_service_ports.sh (Requires sudo)

Automated fix script that configures and restarts services to use correct ports.

**Usage:**
```bash
sudo ./fix_service_ports.sh
```

**What it does:**
1. Tests Nginx configuration validity
2. Reloads Nginx to apply any configuration changes
3. Restarts systemd services if ports are incorrect
4. Verifies all ports after changes
5. Provides detailed status report

**Features:**
- Interactive confirmation before making changes
- Validates Nginx config before reloading
- Restarts only services that need it
- Final verification of all ports
- Color-coded status output

**Safety:**
- Tests Nginx config before reload (prevents breaking Nginx)
- Asks for confirmation before making changes
- Only restarts services that need fixing
- Provides rollback instructions if issues occur

### 3. verify_and_redeploy_services.sh (Comprehensive - Requires sudo)

Full verification and redeployment script with detailed checks.

**Usage:**
```bash
sudo ./verify_and_redeploy_services.sh
```

**Features:**
- Comprehensive port verification
- Service status checks
- Nginx configuration validation
- Symlink verification
- Process identification
- Interactive redeployment
- Post-deployment verification

**Use this when:**
- Setting up services for the first time
- Troubleshooting complex port issues
- Performing full system verification
- Need detailed diagnostic information

## Common Scenarios

### Scenario 1: Quick Health Check

Just want to see if everything is running correctly:

```bash
./quick_port_check.sh
```

If all green checkmarks, you're good!

### Scenario 2: Fix Port Issues

Port check shows issues, need to fix:

```bash
sudo ./fix_service_ports.sh
```

Script will:
1. Show you what's wrong
2. Ask for confirmation
3. Fix the issues
4. Verify the fixes worked

### Scenario 3: Service Not Starting

Service won't start or ports are wrong:

1. Check current status:
   ```bash
   ./quick_port_check.sh
   ```

2. Try automated fix:
   ```bash
   sudo ./fix_service_ports.sh
   ```

3. If still failing, check logs:
   ```bash
   sudo journalctl -u clover-admin-api -n 50
   sudo journalctl -u clover-agent-orchestrator -n 50
   sudo journalctl -u clover-ingestion-service -n 50
   ```

### Scenario 4: After Configuration Changes

Made changes to service configs, need to redeploy:

```bash
sudo ./verify_and_redeploy_services.sh
```

This gives you a full report and allows selective restart.

## Manual Service Management

If you need to manually manage services:

**Check service status:**
```bash
systemctl status clover-admin-api
systemctl status clover-agent-orchestrator
systemctl status clover-ingestion-service
```

**Restart individual service:**
```bash
sudo systemctl restart clover-admin-api
sudo systemctl restart clover-agent-orchestrator
sudo systemctl restart clover-ingestion-service
```

**Reload Nginx:**
```bash
sudo nginx -t  # Test config first
sudo systemctl reload nginx
```

**Check what's using a port:**
```bash
sudo lsof -i :8020  # Replace with port number
ss -tuln | grep :8020
```

## Troubleshooting

### Port already in use by wrong process

```bash
# Find what's using the port
sudo lsof -i :8020

# If it's the wrong process, kill it
sudo kill <PID>

# Then restart the service
sudo systemctl restart clover-agent-orchestrator
```

### Nginx won't reload

```bash
# Test configuration
sudo nginx -t

# Check for syntax errors
# Fix any issues in /etc/nginx/sites-available/

# Then reload
sudo systemctl reload nginx
```

### Service starts but port not listening

Check the configuration files:
- `/home/clover_admin/clover_app/backend/admin-api/app/config.py`
- `/home/clover_admin/clover_app/backend/agent-orchestrator/app/config.py`
- `/home/clover_admin/clover_app/backend/ingestion-query-service/app/config.py`

Ensure PORT values match:
- Admin API: PORT = 7010
- Agent Orchestrator: PORT = 7020
- Ingestion Service: PORT = 7040

### Nginx config not found

Check if symlinks exist:
```bash
ls -la /etc/nginx/sites-enabled/clover-*
```

Create if missing:
```bash
sudo ln -sf /etc/nginx/sites-available/clover-admin-api /etc/nginx/sites-enabled/
sudo ln -sf /etc/nginx/sites-available/clover-agent-orchestrator /etc/nginx/sites-enabled/
sudo ln -sf /etc/nginx/sites-available/clover-ingestion-service /etc/nginx/sites-enabled/
```

## File Locations

**Service Configuration:**
- Admin API: `/home/clover_admin/clover_app/backend/admin-api/`
- Agent Orchestrator: `/home/clover_admin/clover_app/backend/agent-orchestrator/`
- Ingestion Service: `/home/clover_admin/clover_app/backend/ingestion-query-service/`

**Nginx Configurations:**
- `/etc/nginx/sites-available/clover-admin-api`
- `/etc/nginx/sites-available/clover-agent-orchestrator`
- `/etc/nginx/sites-available/clover-ingestion-service`

**Systemd Services:**
- `/etc/systemd/system/clover-admin-api.service`
- `/etc/systemd/system/clover-agent-orchestrator.service`
- `/etc/systemd/system/clover-ingestion-service.service`

**Gunicorn Configurations:**
- `backend/admin-api/gunicorn.conf.py`
- `backend/agent-orchestrator/gunicorn.conf.py`
- `backend/ingestion-query-service/gunicorn.conf.py`

## Best Practices

1. **Always run quick_port_check.sh first** to diagnose issues
2. **Use fix_service_ports.sh for automated fixes** rather than manual intervention
3. **Check logs after any service restart** to ensure clean startup
4. **Test Nginx config** before reloading: `sudo nginx -t`
5. **Use systemd for service management** (don't kill processes manually)
6. **Keep port series consistent** - 70xx for internal, 80xx for external

## Integration with CI/CD

These scripts can be integrated into deployment pipelines:

```bash
# In deployment script
./quick_port_check.sh || {
    echo "Port issues detected, attempting fix..."
    sudo ./fix_service_ports.sh
}
```

## Monitoring

For production monitoring, check these ports regularly:

```bash
# Add to monitoring script
ss -tuln | grep -E ":(7010|7020|7040|8010|8020|8040)" | wc -l
# Should return 6 if all services are running
```

## Support

For issues not resolved by these scripts:

1. Check service logs: `journalctl -u <service-name> -n 100`
2. Check Nginx error log: `/var/log/nginx/clover-*-error.log`
3. Verify configuration files match this documentation
4. Contact R&D Department: Jomar Talambayan

---

**Version:** 1.0.0
**Last Updated:** 2025-11-08
**Author:** Jomar Talambayan | R&D Department
