"""
Lark service client for sending messages
Uses REST API directly (no SDK) - consistent with lark_auth.py
"""
import logging
import json
import httpx
from typing import Optional, Dict, Any
from datetime import datetime, timedelta

from app.config import settings

logger = logging.getLogger(__name__)


class LarkClient:
    """Client for Lark API operations using REST API"""
    
    def __init__(self):
        self.app_id = settings.LARK_APP_ID
        self.app_secret = settings.LARK_APP_SECRET
        self.lark_host = settings.LARK_DOMAIN
        
        # API endpoints
        self.send_message_uri = "/open-apis/im/v1/messages"
        self.reply_message_uri = "/open-apis/im/v1/messages/{message_id}/reply"
        self.app_token_uri = "/open-apis/auth/v3/app_access_token/internal"
        
        # Token cache
        self._app_access_token: Optional[str] = None
        self._app_token_expires_at: Optional[datetime] = None
    
    async def _get_app_access_token(self) -> str:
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
    
    
    async def send_text_message(
        self,
        receive_id: str,
        content: str,
        receive_id_type: str = "chat_id"
    ) -> Optional[str]:
        """
        Send text message to Lark chat using REST API
        
        Args:
            receive_id: Chat ID, user ID, or email
            content: Message text content
            receive_id_type: Type of receive_id ("chat_id", "user_id", "email", "open_id")
            
        Returns:
            Message ID if successful, None otherwise
        """
        try:
            # Get app access token
            token = await self._get_app_access_token()
            
            # Build request
            url = f"{self.lark_host}{self.send_message_uri}"
            params = {"receive_id_type": receive_id_type}
            headers = {
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json; charset=utf-8"
            }
            payload = {
                "receive_id": receive_id,
                "msg_type": "text",
                "content": json.dumps({"text": content})
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.post(url, params=params, headers=headers, json=payload)
                response.raise_for_status()
                
                data = response.json()
                if data.get("code") != 0:
                    logger.error(f"Failed to send message: {data}")
                    return None
                
                message_id = data["data"]["message_id"]
                logger.info(f"Sent message {message_id} to {receive_id}")
                return message_id
            
        except Exception as e:
            logger.error(f"Error sending message: {e}")
            return None
    
    
    async def send_markdown_message(
        self,
        receive_id: str,
        content: str,
        receive_id_type: str = "chat_id",
        title: str = ""
    ) -> Optional[str]:
        """
        Send markdown/rich text message to Lark chat using REST API

        Uses the "post" message type with "md" tag for proper markdown rendering.
        Supports Lark markdown syntax including:
        - **bold**, *italic*, ~~strikethrough~~, ~underline~
        - [hyperlinks](url)
        - @mentions using <at user_id="xxx">name</at>
        - Code blocks with ```language
        - Ordered/unordered lists
        - Quotes with >

        Args:
            receive_id: Chat ID, user ID, or email
            content: Markdown content
            receive_id_type: Type of receive_id
            title: Optional title for the post

        Returns:
            Message ID if successful, None otherwise
        """
        try:
            # Get app access token
            token = await self._get_app_access_token()

            # Build request
            url = f"{self.lark_host}{self.send_message_uri}"
            params = {"receive_id_type": receive_id_type}
            headers = {
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json; charset=utf-8"
            }

            # Use "post" msg_type with "md" tag for proper markdown rendering
            # Reference: https://open.larksuite.com/document/ukTMukTMukTM/uMDMxEjLzATMx4yMwETM
            payload = {
                "receive_id": receive_id,
                "msg_type": "post",
                "content": json.dumps({
                    "zh_cn": {
                        "title": title,
                        "content": [[{
                            "tag": "md",
                            "text": content
                        }]]
                    }
                })
            }

            async with httpx.AsyncClient() as client:
                response = await client.post(url, params=params, headers=headers, json=payload)
                response.raise_for_status()

                data = response.json()
                if data.get("code") != 0:
                    logger.error(f"Failed to send markdown message: {data}")
                    return None

                message_id = data["data"]["message_id"]
                logger.info(f"Sent markdown message {message_id} to {receive_id}")
                return message_id

        except Exception as e:
            logger.error(f"Error sending markdown message: {e}")
            return None
    
    
    async def send_card_message(
        self,
        receive_id: str,
        card_content: Dict[str, Any],
        receive_id_type: str = "chat_id"
    ) -> Optional[str]:
        """
        Send interactive card message using REST API
        
        Args:
            receive_id: Chat ID
            card_content: Card JSON content
            receive_id_type: Type of receive_id
            
        Returns:
            Message ID if successful, None otherwise
        """
        try:
            # Get app access token
            token = await self._get_app_access_token()
            
            # Build request
            url = f"{self.lark_host}{self.send_message_uri}"
            params = {"receive_id_type": receive_id_type}
            headers = {
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json; charset=utf-8"
            }
            payload = {
                "receive_id": receive_id,
                "msg_type": "interactive",
                "content": json.dumps(card_content)
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.post(url, params=params, headers=headers, json=payload)
                response.raise_for_status()
                
                data = response.json()
                if data.get("code") != 0:
                    logger.error(f"Failed to send card: {data}")
                    return None
                
                message_id = data["data"]["message_id"]
                logger.info(f"Sent card message {message_id} to {receive_id}")
                return message_id
            
        except Exception as e:
            logger.error(f"Error sending card message: {e}")
            return None
    
    
    async def reply_message(
        self,
        message_id: str,
        content: str,
        msg_type: str = "text"
    ) -> Optional[str]:
        """
        Reply to a specific message using REST API
        
        Args:
            message_id: ID of message to reply to
            content: Reply content
            msg_type: Message type ("text", "post", "interactive")
            
        Returns:
            Reply message ID if successful
        """
        try:
            # Get app access token
            token = await self._get_app_access_token()
            
            # Build request
            url = f"{self.lark_host}{self.reply_message_uri.format(message_id=message_id)}"
            headers = {
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json; charset=utf-8"
            }
            
            # Format content based on msg_type
            if msg_type == "text":
                formatted_content = json.dumps({"text": content})
            else:
                formatted_content = content
            
            payload = {
                "msg_type": msg_type,
                "content": formatted_content
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.post(url, headers=headers, json=payload)
                response.raise_for_status()
                
                data = response.json()
                if data.get("code") != 0:
                    logger.error(f"Failed to reply to message: {data}")
                    return None
                
                reply_id = data["data"]["message_id"]
                logger.info(f"Replied to {message_id} with {reply_id}")
                return reply_id
            
        except Exception as e:
            logger.error(f"Error replying to message: {e}")
            return None
    
    
    def get_user_info(self, user_id: str, user_id_type: str = "open_id") -> Optional[Dict[str, Any]]:
        """
        Get user information
        
        Note: This is a placeholder. For full user info, use the Contact API
        or the user info from OAuth flow in lark_auth.py
        
        Args:
            user_id: User ID
            user_id_type: Type of user ID
            
        Returns:
            User info dict or None
        """
        try:
            logger.info(f"Getting user info for {user_id}")
            # Placeholder - full implementation would use Contact API
            return {
                "user_id": user_id,
                "user_type": user_id_type
            }
        except Exception as e:
            logger.error(f"Error getting user info: {e}")
            return None


# Global client instance
lark_client = LarkClient()

