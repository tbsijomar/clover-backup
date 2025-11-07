"""
FastAPI application for Agent Orchestrator
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.database import init_db, close_db
from app.api.webhooks import router as webhooks_router
from app.api.admin_clients import router as admin_clients_router
from app.api.oauth import router as oauth_router
from app.api.agent import router as agent_router
from app.api.admin_agent import router as admin_agent_router
from app.services.agent_graph import get_agent_app
from app.services.ingestion_client import ingestion_client
from app.services.lark_mcp_user_client import user_mcp_manager

# Configure logging
logging.basicConfig(
    level=settings.LOG_LEVEL,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for startup and shutdown events
    """
    # Startup
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")

    # Initialize database
    init_db()
    logger.info("Database initialized")

    # Initialize agent
    get_agent_app()
    logger.info("Agent initialized")

    # Start user MCP client manager
    await user_mcp_manager.start()
    logger.info("User MCP client manager started")

    yield

    # Shutdown
    logger.info("Shutting down Agent Orchestrator")

    # Stop user MCP client manager
    await user_mcp_manager.stop()
    logger.info("User MCP client manager stopped")

    close_db()
    logger.info("Database connections closed")


# Initialize FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(webhooks_router)
app.include_router(admin_clients_router)  # Admin client management (no Lark auth)
app.include_router(oauth_router)  # OAuth authorization flow
app.include_router(agent_router)  # Direct agent interaction (Lark users)
app.include_router(admin_agent_router)  # Admin console agent interaction (no Lark auth)


@app.post("/")
async def root():
    """Root endpoint"""
    return {
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "docs": "/docs" if settings.DEBUG else "disabled"
    }


@app.get(f"{settings.API_PREFIX}/health")
async def health_check():
    """
    Health check endpoint
    
    Checks:
    - Application status
    - Database connection
    - Ingestion service connectivity
    """
    health_status = {
        "status": "healthy",
        "version": settings.APP_VERSION,
        "services": {}
    }
    
    # Check ingestion service
    try:
        ingestion_healthy = await ingestion_client.health_check()
        health_status["services"]["ingestion"] = {
            "status": "healthy" if ingestion_healthy else "unhealthy",
            "url": settings.INGESTION_SERVICE_URL
        }
    except Exception as e:
        logger.error(f"Ingestion service health check failed: {e}")
        health_status["services"]["ingestion"] = {
            "status": "unhealthy",
            "error": str(e)
        }
        health_status["status"] = "degraded"
    
    # Determine overall status
    if health_status["status"] == "degraded":
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=health_status
        )
    
    return health_status


@app.get(f"{settings.API_PREFIX}/info")
async def service_info():
    """Service information endpoint"""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "lark_domain": settings.LARK_DOMAIN,
        "agent": {
            "max_iterations": settings.AGENT_MAX_ITERATIONS,
            "timeout": settings.AGENT_TIMEOUT,
            "memory_limit": settings.CONVERSATION_MEMORY_LIMIT
        },
        "rag": {
            "top_k": settings.RAG_TOP_K,
            "score_threshold": settings.RAG_SCORE_THRESHOLD
        }
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower()
    )
