# Start Celery Worker for Ingestion Service
# This script starts the Celery worker to process document ingestion tasks

Write-Host "Starting Celery Worker for Ingestion Service..." -ForegroundColor Green
Write-Host "Worker will process tasks from Redis queue" -ForegroundColor Cyan
Write-Host ""

# Activate virtual environment if it exists
if (Test-Path ".\venv\Scripts\Activate.ps1") {
    Write-Host "Activating virtual environment..." -ForegroundColor Yellow
    & .\venv\Scripts\Activate.ps1
}

# Set environment variables for Huggingface (if needed)
$env:HF_HUB_DISABLE_SYMLINKS = "1"

# Start Celery worker
Write-Host "Starting Celery worker..." -ForegroundColor Yellow
Write-Host "Press Ctrl+C to stop the worker" -ForegroundColor Gray
Write-Host ""

celery -A app.tasks.celery_app worker --loglevel=INFO --pool=solo --concurrency=1

# Note: Using --pool=solo for Windows compatibility
# For production on Linux, use: celery -A app.tasks.celery_app worker --loglevel=INFO --concurrency=4
