"""
Lark integration endpoints for auto-account creation
These endpoints support the P2P chat create event handler
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from datetime import datetime

from app.database import get_db
from app.models import User, UserInvitation, InvitationStatus, UserStatus
from app.auth import hash_password
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/users", tags=["User Management - Lark Integration"])


class CheckInvitationResponse(BaseModel):
    """Response for checking invitation"""
    has_invitation: bool
    invitation_token: str = None
    solution_type: str = None
    role: str = None


class AutoCreateUserRequest(BaseModel):
    """Request to auto-create user from Lark"""
    email: EmailStr
    lark_user_id: str
    lark_open_id: str
    full_name: str
    invitation_token: str


@router.get("/check-invitation", response_model=CheckInvitationResponse)
async def check_invitation(
    email: EmailStr,
    db: Session = Depends(get_db)
):
    """
    Check if a user has a pending invitation

    Used by agent-orchestrator during P2P chat creation.
    """
    try:
        # Find pending invitation for this email
        invitation = db.query(UserInvitation).filter(
            UserInvitation.invitee_email == email,
            UserInvitation.status == InvitationStatus.PENDING,
            UserInvitation.expires_at > datetime.utcnow()
        ).first()

        if invitation:
            return CheckInvitationResponse(
                has_invitation=True,
                invitation_token=invitation.invitation_token,
                solution_type=invitation.solution_type.value,
                role=invitation.role.value
            )
        else:
            return CheckInvitationResponse(has_invitation=False)

    except Exception as e:
        logger.error(f"Error checking invitation for {email}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to check invitation"
        )


@router.post("/auto-create-from-lark", status_code=status.HTTP_201_CREATED)
async def auto_create_user_from_lark(
    request: AutoCreateUserRequest,
    db: Session = Depends(get_db)
):
    """
    Auto-create user account from Lark P2P chat event

    Creates a user account based on a pending invitation when they
    first message the Lark bot.
    """
    try:
        # Find invitation by token
        invitation = db.query(UserInvitation).filter(
            UserInvitation.invitation_token == request.invitation_token,
            UserInvitation.status == InvitationStatus.PENDING
        ).first()

        if not invitation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Invitation not found or already used"
            )

        # Verify email matches
        if invitation.invitee_email != request.email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email does not match invitation"
            )

        # Check if invitation is expired
        if invitation.expires_at < datetime.utcnow():
            invitation.status = InvitationStatus.EXPIRED
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invitation has expired"
            )

        # Check if user already exists
        existing_user = db.query(User).filter(User.email == request.email).first()
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User account already exists"
            )

        # Create user account
        new_user = User(
            email=request.email,
            full_name=request.full_name,
            password_hash=None,  # No password for Lark-only users
            role=invitation.role,
            status=UserStatus.ACTIVE,
            lark_user_id=request.lark_user_id,
            invited_by=invitation.inviter_id,
            solution_type=invitation.solution_type
        )

        db.add(new_user)

        # Update invitation status
        invitation.status = InvitationStatus.ACCEPTED
        invitation.accepted_at = datetime.utcnow()

        db.commit()
        db.refresh(new_user)

        logger.info(f"Auto-created user account for {request.email} from Lark")

        return {
            "id": str(new_user.id),
            "email": new_user.email,
            "full_name": new_user.full_name,
            "role": new_user.role.value,
            "solution_type": new_user.solution_type.value if new_user.solution_type else None,
            "lark_user_id": new_user.lark_user_id,
            "created_at": new_user.created_at.isoformat()
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error auto-creating user from Lark: {e}", exc_info=True)
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create user account"
        )
