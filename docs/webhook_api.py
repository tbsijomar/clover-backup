#!/usr/bin/env python3
"""
FastAPI Webhook Integration
Handles incoming Lark webhook events and routes to agent
"""

from fastapi import FastAPI, Request, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
import hmac
import hashlib
import os
from datetime import datetime
import logging

from scripts.agent_orchestrator import process_message, stream_message

app = FastAPI(title="Project Clover Agent API")
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Lark app credentials
LARK_APP_SECRET = os.getenv("LARK_APP_SECRET")
LARK_VERIFICATION_TOKEN = os.getenv("LARK_VERIFICATION_TOKEN")


def verify_lark_signature(
    timestamp: str,
    nonce: str,
    encrypt_key: str,
    body: bytes,
    signature: str
) -> bool:
    """Verify Lark webhook signature
    
    Args:
        timestamp: Request timestamp from header
        nonce: Request nonce from header
        encrypt_key: Lark app secret
        body: Raw request body
        signature: Signature from header
    
    Returns:
        True if signature is valid
    """
    # Construct signature string
    sign_str = f"{timestamp}{nonce}{encrypt_key}{body.decode()}"
    
    # Calculate expected signature
    expected_signature = hashlib.sha256(sign_str.encode()).hexdigest()
    
    return hmac.compare_digest(signature, expected_signature)


async def authenticate_lark_user(user_id: str) -> dict:
    """Authenticate and get user info from Lark
    
    Args:
        user_id: Lark user ID
    
    Returns:
        User information with role
    """
    # This would call Lark API to get user profile
    # For now, mock implementation
    from services.lark_auth import LarkAuthClient
    
    lark_auth = LarkAuthClient()
    user_info = await lark_auth.get_user_info(user_id)
    
    # Map job title to role
    job_title = user_info.get("job_title", "").lower()
    
    if "functional consultant" in job_title or "fc" in job_title:
        role = "fc"
    elif "developer" in job_title or "engineer" in job_title:
        role = "developer"
    else:
        role = "fc"  # Default to FC
    
    return {
        "user_id": user_id,
        "name": user_info.get("name"),
        "email": user_info.get("email"),
        "role": role
    }


@app.post("/webhooks/lark/events")
async def handle_lark_webhook(request: Request, background_tasks: BackgroundTasks):
    """Handle incoming Lark webhook events
    
    Supports:
    - URL verification (first-time setup)
    - Message receive events
    - Card action events
    
    Returns:
        JSON response for Lark platform
    """
    # Get headers
    signature = request.headers.get("X-Lark-Signature")
    timestamp = request.headers.get("X-Lark-Request-Timestamp")
    nonce = request.headers.get("X-Lark-Request-Nonce")
    
    # Get raw body
    body = await request.body()
    
    # Verify signature
    if not verify_lark_signature(timestamp, nonce, LARK_APP_SECRET, body, signature):
        logger.warning("Invalid Lark webhook signature")
        raise HTTPException(status_code=401, detail="Invalid signature")
    
    # Parse body
    data = await request.json()
    
    # Handle URL verification (first-time setup)
    if data.get("type") == "url_verification":
        challenge = data.get("challenge")
        return JSONResponse({"challenge": challenge})
    
    # Extract event data
    header = data.get("header", {})
    event_type = header.get("event_type")
    event = data.get("event", {})
    
    # Handle message receive event
    if event_type == "im.message.receive_v1":
        # Extract message details
        sender = event.get("sender", {})
        user_id = sender.get("sender_id", {}).get("user_id")
        
        message = event.get("message", {})
        chat_id = message.get("chat_id")
        message_type = message.get("message_type")
        content = message.get("content")
        
        # Parse content based on message type
        if message_type == "text":
            import json
            content_obj = json.loads(content)
            message_text = content_obj.get("text", "")
        else:
            logger.warning(f"Unsupported message type: {message_type}")
            return JSONResponse({"status": "ok"})
        
        # Authenticate user
        try:
            user_info = await authenticate_lark_user(user_id)
        except Exception as e:
            logger.error(f"User authentication failed: {e}")
            raise HTTPException(status_code=401, detail="Authentication failed")
        
        # Process message through agent (async background task)
        background_tasks.add_task(
            process_and_respond,
            user_info=user_info,
            chat_id=chat_id,
            message_text=message_text
        )
        
        return JSONResponse({"status": "ok"})
    
    # Handle card action event (button clicks)
    elif event_type == "card.action.trigger":
        # Extract action details
        action = event.get("action", {})
        action_value = action.get("value", {})
        user_id = event.get("operator", {}).get("user_id")
        
        # Authenticate user
        user_info = await authenticate_lark_user(user_id)
        
        # Handle different action types
        action_type = action_value.get("action")
        
        if action_type == "run_test":
            # User clicked "Run Test" button
            test_script = action_value.get("test_script")
            chat_id = action_value.get("chat_id")
            
            background_tasks.add_task(
                run_test_action,
                user_info=user_info,
                chat_id=chat_id,
                test_script=test_script
            )
        
        elif action_type == "view_conversation":
            # User clicked "View Conversation" in search results
            conversation_id = action_value.get("conversation_id")
            chat_id = action_value.get("chat_id")
            
            background_tasks.add_task(
                load_conversation_action,
                user_info=user_info,
                chat_id=chat_id,
                conversation_id=conversation_id
            )
        
        return JSONResponse({"status": "ok"})
    
    # Unknown event type
    logger.warning(f"Unknown event type: {event_type}")
    return JSONResponse({"status": "ok"})


async def process_and_respond(user_info: dict, chat_id: str, message_text: str):
    """Process message through agent and send response
    
    Args:
        user_info: Authenticated user information
        chat_id: Lark chat ID
        message_text: User message content
    """
    logger.info(f"Processing message from {user_info['user_id']}: {message_text}")
    
    try:
        result = await process_message(
            user_id=user_info["user_id"],
            user_role=user_info["role"],
            lark_chat_id=chat_id,
            message=message_text
        )
        
        if not result["success"]:
            # Send error message to user
            from services.lark_client import LarkMessageClient
            lark_client = LarkMessageClient()
            await lark_client.send_message(
                chat_id=chat_id,
                content=f"❌ Error: {result['error']}",
                message_type="text"
            )
    
    except Exception as e:
        logger.error(f"Message processing failed: {e}")
        # Send generic error to user
        from services.lark_client import LarkMessageClient
        lark_client = LarkMessageClient()
        await lark_client.send_message(
            chat_id=chat_id,
            content="❌ Sorry, I encountered an error. Please try again.",
            message_type="text"
        )


async def run_test_action(user_info: dict, chat_id: str, test_script: str):
    """Handle test execution action
    
    Args:
        user_info: Authenticated user information
        chat_id: Lark chat ID
        test_script: Test script to execute
    """
    logger.info(f"Running test for {user_info['user_id']}")
    
    # Create a special message to trigger test runner
    message = f"__RUN_TEST__\n{test_script}"
    
    await process_and_respond(user_info, chat_id, message)


async def load_conversation_action(
    user_info: dict,
    chat_id: str,
    conversation_id: str
):
    """Handle load conversation action
    
    Args:
        user_info: Authenticated user information
        chat_id: Lark chat ID
        conversation_id: Conversation ID to load
    """
    logger.info(f"Loading conversation {conversation_id} for {user_info['user_id']}")
    
    # Create a special message to trigger conversation loader
    message = f"__LOAD_CONVERSATION__\n{conversation_id}"
    
    await process_and_respond(user_info, chat_id, message)


@app.get("/health")
async def health_check():
    """Health check endpoint for monitoring"""
    return {
        "status": "healthy",
        "service": "agent-orchestrator",
        "timestamp": datetime.utcnow().isoformat()
    }


@app.post("/agent/invoke")
async def invoke_agent(request: Request):
    """Internal API endpoint for direct agent invocation
    
    Used by other services (e.g., admin console) to invoke agent
    
    Request body:
        {
            "user_id": "string",
            "user_role": "fc" | "developer",
            "lark_chat_id": "string",
            "message": "string",
            "conversation_id": "string" (optional)
        }
    
    Returns:
        Agent response with state
    """
    data = await request.json()
    
    result = await process_message(
        user_id=data["user_id"],
        user_role=data["user_role"],
        lark_chat_id=data["lark_chat_id"],
        message=data["message"],
        conversation_id=data.get("conversation_id")
    )
    
    return JSONResponse(result)


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )
