"""
Conversation Summarizer Node - Auto-summarize conversations at 6 pairs (v2.3.0+)
Extracts semantic memories and trims conversation history
"""
import logging
import json
from typing import Dict, Any, List
from datetime import datetime
from uuid import UUID
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate

from app.config import settings
from app.services.agent_state import AgentState
from app.services.memory_service import get_memory_service
from app.services.prompt_loader import get_prompt
from app.database import get_db_context
from app.models import Conversation

logger = logging.getLogger(__name__)


async def conversation_summarizer_node(state: AgentState) -> AgentState:
    """
    Check and summarize conversation if >= 6 message pairs

    Workflow:
    1. Check if conversation_id exists and has >= 6 pairs
    2. Extract last 12 messages (6 pairs)
    3. Use LLM to summarize and extract semantic facts
    4. Save extracted facts to semantic_memory
    5. Mark conversation as summarized
    6. Optionally trim message history to last 2 pairs (4 messages)

    Args:
        state: Current agent state

    Returns:
        Updated state with summarization metadata
    """
    conversation_id = state.get("conversation_id")
    user_id = state.get("user_id")
    user_profile = state.get("user_profile")

    if not conversation_id or not user_id:
        logger.debug("No conversation_id or user_id, skipping summarization")
        return state

    logger.info(f"Checking conversation {conversation_id} for summarization")

    # Initialize metadata
    if "execution_metadata" not in state:
        state["execution_metadata"] = {}

    try:
        memory_service = get_memory_service()

        # Check if summarization needed
        needs_summary = await memory_service.check_conversation_needs_summarization(
            UUID(conversation_id)
        )

        if not needs_summary:
            logger.debug("Conversation does not need summarization yet")
            state["execution_metadata"]["summarization_skipped"] = True
            return state

        logger.info("Conversation needs summarization - proceeding")

        # Extract last 12 messages (6 pairs)
        messages = state.get("messages", [])
        if len(messages) < 12:
            logger.warning(f"Not enough messages for summarization: {len(messages)}")
            return state

        last_12_messages = messages[-12:]

        # Format conversation history
        conversation_history = _format_conversation_for_summarization(last_12_messages)

        # Extract user context
        full_name = "Unknown"
        user_role = state.get("user_role", "fc")
        company = "Not specified"
        department = "Not specified"
        handled_clients = []

        if user_profile:
            full_name = user_profile.lark_user_name or "Unknown"
            company = user_profile.company or "Not specified"
            department = user_profile.department or "Not specified"
            handled_clients = user_profile.handled_clients or []

        # Use LLM to extract semantic facts
        extracted_facts = await _extract_semantic_facts(
            conversation_history=conversation_history,
            full_name=full_name,
            user_role=user_role,
            company=company,
            department=department,
            handled_clients=", ".join(handled_clients)
        )

        # Save extracted facts to semantic memory
        saved_count = await _save_extracted_facts(
            user_id=user_id,
            facts=extracted_facts,
            conversation_id=UUID(conversation_id)
        )

        logger.info(f"Extracted and saved {saved_count} semantic memories")

        # Mark conversation as summarized
        await memory_service.mark_conversation_summarized(UUID(conversation_id))

        # Optionally trim message history (keep last 2 pairs = 4 messages)
        if len(messages) > 4:
            # Keep only last 4 messages in state
            state["messages"] = messages[-4:]
            logger.info("Trimmed conversation history to last 2 pairs (4 messages)")

        # Update metadata
        state["execution_metadata"]["conversation_summarized"] = True
        state["execution_metadata"]["semantic_facts_extracted"] = saved_count
        state["execution_metadata"]["messages_trimmed"] = len(messages) - 4 if len(messages) > 4 else 0

    except Exception as e:
        logger.error(f"Error in conversation summarization: {e}")
        state["execution_metadata"]["summarization_error"] = str(e)
        # Don't raise - graceful degradation

    return state


def _format_conversation_for_summarization(messages: List) -> str:
    """Format messages into readable conversation history"""
    formatted_lines = []

    for msg in messages:
        role = msg.__class__.__name__  # HumanMessage, AIMessage, etc.
        content = msg.content

        # Map role names
        role_map = {
            "HumanMessage": "User",
            "AIMessage": "Assistant",
            "SystemMessage": "System"
        }
        role_display = role_map.get(role, role)

        formatted_lines.append(f"{role_display}: {content}")

    return "\n".join(formatted_lines)


async def _extract_semantic_facts(
    conversation_history: str,
    full_name: str,
    user_role: str,
    company: str,
    department: str,
    handled_clients: str
) -> Dict[str, Any]:
    """
    Use LLM to extract semantic facts from conversation

    Args:
        conversation_history: Formatted conversation
        full_name: User's full name
        user_role: User role (fc/developer)
        company: Company name
        department: Department name
        handled_clients: Comma-separated client list

    Returns:
        Extracted facts dictionary
    """
    try:
        # Initialize LLM
        llm = ChatOpenAI(
            model=settings.OPENAI_MODEL_MINI,
            temperature=0,
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_BASE_URL
        )

        # Get prompt template
        prompt_text = get_prompt(
            "conversation_summarization_6pairs",
            full_name=full_name,
            user_role=user_role,
            company=company,
            department=department,
            handled_clients=handled_clients,
            conversation_history=conversation_history
        )

        # Invoke LLM
        messages = [
            SystemMessage(content=prompt_text)
        ]

        response = await llm.ainvoke(messages)
        content = response.content

        # Parse JSON response
        # Extract JSON from markdown code blocks if present
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()

        facts = json.loads(content)
        logger.info("Successfully extracted semantic facts from conversation")

        return facts

    except Exception as e:
        logger.error(f"Error extracting semantic facts: {e}")
        # Return empty structure on error
        return {
            "user_preferences": {},
            "client_context": {},
            "domain_expertise": {},
            "key_facts": []
        }


async def _save_extracted_facts(
    user_id: str,
    facts: Dict[str, Any],
    conversation_id: UUID
) -> int:
    """
    Save extracted facts to semantic memory

    Args:
        user_id: User ID
        facts: Extracted facts dictionary
        conversation_id: Source conversation ID

    Returns:
        Number of facts saved
    """
    memory_service = get_memory_service()
    saved_count = 0

    try:
        # Save user preferences
        if facts.get("user_preferences"):
            prefs = facts["user_preferences"]

            # Communication style
            if prefs.get("communication_style"):
                await memory_service.save_semantic_memory(
                    user_id=user_id,
                    namespace="preferences",
                    memory_key="communication",
                    memory_value={
                        "style": prefs["communication_style"],
                        "format": prefs.get("format_preference", "mixed"),
                        "language": "en"
                    },
                    confidence_score=0.8,  # Higher confidence from actual conversation
                    source_conversation_id=conversation_id
                )
                saved_count += 1

        # Save client context
        if facts.get("client_context"):
            ctx = facts["client_context"]

            if ctx.get("primary_clients"):
                await memory_service.save_semantic_memory(
                    user_id=user_id,
                    namespace="client_context",
                    memory_key="primary_clients",
                    memory_value={
                        "clients": ctx["primary_clients"],
                        "active_projects": ctx.get("active_projects", [])
                    },
                    confidence_score=0.9,
                    source_conversation_id=conversation_id
                )
                saved_count += 1

        # Save domain expertise
        if facts.get("domain_expertise"):
            expertise = facts["domain_expertise"]

            if expertise.get("systems") or expertise.get("modules"):
                await memory_service.save_semantic_memory(
                    user_id=user_id,
                    namespace="domain_expertise",
                    memory_key="systems_and_modules",
                    memory_value={
                        "systems": expertise.get("systems", []),
                        "modules": expertise.get("modules", []),
                        "recent_topics": expertise.get("recent_topics", [])
                    },
                    confidence_score=0.7,
                    source_conversation_id=conversation_id
                )
                saved_count += 1

        # Save key facts as separate entries
        if facts.get("key_facts"):
            for idx, fact in enumerate(facts["key_facts"]):
                await memory_service.save_semantic_memory(
                    user_id=user_id,
                    namespace="domain_expertise",
                    memory_key=f"fact_{datetime.utcnow().timestamp()}_{idx}",
                    memory_value={"fact": fact},
                    confidence_score=0.6,
                    source_conversation_id=conversation_id
                )
                saved_count += 1

        logger.info(f"Saved {saved_count} semantic memories from conversation")

    except Exception as e:
        logger.error(f"Error saving extracted facts: {e}")

    return saved_count
