"""
Lark OAuth Authentication Service
Implements OAuth 2.0 flow using Lark REST API directly (no SDK)
"""
import logging
import httpx
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
from urllib.parse import urlencode

from app.config import settings

logger = logging.getLogger(__name__)


class LarkAuthService:
    """
    Lark OAuth 2.0 authentication service

    Implements the flow:
    1. User sends first message to bot
    2. Bot detects unauthorized user and sends OAuth link
    3. User clicks link and authorizes
    4. Bot receives callback with code
    5. Bot exchanges code for access_token and refresh_token
    6. Bot stores tokens and user info in Redis
    """

    def __init__(self):
        self.app_id = settings.LARK_APP_ID
        self.app_secret = settings.LARK_APP_SECRET
        self.lark_host = settings.LARK_DOMAIN
        self.redirect_uri = settings.LARK_OAUTH_REDIRECT_URI

        # API endpoints
        self.auth_uri = "/open-apis/authen/v1/authorize"
        self.token_uri = "/open-apis/authen/v2/oauth/token"
        self.user_info_uri = "/open-apis/authen/v1/user_info"
        self.app_token_uri = "/open-apis/auth/v3/app_access_token/internal"

        # App access token cache (in-memory is OK for this)
        self._app_access_token: Optional[str] = None
        self._app_token_expires_at: Optional[datetime] = None
    
    async def get_app_access_token(self) -> str:
        """
        Get app_access_token for bot operations
        Caches token until expiration
        
        Returns:
            App access token string
        """
        # Check if we have a valid cached token
        if (self._app_access_token and 
            self._app_token_expires_at and 
            datetime.utcnow() < self._app_token_expires_at):
            return self._app_access_token
        
        # Get new app access token
        url = f"{self.lark_host}{self.app_token_uri}"
        payload = {
            "app_id": self.app_id,
            "app_secret": self.app_secret
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()
            
            data = response.json()
            if data.get("code") != 0:
                raise Exception(f"Failed to get app access token: {data}")
            
            self._app_access_token = data["app_access_token"]
            # Set expiration (default 2 hours, refresh 10 minutes early)
            expires_in = data.get("expire", 7200)
            self._app_token_expires_at = datetime.utcnow() + timedelta(seconds=expires_in - 600)
            
            logger.info("Got new app access token")
            return self._app_access_token
    
    def build_authorization_url(self, state: str) -> str:
        """
        Build OAuth authorization URL
        
        Args:
            state: State parameter for CSRF protection
            
        Returns:
            Authorization URL string
        """
        params = {
            "app_id": self.app_id,
            "redirect_uri": self.redirect_uri,
            "state": state,
            "scope": settings.LARK_OAUTH_SCOPES
        }
        
        auth_url = f"{self.lark_host}{self.auth_uri}?{urlencode(params)}"
        return auth_url
    
    async def exchange_code_for_token(self, code: str) -> Dict[str, Any]:
        """
        Exchange authorization code for access token
        
        Args:
            code: Authorization code from OAuth callback
            
        Returns:
            Token response with access_token, refresh_token, etc.
        """
        url = f"{self.lark_host}{self.token_uri}"
        
        # Include offline_access in scope to ensure refresh_token is returned
        payload = {
            "grant_type": "authorization_code",
            "client_id": self.app_id,
            "client_secret": self.app_secret,
            "code": code,
            "redirect_uri": self.redirect_uri,
            "scope": settings.LARK_OAUTH_SCOPES  # Must include offline_access to get refresh_token
        }
        
        headers = {
            "Content-Type": "application/json"
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            
            data = response.json()
            if data.get("code") != 0:
                error_msg = data.get("error_description", data.get("msg", "Unknown error"))
                raise Exception(f"Failed to exchange code for token: {error_msg}")
            
            # Log token response for debugging (without sensitive tokens)
            logger.info(f"Successfully exchanged code for token")
            logger.info(f"Token response contains: access_token={bool(data.get('access_token'))}, "
                       f"refresh_token={bool(data.get('refresh_token'))}, "
                       f"expires_in={data.get('expires_in')}, "
                       f"scope={data.get('scope')}")
            
            if not data.get("refresh_token"):
                logger.warning("No refresh_token returned in token exchange response. "
                             "Ensure 'offline_access' scope is enabled and user granted it.")
            
            return data
    
    async def get_user_info(self, user_access_token: str) -> Dict[str, Any]:
        """
        Get user information using user_access_token
        
        Args:
            user_access_token: User's access token
            
        Returns:
            User information dict
        """
        url = f"{self.lark_host}{self.user_info_uri}"
        
        headers = {
            "Authorization": f"Bearer {user_access_token}",
            "Content-Type": "application/json"
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=headers)
            response.raise_for_status()
            
            data = response.json()
            if data.get("code") != 0:
                raise Exception(f"Failed to get user info: {data}")
            
            logger.info(f"Got user info for user")
            return data.get("data", {})
    
    def is_user_authenticated(self, user_id: str) -> bool:
        """
        Check if user is authenticated

        Args:
            user_id: Lark user ID

        Returns:
            True if user has valid access token
        """
        from app.services.redis_store import redis_store
        return redis_store.is_authenticated(user_id)
    
    async def store_user_session(
        self,
        user_id: str,
        access_token: str,
        refresh_token: Optional[str],
        expires_in: int,
        user_info: Dict[str, Any]
    ):
        """
        Store user session after successful authentication

        Args:
            user_id: Lark user ID
            access_token: User access token
            refresh_token: Refresh token (optional)
            expires_in: Token expiration in seconds
            user_info: User information from Lark API
        """
        from app.services.redis_store import redis_store
        from app.services.conversation_service import get_conversation_service
        from datetime import timedelta
        
        logger.info(f"Storing session for user {user_id}")
        logger.info(f"User info received: {user_info}")
        logger.info(f"Tokens received: access_token={bool(access_token)}, refresh_token={bool(refresh_token)}, expires_in={expires_in}")
        
        # Store in Redis for quick access
        redis_store.store_session(
            user_id=user_id,
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=expires_in,
            user_info=user_info
        )
        logger.info(f"Stored session for user {user_id} in Redis (refresh_token={'present' if refresh_token else 'MISSING'})")
        
        # Also store/update in database for persistence
        try:
            conversation_service = get_conversation_service()
            
            # Determine user role - check user_info or default to 'fc'
            # Lark doesn't return 'role' field, so we default to 'fc' for functional consultants
            user_role = 'fc'
            
            # Prepare user metadata from Lark user info
            # Use .get() with None default to handle missing fields gracefully
            user_metadata = {
                'name': user_info.get('name'),
                'en_name': user_info.get('en_name'),
                'email': user_info.get('email'),
                'enterprise_email': user_info.get('enterprise_email'),
                'mobile': user_info.get('mobile'),
                'employee_no': user_info.get('employee_no'),
                'tenant_key': user_info.get('tenant_key'),
                'open_id': user_info.get('open_id'),
                'union_id': user_info.get('union_id'),
                'avatar_url': user_info.get('avatar_url'),
                'avatar_thumb': user_info.get('avatar_thumb'),
                'avatar_middle': user_info.get('avatar_middle'),
                'avatar_big': user_info.get('avatar_big'),
                'user_id': user_info.get('user_id')
            }
            
            # Remove None values to keep the JSON clean
            user_metadata = {k: v for k, v in user_metadata.items() if v is not None}
            
            logger.info(f"Prepared user_metadata: {user_metadata}")
            
            # Create or update user session in database
            user_session = await conversation_service.get_or_create_session(
                user_id=user_id,
                user_role=user_role,
                user_metadata=user_metadata
            )
            
            # Update tokens in database session
            from app.database import get_db_context
            from app.models import UserSession
            with get_db_context() as db:
                db_session = db.query(UserSession).filter(UserSession.id == user_session.id).first()
                if db_session:
                    db_session.lark_access_token = access_token
                    db_session.lark_refresh_token = refresh_token
                    db_session.token_expires_at = datetime.utcnow() + timedelta(seconds=expires_in)
                    db_session.user_metadata = user_metadata
                    db.commit()
                    logger.info(f"Updated tokens and user_metadata in database for user {user_id}")
                    logger.info(f"Database verification - lark_refresh_token stored: {bool(db_session.lark_refresh_token)}")
                    if not refresh_token:
                        logger.warning(f"WARNING: refresh_token is None/empty for user {user_id}. "
                                     "User will need to re-authenticate when access_token expires.")
                else:
                    logger.warning(f"Could not find user session {user_session.id} in database")
                    
            logger.info(f"Stored/updated user session in database for user {user_id}")
            
        except Exception as e:
            logger.error(f"Failed to store user session in database: {e}", exc_info=True)
            # Don't fail the whole operation if database storage fails
            # Redis storage succeeded, so user can still authenticate
    
    def get_user_session(self, user_id: str) -> Optional[Dict[str, Any]]:
        """
        Get user session data

        Args:
            user_id: Lark user ID

        Returns:
            Session dict or None
        """
        from app.services.redis_store import redis_store
        return redis_store.get_session(user_id)
    
    async def refresh_user_token(self, user_id: str) -> bool:
        """
        Refresh user access token using refresh_token

        Args:
            user_id: Lark user ID

        Returns:
            True if refresh succeeded
        """
        from app.services.redis_store import redis_store
        from app.database import get_db_context
        from app.models import UserSession

        session = redis_store.get_session(user_id)
        if not session or not session.get("refresh_token"):
            logger.warning(f"Cannot refresh token for user {user_id}: no refresh_token in Redis session")
            # Try to get from database as fallback
            try:
                with get_db_context() as db:
                    db_session = db.query(UserSession).filter(UserSession.user_id == user_id).first()
                    if db_session and db_session.lark_refresh_token:
                        logger.info(f"Found refresh_token in database for user {user_id}, using it")
                        refresh_token = db_session.lark_refresh_token
                    else:
                        logger.error(f"No refresh_token found in database either for user {user_id}")
                        return False
            except Exception as e:
                logger.error(f"Error fetching refresh_token from database: {e}")
                return False
        else:
            refresh_token = session["refresh_token"]

        url = f"{self.lark_host}{self.token_uri}"

        payload = {
            "grant_type": "refresh_token",
            "client_id": self.app_id,
            "client_secret": self.app_secret,
            "refresh_token": refresh_token,
            "scope": settings.LARK_OAUTH_SCOPES  # Include offline_access to get new refresh_token
        }

        headers = {
            "Content-Type": "application/json"
        }

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(url, json=payload, headers=headers)
                response.raise_for_status()

                data = response.json()
                if data.get("code") != 0:
                    logger.error(f"Failed to refresh token: {data}")
                    return False

                # Update session with new tokens
                new_access_token = data.get("access_token")
                new_refresh_token = data.get("refresh_token")
                expires_in = data.get("expires_in", 7200)

                # Update session in Redis
                updates = {
                    "access_token": new_access_token,
                    "expires_in": expires_in
                }
                if new_refresh_token:
                    updates["refresh_token"] = new_refresh_token

                redis_store.update_session(user_id, updates)
                
                # Also update in database for persistence
                try:
                    with get_db_context() as db:
                        db_session = db.query(UserSession).filter(UserSession.user_id == user_id).first()
                        if db_session:
                            db_session.lark_access_token = new_access_token
                            if new_refresh_token:
                                db_session.lark_refresh_token = new_refresh_token
                            db_session.token_expires_at = datetime.utcnow() + timedelta(seconds=expires_in)
                            db.commit()
                            logger.info(f"Updated refreshed tokens in database for user {user_id}")
                except Exception as e:
                    logger.error(f"Error updating refreshed tokens in database: {e}")

                logger.info(f"Refreshed token for user {user_id} (new_refresh_token={'present' if new_refresh_token else 'not returned'})")
                return True

        except Exception as e:
            logger.error(f"Error refreshing token: {e}")
            return False
    
    async def send_auth_required_message(self, user_id: str, chat_id: str, state: str) -> bool:
        """
        Send authentication required message to user with OAuth link
        
        Args:
            user_id: Lark user ID  
            chat_id: Chat ID to send message to
            state: State parameter for OAuth flow
            
        Returns:
            True if message sent successfully
        """
        auth_url = self.build_authorization_url(state)
        
        # Build message content
        message = f"""👋 Welcome to Project Clover!

Before I can assist you, please authorize this bot to access your Lark account.

🔐 **Click here to authorize**: {auth_url}

After authorization, you can start asking me questions about your documentation!"""
        
        # Send message using REST API
        try:
            app_token = await self.get_app_access_token()
            
            url = f"{self.lark_host}/open-apis/im/v1/messages"
            params = {"receive_id_type": "chat_id"}
            
            content = {
                "text": message
            }
            
            payload = {
                "receive_id": chat_id,
                "msg_type": "text",
                "content": str(content).replace("'", '"')  # Convert to JSON string
            }
            
            headers = {
                "Authorization": f"Bearer {app_token}",
                "Content-Type": "application/json; charset=utf-8"
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.post(url, params=params, json=payload, headers=headers)
                response.raise_for_status()
                
                data = response.json()
                if data.get("code") == 0:
                    logger.info(f"Sent auth required message to chat {chat_id}")
                    return True
                else:
                    logger.error(f"Failed to send auth message: {data}")
                    return False
        
        except Exception as e:
            logger.error(f"Error sending auth message: {e}")
            return False


# Global instance
lark_auth_service = LarkAuthService()
