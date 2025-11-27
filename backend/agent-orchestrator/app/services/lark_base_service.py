"""
Lark Base Service for User Profile Management
High-level service for managing user profiles in Lark Base
"""
import logging
from typing import Optional, List
from datetime import datetime

from app.services.mcp_client import mcp_client, MCPContext
from app.services.data_models import UserProfile
from app.config import settings

logger = logging.getLogger(__name__)


class LarkBaseService:
    """
    Service for managing user profiles in Lark Base
    Provides high-level CRUD operations using MCP client
    """
    
    def __init__(self):
        self.app_token = settings.LARK_BASE_APP_TOKEN
        self.table_id = settings.LARK_BASE_TABLE_ID
    
    async def get_user_profile(
        self,
        lark_user_id: str,
        lark_user_name: str
    ) -> Optional[UserProfile]:
        """
        Retrieve user profile from Lark Base

        Args:
            lark_user_id: Lark user ID
            lark_user_name: Lark display name (for fallback)

        Returns:
            UserProfile if found, None otherwise
        """
        import asyncio
        import warnings
        
        # Suppress GeneratorExit and RuntimeError warnings from MCP timeout cleanup
        warnings.filterwarnings('ignore', category=RuntimeWarning, message='.*async generator.*')
        
        try:
            # Add 5-second timeout to prevent hanging
            # Increased from 3s to allow for network latency
            async with asyncio.timeout(5):
                async with MCPContext():
                    # Search for user by user_id field
                    records = await mcp_client.search_base_records(
                        app_token=self.app_token,
                        table_id=self.table_id,
                        filter_conditions={
                            "field_name": "user_id",
                            "operator": "is",
                            "value": lark_user_id
                        }
                    )

                    if records:
                        # Return first matching record
                        record = records[0]
                        profile = UserProfile.from_lark_base_record(
                            record=record,
                            user_id=lark_user_id,
                            user_name=lark_user_name
                        )
                        logger.info(f"Retrieved profile for user {lark_user_id}")
                        return profile
                    else:
                        logger.info(f"No profile found for user {lark_user_id}")
                        return None

        except asyncio.TimeoutError:
            logger.warning(f"MCP connection timeout when retrieving profile for {lark_user_id}")
            # Return None to indicate profile couldn't be retrieved
            # The caller should handle this gracefully
            return None
        except (RuntimeError, ConnectionError, GeneratorExit) as e:
            # Suppress MCP context manager cleanup errors
            logger.debug(f"MCP connection cleanup for {lark_user_id}: {type(e).__name__}")
            # Return None for connection errors
            return None
        except Exception as e:
            logger.error(f"Error retrieving user profile for {lark_user_id}: {e}", exc_info=True)
            return None
    
    async def create_user_profile(self, profile: UserProfile) -> bool:
        """
        Create a new user profile in Lark Base
        
        Args:
            profile: UserProfile to create
            
        Returns:
            Success status
        """
        try:
            async with MCPContext():
                # Convert profile to Base record format
                record_data = profile.to_lark_base_record()
                
                result = await mcp_client.create_base_record(
                    app_token=self.app_token,
                    table_id=self.table_id,
                    fields=record_data["fields"]
                )
                
                logger.info(f"Created profile for user {profile.lark_user_id}")
                return True
                
        except Exception as e:
            logger.error(f"Error creating user profile: {e}")
            return False
    
    async def update_user_profile(
        self,
        profile: UserProfile,
        record_id: Optional[str] = None
    ) -> bool:
        """
        Update existing user profile in Lark Base
        
        Args:
            profile: Updated UserProfile
            record_id: Optional record ID (will search if not provided)
            
        Returns:
            Success status
        """
        try:
            async with MCPContext():
                # If record_id not provided, search for it
                if not record_id:
                    records = await mcp_client.search_base_records(
                        app_token=self.app_token,
                        table_id=self.table_id,
                        filter_conditions={
                            "field_name": "user_id",
                            "operator": "is",
                            "value": profile.lark_user_id
                        }
                    )
                    
                    if not records:
                        logger.warning(f"No existing profile found for {profile.lark_user_id}, creating new one")
                        return await self.create_user_profile(profile)
                    
                    record_id = records[0].get("record_id")
                
                # Update profile timestamp
                profile.updated_at = datetime.utcnow()
                
                # Convert profile to Base record format
                record_data = profile.to_lark_base_record()
                
                result = await mcp_client.update_base_record(
                    app_token=self.app_token,
                    table_id=self.table_id,
                    record_id=record_id,
                    fields=record_data["fields"]
                )
                
                logger.info(f"Updated profile for user {profile.lark_user_id}")
                return True
                
        except Exception as e:
            logger.error(f"Error updating user profile: {e}")
            return False
    
    async def save_user_profile(self, profile: UserProfile) -> bool:
        """
        Create or update user profile (upsert operation)
        
        Args:
            profile: UserProfile to save
            
        Returns:
            Success status
        """
        try:
            # Check if profile exists
            existing_profile = await self.get_user_profile(
                lark_user_id=profile.lark_user_id,
                lark_user_name=profile.lark_user_name
            )
            
            if existing_profile:
                # Update existing profile
                return await self.update_user_profile(profile)
            else:
                # Create new profile
                return await self.create_user_profile(profile)
                
        except Exception as e:
            logger.error(f"Error saving user profile: {e}")
            return False
    
    async def delete_user_profile(self, lark_user_id: str) -> bool:
        """
        Delete user profile from Lark Base
        Note: This is a soft delete - sets profile_completed to False
        
        Args:
            lark_user_id: Lark user ID
            
        Returns:
            Success status
        """
        try:
            # Get existing profile
            profile = await self.get_user_profile(
                lark_user_id=lark_user_id,
                lark_user_name=""
            )
            
            if not profile:
                logger.warning(f"No profile found to delete for {lark_user_id}")
                return False
            
            # Mark as incomplete (soft delete)
            profile.profile_completed = False
            profile.updated_at = datetime.utcnow()
            
            return await self.update_user_profile(profile)
            
        except Exception as e:
            logger.error(f"Error deleting user profile: {e}")
            return False
    
    async def list_all_profiles(self) -> List[UserProfile]:
        """
        List all user profiles in Lark Base
        
        Returns:
            List of UserProfile objects
        """
        try:
            async with MCPContext():
                records = await mcp_client.search_base_records(
                    app_token=self.app_token,
                    table_id=self.table_id
                )
                
                profiles = []
                for record in records:
                    fields = record.get("fields", {})
                    user_id = fields.get("user_id", "")
                    user_name = fields.get("full_name", "")
                    
                    if user_id:
                        profile = UserProfile.from_lark_base_record(
                            record=record,
                            user_id=user_id,
                            user_name=user_name
                        )
                        profiles.append(profile)
                
                logger.info(f"Retrieved {len(profiles)} profiles from Lark Base")
                return profiles
                
        except Exception as e:
            logger.error(f"Error listing profiles: {e}")
            return []
    
    async def search_profiles_by_company(self, company: str) -> List[UserProfile]:
        """
        Search profiles by company name
        
        Args:
            company: Company name to search for
            
        Returns:
            List of matching UserProfile objects
        """
        try:
            async with MCPContext():
                records = await mcp_client.search_base_records(
                    app_token=self.app_token,
                    table_id=self.table_id,
                    filter_conditions={
                        "field_name": "company",
                        "operator": "is",
                        "value": company
                    }
                )
                
                profiles = []
                for record in records:
                    fields = record.get("fields", {})
                    user_id = fields.get("user_id", "")
                    user_name = fields.get("full_name", "")
                    
                    if user_id:
                        profile = UserProfile.from_lark_base_record(
                            record=record,
                            user_id=user_id,
                            user_name=user_name
                        )
                        profiles.append(profile)
                
                logger.info(f"Found {len(profiles)} profiles for company {company}")
                return profiles
                
        except Exception as e:
            logger.error(f"Error searching profiles by company: {e}")
            return []
    
    async def get_profile_statistics(self) -> dict:
        """
        Get statistics about user profiles
        
        Returns:
            Dictionary with profile statistics
        """
        try:
            profiles = await self.list_all_profiles()
            
            stats = {
                "total_profiles": len(profiles),
                "completed_profiles": sum(1 for p in profiles if p.profile_completed),
                "incomplete_profiles": sum(1 for p in profiles if not p.profile_completed),
                "companies": {},
                "departments": {},
                "total_clients": 0
            }
            
            # Count by company
            for profile in profiles:
                if profile.company:
                    stats["companies"][profile.company] = stats["companies"].get(profile.company, 0) + 1
                
                if profile.department:
                    stats["departments"][profile.department] = stats["departments"].get(profile.department, 0) + 1
                
                stats["total_clients"] += len(profile.handled_clients)
            
            logger.info(f"Generated profile statistics: {stats}")
            return stats
            
        except Exception as e:
            logger.error(f"Error getting profile statistics: {e}")
            return {
                "total_profiles": 0,
                "completed_profiles": 0,
                "incomplete_profiles": 0,
                "companies": {},
                "departments": {},
                "total_clients": 0
            }


# Global Lark Base service instance
lark_base_service = LarkBaseService()
