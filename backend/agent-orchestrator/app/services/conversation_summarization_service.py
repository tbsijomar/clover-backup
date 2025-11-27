"""
Conversation Summarization Service
Summarizes conversations from Redis and saves to PostgreSQL
"""
import logging
from uuid import UUID
from typing import List, Dict, Any

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage

from app.config import settings
from app.services.redis_conversation_service import redis_conversation_service
from app.services.conversation_service import get_conversation_service

logger = logging.getLogger(__name__)


async def generate_conversation_summary(messages: List[Dict[str, Any]]) -> str:
    """
    Generate summary of conversation using gpt-4o-mini

    Args:
        messages: List of message dictionaries from Redis

    Returns:
        Summary string
    """
    if not messages:
        return "No messages to summarize"

    # Build conversation text
    conversation_text = []
    for msg in messages:
        role = msg.get("role", "unknown")
        content = msg.get("content", "")
        conversation_text.append(f"{role.upper()}: {content}")

    full_conversation = "\n\n".join(conversation_text)

    summary_prompt = f"""Summarize this conversation concisely in 2-3 sentences, focusing on:
1. Main topics discussed
2. Key decisions or actions taken
3. Important context for future reference

CONVERSATION:
{full_conversation}

Provide a clear, professional summary."""

    llm = ChatOpenAI(
        model=settings.OPENAI_MODEL_MINI,  # gpt-4o-mini for cost efficiency
        temperature=0.3,
        api_key=settings.OPENAI_API_KEY,
        base_url=settings.OPENAI_BASE_URL
    )

    messages_llm = [HumanMessage(content=summary_prompt)]
    response = await llm.ainvoke(messages_llm)

    summary = response.content
    logger.info(f"Generated summary ({len(summary)} chars): {summary[:100]}...")

    return summary


async def summarize_and_save_to_postgres(conversation_id: str):
    """
    Summarize conversation from Redis and save to PostgreSQL

    This function:
    1. Loads all messages from Redis
    2. Generates summary using gpt-4o-mini
    3. Saves summary to conversations table in PostgreSQL
    4. Updates conversation metadata

    Args:
        conversation_id: Conversation ID to summarize
    """
    logger.info(f"Summarizing conversation {conversation_id}")

    try:
        # Get all messages from Redis
        messages = await redis_conversation_service.get_messages(conversation_id)

        if not messages:
            logger.warning(f"No messages found in Redis for conversation {conversation_id}")
            return

        logger.info(f"Retrieved {len(messages)} messages from Redis")

        # Generate summary with gpt-4o-mini
        summary = await generate_conversation_summary(messages)

        # Calculate message pairs count
        message_pairs_count = len(messages) // 2

        # Save to PostgreSQL
        conversation_service = get_conversation_service()

        await conversation_service.update_conversation_summary(
            conversation_id=UUID(conversation_id),
            summary=summary,
            message_pairs_count=message_pairs_count
        )

        logger.info(
            f"Saved summary to PostgreSQL for conversation {conversation_id} "
            f"({message_pairs_count} message pairs)"
        )

    except Exception as e:
        logger.error(f"Error summarizing conversation {conversation_id}: {e}", exc_info=True)
        raise
