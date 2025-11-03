# PowerShell script to start Ingestion Service
# Project Clover - Ingestion Service Startup

Write-Host "=== Starting Project Clover Ingestion Service ===" -ForegroundColor Cyan

# Check if Redis is running
Write-Host "`nChecking dependencies..." -ForegroundColor Yellow

$redisRunning = $false
try {
    $redisCheck = redis-cli ping 2>&1
    if ($redisCheck -eq "PONG") {
        $redisRunning = $true
        Write-Host "[OK] Redis is running" -ForegroundColor Green
    }
} catch {
    Write-Host "[ERROR] Redis is not running. Please start Redis first." -ForegroundColor Red
    Write-Host "You can download Redis for Windows from: https://github.com/microsoftarchive/redis/releases" -ForegroundColor Yellow
    exit 1
}

# Check if ChromaDB is accessible
$chromadbRunning = $false
try {
    $chromadbUrl = "http://192.168.2.70:7000/api/v1/heartbeat"
    $response = Invoke-WebRequest -Uri $chromadbUrl -TimeoutSec 5 -UseBasicParsing
    if ($response.StatusCode -eq 200) {
        $chromadbRunning = $true
        Write-Host "[OK] ChromaDB is accessible" -ForegroundColor Green
    }
} catch {
    Write-Host "[WARNING] ChromaDB is not accessible. Some features may not work." -ForegroundColor Yellow
}

# Check if virtual environment exists
if (Test-Path "venv\Scripts\Activate.ps1") {
    Write-Host "`nActivating virtual environment..." -ForegroundColor Yellow
    & "venv\Scripts\Activate.ps1"
} else {
    Write-Host "[INFO] No virtual environment found. Using system Python." -ForegroundColor Yellow
}

# Start Celery worker in background
Write-Host "`nStarting Celery worker..." -ForegroundColor Yellow
$celeryJob = Start-Job -ScriptBlock {
    celery -A app.tasks worker --loglevel=info --pool=solo
}
Write-Host "[OK] Celery worker started (Job ID: $($celeryJob.Id))" -ForegroundColor Green

Start-Sleep -Seconds 2

# Start FastAPI server
Write-Host "`nStarting FastAPI server..." -ForegroundColor Yellow
Write-Host "API Documentation: http://localhost:8001/api/v1/docs" -ForegroundColor Cyan
Write-Host "`nPress Ctrl+C to stop all services..." -ForegroundColor Yellow
Write-Host ""

try {
    uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload
} finally {
    # Cleanup: Stop Celery worker
    Write-Host "`nStopping Celery worker..." -ForegroundColor Yellow
    Stop-Job -Job $celeryJob
    Remove-Job -Job $celeryJob
    Write-Host "[OK] Services stopped" -ForegroundColor Green
}
