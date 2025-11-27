"""
Memory Writer Node - Extracts and saves memories from interactions (v2.3.0+)
Creates semantic and episodic memories post-execution
"""
import logging
import json
from typing import Dict, Any, Optional
from uuid import UUID
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage

from app.config import settings
from app.services.agent_state import AgentState
from app.services.memory_service import get_memory_service
from app.services.prompt_loader import get_prompt
from ..data_models import UserProfile

logger = logging.getLogger(__name__)


async def memory_writer_node(state: AgentState) -> AgentState:
    """
    Extract and save memories from the current interaction

    Workflow:
    1. Extract semantic facts from interaction (if significant)
    2. Create episodic memory for successful interactions
    3. Invalidate user memory cache

    Args:
        state: Current agent state with execution results

    Returns:
        Updated state with memory creation metadata
    """
    user_id = state.get("user_id")
    conversation_id = state.get("conversation_id")
    user_profile = state.get("user_profile")

    if not user_id:
        logger.debug("No user_id, skipping memory extraction")
        return state

    logger.info(f"Extracting memories from interaction for user {user_id}")

    # Initialize metadata
    if "execution_metadata" not in state:
        state["execution_metadata"] = {}

    try:
        memory_service = get_memory_service()

        # Extract user query and assistant response
        messages = state.get("messages", [])
        if len(messages) < 2:
            logger.debug("Not enough messages for memory extraction")
            return state

        user_query = messages[-2].content if len(messages) >= 2 else ""
        assistant_response = messages[-1].content if messages else ""

        # Check if interaction was successful (no errors, good confidence)
        confidence = state.get("confidence", 0.0)
        has_error = bool(state.get("error"))
        success_score = 0.8 if (confidence > 0.7 and not has_error) else 0.5

        # Extract semantic memories (if user provided new information)
        semantic_count = await _extract_and_save_semantic(
            user_id=user_id,
            user_query=user_query,
            assistant_response=assistant_response,
            user_profile=user_profile,
            conversation_id=UUID(conversation_id) if conversation_id else None
        )

        # Create episodic memory for successful interactions
        # ONLY create episodic memory after 12 message pairs (when conversation is in DB)
        episodic_count = 0
        if success_score >= 0.7 and conversation_id:
            # Check if conversation needs summarization (>= 12 pairs)
            needs_summary = await memory_service.check_conversation_needs_summarization(
                UUID(conversation_id)
            )

            # Only create episodic memory if conversation exists and has >= 12 pairs
            if needs_summary:
                episodic_count = await _create_episodic_memory(
                    user_id=user_id,
                    user_query=user_query,
                    assistant_response=assistant_response,
                    state=state,
                    success_score=success_score,
                    conversation_id=UUID(conversation_id)
                )
                logger.info("Episodic memory created for conversation with >= 12 pairs")
            else:
                logger.debug("Skipping episodic memory creation - conversation does not have 12 pairs yet")

        # Invalidate cache to reflect new memories
        if semantic_count > 0 or episodic_count > 0:
            await memory_service.invalidate_user_cache(user_id)
            logger.info(f"Invalidated memory cache for user {user_id}")

        # Update metadata
        state["execution_metadata"]["semantic_memories_created"] = semantic_count
        state["execution_metadata"]["episodic_memories_created"] = episodic_count
        state["execution_metadata"]["memory_writer_executed"] = True

        logger.info(
            f"Memory extraction complete: "
            f"{semantic_count} semantic, {episodic_count} episodic"
        )

    except Exception as e:
        logger.error(f"Error in memory extraction: {e}")
        state["execution_metadata"]["memory_extraction_error"] = str(e)
        # Don't raise - graceful degradation

    return state


async def _extract_and_save_semantic(
    user_id: str,
    user_query: str,
    assistant_response: str,
    user_profile: Optional[UserProfile],
    conversation_id: Optional[UUID]
) -> int:
    """
    Extract semantic facts from single interaction

    Args:
        user_id: User ID
        user_query: User's query
        assistant_response: Assistant's response
        user_profile: User profile
        conversation_id: Conversation ID

    Returns:
        Number of semantic memories saved
    """
    try:
        # Initialize LLM
        llm = ChatOpenAI(
            model=settings.OPENAI_MODEL_MINI,
            temperature=0,
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_BASE_URL
        )

        # Get current profile summary
        current_profile = {}
        if user_profile:
            current_profile = {
                "company": user_profile.company,
                "role": user_profile.role,
                "department": user_profile.department,
                "handled_clients": user_profile.handled_clients
            }

        # Format prompt
        prompt_text = get_prompt(
            "semantic_memory_extraction_single",
            user_query=user_query,
            assistant_response=assistant_response,
            user_feedback="none",  # TODO: Integrate feedback mechanism
            current_profile=json.dumps(current_profile, indent=2)
        )

        # Invoke LLM
        messages = [SystemMessage(content=prompt_text)]
        response = await llm.ainvoke(messages)
        content = response.content

        # Check if content is empty or None
        if not content or not content.strip():
            logger.warning("LLM returned empty content for semantic extraction")
            return 0

        # Parse JSON response
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()

        # Log the content for debugging
        logger.debug(f"Attempting to parse JSON content: {content[:200]}...")

        extraction = json.loads(content)

        # Save extracted facts
        memory_service = get_memory_service()
        saved_count = 0

        # Add new facts
        for fact in extraction.get("facts_to_add", []):
            await memory_service.save_semantic_memory(
                user_id=user_id,
                namespace=fact["namespace"],
                memory_key=fact["key"],
                memory_value=fact["value"],
                confidence_score=fact.get("confidence", 0.7),
                source_conversation_id=conversation_id
            )
            saved_count += 1

        # Update existing facts
        for fact in extraction.get("facts_to_update", []):
            await memory_service.save_semantic_memory(
                user_id=user_id,
                namespace=fact["namespace"],
                memory_key=fact["key"],
                memory_value=fact["value"],
                confidence_score=fact.get("confidence", 0.7),
                source_conversation_id=conversation_id
            )
            saved_count += 1

        logger.info(f"Extracted and saved {saved_count} semantic facts")
        return saved_count

    except json.JSONDecodeError as e:
        logger.error(f"JSON parsing error in semantic extraction: {e}")
        logger.error(f"Raw LLM response: {content if 'content' in locals() else 'No content'}")
        return 0
    except Exception as e:
        logger.error(f"Error extracting semantic facts: {e}", exc_info=True)
        return 0


async def _create_episodic_memory(
    user_id: str,
    user_query: str,
    assistant_response: str,
    state: AgentState,
    success_score: float,
    conversation_id: Optional[UUID]
) -> int:
    """
    Create episodic memory from successful interaction

    Args:
        user_id: User ID
        user_query: User's query
        assistant_response: Assistant's response
        state: Agent state
        success_score: Success score (0-1)
        conversation_id: Conversation ID

    Returns:
        Number of episodic memories created (0 or 1)
    """
    try:
        # Initialize LLM
        llm = ChatOpenAI(
            model=settings.OPENAI_MODEL_MINI,
            temperature=0,
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_BASE_URL
        )

        # Extract metadata from state
        nodes_executed = state.get("execution_metadata", {}).get("nodes_executed", [])
        rag_docs_count = len(state.get("retrieved_docs", []))
        execution_time_ms = state.get("execution_metadata", {}).get("execution_time_ms", 0)
        client_name = state.get("user_profile", {}).get("company") if state.get("user_profile") else None
        intent = state.get("intent", "unknown")

        # Format prompt
        prompt_text = get_prompt(
            "episodic_memory_creation",
            query=user_query,
            response=assistant_response,
            nodes_executed=", ".join(nodes_executed) if nodes_executed else "none",
            rag_docs_count=str(rag_docs_count),
            execution_time_ms=str(execution_time_ms),
            user_feedback="positive",  # TODO: Integrate feedback
            client_name=client_name or "unknown",
            intent=intent
        )

        # Invoke LLM
        messages = [SystemMessage(content=prompt_text)]
        response = await llm.ainvoke(messages)
        content = response.content

        # Check if content is empty or None
        if not content or not content.strip():
            logger.warning("LLM returned empty content for episodic memory creation")
            return 0

        # Parse JSON response
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()

        # Log the content for debugging
        logger.debug(f"Attempting to parse episodic JSON content: {content[:200]}...")

        episode_data = json.loads(content)

        # Create episodic memory
        memory_service = get_memory_service()

        await memory_service.save_episodic_memory(
            user_id=user_id,
            episode_type=episode_data["episode_type"],
            episode_summary=episode_data["episode_summary"],
            full_context={
                "query": user_query,
                "response": assistant_response,
                "nodes_executed": nodes_executed,
                "rag_docs_count": rag_docs_count,
                "key_learnings": episode_data.get("key_learnings", [])
            },
            success_score=episode_data.get("success_score", success_score),
            conversation_id=conversation_id,
            client_name=client_name,
            intent=intent,
            tags=episode_data.get("tags", []),
            execution_time_ms=execution_time_ms,
            embedding=None  # TODO: Generate embeddings in future
        )

        logger.info(f"Created episodic memory: {episode_data['episode_type']}")
        return 1

    except json.JSONDecodeError as e:
        logger.error(f"JSON parsing error in episodic memory creation: {e}")
        logger.error(f"Raw LLM response: {content if 'content' in locals() else 'No content'}")
        return 0
    except Exception as e:
        logger.error(f"Error creating episodic memory: {e}", exc_info=True)
        return 0
