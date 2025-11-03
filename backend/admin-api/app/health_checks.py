"""
Health check utilities for external services
"""
import asyncio
from datetime import datetime
from typing import Optional
import logging

logger = logging.getLogger(__name__)


async def check_redis_health(host: str, port: int, password: Optional[str] = None) -> dict:
    """
    Check Redis health using redis-py.
    
    Args:
        host: Redis host
        port: Redis port
        password: Redis password (optional)
        
    Returns:
        dict with status, latency, and message
    """
    try:
        import redis.asyncio as aioredis
        
        start_time = datetime.utcnow()
        
        # Create Redis client
        redis_client = aioredis.Redis(
            host=host,
            port=port,
            password=password,
            decode_responses=True,
            socket_timeout=5,
            socket_connect_timeout=5
        )
        
        try:
            # Ping Redis
            await redis_client.ping()
            latency = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            # Get info
            info = await redis_client.info()
            
            # Get memory usage
            used_memory_human = info.get('used_memory_human', 'Unknown')
            connected_clients = info.get('connected_clients', 0)
            uptime_in_seconds = info.get('uptime_in_seconds', 0)
            
            return {
                "status": "UP",
                "latency_ms": round(latency, 2),
                "message": f"Redis is healthy | Clients: {connected_clients} | Memory: {used_memory_human}",
                "details": {
                    "connected_clients": connected_clients,
                    "used_memory": used_memory_human,
                    "uptime_seconds": uptime_in_seconds,
                    "version": info.get('redis_version', 'Unknown')
                }
            }
            
        finally:
            await redis_client.close()
            
    except ImportError:
        return {
            "status": "DOWN",
            "latency_ms": None,
            "message": "Redis client not installed (pip install redis)",
            "details": None
        }
    except Exception as e:
        logger.error(f"Redis health check failed: {e}")
        return {
            "status": "DOWN",
            "latency_ms": None,
            "message": f"Redis connection failed: {str(e)}",
            "details": None
        }


async def check_postgresql_health(database_url: str) -> dict:
    """
    Check PostgreSQL health using SQLAlchemy.
    
    Args:
        database_url: PostgreSQL connection URL
        
    Returns:
        dict with status, latency, and message
    """
    try:
        from sqlalchemy import create_engine, text
        from sqlalchemy.pool import NullPool
        
        start_time = datetime.utcnow()
        
        # Create engine with no pooling for health check
        engine = create_engine(database_url, poolclass=NullPool)
        
        try:
            # Test connection
            with engine.connect() as conn:
                # Execute simple query
                result = conn.execute(text("SELECT version()"))
                version = result.scalar()
                
                # Get database size
                size_result = conn.execute(text(
                    "SELECT pg_size_pretty(pg_database_size(current_database()))"
                ))
                db_size = size_result.scalar()
                
                # Get connection count
                conn_result = conn.execute(text(
                    "SELECT count(*) FROM pg_stat_activity WHERE datname = current_database()"
                ))
                connections = conn_result.scalar()
                
                latency = (datetime.utcnow() - start_time).total_seconds() * 1000
                
                return {
                    "status": "UP",
                    "latency_ms": round(latency, 2),
                    "message": f"PostgreSQL is healthy | Connections: {connections} | Size: {db_size}",
                    "details": {
                        "version": version,
                        "database_size": db_size,
                        "active_connections": connections
                    }
                }
                
        finally:
            engine.dispose()
            
    except Exception as e:
        logger.error(f"PostgreSQL health check failed: {e}")
        return {
            "status": "DOWN",
            "latency_ms": None,
            "message": f"PostgreSQL connection failed: {str(e)}",
            "details": None
        }
