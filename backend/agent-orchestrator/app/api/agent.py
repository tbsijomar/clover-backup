"""
Agent interaction endpoints for direct communication with the agent orchestrator
"""
import logging
from typing import Optional
from uuid import uuid4

from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel, Field
from langchain_core.messages import HumanMessage

from app.services.agent_graph import process_message
from app.config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix=f"{settings.API_PREFIX}/agent", tags=["agent"])


class AgentQueryRequest(BaseModel):
    """Request model for agent query"""
    message: str = Field(..., description="User message to send to the agent", min_length=1)
    user_id: Optional[str] = Field(default=None, description="User ID for conversation tracking")
    conversation_id: Optional[str] = Field(default=None, description="Conversation ID for context")
    client_name: Optional[str] = Field(default=None, description="Client context for the query")
    additional_context: Optional[dict] = Field(default=None, description="Additional context for the agent")


class AgentQueryResponse(BaseModel):
    """Response model for agent query"""
    conversation_id: str = Field(..., description="Unique conversation ID")
    message: str = Field(..., description="Agent's response message")
    sources: Optional[list] = Field(default=None, description="Sources used by the agent")
    client_detected: Optional[str] = Field(default=None, description="Detected client name")
    intent: Optional[str] = Field(default=None, description="Detected user intent")
    execution_time_ms: Optional[float] = Field(default=None, description="Total execution time")
    metadata: Optional[dict] = Field(default=None, description="Additional metadata")


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    agent_ready: bool
    version: str


@router.post("/query", response_model=AgentQueryResponse)
async def query_agent(request: AgentQueryRequest):
    """
    Send a query directly to the agent orchestrator
    
    This endpoint allows direct interaction with the agent without going through
    the Lark webhook. Useful for testing, admin console interaction, and integrations.
    
    Args:
        request: Agent query request containing message and context
        
    Returns:
        Agent response with answer and metadata
        
    Raises:
        HTTPException: If agent processing fails
    """
    try:
        # Generate IDs if not provided
        conversation_id = request.conversation_id or str(uuid4())
        user_id = request.user_id or "admin_console"
        # Use a virtual chat ID for admin console
        lark_chat_id = f"admin_chat_{user_id}"
        
        logger.info(f"Agent query received - conversation_id: {conversation_id}, user: {user_id}")
        logger.debug(f"Query message: {request.message[:100]}...")
        
        # Process message through agent
        # Note: For admin console, we bypass Lark authentication
        result = await process_message(
            user_id=user_id,
            user_role="admin",  # Admin console user
            lark_chat_id=lark_chat_id,
            message=request.message,
            lark_message_id=None,
            conversation_id=conversation_id
        )
        
        # Extract response data from result state
        state = result.get("state", {})
        messages = state.get("messages", [])
        
        # Get the last AI message
        response_text = "No response generated"
        if messages:
            for msg in reversed(messages):
                if hasattr(msg, 'content') and not isinstance(msg, HumanMessage):
                    response_text = msg.content
                    break
        
        # Build response
        response_data = {
            "conversation_id": conversation_id,
            "message": response_text,
            "sources": state.get("retrieved_docs", []),
            "client_detected": state.get("client_name"),
            "intent": state.get("intent"),
            "execution_time_ms": None,  # Calculate if needed
            "metadata": {
                "node_execution_order": [],
                "user_role": "admin",
                "success": result.get("success", False),
            }
        }
        
        logger.info(f"Agent query completed - conversation_id: {conversation_id}")
        return AgentQueryResponse(**response_data)
        
    except Exception as e:
        logger.error(f"Agent query failed: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Agent processing failed: {str(e)}"
        )


@router.get("/health", response_model=HealthResponse)
async def agent_health():
    """
    Check if the agent is ready to process requests
    
    Returns:
        Health status of the agent system
    """
    try:
        from app.services.agent_graph import get_agent_app
        
        agent = get_agent_app()
        agent_ready = agent is not None
        
        return HealthResponse(
            status="healthy" if agent_ready else "unhealthy",
            agent_ready=agent_ready,
            version=settings.APP_VERSION
        )
    except Exception as e:
        logger.error(f"Agent health check failed: {str(e)}")
        return HealthResponse(
            status="unhealthy",
            agent_ready=False,
            version=settings.APP_VERSION
        )


@router.get("/capabilities")
async def agent_capabilities():
    """
    Get information about agent capabilities and configuration
    
    Returns:
        Agent capabilities and configuration details
    """
    return {
        "capabilities": [
            "client_detection",
            "intent_parsing",
            "user_profiling",
            "rag_retrieval",
            "multi_turn_conversation",
        ],
        "configuration": {
            "max_iterations": settings.AGENT_MAX_ITERATIONS,
            "timeout_seconds": settings.AGENT_TIMEOUT,
            "memory_limit": settings.CONVERSATION_MEMORY_LIMIT,
            "rag_top_k": settings.RAG_TOP_K,
            "rag_score_threshold": settings.RAG_SCORE_THRESHOLD,
        },
        "supported_features": {
            "client_context_detection": True,
            "knowledge_base_search": True,
            "conversation_memory": True,
            "user_profiling": True,
            "intent_classification": True,
        }
    }
