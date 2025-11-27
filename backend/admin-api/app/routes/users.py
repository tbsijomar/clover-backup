"""
User management API routes
"""
from fastapi import APIRouter, Depends, HTTPException, status, Request, Query
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from sqlalchemy import func, or_
from typing import Optional, List
from datetime import datetime, timedelta

from app.database import get_db
from app.models import User, UserRole, UserStatus, AuditLog
from app.schemas import (
    UserResponse, UserListResponse, UserCreate, UserUpdate, UserInvite,
    MessageResponse, AuditLogResponse, AuditLogListResponse
)
from app.auth import hash_password, generate_reset_token, generate_default_password
from app.dependencies import get_current_admin_user, log_audit_event
from app.config import settings
from app.email_service import send_invitation_email

router = APIRouter(prefix="/users", tags=["User Management"])


@router.get("", response_model=UserListResponse)
async def list_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user_status: Optional[UserStatus] = None,
    role: Optional[UserRole] = None,
    search: Optional[str] = None,
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """
    List all users with filtering and pagination.
    
    Requires admin role.
    """
    query = db.query(User)
    
    # Apply filters
    if user_status:
        query = query.filter(User.status == user_status)
    
    if role:
        query = query.filter(User.role == role)
    
    if search:
        search_term = f"%{search}%"
        query = query.filter(
            or_(
                User.email.ilike(search_term),
                User.full_name.ilike(search_term),
                User.lark_user_id.ilike(search_term)
            )
        )
    
    # Get total count
    total = query.count()
    
    # Apply pagination
    offset = (page - 1) * page_size
    users = query.order_by(User.created_at.desc()).offset(offset).limit(page_size).all()
    
    # Ensure users found
    if not users:
        return JSONResponse(
            content={
                "users": [],
                "total": 0,
                "page": page,
                "page_size": page_size
            },
            status_code=status.HTTP_404_NOT_FOUND
        )

    return UserListResponse(
        users=[UserResponse.from_orm(user) for user in users],
        total=total,
        page=page,
        page_size=page_size
    )


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: str,
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """
    Get user by ID.

    Requires admin role.
    """
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_204_NO_CONTENT,
            detail="User not found"
        )

    return UserResponse.from_orm(user)


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    request: Request,
    user_data: UserCreate,
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """
    Create a new user.
    
    Requires admin role.
    """
    # Check if email already exists
    existing_user = db.query(User).filter(User.email == user_data.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Create user
    new_user = User(
        email=user_data.email,
        full_name=user_data.full_name,
        password_hash=hash_password(user_data.password),
        role=user_data.role,
        status=UserStatus.ACTIVE
    )
    
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    # Log audit event
    await log_audit_event(
        db=db,
        user=current_admin,
        action="create_user",
        resource_type="user",
        resource_id=str(new_user.id),
        details={"email": new_user.email, "role": new_user.role.value},
        request=request
    )
    
    return UserResponse.from_orm(new_user)


@router.post("/invite", response_model=MessageResponse)
async def invite_user(
    request: Request,
    invite_data: UserInvite,
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """
    Invite a new user (creates pending user with invitation token).

    - Generates a unique invitation token (12-hour expiration)
    - Creates a default password that must be changed on first login
    - Sends invitation email with login credentials and acceptance link

    Requires admin role.
    """
    # Check if email already exists
    existing_user = db.query(User).filter(User.email == invite_data.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    # Generate invitation token (12-hour expiration)
    invitation_token = generate_reset_token()
    token_expires = datetime.utcnow() + timedelta(hours=settings.INVITATION_TOKEN_EXPIRE_HOURS)

    # Generate default password
    default_password = generate_default_password()

    # Create pending user with hashed default password
    new_user = User(
        email=invite_data.email,
        full_name=invite_data.full_name,
        password_hash=hash_password(default_password),
        role=invite_data.role,
        status=UserStatus.PENDING,
        reset_token=invitation_token,
        reset_token_expires=token_expires,
        requires_password_change=True  # Force password change on first login
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    # Send invitation email with current admin as sender
    email_sent = await send_invitation_email(
        recipient_email=new_user.email,
        recipient_name=new_user.full_name,
        invitation_token=invitation_token,
        default_password=default_password,
        sender_email=current_admin.email,
        sender_name=current_admin.full_name
    )

    if not email_sent:
        # Log warning but don't fail the invitation
        print(f"Warning: Failed to send invitation email to {new_user.email}")
        print(f"Invitation token: {invitation_token}")
        print(f"Default password: {default_password}")

    # Log audit event
    await log_audit_event(
        db=db,
        user=current_admin,
        action="invite_user",
        resource_type="user",
        resource_id=str(new_user.id),
        details={
            "email": new_user.email,
            "role": new_user.role.value,
            "email_sent": email_sent
        },
        request=request
    )

    return MessageResponse(
        message=f"Invitation sent to {invite_data.email}" if email_sent else
                f"User created but email failed. Please contact system administrator."
    )


@router.patch("/{user_id}", response_model=UserResponse)
async def update_user(
    request: Request,
    user_id: str,
    user_data: UserUpdate,
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """
    Update user information.

    Requires admin role.
    """
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND ,
            detail="User not found"
        )
    
    # Update fields
    update_data = user_data.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(user, field, value)
    
    db.commit()
    db.refresh(user)
    
    # Log audit event
    await log_audit_event(
        db=db,
        user=current_admin,
        action="update_user",
        resource_type="user",
        resource_id=str(user.id),
        details=update_data,
        request=request
    )
    
    return UserResponse.from_orm(user)


@router.post("/{user_id}/deactivate", response_model=MessageResponse)
async def deactivate_user(
    request: Request,
    user_id: str,
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """
    Deactivate a user account.

    Requires admin role.
    """
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Don't allow deactivating yourself
    if user.id == current_admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot deactivate your own account"
        )
    
    user.status = UserStatus.INACTIVE
    db.commit()
    
    # Log audit event
    await log_audit_event(
        db=db,
        user=current_admin,
        action="deactivate_user",
        resource_type="user",
        resource_id=str(user.id),
        details={"email": user.email},
        request=request
    )
    
    return MessageResponse(
        message=f"User {user.email} deactivated successfully"
    )


@router.post("/{user_id}/reactivate", response_model=MessageResponse)
async def reactivate_user(
    request: Request,
    user_id: str,
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """
    Reactivate a deactivated user account.

    Requires admin role.
    """
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    user.status = UserStatus.ACTIVE
    db.commit()
    
    # Log audit event
    await log_audit_event(
        db=db,
        user=current_admin,
        action="reactivate_user",
        resource_type="user",
        resource_id=str(user.id),
        details={"email": user.email},
        request=request
    )
    
    return MessageResponse(
        message=f"User {user.email} reactivated successfully"
    )


@router.delete("/{user_id}", response_model=MessageResponse)
async def delete_user(
    request: Request,
    user_id: str,
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """
    Delete a user account (hard delete).

    Requires admin role. Use with caution!
    """
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Don't allow deleting yourself
    if user.id == current_admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete your own account"
        )
    
    email = user.email
    db.delete(user)
    db.commit()
    
    # Log audit event
    await log_audit_event(
        db=db,
        user=current_admin,
        action="delete_user",
        resource_type="user",
        resource_id=str(user_id),
        details={"email": email},
        request=request
    )
    
    return MessageResponse(
        message=f"User {email} deleted successfully"
    )


@router.get("/{user_id}/activity", response_model=AuditLogListResponse)
async def get_user_activity(
    user_id: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """
    Get activity logs for a specific user.

    Requires admin role.
    """
    # Verify user exists
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Query audit logs
    query = db.query(AuditLog).filter(AuditLog.user_id == user_id)
    total = query.count()
    
    offset = (page - 1) * page_size
    logs = query.order_by(AuditLog.created_at.desc()).offset(offset).limit(page_size).all()
    
    return AuditLogListResponse(
        logs=[AuditLogResponse.from_orm(log) for log in logs],
        total=total,
        page=page,
        page_size=page_size
    )
