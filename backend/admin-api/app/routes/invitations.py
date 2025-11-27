"""
User invitation routes for admin-api
Handles creating, accepting, and managing user invitations
"""
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from typing import List
from datetime import datetime, timedelta
import secrets

from app.database import get_db
from app.models import User, UserInvitation, InvitationStatus, UserRole, SolutionType, UserStatus
from app.schemas import (
    UserInvitationCreate,
    UserInvitationResponse,
    UserInvitationListResponse,
    AcceptInvitationRequest,
    UserResponse,
    MessageResponse
)
from app.dependencies import get_current_user
from app.auth import hash_password
from app.email_service import send_invitation_email

router = APIRouter(prefix="/invitations", tags=["invitations"])

# Constants
INVITATION_EXPIRY_DAYS = 7


def generate_invitation_token() -> str:
    """Generate a secure invitation token"""
    return secrets.token_urlsafe(32)


def generate_temporary_password() -> str:
    """
    Generate a secure temporary password

    Format: 3 random words + 2 digits + 1 special char
    Example: River-Mountain-Sky-42!
    """
    import random
    import string

    words = [
        "River", "Mountain", "Sky", "Ocean", "Forest", "Meadow", "Valley", "Summit",
        "Cloud", "Storm", "Sunrise", "Sunset", "Rainbow", "Thunder", "Lightning",
        "Phoenix", "Dragon", "Eagle", "Falcon", "Wolf", "Tiger", "Bear", "Lion"
    ]

    # Select 3 random words
    selected_words = random.sample(words, 3)

    # Generate 2 random digits
    digits = ''.join(random.choices(string.digits, k=2))

    # Generate 1 special character
    special = random.choice("!@#$%^&*")

    # Combine: Word1-Word2-Word3-DigitsSpecial
    temp_password = f"{'-'.join(selected_words)}-{digits}{special}"

    return temp_password


def create_audit_log(db: Session, user_id: str, action: str, resource_type: str, resource_id: str, details: dict, request: Request):
    """Helper to create audit log entries"""
    from app.models import AuditLog
    audit_log = AuditLog(
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details=details,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent")
    )
    db.add(audit_log)
    db.commit()


@router.post("", response_model=UserInvitationResponse, status_code=status.HTTP_201_CREATED)
async def create_invitation(
    invitation: UserInvitationCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Create a new user invitation

    Only admin users can invite new users.
    An invitation email will be sent to the invitee.
    """
    # Check if current user is admin
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admin users can create invitations"
        )

    # Check if user with this email already exists
    existing_user = db.query(User).filter(User.email == invitation.invitee_email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email already exists"
        )

    # Check if there's already a pending invitation for this email
    existing_invitation = db.query(UserInvitation).filter(
        and_(
            UserInvitation.invitee_email == invitation.invitee_email,
            UserInvitation.status == InvitationStatus.PENDING,
            UserInvitation.expires_at > datetime.utcnow()
        )
    ).first()

    if existing_invitation:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Active invitation already exists for this email"
        )

    # Create invitation
    invitation_token = generate_invitation_token()
    expires_at = datetime.utcnow() + timedelta(days=INVITATION_EXPIRY_DAYS)

    # Generate temporary password for admin users only
    temp_password = None
    temp_password_hash = None
    if invitation.role == UserRole.ADMIN:
        temp_password = generate_temporary_password()
        temp_password_hash = hash_password(temp_password)

    new_invitation = UserInvitation(
        inviter_id=current_user.id,
        invitee_email=invitation.invitee_email,
        invitee_name=invitation.invitee_name,
        solution_type=invitation.solution_type,
        role=invitation.role,
        status=InvitationStatus.PENDING,
        invitation_token=invitation_token,
        temp_password_hash=temp_password_hash,
        expires_at=expires_at
    )

    db.add(new_invitation)
    db.commit()
    db.refresh(new_invitation)

    # Send invitation email (dual template: admin vs regular user)
    try:
        await send_invitation_email(
            to_email=invitation.invitee_email,
            invitee_name=invitation.invitee_name or invitation.invitee_email,
            inviter_name=current_user.full_name or current_user.email,
            solution_type=invitation.solution_type.value,
            invitation_token=invitation_token,
            expires_at=expires_at,
            user_role=invitation.role.value,
            temp_password=temp_password,
            sender_email=current_user.email
        )
    except Exception as e:
        # Log error but don't fail the invitation creation
        print(f"Failed to send invitation email: {e}")

    # Create audit log
    create_audit_log(
        db=db,
        user_id=current_user.id,
        action="create_invitation",
        resource_type="invitation",
        resource_id=str(new_invitation.id),
        details={
            "invitee_email": invitation.invitee_email,
            "solution_type": invitation.solution_type.value,
            "role": invitation.role.value
        },
        request=request
    )

    return new_invitation


@router.get("", response_model=UserInvitationListResponse)
async def list_invitations(
    page: int = 1,
    page_size: int = 20,
    status_filter: str = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    List invitations created by the current admin user

    Supports filtering by status and pagination.
    """
    # Check if current user is admin
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admin users can view invitations"
        )

    # Build query
    query = db.query(UserInvitation).filter(UserInvitation.inviter_id == current_user.id)

    # Apply status filter
    if status_filter:
        try:
            status_enum = InvitationStatus(status_filter)
            query = query.filter(UserInvitation.status == status_enum)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status: {status_filter}"
            )

    # Get total count
    total = query.count()

    # Apply pagination
    invitations = query.order_by(UserInvitation.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()

    return UserInvitationListResponse(
        invitations=invitations,
        total=total,
        page=page,
        page_size=page_size
    )


@router.post("/accept", response_model=UserResponse)
async def accept_invitation(
    request_data: AcceptInvitationRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Accept a user invitation (Admin users only)

    Creates a new admin user account based on the invitation details.
    For regular users (FC/Developer), accounts are auto-created when they message the Lark bot.
    """
    # Find invitation by token
    invitation = db.query(UserInvitation).filter(
        UserInvitation.invitation_token == request_data.invitation_token
    ).first()

    if not invitation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invalid invitation token"
        )

    # Check if invitation is for admin user
    if invitation.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This endpoint is for admin invitations only. Regular users should message the Lark bot to activate their account."
        )

    # Check if invitation is expired
    if invitation.expires_at < datetime.utcnow():
        invitation.status = InvitationStatus.EXPIRED
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invitation has expired"
        )

    # Check if invitation is still pending
    if invitation.status != InvitationStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invitation is {invitation.status.value}"
        )

    # Check if user with this email already exists
    existing_user = db.query(User).filter(User.email == invitation.invitee_email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User account already exists"
        )

    # Create admin user account
    new_user = User(
        email=invitation.invitee_email,
        full_name=request_data.full_name or invitation.invitee_name,
        password_hash=hash_password(request_data.password),
        role=invitation.role,
        status=UserStatus.ACTIVE,
        invited_by=invitation.inviter_id,
        solution_type=invitation.solution_type,
        requires_password_change=True  # Force password change on first login
    )

    db.add(new_user)

    # Update invitation status
    invitation.status = InvitationStatus.ACCEPTED
    invitation.accepted_at = datetime.utcnow()

    db.commit()
    db.refresh(new_user)

    # Create audit log
    create_audit_log(
        db=db,
        user_id=new_user.id,
        action="accept_invitation",
        resource_type="user",
        resource_id=str(new_user.id),
        details={
            "invitation_id": str(invitation.id),
            "solution_type": invitation.solution_type.value
        },
        request=request
    )

    return new_user


@router.delete("/{invitation_id}", response_model=MessageResponse)
async def cancel_invitation(
    invitation_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Cancel a pending invitation

    Only the admin who created the invitation can cancel it.
    """
    # Check if current user is admin
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admin users can cancel invitations"
        )

    # Find invitation
    invitation = db.query(UserInvitation).filter(
        and_(
            UserInvitation.id == invitation_id,
            UserInvitation.inviter_id == current_user.id
        )
    ).first()

    if not invitation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invitation not found"
        )

    # Check if invitation can be cancelled
    if invitation.status != InvitationStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot cancel invitation with status: {invitation.status.value}"
        )

    # Update status to cancelled
    invitation.status = InvitationStatus.CANCELLED
    db.commit()

    # Create audit log
    create_audit_log(
        db=db,
        user_id=current_user.id,
        action="cancel_invitation",
        resource_type="invitation",
        resource_id=str(invitation.id),
        details={
            "invitee_email": invitation.invitee_email
        },
        request=request
    )

    return MessageResponse(
        message="Invitation cancelled successfully",
        success=True
    )


@router.get("/{invitation_id}", response_model=UserInvitationResponse)
async def get_invitation(
    invitation_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get invitation details

    Only the admin who created the invitation can view it.
    """
    # Check if current user is admin
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admin users can view invitation details"
        )

    # Find invitation
    invitation = db.query(UserInvitation).filter(
        and_(
            UserInvitation.id == invitation_id,
            UserInvitation.inviter_id == current_user.id
        )
    ).first()

    if not invitation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invitation not found"
        )

    return invitation
