"""
Admin Router Node for LangGraph
Routes admin users directly to memory_loader, bypassing profile checks
"""
import logging
from typing import Any, Dict, Literal

from app.services.agent_state import AgentState

logger = logging.getLogger(__name__)


def admin_router_node(state: AgentState) -> Dict[str, Any]:
    """
    Router node that determines if user is admin and sets appropriate routing

    This is the entry point for the agent graph.
    - Admin users: Route directly to memory_loader (skip profile_checker, assume complete profile)
    - Regular users: Route to profile_checker for profiling

    Args:
        state: Current agent state

    Returns:
        Updated state with routing decision
    """
    user_id = state.get("user_id", "")
    user_role = state.get("user_role", "")

    logger.info(f"Admin router checking user: {user_id} with role: {user_role}")

    # Check if user is admin
    is_admin = user_id.startswith("admin_") or user_role == "admin"

    if is_admin:
        logger.info(f"Admin user detected, routing directly to memory_loader (skip profiling)")
        return {
            "user_profile": None,
            "profile_complete": True,
            "awaiting_profile_info": False,
            "next_action": "memory_loader"
        }
    else:
        logger.info(f"Regular user detected, routing to profile checker")
        return {
            "next_action": "profile_checker"
        }


def route_from_admin_router(state: AgentState) -> Literal["profile_checker", "memory_loader"]:
    """
    Router function to determine next node after admin check

    Args:
        state: Current agent state

    Returns:
        Next node name: "profile_checker" or "memory_loader"
    """
    next_action = state.get("next_action", "profile_checker")

    logger.info(f"Admin router decision: {next_action}")

    return next_action
