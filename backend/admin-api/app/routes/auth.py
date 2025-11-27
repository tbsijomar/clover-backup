"""
Authentication API routes
"""
from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from datetime import timedelta, datetime
import logging


from app.database import get_db
from app.models import User, UserStatus
from app.schemas import (
    LoginRequest, LoginResponse, RefreshTokenRequest, RefreshTokenResponse,
    ForgotPasswordRequest, ResetPasswordRequest, ChangePasswordRequest,
    MessageResponse, UserResponse
)
from app.auth import (
    verify_password, create_access_token, create_refresh_token,
    decode_token, verify_token_type, hash_password,
    create_password_reset_token, verify_password_reset_token
)
from app.dependencies import get_current_user, update_last_login, log_audit_event
from app.config import settings

# Get logger
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/login", response_model=LoginResponse)
async def login(
    request: Request,
    credentials: LoginRequest,
    db: Session = Depends(get_db)
):
    """
    Authenticate user with email and password.
    
    Returns JWT access token and refresh token.
    """
    try:
        # Find user by email
        user = db.query(User).filter(User.email == credentials.email).first()
        
        if not user:
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "Incorrect email or password"}
            )
        
        logger.info(f"[ADMIN-API] Attempting login for user: {user.email}")
        
        # Verify password
        if not user.password_hash or not verify_password(credentials.password, user.password_hash):
            print("Password verification failed")
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "Incorrect email or password"}
            )
            
        logger.info(f"[ADMIN-API] Password verified for user: {user.email}")
        
        # Check user status
        if user.status != UserStatus.ACTIVE:
            return JSONResponse(
                status_code=status.HTTP_403_FORBIDDEN,
                content={"detail": f"User account is {user.status.value}"}
            )
        
        # Create access token
        access_token_expires = timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": user.email, "role": user.role.value},
            expires_delta=access_token_expires
        )
        
        logger.info(f"[ADMIN-API] Access token created for user: {user.email}")
        
        # Create refresh token (longer expiry if "remember me")
        if credentials.remember_me:
            refresh_token_expires = timedelta(days=30)  # 30 days for "remember me"
        else:
            refresh_token_expires = timedelta(days=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS)
        
        refresh_token = create_refresh_token(
            data={"sub": user.email},
            expires_delta=refresh_token_expires
        )
        
        # Update last login
        await update_last_login(user, db)
        
        # Log audit event
        await log_audit_event(
            db=db,
            user=user,
            action="login",
            details={"remember_me": credentials.remember_me},
            request=request
        )
        
        logger.info(f"[ADMIN-API] User '{user.email}' logged in successfully")
        
        # Ensure user.id is str for response
        user.id = str(user.id)
        
        return LoginResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=int(access_token_expires.total_seconds()),
            user=UserResponse.from_orm(user)
        )
        
    except Exception as e:
        logger.error(f"[ADMIN-API] Login error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.post("/refresh", response_model=RefreshTokenResponse)
async def refresh_token(
    refresh_request: RefreshTokenRequest,
    db: Session = Depends(get_db)
):
    """
    Refresh access token using refresh token.
    """
    # Decode refresh token
    payload = decode_token(refresh_request.refresh_token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )
    
    # Verify token type
    if not verify_token_type(payload, "refresh"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type",
        )
    
    # Extract email
    email = payload.get("sub")
    if not email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
        )
    
    # Get user
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    
    # Check user status
    if user.status != UserStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"User account is {user.status.value}",
        )
    
    # Create new access token
    access_token_expires = timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.email, "role": user.role.value},
        expires_delta=access_token_expires
    )
    
    return RefreshTokenResponse(
        access_token=access_token,
        expires_in=int(access_token_expires.total_seconds())
    )


@router.post("/forgot-password", response_model=MessageResponse)
async def forgot_password(
    request: Request,
    forgot_request: ForgotPasswordRequest,
    db: Session = Depends(get_db)
):
    """
    Request password reset token.
    
    Sends reset token to user's email (placeholder for now).
    """
    # Find user
    user = db.query(User).filter(User.email == forgot_request.email).first()
    
    # Always return success (don't reveal if email exists)
    if not user:
        return MessageResponse(
            message="If the email exists, a password reset link has been sent"
        )
    
    # Generate reset token
    reset_token = create_password_reset_token(user.email)
    
    # Store token in database (for verification)
    user.reset_token = reset_token
    db.commit()
    
    # Log audit event
    await log_audit_event(
        db=db,
        user=user,
        action="password_reset_requested",
        request=request
    )
    
    # TODO: Send email with reset link
    # For now, log the token (in production, send via email)
    print(f"Password reset token for {user.email}: {reset_token}")
    
    return MessageResponse(
        message="If the email exists, a password reset link has been sent"
    )


@router.post("/reset-password", response_model=MessageResponse)
async def reset_password(
    request: Request,
    reset_request: ResetPasswordRequest,
    db: Session = Depends(get_db)
):
    """
    Reset password using reset token.
    """
    # Verify reset token
    email = verify_password_reset_token(reset_request.token)
    if not email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token",
        )
    
    # Get user
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    
    # Verify token matches stored token
    if user.reset_token != reset_request.token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid reset token",
        )
    
    # Update password
    user.password_hash = hash_password(reset_request.new_password)
    user.reset_token = None
    user.reset_token_expires = None
    db.commit()
    
    # Log audit event
    await log_audit_event(
        db=db,
        user=user,
        action="password_reset_completed",
        request=request
    )
    
    return MessageResponse(
        message="Password reset successfully"
    )


@router.post("/change-password", response_model=MessageResponse)
async def change_password(
    request: Request,
    change_request: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Change password for authenticated user.

    Also clears the requires_password_change flag if set.
    """
    # Verify current password
    if not current_user.password_hash or not verify_password(
        change_request.current_password,
        current_user.password_hash
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect current password",
        )

    # Update password and clear password change requirement
    current_user.password_hash = hash_password(change_request.new_password)
    current_user.requires_password_change = False
    db.commit()

    # Log audit event
    await log_audit_event(
        db=db,
        user=current_user,
        action="password_changed",
        request=request
    )

    return MessageResponse(
        message="Password changed successfully"
    )


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    """
    Get current authenticated user information.
    """
    
    # Ensure user.id is str for response
    current_user.id = str(current_user.id)
    
    return UserResponse.from_orm(current_user)


@router.post("/logout", response_model=MessageResponse)
async def logout(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Logout current user (client should discard tokens).
    """
    # Log audit event
    await log_audit_event(
        db=db,
        user=current_user,
        action="logout",
        request=request
    )

    return MessageResponse(
        message="Logged out successfully"
    )


@router.post("/accept-invitation", response_model=MessageResponse)
async def accept_invitation(
    request: Request,
    token: str,
    db: Session = Depends(get_db)
):
    """
    Accept invitation and activate user account.

    This endpoint verifies the invitation token and activates the user.
    The user can then login with their email and the temporary password
    provided in the invitation email.
    """
    # Find user with matching reset token
    user = db.query(User).filter(User.reset_token == token).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid invitation token"
        )

    # Check if token has expired
    # Convert to datetime if it's a date object for comparison
    token_expires = user.reset_token_expires
    if isinstance(token_expires, datetime):
        token_expires_dt = token_expires
    else:
        # It's a date object, convert to datetime at end of day
        from datetime import time
        token_expires_dt = datetime.combine(token_expires, time.max) if token_expires else None
    
    if token_expires_dt and token_expires_dt < datetime.utcnow():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invitation token has expired. Please contact your administrator."
        )

    # Activate user and clear invitation token
    user.status = UserStatus.ACTIVE
    user.reset_token = None
    user.reset_token_expires = None

    db.commit()

    # Log audit event
    await log_audit_event(
        db=db,
        user=user,
        action="accept_invitation",
        details={"email": user.email},
        request=request
    )

    return MessageResponse(
        message="Invitation accepted successfully. You can now login with your credentials."
    )
