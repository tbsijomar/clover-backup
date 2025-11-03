"""
Dashboard and service health monitoring routes
"""
from fastapi import APIRouter, Depends, HTTPException, status, Header
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from sqlalchemy import func, and_
from typing import List, Dict, Optional
import httpx
import asyncio
import logging

from app.database import get_db
from app.models import User, Conversation, TestRun, DocumentIngestJob, UserStatus
from app.schemas import (
    DashboardResponse, SystemOverview, ServiceHealth, ServiceStatusEnum
)
from app.dependencies import get_current_admin_user
from app.config import settings
from app.health_checks import check_redis_health, check_postgresql_health

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])

async def check_service_health(
    service_name: str,
    url: str,
    health_endpoint: str = "/health",
    headers: Optional[Dict[str, str]] = None
) -> ServiceHealth:
    """
    Check health of an external service.
    
    Args:
        service_name: Name of the service
        url: Base URL of the service
        health_endpoint: Health check endpoint path
        
    Returns:
        ServiceHealth object with status and metrics
    """
    try:
        async with httpx.AsyncClient(timeout=settings.HEALTH_CHECK_TIMEOUT) as client:
            start_time = datetime.utcnow()
            response = await client.get(f"{url}{health_endpoint}", headers=headers)
            latency = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            if response.status_code == 200:
                data = response.json()
                
                logger.info(f"{service_name} health check data: {data}")
                
                return ServiceHealth(
                    name=service_name,
                    status=ServiceStatusEnum.UP,
                    last_heartbeat=datetime.utcnow(),
                    latency_p50_ms=latency,
                    latency_p95_ms=data.get("latency_p95_ms"),
                    latency_p99_ms=data.get("latency_p99_ms"),
                    error_rate=data.get("error_rate", 0.0),
                    message="Service is healthy"
                )
            else:
                
                logger.info(f"{service_name} health check failed with status {response.status_code}")
                
                return ServiceHealth(
                    name=service_name,
                    status=ServiceStatusEnum.DEGRADED,
                    last_heartbeat=datetime.utcnow(),
                    latency_p50_ms=latency,
                    message=f"Service returned status {response.status_code}"
                )
                
    except httpx.ConnectError:
        return ServiceHealth(
            name=service_name,
            status=ServiceStatusEnum.DOWN,
            message="Cannot connect to service"
        )
    except httpx.TimeoutException:
        return ServiceHealth(
            name=service_name,
            status=ServiceStatusEnum.DEGRADED,
            message="Service health check timed out"
        )
    except Exception as e:
        return ServiceHealth(
            name=service_name,
            status=ServiceStatusEnum.DOWN,
            message=f"Health check failed: {str(e)}"
        )


async def get_system_metrics(db: Session) -> SystemOverview:
    """
    Calculate system-wide metrics for dashboard overview.
    
    Args:
        db: Database session
        
    Returns:
        SystemOverview with key metrics
    """
    now = datetime.utcnow()
    last_24h = now - timedelta(hours=24)
    
    # Active users in last 24 hours
    active_users_24h = db.query(func.count(func.distinct(User.id))).filter(
        and_(
            User.last_login >= last_24h,
            User.status == UserStatus.ACTIVE
        )
    ).scalar() or 0
    
    # Total conversations in last 24 hours
    total_queries_24h = db.query(func.count(Conversation.id)).filter(
        Conversation.created_at >= last_24h
    ).scalar() or 0
    
    # Average response time (mock - would need to track in practice)
    # This would ideally come from application metrics/telemetry
    avg_response_time_ms = 850.0  # Placeholder
    
    # Total counts
    total_conversations = db.query(func.count(Conversation.id)).scalar() or 0
    total_test_runs = db.query(func.count(TestRun.id)).scalar() or 0
    total_documents = db.query(func.count(DocumentIngestJob.id)).filter(
        DocumentIngestJob.status == "completed"
    ).scalar() or 0
    
    return SystemOverview(
        active_users_24h=active_users_24h,
        total_queries_24h=total_queries_24h,
        avg_response_time_ms=avg_response_time_ms,
        total_conversations=total_conversations,
        total_test_runs=total_test_runs,
        total_documents=total_documents
    )


@router.get("", response_model=DashboardResponse)
async def get_dashboard(
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db),
    authorization: str = Header(None)
):
    """
    Get dashboard overview with system metrics and service health.
    
    Requires admin role.
    """
    # Get system metrics
    system_overview = await get_system_metrics(db)
    
    # Check health of all services in parallel
    auth_headers = {"Authorization": authorization} if authorization else None

    service_checks = [
        check_service_health(
            "Ingestion Service",
            settings.INGESTION_SERVICE_URL,
            "/api/v1/health",
            headers=auth_headers
        ),
        check_service_health(
            "ChromaDB",
            settings.CHROMADB_URL,
            "/api/v2/heartbeat"
        )
    ]
    
    # Add optional services
    if settings.OCR_SERVICE_URL:
        service_checks.append(
            check_service_health(
                "OCR Service",
                settings.OCR_SERVICE_URL,
                headers=auth_headers
            )
        )
    
    # Execute HTTP health checks in parallel
    http_services = await asyncio.gather(*service_checks)
    
    # Check Redis
    redis_result = await check_redis_health(
        host=settings.DATABASE_HOST,  # Assuming Redis is on same host
        port=7030,
        password=settings.REDIS_PASSWORD  # Update if Redis has password
    )
    
    redis_service = ServiceHealth(
        name="Redis",
        status=ServiceStatusEnum(redis_result["status"]),
        last_heartbeat=datetime.utcnow() if redis_result["status"] == "UP" else None,
        latency_p50_ms=redis_result.get("latency_ms"),
        message=redis_result["message"]
    )
    
    # Check PostgreSQL
    postgres_result = await check_postgresql_health(settings.DATABASE_URL)
    
    postgres_service = ServiceHealth(
        name="PostgreSQL",
        status=ServiceStatusEnum(postgres_result["status"]),
        last_heartbeat=datetime.utcnow() if postgres_result["status"] == "UP" else None,
        latency_p50_ms=postgres_result.get("latency_ms"),
        message=postgres_result["message"]
    )
    
    # Combine all services
    all_services = [redis_service, postgres_service] + list(http_services)
    
    return DashboardResponse(
        system_overview=system_overview,
        services=all_services,
        timestamp=datetime.utcnow()
    )


@router.get("/services", response_model=List[ServiceHealth])
async def get_services_status(
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db),
    authorization: str = Header(None)
):
    """
    Get detailed status for all services.
    
    Requires admin role.
    """
    # Check all HTTP services
    auth_headers = {"Authorization": authorization} if authorization else None

    service_checks = [
        check_service_health(
            "Ingestion Service",
            settings.INGESTION_SERVICE_URL,
            "/api/v1/health",
            headers=auth_headers
        ),
        check_service_health(
            "ChromaDB",
            settings.CHROMADB_URL,
            "/api/v1/heartbeat"
        )
    ]
    
    if settings.OCR_SERVICE_URL:
        service_checks.append(
            check_service_health(
                "OCR Service",
                settings.OCR_SERVICE_URL,
                headers=auth_headers
            )
        )
    
    http_services = await asyncio.gather(*service_checks)
    
    # Check Redis
    redis_result = await check_redis_health(
        host=settings.DATABASE_HOST,
        port=6379,
        password=None
    )
    
    redis_service = ServiceHealth(
        name="Redis",
        status=ServiceStatusEnum(redis_result["status"]),
        last_heartbeat=datetime.utcnow() if redis_result["status"] == "UP" else None,
        latency_p50_ms=redis_result.get("latency_ms"),
        message=redis_result["message"]
    )
    
    # Check PostgreSQL
    postgres_result = await check_postgresql_health(settings.DATABASE_URL)
    
    postgres_service = ServiceHealth(
        name="PostgreSQL",
        status=ServiceStatusEnum(postgres_result["status"]),
        last_heartbeat=datetime.utcnow() if postgres_result["status"] == "UP" else None,
        latency_p50_ms=postgres_result.get("latency_ms"),
        message=postgres_result["message"]
    )
    
    # Combine all services
    all_services = [redis_service, postgres_service] + list(http_services)
    
    return all_services


@router.get("/services/redis", response_model=ServiceHealth)
async def check_redis_service(
    current_admin: User = Depends(get_current_admin_user)
):
    """
    Check Redis service health (manual refresh).
    
    Requires admin role.
    """
    result = await check_redis_health(
        host=settings.DATABASE_HOST,
        port=6379,
        password=None
    )
    
    return ServiceHealth(
        name="Redis",
        status=ServiceStatusEnum(result["status"]),
        last_heartbeat=datetime.utcnow() if result["status"] == "UP" else None,
        latency_p50_ms=result.get("latency_ms"),
        message=result["message"]
    )


@router.get("/services/postgresql", response_model=ServiceHealth)
async def check_postgresql_service(
    current_admin: User = Depends(get_current_admin_user)
):
    """
    Check PostgreSQL service health (manual refresh).
    
    Requires admin role.
    """
    result = await check_postgresql_health(settings.DATABASE_URL)
    
    return ServiceHealth(
        name="PostgreSQL",
        status=ServiceStatusEnum(result["status"]),
        last_heartbeat=datetime.utcnow() if result["status"] == "UP" else None,
        latency_p50_ms=result.get("latency_ms"),
        message=result["message"]
    )


@router.get("/services/chromadb", response_model=ServiceHealth)
async def check_chromadb_service(
    current_admin: User = Depends(get_current_admin_user)
):
    """
    Check ChromaDB service health (manual refresh).
    
    Requires admin role.
    """
    return await check_service_health(
        "ChromaDB",
        settings.CHROMADB_URL,
        "/api/v1/heartbeat"
    )


@router.get("/services/ingestion", response_model=ServiceHealth)
async def check_ingestion_service(
    current_admin: User = Depends(get_current_admin_user),
    authorization: str = Header(None)
):
    """
    Check Ingestion Service health (manual refresh).
    
    Requires admin role.
    """
    auth_headers = {"Authorization": authorization} if authorization else None

    return await check_service_health(
        "Ingestion Service",
        settings.INGESTION_SERVICE_URL,
        "/api/v1/health",
        headers=auth_headers
    )


@router.get("/metrics/users")
async def get_user_metrics(
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """
    Get detailed user metrics.
    
    Requires admin role.
    """
    now = datetime.utcnow()
    
    # Users by status
    users_by_status = db.query(
        User.status,
        func.count(User.id).label("count")
    ).group_by(User.status).all()
    
    # Users by role
    users_by_role = db.query(
        User.role,
        func.count(User.id).label("count")
    ).group_by(User.role).all()
    
    # New users last 7 days
    last_7_days = now - timedelta(days=7)
    new_users_7d = db.query(func.count(User.id)).filter(
        User.created_at >= last_7_days
    ).scalar()
    
    # Active users last 7 days
    active_users_7d = db.query(func.count(User.id)).filter(
        User.last_login >= last_7_days
    ).scalar()
    
    return {
        "users_by_status": [
            {"status": status.value, "count": count}
            for status, count in users_by_status
        ],
        "users_by_role": [
            {"role": role.value, "count": count}
            for role, count in users_by_role
        ],
        "new_users_last_7_days": new_users_7d,
        "active_users_last_7_days": active_users_7d,
        "timestamp": now
    }


@router.get("/metrics/queries")
async def get_query_metrics(
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """
    Get query and conversation metrics.
    
    Requires admin role.
    """
    now = datetime.utcnow()
    
    # Queries per day for last 7 days
    queries_per_day = []
    for i in range(7):
        day_start = (now - timedelta(days=i)).replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day_start + timedelta(days=1)
        
        count = db.query(func.count(Conversation.id)).filter(
            and_(
                Conversation.created_at >= day_start,
                Conversation.created_at < day_end
            )
        ).scalar()
        
        queries_per_day.append({
            "date": day_start.date().isoformat(),
            "count": count
        })
    
    queries_per_day.reverse()  # Oldest first
    
    return {
        "queries_per_day": queries_per_day,
        "timestamp": now
    }


@router.get("/metrics/tests")
async def get_test_metrics(
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """
    Get test execution metrics.
    
    Requires admin role.
    """
    now = datetime.utcnow()
    last_7_days = now - timedelta(days=7)
    
    # Tests by status
    tests_by_status = db.query(
        TestRun.status,
        func.count(TestRun.id).label("count")
    ).filter(
        TestRun.created_at >= last_7_days
    ).group_by(TestRun.status).all()
    
    # Average execution time
    avg_execution_time = db.query(
        func.avg(TestRun.execution_time_ms)
    ).filter(
        and_(
            TestRun.created_at >= last_7_days,
            TestRun.execution_time_ms.isnot(None)
        )
    ).scalar() or 0
    
    return {
        "tests_by_status_last_7_days": [
            {"status": status, "count": count}
            for status, count in tests_by_status
        ],
        "avg_execution_time_ms": float(avg_execution_time),
        "timestamp": now
    }
