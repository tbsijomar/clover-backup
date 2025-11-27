"""
Lark webhook event handlers
"""
import logging
import json
import hashlib
import hmac
import secrets
import base64
from typing import Dict, Any, Optional
from Crypto.Cipher import AES
from Crypto.Util.Padding import unpad
from fastapi import APIRouter, Request, HTTPException, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.config import settings
from app.services.agent_graph import process_message
from app.services.lark_auth import lark_auth_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


def decrypt_lark_event(encrypt_key: str, encrypted_str: str) -> str:
    """
    Decrypt Lark encrypted event data
    
    Args:
        encrypt_key: Lark encrypt key
        encrypted_str: Base64 encoded encrypted string
        
    Returns:
        Decrypted JSON string
    """
    # Hash the encrypt key with SHA256 to get the AES key
    key = hashlib.sha256(encrypt_key.encode()).digest()
    
    # Decode the base64 encrypted string
    encrypted_data = base64.b64decode(encrypted_str)
    
    # Extract IV (first 16 bytes) and ciphertext
    iv = encrypted_data[:16]
    ciphertext = encrypted_data[16:]
    
    # Decrypt using AES-256-CBC
    cipher = AES.new(key, AES.MODE_CBC, iv)
    decrypted_data = unpad(cipher.decrypt(ciphertext), AES.block_size)
    
    return decrypted_data.decode('utf-8')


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
        
        # Log raw request for debugging
        logger.info(f"Raw request body: {body_str[:500]}")
        logger.info(f"Content-Type: {request.headers.get('content-type')}")
        
        # Handle empty body
        if not body_str or body_str.strip() == "":
            logger.warning("Received empty request body")
            return JSONResponse(
                content={"code": 0, "msg": "success"},
                status_code=200,
                media_type="application/json; charset=utf-8"
            )
        
        # Parse JSON
        data = json.loads(body_str)
        
        # Check if the request is encrypted
        if "encrypt" in data:
            logger.info("Received encrypted Lark event, decrypting...")
            if not settings.LARK_WEBHOOK_ENCRYPT_KEY:
                logger.error("Received encrypted event but no encrypt key configured")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Encrypt key not configured"
                )
            
            # Decrypt the event
            encrypted_str = data["encrypt"]
            decrypted_str = decrypt_lark_event(settings.LARK_WEBHOOK_ENCRYPT_KEY, encrypted_str)
            logger.info(f"Decrypted event: {decrypted_str[:500]}")
            
            # Parse the decrypted JSON
            data = json.loads(decrypted_str)
        
        logger.info(f"Received Lark event: {data.get('header', {}).get('event_type', 'unknown')}")
        
        # Handle URL verification challenge
        if data.get("type") == "url_verification":
            challenge = data.get("challenge")
            logger.info(f"URL verification challenge received: {challenge}")
            return JSONResponse(
                content={"challenge": challenge},
                status_code=200,
                media_type="application/json; charset=utf-8"
            )
        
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
        elif event_type == "application.bot.menu_v6":
            await handle_bot_added(data)
        elif event_type == "card.action.trigger":
            await handle_card_action(data)
        elif event_type == "p2p_chat_create":
            await handle_p2p_chat_create(data)
        else:
            logger.info(f"Unhandled event type: {event_type}")
        
        # Return success response
        return JSONResponse(
            content={"code": 0, "msg": "success"},
            status_code=200,
            media_type="application/json"
        )
        
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in request: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid JSON"
        )
    except Exception as e:
        logger.error(f"Error handling Lark event: {e}", exc_info=True)
        # Return success to prevent retries for application errors
        return JSONResponse(
            content={"code": 0, "msg": "success"},
            status_code=200,
            media_type="application/json"
        )


async def handle_message_received(data: Dict[str, Any]) -> None:
    """
    Handle message received event

    Args:
        data: Lark event data
    """
    try:
        # Extract event ID for deduplication
        event_id = data.get("header", {}).get("event_id")

        # Check if this event has already been processed
        from app.services.redis_store import redis_store
        if event_id and redis_store.is_event_processed(event_id):
            logger.info(f"Event {event_id} already processed, skipping duplicate")
            return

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

        # Mark event as processed to prevent duplicate processing
        if event_id:
            redis_store.mark_event_processed(event_id)
        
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
        
        # Handle /start command
        if text.strip().lower() == "/start":
            # Check if user is already authenticated
            if lark_auth_service.is_user_authenticated(user_id):
                logger.info(f"User {user_id} already authenticated, skipping /start")
                from app.services.lark_client import lark_client
                await lark_client.send_text_message(
                    receive_id=chat_id,
                    content="You're already authenticated! How can I help you today?",
                    receive_id_type="chat_id"
                )
                return
            
            logger.info(f"User {user_id} initiated /start command")
            
            # Build authorization URL
            auth_url = f"http://103.93.220.133:8020/oauth/authorize?user_id={user_id}&chat_id={chat_id}"
            
            # Build authorization card
            from app.services.lark_card_builder import build_authorization_card
            card_content = build_authorization_card(auth_url)
            
            # Send interactive card via Lark API
            from app.services.lark_client import lark_client
            await lark_client.send_card_message(
                receive_id=chat_id,
                card_content=card_content,
                receive_id_type="chat_id"
            )
            
            logger.info(f"Sent authorization card to user {user_id}")
            return
        
        # Check if user is authenticated for non-/start messages
        if not lark_auth_service.is_user_authenticated(user_id):
            logger.info(f"User {user_id} not authenticated, prompting /start")
            
            from app.services.lark_client import lark_client
            await lark_client.send_text_message(
                receive_id=chat_id,
                content="Welcome! Please send **/start** to begin authorization.",
                receive_id_type="chat_id"
            )
            
            return
        
        # User is authenticated, proceed with normal flow
        logger.info(f"User {user_id} is authenticated, processing message")
        
        # Check for user profile using user_id, and validate with user_sessions to check token_expires_at
        # if token_expires_at < datetime.utcnow()
        # with get_db_context() as db:
            # user_session = db.query(UserSession).filter(UserSession.user_id == user_id).first()
            # if user_session
        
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


async def handle_bot_added(data: Dict[str, Any]) -> None:
    """
    Handle bot added to chat event
    
    Sends a welcome message prompting the user to send /start
    
    Args:
        data: Lark event data
    """
    try:
        event = data.get("event", {})
        chat_id = event.get("chat_id")
        
        if not chat_id:
            logger.warning("No chat_id in bot_added event")
            return
        
        logger.info(f"Bot added to chat {chat_id}, sending welcome message")
        
        # Send welcome message
        from app.services.lark_client import lark_client
        await lark_client.send_text_message(
            receive_id=chat_id,
            content="👋 Welcome to Clover! Send **/start** to begin.",
            receive_id_type="chat_id"
        )
        
        logger.info(f"Sent welcome message to chat {chat_id}")
        
    except Exception as e:
        logger.error(f"Error handling bot added: {e}", exc_info=True)


async def handle_card_action(data: Dict[str, Any]) -> None:
    """
    Handle card action trigger event (button clicks, form submissions)

    Args:
        data: Lark event data
    """
    try:
        event = data.get("event", {})
        operator = event.get("operator", {})
        action = event.get("action", {})
        context = event.get("context", {})

        # Extract user info
        user_id = operator.get("user_id") or operator.get("open_id")
        open_message_id = context.get("open_message_id")
        open_chat_id = context.get("open_chat_id")

        logger.info(f"Card action from user {user_id}: {action.get('tag', 'unknown')}")

        # Check action value for step identification
        action_value = action.get("value", {})
        form_value = action.get("form_value", {})

        # Handle different profiling steps
        step = action_value.get("step")

        if step == "company":
            # Company selection button clicked
            await handle_company_selection(user_id, open_chat_id, action_value)

        elif step == "client_handling":
            # Client handling Yes/No button clicked
            await handle_client_handling_selection(user_id, open_chat_id, action_value)

        elif step == "confirmation":
            # Profile confirmation Yes/No button clicked
            await handle_profile_confirmation(user_id, open_chat_id, action_value)

        elif form_value:
            # Form submission
            await handle_form_submission(user_id, open_chat_id, form_value, action)

        else:
            logger.warning(f"Unhandled card action: {action}")

    except Exception as e:
        logger.error(f"Error handling card action: {e}", exc_info=True)


async def handle_company_selection(user_id: str, chat_id: str, action_value: dict) -> None:
    """
    Handle company selection from button click

    Args:
        user_id: User ID
        chat_id: Chat ID
        action_value: Action value containing selection
    """
    from app.services.lark_client import lark_client
    from app.services.redis_conversation_service import redis_conversation_service
    from app.services.lark_card_builder import build_role_selection_card

    company = action_value.get("selection")
    logger.info(f"User {user_id} selected company: {company}")

    # Store in Redis
    await redis_conversation_service.save_profiling_response(user_id, "company", company)

    # Send role selection card
    role_card = build_role_selection_card(company)
    await lark_client.send_card_message(
        receive_id=chat_id,
        card_content=role_card,
        receive_id_type="chat_id"
    )


async def handle_client_handling_selection(user_id: str, chat_id: str, action_value: dict) -> None:
    """
    Handle client handling Yes/No selection

    Args:
        user_id: User ID
        chat_id: Chat ID
        action_value: Action value containing selection
    """
    from app.services.lark_client import lark_client
    from app.services.redis_conversation_service import redis_conversation_service
    from app.services.lark_card_builder import build_client_list_input_card

    selection = action_value.get("selection")
    logger.info(f"User {user_id} client handling selection: {selection}")

    if selection == "yes":
        # User handles specific clients - show input card
        client_input_card = build_client_list_input_card()
        await lark_client.send_card_message(
            receive_id=chat_id,
            card_content=client_input_card,
            receive_id_type="chat_id"
        )
    else:
        # User is a generalist - save and show summary
        await redis_conversation_service.save_profiling_response(user_id, "clients", ["generalist"])
        await generate_and_show_profile_summary(user_id, chat_id)


async def handle_profile_confirmation(user_id: str, chat_id: str, action_value: dict) -> None:
    """
    Handle profile confirmation Yes/No selection

    Args:
        user_id: User ID
        chat_id: Chat ID
        action_value: Action value containing selection
    """
    from app.services.lark_client import lark_client
    from app.services.redis_conversation_service import redis_conversation_service
    from app.services.profile_service import profile_service
    from app.services.conversation_service import get_conversation_service
    from app.services.lark_card_builder import build_profile_complete_card, build_company_selection_card

    selection = action_value.get("selection")
    logger.info(f"User {user_id} profile confirmation: {selection}")

    if selection == "yes":
        # Save profile to PostgreSQL
        profiling_responses = await redis_conversation_service.get_profiling_state(user_id)

        # Get or create session
        conversation_service = get_conversation_service()
        session = await conversation_service.get_or_create_session(
            user_id=user_id,
            user_role="fc"  # Default role
        )

        # Parse clients list
        clients = profiling_responses.get("clients", [])
        if isinstance(clients, str):
            clients = [c.strip() for c in clients.split(",")]

        # Check if profile exists
        existing_profile = await profile_service.get_user_profile(user_id)

        if existing_profile:
            # Update existing profile
            await profile_service.update_user_profile(
                user_id=user_id,
                company=profiling_responses.get("company"),
                role=profiling_responses.get("role"),
                department=profiling_responses.get("solutions"),
                handled_clients=clients,
                additional_info=f"Solutions: {profiling_responses.get('solutions')}"
            )
        else:
            # Create new profile
            await profile_service.create_user_profile(
                user_session_id=session.id,
                user_id=user_id,
                user_name="User",  # TODO: Get from Lark API
                company=profiling_responses.get("company"),
                role=profiling_responses.get("role"),
                department=profiling_responses.get("solutions"),
                handled_clients=clients,
                additional_info=f"Solutions: {profiling_responses.get('solutions')}"
            )

        # Clear Redis state
        await redis_conversation_service.clear_profiling_state(user_id)

        # Send completion card
        complete_card = build_profile_complete_card()
        await lark_client.send_card_message(
            receive_id=chat_id,
            card_content=complete_card,
            receive_id_type="chat_id"
        )

    else:
        # Restart profiling
        await redis_conversation_service.clear_profiling_state(user_id)
        restart_card = build_company_selection_card()
        await lark_client.send_card_message(
            receive_id=chat_id,
            card_content=restart_card,
            receive_id_type="chat_id"
        )


async def handle_form_submission(user_id: str, chat_id: str, form_value: dict, action: dict) -> None:
    """
    Handle form submission (role, solutions, clients)

    Args:
        user_id: User ID
        chat_id: Chat ID
        form_value: Form values
        action: Action data
    """
    from app.services.lark_client import lark_client
    from app.services.redis_conversation_service import redis_conversation_service
    from app.services.lark_card_builder import (
        build_solutions_selection_card,
        build_client_handling_question_card
    )

    action_name = action.get("name")
    logger.info(f"Form submission from user {user_id}: {action_name}, values: {form_value}")

    if action_name == "role_submit":
        # Role form submitted
        role_selection = form_value.get("role_selection")
        role_manual = form_value.get("role_manual", "").strip()

        # Determine final role value
        if role_selection == "other" and role_manual:
            final_role = role_manual
        else:
            final_role = role_selection

        logger.info(f"User {user_id} selected role: {final_role}")

        # Store in Redis
        await redis_conversation_service.save_profiling_response(user_id, "role", final_role)

        # Get company for next card
        profiling_responses = await redis_conversation_service.get_profiling_state(user_id)
        company = profiling_responses.get("company", "")

        # Send solutions selection card
        solutions_card = build_solutions_selection_card(company, final_role)
        await lark_client.send_card_message(
            receive_id=chat_id,
            card_content=solutions_card,
            receive_id_type="chat_id"
        )

    elif action_name == "solutions_submit":
        # Solutions form submitted
        solutions_selection = form_value.get("solutions_selection", [])

        logger.info(f"User {user_id} selected solutions: {solutions_selection}")

        # Store in Redis
        await redis_conversation_service.save_profiling_response(user_id, "solutions", solutions_selection)

        # Get company and role for next card
        profiling_responses = await redis_conversation_service.get_profiling_state(user_id)
        company = profiling_responses.get("company", "")
        role = profiling_responses.get("role", "")

        # Send client handling question card
        client_question_card = build_client_handling_question_card(company, role, solutions_selection)
        await lark_client.send_card_message(
            receive_id=chat_id,
            card_content=client_question_card,
            receive_id_type="chat_id"
        )

    elif action_name == "clients_submit":
        # Clients form submitted
        clients_input = form_value.get("clients_input", "").strip()

        # Parse comma-separated list
        clients = [c.strip() for c in clients_input.split(",") if c.strip()]

        logger.info(f"User {user_id} entered clients: {clients}")

        # Store in Redis
        await redis_conversation_service.save_profiling_response(user_id, "clients", clients)

        # Generate and show profile summary
        await generate_and_show_profile_summary(user_id, chat_id)


async def generate_and_show_profile_summary(user_id: str, chat_id: str) -> None:
    """
    Generate AI profile summary and show confirmation card

    Args:
        user_id: User ID
        chat_id: Chat ID
    """
    from app.services.lark_client import lark_client
    from app.services.redis_conversation_service import redis_conversation_service
    from app.services.lark_card_builder import build_profile_confirmation_card
    from langchain_openai import ChatOpenAI
    from langchain_core.messages import HumanMessage
    from app.config import settings

    # Get profiling responses
    profiling_responses = await redis_conversation_service.get_profiling_state(user_id)

    # Build summary input
    solutions_str = ", ".join(profiling_responses.get("solutions", [])) if isinstance(
        profiling_responses.get("solutions"), list
    ) else profiling_responses.get("solutions", "Not specified")

    clients_list = profiling_responses.get("clients", [])
    clients_str = ", ".join(clients_list) if isinstance(clients_list, list) else "N/A"

    summary_input = f"""
Company: {profiling_responses.get('company', 'Not specified')}
Role: {profiling_responses.get('role', 'Not specified')}
Solutions Supported: {solutions_str}
Handled Clients: {clients_str}
"""

    summary_prompt = f"""Generate a clear, professional summary of this user profile:

{summary_input}

Format it as bullet points for easy reading. Be concise but complete."""

    # Generate summary with gpt-4o-mini
    llm = ChatOpenAI(
        model=settings.OPENAI_MODEL_MINI,
        temperature=0.3,
        api_key=settings.OPENAI_API_KEY,
        base_url=settings.OPENAI_BASE_URL
    )

    messages = [HumanMessage(content=summary_prompt)]
    response = await llm.ainvoke(messages)
    summary = response.content

    logger.info(f"Generated profile summary for user {user_id}")

    # Send confirmation card
    confirmation_card = build_profile_confirmation_card(summary)
    await lark_client.send_card_message(
        receive_id=chat_id,
        card_content=confirmation_card,
        receive_id_type="chat_id"
    )


async def handle_p2p_chat_create(data: Dict[str, Any]) -> None:
    """
    Handle P2P chat creation event

    This is triggered when a user first messages the bot.
    Used to auto-create accounts for invited regular users (FC/Developer).

    Args:
        data: Lark event data
    """
    try:
        event = data.get("event", {})
        chat_id = event.get("chat_id")
        user = event.get("user", {})

        # Extract user info
        open_id = user.get("open_id")
        user_id = user.get("user_id", open_id)
        user_name = user.get("name", "User")

        logger.info(f"P2P chat created with user {user_id} (open_id: {open_id})")

        # Try to get user email from Lark API
        from app.services.lark_client import lark_client
        user_email = None

        try:
            # Get user info from Lark to retrieve email
            user_info = await lark_client.get_user_info(open_id)
            user_email = user_info.get("email")
            logger.info(f"Retrieved email for user {user_id}: {user_email}")
        except Exception as e:
            logger.warning(f"Could not retrieve email for user {user_id}: {e}")

        # Check if there's a pending invitation for this email
        if user_email:
            import httpx
            admin_api_url = getattr(settings, 'ADMIN_API_URL', 'http://localhost:8002')

            try:
                async with httpx.AsyncClient() as client:
                    # Check for pending invitation
                    response = await client.get(
                        f"{admin_api_url}/api/users/check-invitation",
                        params={"email": user_email}
                    )

                    if response.status_code == 200:
                        invitation_data = response.json()

                        if invitation_data.get("has_invitation"):
                            # Auto-create user account
                            logger.info(f"Found pending invitation for {user_email}, auto-creating account")

                            create_response = await client.post(
                                f"{admin_api_url}/api/users/auto-create-from-lark",
                                json={
                                    "email": user_email,
                                    "lark_user_id": user_id,
                                    "lark_open_id": open_id,
                                    "full_name": user_name,
                                    "invitation_token": invitation_data.get("invitation_token")
                                }
                            )

                            if create_response.status_code == 201:
                                # Account created successfully
                                user_data = create_response.json()
                                logger.info(f"Successfully created account for {user_email}")

                                # Send welcome message
                                await lark_client.send_text_message(
                                    receive_id=chat_id,
                                    content=f"Welcome to Project Clover, {user_name}! 🎉\n\nYour account has been activated successfully.\n\n**Solution:** {user_data.get('solution_type')}\n**Role:** {user_data.get('role')}\n\nYou can now start asking questions or requesting assistance. Send **/start** to begin authorization if needed.",
                                    receive_id_type="chat_id"
                                )
                                return
                            else:
                                logger.error(f"Failed to create account: {create_response.text}")
                        else:
                            logger.info(f"No pending invitation found for {user_email}")

            except Exception as e:
                logger.error(f"Error checking/creating account for {user_email}: {e}", exc_info=True)

        # Default welcome message if no invitation found or on error
        await lark_client.send_text_message(
            receive_id=chat_id,
            content=f"Welcome to Clover, {user_name}! 👋\n\nSend **/start** to begin authorization and start using the bot.",
            receive_id_type="chat_id"
        )

    except Exception as e:
        logger.error(f"Error handling p2p_chat_create: {e}", exc_info=True)


@router.get("/lark/health")
async def lark_webhook_health():
    """Health check for Lark webhook"""
    return {
        "status": "healthy",
        "webhook": "active",
        "verification_token_configured": bool(settings.LARK_WEBHOOK_VERIFICATION_TOKEN),
        "encrypt_key_configured": bool(settings.LARK_WEBHOOK_ENCRYPT_KEY)
    }
