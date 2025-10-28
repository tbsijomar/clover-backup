"""
Authentication dependencies and middleware for FastAPI
"""
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime

from app.database import get_db
from app.models import User, UserRole, UserStatus, AuditLog
from app.auth import decode_token, verify_token_type
from app.config import settings

# HTTP Bearer token scheme
security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    """
    Dependency to get the current authenticated user from JWT token.
    
    Args:
        credentials: HTTP Authorization header with Bearer token
        db: Database session
        
    Returns:
        Authenticated User object
        
    Raises:
        HTTPException: If token is invalid or user not found
    """
    token = credentials.credentials
    
    # Decode token
    payload = decode_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Verify token type
    if not verify_token_type(payload, "access"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Extract email from token
    email: str = payload.get("sub")
    if not email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Get user from database
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Check if user is active
    if user.status != UserStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"User account is {user.status.value}",
        )
    
    return user


async def get_current_admin_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    Dependency to ensure the current user has admin role.
    
    Args:
        current_user: Current authenticated user
        
    Returns:
        User object if user is admin
        
    Raises:
        HTTPException: If user is not an admin
    """
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )
    
    return current_user


async def get_optional_user(
    request: Request,
    db: Session = Depends(get_db)
) -> Optional[User]:
    """
    Dependency to optionally get the current user (doesn't raise error if not authenticated).
    
    Args:
        request: FastAPI request object
        db: Database session
        
    Returns:
        User object if authenticated, None otherwise
    """
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        return None
    
    token = auth_header.split(" ")[1]
    payload = decode_token(token)
    if not payload:
        return None
    
    email = payload.get("sub")
    if not email:
        return None
    
    user = db.query(User).filter(User.email == email).first()
    return user


# ==================== Audit Logging ====================

async def log_audit_event(
    db: Session,
    user: Optional[User],
    action: str,
    resource_type: Optional[str] = None,
    resource_id: Optional[str] = None,
    details: Optional[dict] = None,
    request: Optional[Request] = None
):
    """
    Log an audit event to the database.
    
    Args:
        db: Database session
        user: User performing the action (None for system actions)
        action: Action being performed (e.g., "login", "create_user")
        resource_type: Type of resource being acted upon (e.g., "user", "api_key")
        resource_id: ID of the resource
        details: Additional details as JSON
        request: FastAPI request object (for IP and user agent)
    """
    ip_address = None
    user_agent = None
    
    if request:
        # Get client IP (handle proxy headers)
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            ip_address = forwarded.split(",")[0].strip()
        else:
            ip_address = request.client.host if request.client else None
        
        user_agent = request.headers.get("User-Agent")
    
    audit_log = AuditLog(
        user_id=user.id if user else None,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details=details,
        ip_address=ip_address,
        user_agent=user_agent
    )
    
    db.add(audit_log)
    db.commit()


class AuditLogMiddleware:
    """
    Middleware to automatically log certain admin actions.
    """
    
    # Actions that should be logged
    LOGGED_METHODS = ["POST", "PUT", "PATCH", "DELETE"]
    
    # Paths to exclude from logging
    EXCLUDED_PATHS = ["/api/v1/auth/login", "/api/v1/auth/refresh", "/docs", "/openapi.json"]
    
    @staticmethod
    async def log_request(
        request: Request,
        user: Optional[User],
        db: Session,
        action: str,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        details: Optional[dict] = None
    ):
        """
        Log a request to the audit log.
        """
        if request.method in AuditLogMiddleware.LOGGED_METHODS:
            if not any(request.url.path.startswith(path) for path in AuditLogMiddleware.EXCLUDED_PATHS):
                await log_audit_event(
                    db=db,
                    user=user,
                    action=action,
                    resource_type=resource_type,
                    resource_id=resource_id,
                    details=details,
                    request=request
                )


# ==================== Update Last Login ====================

async def update_last_login(user: User, db: Session):
    """
    Update user's last login timestamp.
    
    Args:
        user: User object
        db: Database session
    """
    user.last_login = datetime.utcnow()
    db.commit()
