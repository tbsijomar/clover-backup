"""
Profile Checker Node for LangGraph
Checks if user has completed their profile in PostgreSQL database
"""
import logging
from typing import Any, Dict

from app.services.agent_state import AgentState
from app.services.profile_service import profile_service
from app.services.conversation_service import get_conversation_service

logger = logging.getLogger(__name__)


async def profile_checker_node(state: AgentState) -> Dict[str, Any]:
    """
    Check if user has completed their profile in PostgreSQL database

    This node is the entry point after admin_router.
    It checks the database for the user's profile and routes accordingly:
    - Admin users: Skip profiling and proceed directly to memory_loader
    - If profile exists and is complete -> proceed to memory_loader
    - If profile is incomplete or missing -> route to user_profiling

    Args:
        state: Current agent state

    Returns:
        Updated state with profile information and routing decision
    """
    logger.info(f"Checking profile for user {state['user_id']}")

    try:
        # Extract user information from state
        lark_user_id = state["user_id"]
        user_role = state.get("user_role", "fc")

        # Skip profiling for admin users (from admin console)
        if lark_user_id.startswith("admin_") or user_role == "admin":
            logger.info(f"Admin user detected, skipping profile check")
            return {
                "user_profile": None,
                "profile_complete": True,  # Mark as complete to skip profiling
                "awaiting_profile_info": False,
                "next_action": "memory_loader"
            }

        # Check if we're already in profiling mode (from checkpointer state)
        # If user is in the middle of profiling, continue profiling flow
        if state.get("awaiting_profile_info"):
            logger.info(f"User {lark_user_id} is in profiling mode, continuing profiling flow")
            logger.info(f"Current profiling_step from state: {state.get('profiling_step')}")
            return {
                "user_profile": state.get("user_profile"),
                "profile_complete": state.get("profile_complete", False),
                "awaiting_profile_info": True,
                "profiling_step": state.get("profiling_step"),  # Preserve profiling step
                "next_action": "user_profiling"
            }
        
        # Also check if profiling_step exists (user started profiling)
        if state.get("profiling_step") and state.get("profiling_step") != "complete":
            logger.info(f"User {lark_user_id} has profiling_step={state.get('profiling_step')}, continuing profiling")
            return {
                "user_profile": state.get("user_profile"),
                "profile_complete": False,
                "awaiting_profile_info": True,
                "profiling_step": state.get("profiling_step"),
                "next_action": "user_profiling"
            }

        # Check if profile already exists in state (from checkpointer)
        existing_profile = state.get("user_profile")
        
        # Handle both dict and object profiles
        profile_is_complete = False
        if existing_profile:
            if isinstance(existing_profile, dict):
                # Profile is a dict - check for required fields
                profile_is_complete = bool(
                    existing_profile.get("company") and 
                    existing_profile.get("role")
                )
            else:
                # Profile is an object - call is_complete method
                profile_is_complete = existing_profile.is_complete()
        
        if existing_profile and profile_is_complete:
            logger.info(f"Complete profile found in state for user {lark_user_id}")
            return {
                "user_profile": existing_profile,
                "profile_complete": True,
                "awaiting_profile_info": False,
                "next_action": "memory_loader"
            }

        # Retrieve user profile from PostgreSQL database
        user_profile = await profile_service.get_user_profile(user_id=lark_user_id)
        
        if user_profile and user_profile.is_complete():
            # Profile exists and is complete in database
            logger.info(f"Complete profile found in database for user {lark_user_id}")
            logger.info(f"Profile: {user_profile.get_context_summary()}")
            
            return {
                "user_profile": user_profile,
                "profile_complete": True,
                "awaiting_profile_info": False,
                "next_action": "memory_loader"
            }
        
        elif user_profile and not user_profile.is_complete():
            # Profile exists but incomplete - resume profiling
            logger.info(f"Incomplete profile found in database for user {lark_user_id}")
            missing_fields = []
            if not user_profile.company:
                missing_fields.append("company")
            if not user_profile.role:
                missing_fields.append("role")
            if not user_profile.department:
                missing_fields.append("department")
            logger.info(f"Missing fields: {missing_fields}")
            
            return {
                "user_profile": user_profile,
                "profile_complete": False,
                "awaiting_profile_info": True,
                "next_action": "user_profiling"
            }
        
        else:
            # No profile found in database - check if user has existing conversation history
            logger.info(f"No profile found in database for user {lark_user_id}")
            
            # Check if user has existing conversations (indicating they're an existing user)
            # This prevents re-profiling users who authenticated before profiling was implemented
            try:
                conversation_service = get_conversation_service()
                conversation_id = state.get("conversation_id")
                
                # If we have a conversation_id and it has message history, skip profiling
                if conversation_id:
                    from app.database import get_db_context
                    from app.models import Conversation
                    from uuid import UUID
                    
                    with get_db_context() as db:
                        conv = db.query(Conversation).filter(
                            Conversation.id == UUID(conversation_id)
                        ).first()
                        
                        if conv and conv.message_pairs_count > 3:
                            # User has significant conversation history, skip profiling
                            logger.info(
                                f"User {lark_user_id} has existing conversation with "
                                f"{conv.message_pairs_count} message pairs, skipping profiling"
                            )
                            return {
                                "user_profile": None,
                                "profile_complete": True,  # Mark as complete to skip profiling
                                "awaiting_profile_info": False,
                                "next_action": "memory_loader"
                            }
            except Exception as e:
                logger.warning(f"Error checking conversation history: {e}")
                # Continue with profiling if check fails

            # Check if we have a partial profile from previous interactions in state
            # This prevents re-sending welcome message
            if existing_profile is not None:
                logger.info(f"Using partial profile from state for user {lark_user_id}")
                return {
                    "user_profile": existing_profile,
                    "profile_complete": False,
                    "awaiting_profile_info": True,
                    "next_action": "user_profiling"
                }
            
            # First time profiling - send company selection card
            logger.info(f"Initiating profiling for new user {lark_user_id}")

            # Send initial company selection card
            lark_chat_id = state.get("lark_chat_id")
            if lark_chat_id:
                from app.services.lark_client import lark_client
                from app.services.lark_card_builder import build_company_selection_card

                try:
                    company_card = build_company_selection_card()
                    await lark_client.send_card_message(
                        receive_id=lark_chat_id,
                        card_content=company_card,
                        receive_id_type="chat_id"
                    )
                    logger.info(f"Sent company selection card to user {lark_user_id}")
                except Exception as e:
                    logger.error(f"Error sending company selection card: {e}", exc_info=True)

            return {
                "user_profile": None,
                "profile_complete": False,
                "awaiting_profile_info": True,
                "profiling_step": "company",  # Initialize profiling step
                "next_action": "END"  # End the flow - wait for user button click
            }
    
    except Exception as e:
        logger.error(f"Error in profile checker: {e}", exc_info=True)
        # On error, proceed to memory_loader anyway
        return {
            "user_profile": state.get("user_profile"),
            "profile_complete": False,
            "awaiting_profile_info": False,
            "next_action": "memory_loader",
            "error": f"Profile check error: {str(e)}"
        }
    
    except Exception as e:
        logger.error(f"Error checking user profile: {e}", exc_info=True)
        
        # On error, proceed without profile (fallback behavior)
        return {
            "user_profile": None,
            "profile_complete": False,
            "awaiting_profile_info": False,
            "next_action": "intent_parser",
            "error": f"Profile check failed: {str(e)}"
        }


def profile_checker_node_sync(state: AgentState) -> Dict[str, Any]:
    """
    Synchronous wrapper for profile_checker_node
    LangGraph requires sync functions by default
    """
    import asyncio
    
    # Check if we're already in an event loop
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        # No loop running, create one
        return asyncio.run(profile_checker_node(state))
    else:
        # Already in a loop, create a task
        return loop.run_until_complete(profile_checker_node(state))


def should_profile_user(state: AgentState) -> str:
    """
    Router function to determine next node after profile check
    
    Args:
        state: Current agent state
        
    Returns:
        Next node name: "user_profiling" or "intent_parser"
    """
    next_action = state.get("next_action", "intent_parser")
    
    logger.info(f"Routing decision: {next_action}")
    
    return next_action
