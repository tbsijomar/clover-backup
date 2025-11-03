#!/usr/bin/env python3
"""
Startup script for Ingestion Service
"""
import sys
import subprocess
import time
import logging
import os
from app.config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def check_redis():      
    """Check if Redis is running"""
    try:
        cmd = [
            "redis-cli",
            "-h", settings.REDIS_HOST,
            "-p", str(settings.REDIS_PORT)
        ]
        if settings.REDIS_PASSWORD:
            cmd.extend(["-a", settings.REDIS_PASSWORD])
        cmd.append("ping")

        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=5
        )

        if result.returncode != 0:
            print(f"Redis CLI exited with code {result.returncode}")
            logger.error(f"Redis CLI error: {result.stderr.strip()}")
            return False

        print(result.stdout.strip())

        return result.stdout.strip() == "PONG"
    except Exception as e:
        logger.error(f"Redis check failed: {e}")
        return False


def check_chromadb():
    """Check if ChromaDB is accessible"""
    try:
        import requests
        
        url = f"{settings.CHROMADB_URL}/api/v2/heartbeat"
        
        response = requests.get(
            url,
            timeout=5
        )
        
        if response.ok:
            logger.info(f"ChromaDB reachable: {url} ({response.status_code})")
            return True
    except Exception as e:
        logger.error(f"ChromaDB check failed: {e}")
        return False


def start_celery():
    """Start Celery worker process"""
    try:
        logger.info("Starting Celery worker...")
        env = os.environ.copy()
        env["CELERY_BROKER_URL"] = f"redis://:{settings.REDIS_PASSWORD}@{settings.REDIS_HOST}:{settings.REDIS_PORT}/0"
        env["CELERY_RESULT_BACKEND"] = env["CELERY_BROKER_URL"]

        process = subprocess.Popen(
            ["celery", "-A", "app.tasks", "worker", "--loglevel=info"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            env=env
        )

        logger.info(f"Celery worker started (PID {process.pid})")
        return process

    except Exception as e:
        logger.error(f"Failed to start Celery worker: {e}")
        return None


def start_fastapi():
    """Start FastAPI server"""
    logger.info("Starting FastAPI server...")
    return subprocess.Popen(
        [
            "uvicorn",
            "app.main:app",
            "--host", "0.0.0.0",
            "--port", "7020",
            "--reload"
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )


def main():
    """Main startup routine"""
    logger.info("=== Starting Project Clover Ingestion Service ===")
    
    # Check dependencies
    logger.info("Checking dependencies...")
    
    if not check_redis():
        logger.error("❌ Redis is not running. Please start Redis first.")
        sys.exit(1)
    logger.info("✅ Redis is running")
    
    if not check_chromadb():
        logger.warning("⚠️  ChromaDB is not accessible. Some features may not work.")
    else:
        logger.info("✅ ChromaDB is accessible")
    
    # Start services
    celery_process = start_celery()
    time.sleep(2)  # Give Celery time to start
    
    fastapi_process = start_fastapi()
    
    logger.info("✅ All services started")
    logger.info("FastAPI docs available at: http://localhost:7020/api/v1/docs")
    
    try:
        # Keep running
        celery_process.wait()
    except KeyboardInterrupt:
        logger.info("\nShutting down...")
        celery_process.terminate()
        fastapi_process.terminate()
        logger.info("Services stopped")


if __name__ == "__main__":
    main()
