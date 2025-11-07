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
    6. Bot stores tokens and user info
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
        
        # In-memory storage (should be moved to database in production)
        self._app_access_token: Optional[str] = None
        self._app_token_expires_at: Optional[datetime] = None
        self._user_sessions: Dict[str, Dict[str, Any]] = {}
    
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
        
        payload = {
            "grant_type": "authorization_code",
            "client_id": self.app_id,
            "client_secret": self.app_secret,
            "code": code,
            "redirect_uri": self.redirect_uri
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
            
            logger.info(f"Successfully exchanged code for token")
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
        session = self._user_sessions.get(user_id)
        if not session:
            return False
        
        # Check if token is expired
        expires_at = session.get("expires_at")
        if expires_at and datetime.utcnow() < expires_at:
            return True
        
        return False
    
    def store_user_session(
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
            user_info: User information
        """
        self._user_sessions[user_id] = {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "expires_at": datetime.utcnow() + timedelta(seconds=expires_in),
            "user_info": user_info,
            "created_at": datetime.utcnow()
        }
        
        logger.info(f"Stored session for user {user_id}")
    
    def get_user_session(self, user_id: str) -> Optional[Dict[str, Any]]:
        """
        Get user session data
        
        Args:
            user_id: Lark user ID
            
        Returns:
            Session dict or None
        """
        return self._user_sessions.get(user_id)
    
    async def refresh_user_token(self, user_id: str) -> bool:
        """
        Refresh user access token using refresh_token
        
        Args:
            user_id: Lark user ID
            
        Returns:
            True if refresh succeeded
        """
        session = self._user_sessions.get(user_id)
        if not session or not session.get("refresh_token"):
            return False
        
        url = f"{self.lark_host}{self.token_uri}"
        
        payload = {
            "grant_type": "refresh_token",
            "client_id": self.app_id,
            "client_secret": self.app_secret,
            "refresh_token": session["refresh_token"]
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
                access_token = data.get("access_token")
                refresh_token = data.get("refresh_token")
                expires_in = data.get("expires_in", 7200)
                
                session["access_token"] = access_token
                if refresh_token:
                    session["refresh_token"] = refresh_token
                session["expires_at"] = datetime.utcnow() + timedelta(seconds=expires_in)
                
                logger.info(f"Refreshed token for user {user_id}")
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
