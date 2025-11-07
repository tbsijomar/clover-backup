"""
Lark webhook event handlers
"""
import logging
import json
import hashlib
import hmac
import secrets
from typing import Dict, Any, Optional
from fastapi import APIRouter, Request, HTTPException, status
from pydantic import BaseModel

from app.config import settings
from app.services.agent_graph import process_message
from app.services.lark_auth import lark_auth_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


class LarkEventChallenge(BaseModel):
    """Lark URL verification challenge"""
    challenge: str
    token: str
    type: str


class LarkEventHeader(BaseModel):
    """Lark event header"""
    event_id: str
    event_type: str
    create_time: str
    token: str
    app_id: str
    tenant_key: str


class LarkMessageSender(BaseModel):
    """Message sender information"""
    sender_id: dict
    sender_type: str
    tenant_key: str


class LarkMessageContent(BaseModel):
    """Message content"""
    text: str


class LarkMessage(BaseModel):
    """Lark message data"""
    message_id: str
    root_id: Optional[str] = None
    parent_id: Optional[str] = None
    create_time: str
    chat_id: str
    chat_type: str
    message_type: str
    content: str


class LarkEvent(BaseModel):
    """Lark event structure"""
    sender: LarkMessageSender
    message: LarkMessage


class LarkEventRequest(BaseModel):
    """Complete Lark event request"""
    schema_: str = None
    header: LarkEventHeader
    event: LarkEvent


def verify_lark_signature(timestamp: str, nonce: str, encrypt_key: str, body: str, signature: str) -> bool:
    """
    Verify Lark webhook signature
    
    Args:
        timestamp: Request timestamp
        nonce: Request nonce
        encrypt_key: Lark encrypt key
        body: Request body
        signature: Request signature
        
    Returns:
        True if signature is valid
    """
    if not encrypt_key:
        logger.warning("No encrypt key configured, skipping signature verification")
        return True
    
    # Build signature string
    sign_str = f"{timestamp}{nonce}{encrypt_key}{body}"
    
    # Calculate signature
    calculated_signature = hashlib.sha256(sign_str.encode()).hexdigest()
    
    return hmac.compare_digest(calculated_signature, signature)


@router.post("/lark/events")
async def handle_lark_event(request: Request):
    """
    Handle incoming Lark bot events
    
    This endpoint receives webhooks from Lark for:
    - Message received events
    - URL verification challenges
    - Other bot interactions
    """
    try:
        # Get request body
        body = await request.body()
        body_str = body.decode("utf-8")
        
        # Parse JSON
        data = json.loads(body_str)
        
        logger.info(f"Received Lark event: {data.get('header', {}).get('event_type', 'unknown')}")
        
        # Handle URL verification challenge
        if data.get("type") == "url_verification":
            challenge = data.get("challenge")
            logger.info(f"URL verification challenge received: {challenge}")
            return {"challenge": challenge}
        
        # Verify signature if encrypt key is configured
        if settings.LARK_WEBHOOK_ENCRYPT_KEY:
            headers = request.headers
            timestamp = headers.get("X-Lark-Request-Timestamp", "")
            nonce = headers.get("X-Lark-Request-Nonce", "")
            signature = headers.get("X-Lark-Signature", "")
            
            if not verify_lark_signature(
                timestamp,
                nonce,
                settings.LARK_WEBHOOK_ENCRYPT_KEY,
                body_str,
                signature
            ):
                logger.error("Invalid Lark signature")
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid signature"
                )
        
        # Verify token
        token = data.get("header", {}).get("token")
        if settings.LARK_WEBHOOK_VERIFICATION_TOKEN:
            if token != settings.LARK_WEBHOOK_VERIFICATION_TOKEN:
                logger.error(f"Invalid token: {token}")
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid token"
                )
        
        # Handle message received event
        event_type = data.get("header", {}).get("event_type")
        
        if event_type == "im.message.receive_v1":
            await handle_message_received(data)
        else:
            logger.info(f"Unhandled event type: {event_type}")
        
        # Return success response
        return {"code": 0, "msg": "success"}
        
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in request: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid JSON"
        )
    except Exception as e:
        logger.error(f"Error handling Lark event: {e}", exc_info=True)
        # Return success to prevent retries for application errors
        return {"code": 0, "msg": "success"}


async def handle_message_received(data: Dict[str, Any]) -> None:
    """
    Handle message received event
    
    Args:
        data: Lark event data
    """
    try:
        event = data.get("event", {})
        sender = event.get("sender", {})
        message = event.get("message", {})
        
        # Extract message details
        message_id = message.get("message_id")
        chat_id = message.get("chat_id")
        chat_type = message.get("chat_type")
        message_type = message.get("message_type")
        content_str = message.get("content", "{}")
        
        # Extract user info
        sender_id = sender.get("sender_id", {})
        open_id = sender_id.get("open_id")
        user_id = sender_id.get("user_id", open_id)
        
        logger.info(f"Message received from {user_id} in chat {chat_id}")
        
        # Parse message content
        try:
            content = json.loads(content_str)
            text = content.get("text", "")
        except json.JSONDecodeError:
            logger.error(f"Failed to parse message content: {content_str}")
            text = content_str
        
        # Skip empty messages
        if not text or not text.strip():
            logger.info("Skipping empty message")
            return
        
        # Check if user is authenticated
        if not lark_auth_service.is_user_authenticated(user_id):
            logger.info(f"User {user_id} not authenticated, sending auth link")
            
            # Generate state for OAuth flow
            state = secrets.token_urlsafe(32)
            
            # Send authentication required message with OAuth link
            auth_url = f"{settings.LARK_DOMAIN.replace('https://open.larksuite.com', 'http://localhost:8002')}/oauth/authorize?user_id={user_id}&chat_id={chat_id}"
            
            message_text = f"""👋 Welcome to Project Clover!

Before I can assist you, please authorize this bot to access your Lark account.

🔐 **Click here to authorize**: {auth_url}

After authorization, you can start asking me questions about your documentation!"""
            
            # Send message via Lark API
            from app.services.lark_client import lark_client
            await lark_client.send_text_message(
                receive_id=chat_id,
                content=message_text,
                receive_id_type="chat_id"
            )
            
            logger.info(f"Sent auth link to user {user_id}")
            return
        
        # User is authenticated, proceed with normal flow
        logger.info(f"User {user_id} is authenticated, processing message")
        
        # Determine user role (default to "fc" for now)
        # TODO: Implement proper role detection from Lark user info
        user_role = "fc"
        
        # Process message through agent
        logger.info(f"Processing message: '{text[:100]}...'")
        
        result = await process_message(
            user_id=user_id,
            user_role=user_role,
            lark_chat_id=chat_id,
            message=text,
            lark_message_id=message_id
        )
        
        if result["success"]:
            logger.info(f"Message processed successfully: {result['conversation_id']}")
        else:
            logger.error(f"Message processing failed: {result.get('error')}")
        
    except Exception as e:
        logger.error(f"Error handling message received: {e}", exc_info=True)


@router.get("/lark/health")
async def lark_webhook_health():
    """Health check for Lark webhook"""
    return {
        "status": "healthy",
        "webhook": "active",
        "verification_token_configured": bool(settings.LARK_WEBHOOK_VERIFICATION_TOKEN),
        "encrypt_key_configured": bool(settings.LARK_WEBHOOK_ENCRYPT_KEY)
    }
