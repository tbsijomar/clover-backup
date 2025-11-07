"""
Admin Agent API Routes
Direct agent interaction for admin users without Lark authentication
"""
import logging
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.services.agent_graph import process_message
from app.config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix=f"{settings.API_PREFIX}/agent", tags=["admin-agent"])


# ========== Request/Response Models ==========

class AdminAgentQueryRequest(BaseModel):
    """Request model for admin agent query"""
    message: str
    conversation_id: Optional[str] = None
    client_name: Optional[str] = None
    user_role: str = "admin"  # admin, fc, developer


class AdminAgentQueryResponse(BaseModel):
    """Response model for admin agent query"""
    conversation_id: str
    message: str
    intent: Optional[str] = None
    client_detected: Optional[str] = None
    execution_time_ms: Optional[float] = None
    sources: list = []
    metadata: dict = {}


class AgentCapabilitiesResponse(BaseModel):
    """Response model for agent capabilities"""
    capabilities: list[str]
    configuration: dict
    supported_features: dict


# ========== Endpoints ==========

@router.post("/query", response_model=AdminAgentQueryResponse)
async def query_agent(request: AdminAgentQueryRequest):
    """
    Send a query to the agent orchestrator from admin console

    This endpoint allows admin users to interact with the agent
    without requiring Lark authentication. It's designed for testing
    and direct interaction through the admin console.

    Args:
        request: Query request with message and optional context

    Returns:
        Agent response with conversation context
    """
    logger.info(f"Admin agent query: {request.message[:100]}...")

    try:
        # Use consistent admin user ID for conversation tracking
        # Use "admin_console" as the user_id for all admin console interactions
        admin_user_id = "admin_console"

        # Generate lark_chat_id (not actually used for admin, but required by agent)
        # Use conversation_id as chat_id if provided, else generate new one
        lark_chat_id = request.conversation_id or f"admin_chat_{uuid.uuid4().hex[:8]}"

        # Process message through agent
        result = await process_message(
            user_id=admin_user_id,
            user_role=request.user_role,
            lark_chat_id=lark_chat_id,
            message=request.message,
            lark_message_id=None,
            conversation_id=request.conversation_id
        )

        if not result["success"]:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Agent processing failed: {result.get('error')}"
            )

        # Extract state from result
        state = result.get("state", {})

        # Build response from state
        messages = state.get("messages", [])
        last_message = messages[-1] if messages else None

        response_text = ""
        if last_message and hasattr(last_message, "content"):
            response_text = last_message.content

        # Extract metadata
        intent = state.get("intent")
        retrieved_docs = state.get("retrieved_docs", [])
        execution_metadata = state.get("execution_metadata", {})

        # Calculate execution time
        exec_time = None
        if "started_at" in execution_metadata:
            from datetime import datetime
            try:
                started = datetime.fromisoformat(execution_metadata["started_at"].replace("Z", "+00:00"))
                ended = datetime.utcnow()
                exec_time = (ended - started).total_seconds() * 1000
            except Exception as e:
                logger.warning(f"Failed to calculate execution time: {e}")

        # Format sources from retrieved_docs
        sources = []
        for doc in retrieved_docs[:5]:  # Limit to top 5 sources
            sources.append({
                "title": doc.get("metadata", {}).get("source_filename", "Unknown"),
                "content": doc.get("text", "")[:200] + "..." if len(doc.get("text", "")) > 200 else doc.get("text", ""),
                "score": doc.get("score", 0.0)
            })

        # Detect client from client_name or profile
        client_detected = request.client_name
        if not client_detected:
            user_profile = state.get("user_profile")
            if user_profile:
                client_detected = user_profile.get("client_name")

        return AdminAgentQueryResponse(
            conversation_id=result["conversation_id"],
            message=response_text or "I'm having trouble generating a response. Please try again.",
            intent=intent,
            client_detected=client_detected,
            execution_time_ms=exec_time,
            sources=sources,
            metadata={
                "user_role": request.user_role,
                "profile_complete": state.get("profile_complete", False),
                "retrieved_docs_count": len(retrieved_docs)
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing admin agent query: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/capabilities", response_model=AgentCapabilitiesResponse)
async def get_agent_capabilities():
    """
    Get agent capabilities and configuration

    Returns information about what the agent can do and how it's configured.
    Useful for the admin console to display available features.

    Returns:
        Agent capabilities and configuration
    """
    logger.info("Fetching agent capabilities")

    return AgentCapabilitiesResponse(
        capabilities=[
            "rag_retrieval",
            "conversation_search",
            "issue_fetching",
            "code_search",
            "test_generation",
            "lark_mcp_operations",
            "user_profiling"
        ],
        configuration={
            "max_iterations": settings.AGENT_MAX_ITERATIONS,
            "timeout_seconds": settings.AGENT_TIMEOUT,
            "memory_limit": settings.CONVERSATION_MEMORY_LIMIT,
            "rag_top_k": settings.RAG_TOP_K,
            "rag_score_threshold": settings.RAG_SCORE_THRESHOLD
        },
        supported_features={
            "streaming": False,  # TODO: Implement streaming
            "multi_modal": False,
            "tool_calling": True,
            "memory": True,
            "citations": True,
            "lark_integration": True
        }
    )


@router.get("/health")
async def agent_health():
    """
    Health check for agent endpoints

    Returns:
        Health status
    """
    return {
        "status": "healthy",
        "service": "admin-agent",
        "version": settings.APP_VERSION
    }
