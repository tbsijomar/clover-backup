"""
API routes package
"""
from fastapi import APIRouter
from app.routes import auth, users, dashboard, audit
import logging

# Get logger instance
logger = logging.getLogger(__name__)

# Create main API router
api_router = APIRouter()

# Include all route modules
api_router.include_router(auth.router)
logger.info("[ADMIN-API] Auth routes added to API router.")

api_router.include_router(users.router)
logger.info("[ADMIN-API] User routes added to API router.")

api_router.include_router(dashboard.router)
logger.info("[ADMIN-API] Dashboard routes added to API router.")

api_router.include_router(audit.router)
logger.info("[ADMIN-API] Audit routes added to API router.")
