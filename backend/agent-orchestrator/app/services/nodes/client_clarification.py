"""
Client Clarification Node - Requests client information from user
"""
import logging
import asyncio

from app.services.agent_state import AgentState
from app.services.lark_client import lark_client

logger = logging.getLogger(__name__)


async def request_client_clarification_async(state: AgentState) -> AgentState:
    """
    Request client clarification from user
    
    Args:
        state: Current agent state
        
    Returns:
        Updated agent state
    """
    logger.info("Requesting client clarification from user")
    
    # Update execution metadata
    if "execution_metadata" not in state:
        state["execution_metadata"] = {}
    state["execution_metadata"]["client_clarification_requested"] = True
    
    clarification_message = """**🏢 Client Context Needed**

Your question appears to be about a specific client's workflow or configuration.

**Please specify which client you're referring to:**
• Just reply with the client/company name
• Example: "BSFIL" or "Xentro Malls"

This helps me provide accurate, client-specific information from the knowledge base.
"""
    
    try:
        message_id = await lark_client.send_text_message(
            receive_id=state["lark_chat_id"],
            content=clarification_message,
            receive_id_type="chat_id"
        )
        
        if message_id:
            logger.info(f"Client clarification request sent: {message_id}")
            state["response_sent"] = True
            state["needs_client_clarification"] = True
        else:
            logger.error("Failed to send client clarification request")
            state["error"] = "Failed to send clarification request"
            state["response_sent"] = False
            
    except Exception as e:
        logger.error(f"Error sending client clarification: {e}")
        state["error"] = f"Clarification request error: {str(e)}"
        state["response_sent"] = False
    
    return state


def request_client_clarification_node(state: AgentState) -> AgentState:
    """
    Synchronous wrapper for client clarification node
    
    Args:
        state: Current agent state
        
    Returns:
        Updated agent state
    """
    # Handle both sync and async contexts
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    
    return loop.run_until_complete(request_client_clarification_async(state))
