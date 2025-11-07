"""
Profile Checker Node for LangGraph
Checks if user has completed their profile in Lark Base
"""
import logging
from typing import Any, Dict

from app.services.agent_state import AgentState
from app.services.lark_base_service import lark_base_service
from app.services.data_models import UserProfile

logger = logging.getLogger(__name__)


async def profile_checker_node(state: AgentState) -> Dict[str, Any]:
    """
    Check if user has completed their profile

    This node is the entry point for the agent graph.
    It checks Lark Base for the user's profile and routes accordingly:
    - Admin users: Skip profiling and proceed directly to intent_parser
    - If profile exists and is complete -> proceed to intent_parser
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
                "next_action": "intent_parser"
            }
        
        # Get user name from messages if available
        user_name = ""
        if state.get("messages"):
            last_message = state["messages"][-1]
            if hasattr(last_message, "name"):
                user_name = last_message.name or ""
        
        # Retrieve user profile from Lark Base
        user_profile = await lark_base_service.get_user_profile(
            lark_user_id=lark_user_id,
            lark_user_name=user_name
        )
        
        if user_profile and user_profile.is_complete():
            # Profile exists and is complete
            logger.info(f"Complete profile found for user {lark_user_id}")
            logger.info(f"Profile: {user_profile.get_context_summary()}")
            
            return {
                "user_profile": user_profile,
                "profile_complete": True,
                "awaiting_profile_info": False,
                "next_action": "intent_parser"
            }
        
        elif user_profile and not user_profile.is_complete():
            # Profile exists but incomplete - resume profiling
            logger.info(f"Incomplete profile found for user {lark_user_id}")
            logger.info(f"Missing fields: {[k for k, v in user_profile.to_lark_base_record()['fields'].items() if not v]}")
            
            return {
                "user_profile": user_profile,
                "profile_complete": False,
                "awaiting_profile_info": True,
                "next_action": "user_profiling"
            }
        
        else:
            # No profile found - initiate profiling
            logger.info(f"No profile found for user {lark_user_id}, initiating profiling")
            
            # Create empty profile
            empty_profile = UserProfile(
                lark_user_id=lark_user_id,
                lark_user_name=user_name,
                company=None,
                role=None,
                department=None,
                handled_clients=[],
                additional_info=None,
                profile_completed=False
            )
            
            return {
                "user_profile": empty_profile,
                "profile_complete": False,
                "awaiting_profile_info": True,
                "next_action": "user_profiling"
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
