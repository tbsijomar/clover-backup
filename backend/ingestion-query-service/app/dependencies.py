"""
Authentication dependencies for the ingestion service.
"""
import logging
from typing import Dict, Any

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt

from .config import settings

logger = logging.getLogger(__name__)
bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_admin_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> Dict[str, Any]:
    """
    Validate the Authorization header token and ensure the caller is an admin user.
    """
    if not settings.JWT_SECRET_KEY:
        logger.error("JWT secret key is not configured for the ingestion service")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication configuration error",
        )

    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials

    logger.info(f"Attempting to decode JWT token")
    logger.info(f"JWT_SECRET_KEY configured: {bool(settings.JWT_SECRET_KEY)}")
    logger.info(f"JWT_ALGORITHM: {settings.JWT_ALGORITHM}")

    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
        logger.info(f"Token decoded successfully. Payload: {payload}")
    except JWTError as exc:
        logger.warning("Failed to decode JWT token: %s", exc)
        logger.error(f"Token: {token[:20]}...")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    if payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type",
            headers={"WWW-Authenticate": "Bearer"},
        )

    email = payload.get("sub")
    role = payload.get("role")

    if not email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )

    return {"email": email, "role": role}


async def verify_bot_secret(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> bool:
    """
    Verify the bot API secret for service-to-service communication.
    
    This allows the agent-orchestrator to query documents without admin user auth.
    The bot uses a shared secret configured in both services.
    
    Returns:
        True if authenticated
        
    Raises:
        HTTPException: If authentication fails
    """
    if not settings.BOT_API_SECRET:
        logger.error("BOT_API_SECRET is not configured")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Bot authentication not configured",
        )
    
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Bot authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    token = credentials.credentials
    
    if token != settings.BOT_API_SECRET:
        logger.warning("Invalid bot API secret provided")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid bot credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    logger.info("Bot authenticated successfully")
    return True
