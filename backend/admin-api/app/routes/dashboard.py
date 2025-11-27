"""
Dashboard and service health monitoring routes
"""
from fastapi import APIRouter, Depends, HTTPException, status, Header, Query
from sqlalchemy.orm import Session
from sqlalchemy import inspect, MetaData, text
from datetime import datetime, timedelta
from sqlalchemy import func, and_
from typing import List, Dict, Optional
import httpx
import asyncio
import logging
import chromadb

from app.database import get_db
from app.models import User, Conversation, TestRun, DocumentIngestJob, UserStatus
from app.schemas import (
    DashboardResponse, SystemOverview, ServiceHealth, ServiceStatusEnum,
    DatabaseSchemaResponse, DatabaseTable, TableColumn, DatabaseRelationship,
    ChromaDBCollectionsResponse, ChromaDBCollection,
    ChromaDBCollectionDocumentsResponse, ChromaDBDocument
)
from app.dependencies import get_current_admin_user
from app.config import settings
from app.health_checks import check_redis_health, check_postgresql_health

logger = logging.getLogger(__name__)

# Initialize ChromaDB client
def get_chromadb_client():
    """Get ChromaDB client"""
    try:
        # Parse the CHROMADB_URL to get host and port
        # Format: http://host:port
        url_parts = settings.CHROMADB_URL.replace("http://", "").replace("https://", "").split(":")
        host = url_parts[0]
        port = int(url_parts[1]) if len(url_parts) > 1 else 8000

        client = chromadb.HttpClient(
            host=host,
            port=port
        )
        return client
    except Exception as e:
        logger.error(f"Failed to connect to ChromaDB: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Cannot connect to ChromaDB: {str(e)}"
        )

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


@router.get("/postgresql/schema", response_model=DatabaseSchemaResponse)
async def get_postgresql_schema(
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """
    Get PostgreSQL database schema with tables, columns, and relationships.

    Requires admin role.
    """
    try:
        # Use SQLAlchemy inspector to get schema information
        inspector = inspect(db.bind)

        tables = []
        relationships = []

        # Get all table names
        table_names = inspector.get_table_names()

        for table_name in table_names:
            columns = []

            # Get columns for this table
            for column in inspector.get_columns(table_name):
                # Check if column is part of primary key
                pk_constraint = inspector.get_pk_constraint(table_name)
                is_primary = column['name'] in (pk_constraint.get('constrained_columns', []) if pk_constraint else [])

                # Check for foreign keys
                foreign_key_info = None
                for fk in inspector.get_foreign_keys(table_name):
                    if column['name'] in fk['constrained_columns']:
                        idx = fk['constrained_columns'].index(column['name'])
                        foreign_key_info = {
                            "table": fk['referred_table'],
                            "column": fk['referred_columns'][idx]
                        }

                        # Add to relationships list
                        relationships.append(DatabaseRelationship(
                            from_table=table_name,
                            from_column=column['name'],
                            to_table=fk['referred_table'],
                            to_column=fk['referred_columns'][idx],
                            relationship_type="many-to-one"
                        ))

                columns.append(TableColumn(
                    name=column['name'],
                    type=str(column['type']),
                    nullable=column['nullable'],
                    primary_key=is_primary,
                    foreign_key=foreign_key_info
                ))

            tables.append(DatabaseTable(
                name=table_name,
                columns=columns
            ))

        return DatabaseSchemaResponse(
            tables=tables,
            relationships=relationships
        )

    except Exception as e:
        logger.error(f"Error fetching PostgreSQL schema: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch database schema: {str(e)}"
        )


@router.get("/chromadb/collections", response_model=ChromaDBCollectionsResponse)
async def get_chromadb_collections(
    current_admin: User = Depends(get_current_admin_user)
):
    """
    Get all ChromaDB collections with their document counts.

    Requires admin role.
    """
    try:
        # Get ChromaDB client
        client = get_chromadb_client()

        # List all collections
        collections_list = client.list_collections()

        collections = []
        for collection_obj in collections_list:
            collections.append(ChromaDBCollection(
                name=collection_obj.name,
                document_count=collection_obj.count(),
                metadata=collection_obj.metadata if hasattr(collection_obj, 'metadata') else None
            ))

        return ChromaDBCollectionsResponse(collections=collections)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching ChromaDB collections: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch ChromaDB collections: {str(e)}"
        )


@router.get("/chromadb/collections/{collection_name}/documents", response_model=ChromaDBCollectionDocumentsResponse)
async def get_chromadb_collection_documents(
    collection_name: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_admin: User = Depends(get_current_admin_user)
):
    """
    Get documents from a specific ChromaDB collection with pagination.

    Requires admin role.
    """
    try:
        # Get ChromaDB client
        client = get_chromadb_client()

        # Get the collection
        collection = client.get_collection(name=collection_name)

        # Get total count
        total_count = collection.count()

        # Calculate offset
        offset = (page - 1) * page_size

        # Get documents from collection with pagination
        results = collection.get(
            limit=page_size,
            offset=offset,
            include=["documents", "metadatas"]
        )

        documents = []
        ids = results.get('ids', [])
        docs = results.get('documents', [])
        metadatas = results.get('metadatas', [])

        for i, doc_id in enumerate(ids):
            documents.append(ChromaDBDocument(
                id=doc_id,
                content=docs[i] if i < len(docs) else "",
                metadata=metadatas[i] if i < len(metadatas) else {}
            ))

        return ChromaDBCollectionDocumentsResponse(
            collection_name=collection_name,
            documents=documents,
            total_count=total_count,
            page=page,
            page_size=page_size
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching ChromaDB collection documents: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch collection documents: {str(e)}"
        )
