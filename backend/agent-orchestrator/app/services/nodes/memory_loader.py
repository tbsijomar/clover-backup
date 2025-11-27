"""
Memory Loader Node - Loads semantic and episodic memories for context (v2.3.0+)
CRITICAL: Memories are INTERNAL ONLY and must never leak to user responses
"""
import logging
from typing import List, Dict, Any
from datetime import datetime

from app.services.agent_state import AgentState
from app.services.memory_service import get_memory_service
from app.models import SemanticMemory

logger = logging.getLogger(__name__)


async def memory_loader_node(state: AgentState) -> AgentState:
    """
    Load relevant memories for user context (INTERNAL USE ONLY)

    Loads:
    - All semantic memories (user profile, preferences, client context, expertise)
    - Top-3 episodic memories by success score

    Stores in state["_internal_memories"] to prevent exposure to user

    Args:
        state: Current agent state

    Returns:
        Updated state with _internal_memories and memory tracking
    """
    user_id = state.get("user_id")
    query = state["messages"][-1].content if state.get("messages") else ""

    logger.info(f"Loading memories for user {user_id}")

    # Initialize metadata
    if "execution_metadata" not in state:
        state["execution_metadata"] = {}
    state["execution_metadata"]["memory_loader_executed"] = True

    try:
        memory_service = get_memory_service()

        # Load semantic memories (all namespaces)
        semantic_memories = []
        for namespace in ["user_profile", "preferences", "client_context", "domain_expertise"]:
            memories = await memory_service.get_semantic_memories(
                user_id=user_id,
                namespace=namespace,
                min_confidence=0.3  # Filter low-confidence memories
            )
            semantic_memories.extend(memories)

        logger.info(f"Loaded {len(semantic_memories)} semantic memories")

        # Load episodic memories (top-3 by success score)
        # TODO: In future, use vector similarity search with query embeddings
        episodic_memories = await memory_service.get_episodic_memories(
            user_id=user_id,
            min_success_score=0.5,  # Only successful interactions
            limit=3
        )

        logger.info(f"Loaded {len(episodic_memories)} episodic memories")

        # Format memories for internal context
        formatted_semantic = _format_semantic_memories(semantic_memories)
        formatted_episodic = _format_episodic_memories(episodic_memories)

        # Store in INTERNAL state (underscore prefix prevents leakage)
        state["_internal_memories"] = {
            "semantic": formatted_semantic,
            "episodic": formatted_episodic,
            "loaded_at": datetime.utcnow().isoformat(),
            "total_count": len(semantic_memories) + len(episodic_memories)
        }

        # Track memory IDs for audit purposes
        memory_ids = [str(m.id) for m in semantic_memories + episodic_memories]
        state["memory_ids_used"] = memory_ids

        # Update execution metadata
        state["execution_metadata"]["semantic_memories_loaded"] = len(semantic_memories)
        state["execution_metadata"]["episodic_memories_loaded"] = len(episodic_memories)

        logger.info(f"Memories loaded and stored in _internal_memories (total: {len(memory_ids)})")

    except Exception as e:
        logger.error(f"Error loading memories: {e}")

        # Set empty memories on error (graceful degradation)
        state["_internal_memories"] = {
            "semantic": {},
            "episodic": [],
            "loaded_at": datetime.utcnow().isoformat(),
            "total_count": 0,
            "error": str(e)
        }
        state["memory_ids_used"] = []
        state["error"] = f"Memory loading error: {str(e)}"

    return state


def _format_semantic_memories(memories: List[SemanticMemory]) -> Dict[str, Any]:
    """
    Format semantic memories by namespace for easy access

    Args:
        memories: List of SemanticMemory instances

    Returns:
        Dictionary grouped by namespace
    """
    formatted = {
        "user_profile": {},
        "preferences": {},
        "client_context": {},
        "domain_expertise": {}
    }

    for memory in memories:
        namespace = memory.namespace
        key = memory.memory_key
        value = memory.memory_value
        confidence = memory.confidence_score

        if namespace in formatted:
            formatted[namespace][key] = {
                "value": value,
                "confidence": confidence,
                "last_accessed": memory.last_accessed_at.isoformat() if memory.last_accessed_at else None
            }

    return formatted


def _format_episodic_memories(memories: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Format episodic memories for context injection

    Args:
        memories: List of episodic memory dictionaries

    Returns:
        List of formatted episodic memory dictionaries
    """
    formatted = []

    for memory in memories:
        formatted.append({
            "id": str(memory["id"]),
            "type": memory["episode_type"],
            "summary": memory["episode_summary"],
            "success_score": memory["success_score"],
            "client": memory["client_name"],
            "intent": memory["intent"],
            "tags": memory["tags"] or [],
            "created_at": memory["created_at"].isoformat() if memory["created_at"] else None
        })

    return formatted


def build_memory_context_string(state: AgentState) -> str:
    """
    Build a formatted string from internal memories for LLM context

    This function extracts memories and formats them for injection into prompts.
    Used by response_builder to include memory context.

    Args:
        state: Agent state with _internal_memories

    Returns:
        Formatted memory context string
    """
    memories = state.get("_internal_memories", {})

    if not memories or memories.get("total_count", 0) == 0:
        return "No prior context available."

    semantic = memories.get("semantic", {})
    episodic = memories.get("episodic", [])

    context_parts = []

    # User Profile
    if semantic.get("user_profile"):
        profile = semantic["user_profile"]
        if "basic_info" in profile:
            basic_info = profile["basic_info"]["value"]
            context_parts.append(
                f"User Profile:\n"
                f"- Name: {basic_info.get('full_name', 'Unknown')}\n"
                f"- Company: {basic_info.get('company', 'Unknown')}\n"
                f"- Role: {basic_info.get('role', 'Unknown')}\n"
                f"- Department: {basic_info.get('department', 'Unknown')}\n"
                f"- Handled Clients: {', '.join(basic_info.get('handled_clients', []))}"
            )

    # Preferences
    if semantic.get("preferences"):
        prefs = semantic["preferences"]
        if "communication" in prefs:
            comm_prefs = prefs["communication"]["value"]
            context_parts.append(
                f"Communication Preferences:\n"
                f"- Style: {comm_prefs.get('style', 'professional')}\n"
                f"- Format: {comm_prefs.get('format', 'mixed')}"
            )

    # Client Context
    if semantic.get("client_context"):
        client_ctx = semantic["client_context"]
        if "primary_clients" in client_ctx:
            clients_data = client_ctx["primary_clients"]["value"]
            context_parts.append(
                f"Client Context:\n"
                f"- Primary Clients: {', '.join(clients_data.get('clients', []))}"
            )

    # Past Successes (Episodic)
    if episodic:
        episodic_summaries = [
            f"- [{ep['type']}] {ep['summary']} (success: {ep['success_score']:.2f})"
            for ep in episodic[:2]  # Limit to top 2 for brevity
        ]
        context_parts.append(
            f"Past Successful Interactions:\n" + "\n".join(episodic_summaries)
        )

    return "\n\n".join(context_parts)
