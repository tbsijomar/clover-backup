"""
User Profile Service
Handles database operations for user profiles
"""
import logging
from typing import Optional
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.models import UserProfile as DBUserProfile, UserSession
from app.services.data_models import UserProfile

logger = logging.getLogger(__name__)


class ProfileService:
    """Service for managing user profiles in PostgreSQL"""
    
    async def get_user_profile(self, user_id: str) -> Optional[UserProfile]:
        """
        Retrieve user profile from database
        
        Args:
            user_id: Lark user ID
            
        Returns:
            UserProfile if found, None otherwise
        """
        db = next(get_db())
        try:
            # Query profile by user_id
            db_profile = db.query(DBUserProfile).filter(
                DBUserProfile.user_id == user_id
            ).first()
            
            if db_profile:
                logger.info(f"Retrieved profile for user {user_id} from database")
                return UserProfile(
                    lark_user_id=db_profile.user_id,
                    lark_user_name=db_profile.user_name or user_id,
                    company=db_profile.company,
                    role=db_profile.role,
                    department=db_profile.department,
                    handled_clients=db_profile.handled_clients or [],
                    additional_info=db_profile.additional_info,
                    profile_completed=db_profile.profile_completed,
                    created_at=db_profile.created_at,
                    updated_at=db_profile.updated_at
                )
            else:
                logger.info(f"No profile found for user {user_id}")
                return None
                
        except Exception as e:
            logger.error(f"Error retrieving user profile: {e}", exc_info=True)
            return None
        finally:
            db.close()
    
    async def create_user_profile(
        self,
        user_id: str,
        user_session_id: UUID,
        user_name: Optional[str] = None,
        company: Optional[str] = None,
        role: Optional[str] = None,
        department: Optional[str] = None,
        handled_clients: Optional[list] = None,
        additional_info: Optional[str] = None
    ) -> Optional[UserProfile]:
        """
        Create a new user profile in database
        
        Args:
            user_id: Lark user ID
            user_session_id: User session UUID
            user_name: Lark display name
            company: Company name
            role: Job role
            department: Department
            handled_clients: List of handled clients
            additional_info: Additional information
            
        Returns:
            Created UserProfile or None if failed
        """
        db = next(get_db())
        try:
            # Check if user session exists
            user_session = db.query(UserSession).filter(
                UserSession.id == user_session_id
            ).first()
            
            if not user_session:
                logger.error(f"User session {user_session_id} not found")
                return None
            
            # Create profile
            db_profile = DBUserProfile(
                user_session_id=user_session_id,
                user_id=user_id,
                user_name=user_name,
                company=company,
                role=role,
                department=department,
                handled_clients=handled_clients or [],
                additional_info=additional_info,
                profile_completed=bool(company and role and department)
            )
            
            db.add(db_profile)
            db.commit()
            db.refresh(db_profile)
            
            logger.info(f"Created profile for user {user_id}")
            
            return UserProfile(
                lark_user_id=db_profile.user_id,
                lark_user_name=db_profile.user_name or user_id,
                company=db_profile.company,
                role=db_profile.role,
                department=db_profile.department,
                handled_clients=db_profile.handled_clients or [],
                additional_info=db_profile.additional_info,
                profile_completed=db_profile.profile_completed,
                created_at=db_profile.created_at,
                updated_at=db_profile.updated_at
            )
            
        except IntegrityError as e:
            db.rollback()
            logger.warning(f"Profile already exists for user {user_id}")
            # Return existing profile
            return await self.get_user_profile(user_id)
        except Exception as e:
            db.rollback()
            logger.error(f"Error creating user profile: {e}", exc_info=True)
            return None
        finally:
            db.close()
    
    async def update_user_profile(
        self,
        user_id: str,
        company: Optional[str] = None,
        role: Optional[str] = None,
        department: Optional[str] = None,
        handled_clients: Optional[list] = None,
        additional_info: Optional[str] = None
    ) -> Optional[UserProfile]:
        """
        Update existing user profile
        
        Args:
            user_id: Lark user ID
            company: Company name (optional)
            role: Job role (optional)
            department: Department (optional)
            handled_clients: List of handled clients (optional)
            additional_info: Additional information (optional)
            
        Returns:
            Updated UserProfile or None if failed
        """
        db = next(get_db())
        try:
            # Get existing profile
            db_profile = db.query(DBUserProfile).filter(
                DBUserProfile.user_id == user_id
            ).first()
            
            if not db_profile:
                logger.warning(f"Profile not found for user {user_id}")
                return None
            
            # Update fields if provided
            if company is not None:
                db_profile.company = company
            if role is not None:
                db_profile.role = role
            if department is not None:
                db_profile.department = department
            if handled_clients is not None:
                # Merge with existing clients (avoid duplicates)
                existing = set(db_profile.handled_clients or [])
                new_clients = set(handled_clients)
                db_profile.handled_clients = list(existing.union(new_clients))
            if additional_info is not None:
                db_profile.additional_info = additional_info
            
            # Update completion status
            db_profile.profile_completed = bool(
                db_profile.company and 
                db_profile.role and 
                db_profile.department
            )
            
            db.commit()
            db.refresh(db_profile)
            
            logger.info(f"Updated profile for user {user_id}")
            
            return UserProfile(
                lark_user_id=db_profile.user_id,
                lark_user_name=db_profile.user_name or user_id,
                company=db_profile.company,
                role=db_profile.role,
                department=db_profile.department,
                handled_clients=db_profile.handled_clients or [],
                additional_info=db_profile.additional_info,
                profile_completed=db_profile.profile_completed,
                created_at=db_profile.created_at,
                updated_at=db_profile.updated_at
            )
            
        except Exception as e:
            db.rollback()
            logger.error(f"Error updating user profile: {e}", exc_info=True)
            return None
        finally:
            db.close()


# Global profile service instance
profile_service = ProfileService()
