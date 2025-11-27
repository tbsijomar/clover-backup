"""
LangGraph Agent Orchestrator
Main agent graph construction and execution
"""
import logging
import uuid
from typing import Optional
from datetime import datetime

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.base import BaseCheckpointSaver
from langchain_core.messages import HumanMessage
from langgraph.graph.state import CompiledStateGraph

from app.services.agent_state import AgentState
from app.services.conversation_service import get_conversation_service
from app.services.nodes import (
    response_builder_node,
    admin_router_node,
    route_from_admin_router,
    memory_loader_node,
    memory_writer_node,
)
from app.services.nodes.profile_checker import profile_checker_node_sync, should_profile_user
from app.services.nodes.user_profiling_updated import user_profiling_updated_node
from app.services.nodes.supervisor_agent_simplified import (
    supervisor_agent_node_simplified,
    route_from_supervisor_simplified
)
from app.services.utils import visualize_graph

logger = logging.getLogger(__name__)

# Global agent app and checkpointer instances
_agent_app = None
_redis_checkpointer = None  # Redis checkpointer instance


def build_agent_graph() -> StateGraph:
    """
    Construct the LangGraph agent workflow (Simplified v3.0.0)

    Architecture Flow:
    1. admin_router → profile_checker/memory_loader
    2. profile_checker → user_profiling/memory_loader
    3. memory_loader → supervisor_agent (iterative router)
    4. supervisor_agent → user_profiling (if profile incomplete) OR response_builder
    5. response_builder → memory_writer
    6. memory_writer → END

    Simplified Architecture:
    - Supervisor calls specialized agents as functions (not separate nodes)
    - Iterative loop within supervisor (max 3 iterations)
    - Context evaluation after each iteration
    - No separate task_executor or supervisor_synthesis nodes

    Returns:
        Compiled StateGraph
    """
    logger.info("Building simplified agent graph (v3.0.0)")

    # Initialize graph with agent state
    workflow = StateGraph(AgentState)

    # Add nodes (simplified - removed task_executor, supervisor_synthesis)
    workflow.add_node("admin_router", admin_router_node)
    workflow.add_node("profile_checker", profile_checker_node_sync)
    workflow.add_node("user_profiling", user_profiling_updated_node)
    workflow.add_node("memory_loader", memory_loader_node)
    workflow.add_node("supervisor_agent", supervisor_agent_node_simplified)
    workflow.add_node("response_builder", response_builder_node)
    workflow.add_node("memory_writer", memory_writer_node)

    # Set entry point
    workflow.set_entry_point("admin_router")

    # Admin router → profile_checker (regular users) OR memory_loader (admin users)
    workflow.add_conditional_edges(
        "admin_router",
        route_from_admin_router,
        {
            "profile_checker": "profile_checker",
            "memory_loader": "memory_loader",
        }
    )

    # Profile checker → user_profiling (incomplete) OR memory_loader (complete)
    workflow.add_conditional_edges(
        "profile_checker",
        should_profile_user,
        {
            "user_profiling": "user_profiling",
            "memory_loader": "memory_loader",
        }
    )

    # User profiling ends flow (user will send next message)
    workflow.add_edge("user_profiling", END)

    # Memory loader → supervisor_agent
    workflow.add_edge("memory_loader", "supervisor_agent")

    # Supervisor → user_profiling (if needed) OR response_builder
    workflow.add_conditional_edges(
        "supervisor_agent",
        route_from_supervisor_simplified,
        {
            "profiling_agent": "user_profiling",
            "response_builder": "response_builder",
        }
    )

    # Response builder → memory writer
    workflow.add_edge("response_builder", "memory_writer")

    # Memory writer → END
    workflow.add_edge("memory_writer", END)

    logger.info("Simplified agent graph constructed (6 nodes)")
    return workflow


def compile_agent(checkpointer: Optional[BaseCheckpointSaver] = None) -> CompiledStateGraph:
    """
    Compile the agent graph with optional checkpointing

    Args:
        checkpointer: Optional checkpointer for conversation memory (PostgresSaver or InMemorySaver)

    Returns:
        Compiled agent application
    """
    workflow = build_agent_graph()

    if checkpointer:
        logger.info("Compiling agent with checkpointer")
        return workflow.compile(checkpointer=checkpointer)

    logger.info("Compiling agent without checkpointer")
    return workflow.compile()


def get_agent_app():
    """
    Get or create agent application instance

    Returns:
        Compiled agent application
    """
    global _agent_app, _checkpointer_context

    if _agent_app is None:
        logger.info("Initializing agent application")

        try:
            # Setup PostgreSQL checkpointer for conversation memory
            # Checkpointer persists state between message interactions
            logger.info("Creating async PostgreSQL checkpointer")

            # For sync initialization, we'll compile without checkpointer first
            # The async checkpointer will be initialized lazily on first use
            logger.warning("Compiling agent without checkpointer (will use in-memory for sync init)")
            _agent_app = compile_agent(checkpointer=None)
            logger.info("Agent application initialized (checkpointer will be set up on first async call)")

        except Exception as e:
            logger.error(f"Failed to initialize agent: {e}", exc_info=True)
            logger.warning("Falling back to agent without checkpointer")
            _agent_app = compile_agent(checkpointer=None)

        # # Visualize graph for debugging
        # graph_bytes = _agent_app.get_graph().draw_mermaid_png()
        # visualize_graph(graph_bytes)

    return _agent_app


async def get_agent_app_async():
    """
    Get or create agent application instance with Redis checkpointer

    Returns:
        Compiled agent application with checkpointer
    """
    global _agent_app, _redis_checkpointer

    # Always initialize with Redis checkpointer if not already done
    if _agent_app is None or _redis_checkpointer is None:
        logger.info("Initializing agent application with Redis checkpointer")

        try:
            # Import Redis checkpointer
            from app.services.redis_checkpointer import RedisCheckpointer
            from app.services.redis_store import redis_store

            # Setup Redis checkpointer for conversation memory
            logger.info("Creating Redis checkpointer")

            # Use existing Redis client from redis_store
            _redis_checkpointer = RedisCheckpointer(
                redis_client=redis_store.redis_client,
                ttl=3600  # 1 hour TTL for checkpoints
            )

            _agent_app = compile_agent(checkpointer=_redis_checkpointer)
            logger.info("Agent application initialized with Redis checkpointer")

        except Exception as e:
            logger.error(f"Failed to initialize Redis checkpointer: {e}", exc_info=True)
            logger.warning("Falling back to agent without checkpointer")
            _agent_app = compile_agent(checkpointer=None)

    visualize_graph(_agent_app.get_graph().draw_mermaid_png())

    return _agent_app


async def process_message(
    user_id: str,
    user_role: str,
    lark_chat_id: str,
    message: str,
    lark_message_id: Optional[str] = None,
    conversation_id: Optional[str] = None
) -> dict:
    """
    Process incoming message through agent with Redis locks

    Args:
        user_id: User ID from Lark OAuth
        user_role: "fc" or "developer"
        lark_chat_id: Lark chat ID for responses
        message: User message content
        lark_message_id: Lark message ID
        conversation_id: Optional conversation ID for memory

    Returns:
        Result dictionary with success status and state
    """
    from app.services.redis_conversation_service import redis_conversation_service

    app = await get_agent_app_async()
    conversation_service = get_conversation_service()

    # Create/retrieve UserSession and Conversation in database
    try:
        # Get or create user session
        user_session = await conversation_service.get_or_create_session(
            user_id=user_id,
            user_role=user_role
        )

        # Get or create conversation
        conversation, is_new = await conversation_service.get_or_create_conversation(
            user_session_id=user_session.id,
            lark_chat_id=lark_chat_id,
            conversation_id=conversation_id
        )

        # Use the conversation ID from database
        conversation_id = str(conversation.id)

        if is_new:
            logger.info(f"Created new conversation {conversation_id} for user {user_id}")
        else:
            logger.info(f"Retrieved existing conversation {conversation_id} for user {user_id}")

    except Exception as e:
        logger.error(f"Error creating/retrieving conversation: {e}", exc_info=True)
        # Fallback to generated ID if DB operation fails
        if not conversation_id:
            conversation_id = f"conv_{user_id}_{lark_chat_id}_{uuid.uuid4().hex[:8]}"
        logger.warning(f"Using fallback conversation_id: {conversation_id}")

    # Acquire Redis lock to prevent concurrent processing
    lock_acquired = False
    try:
        lock_acquired = await redis_conversation_service.acquire_conversation_lock(
            user_id=user_id,
            conversation_id=conversation_id,
            timeout=30
        )

        if not lock_acquired:
            logger.warning(f"Lock not acquired for conversation {conversation_id}")
            return {
                "success": False,
                "error": "Another message is being processed. Please wait.",
                "conversation_id": conversation_id,
                "response_sent": False
            }

        logger.info(f"Lock acquired for conversation {conversation_id}")

        # Add user message to Redis
        await redis_conversation_service.add_message(
            conversation_id=conversation_id,
            role="user",
            content=message
        )

        # Load recent messages from Redis
        messages_from_redis = await redis_conversation_service.get_messages(
            conversation_id=conversation_id,
            limit=10  # Last 10 messages for context
        )

        # Convert to LangChain messages
        from langchain_core.messages import HumanMessage, AIMessage
        langchain_messages = []
        for msg in messages_from_redis:
            if msg["role"] == "user":
                langchain_messages.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                langchain_messages.append(AIMessage(content=msg["content"]))

        logger.info(f"Loaded {len(langchain_messages)} messages from Redis")

        # Configure execution with thread_id for checkpointer
        config = {
            "configurable": {
                "thread_id": conversation_id
            }
        }

        # Try to get existing state from checkpointer to preserve profiling state
        existing_state = None
        try:
            # Get the checkpointer state if it exists
            state_snapshot = app.get_state(config)
            logger.info(f"State snapshot retrieved from checkpointer for conversation {conversation_id}")
            if state_snapshot and hasattr(state_snapshot, 'values'):
                existing_state = state_snapshot.values
                logger.info(f"Retrieved existing state from checkpointer for conversation {conversation_id}")
                logger.debug(f"Existing state keys: {existing_state.keys() if existing_state else 'None'}")
                if existing_state:
                    logger.info(f"awaiting_profile_info: {existing_state.get('awaiting_profile_info')}, "
                              f"profile_complete: {existing_state.get('profile_complete')}")
        except Exception as e:
            logger.debug(f"No existing state found in checkpointer: {e}")
            existing_state = None

        # If no checkpointer state, try to load profiling state from Redis
        profiling_state_from_redis = None
        if not existing_state:
            try:
                profiling_responses = await redis_conversation_service.get_profiling_state(conversation_id)
                if profiling_responses:
                    logger.info(f"Loaded profiling state from Redis: {profiling_responses}")
                    # Determine current profiling step based on what's been filled
                    # Note: After showing summary card, we should be at 'confirm' step waiting for yes/no
                    if "clients" in profiling_responses:
                        # All data collected, waiting for confirmation
                        profiling_state_from_redis = {"profiling_step": "confirm"}
                    elif "solutions" in profiling_responses:
                        # Check if FC role - if so, need clients; otherwise go to confirm
                        role = profiling_responses.get("role", "")
                        from app.services.nodes.user_profiling_updated import _is_fc_role
                        if _is_fc_role(role):
                            profiling_state_from_redis = {"profiling_step": "clients"}
                        else:
                            # Non-FC with solutions filled = ready for confirmation
                            profiling_state_from_redis = {"profiling_step": "confirm"}
                    elif "role" in profiling_responses:
                        profiling_state_from_redis = {"profiling_step": "solutions"}
                    elif "company" in profiling_responses:
                        profiling_state_from_redis = {"profiling_step": "role"}
                    else:
                        profiling_state_from_redis = {"profiling_step": "company"}
                    
                    profiling_state_from_redis["awaiting_profile_info"] = True
                    logger.info(f"Derived profiling step: {profiling_state_from_redis.get('profiling_step')}")
            except Exception as e:
                logger.debug(f"No profiling state found in Redis: {e}")

        # Create initial state with messages from Redis
        initial_state: AgentState = {
            "messages": langchain_messages,
            "user_id": user_id,
            "user_role": user_role,
            "lark_chat_id": lark_chat_id,
            "lark_message_id": lark_message_id,
            "conversation_id": conversation_id,
            # Preserve profile state from checkpointer if it exists, otherwise from Redis
            "user_profile": existing_state.get("user_profile") if existing_state else None,
            "profile_complete": (
                existing_state.get("profile_complete", False) if existing_state 
                else profiling_state_from_redis.get("profile_complete", False) if profiling_state_from_redis 
                else False
            ),
            "awaiting_profile_info": (
                existing_state.get("awaiting_profile_info", False) if existing_state 
                else profiling_state_from_redis.get("awaiting_profile_info", False) if profiling_state_from_redis 
                else False
            ),
            "profiling_step": (
                existing_state.get("profiling_step") if existing_state 
                else profiling_state_from_redis.get("profiling_step") if profiling_state_from_redis 
                else None
            ),
            "issue_context": None,
            "retrieved_docs": [],
            "next_action": None,
            "intent": None,
            "entities": {},
            "confidence": 0.0,
            "search_results": [],
            "lark_operation": None,
            "lark_mcp_results": None,
            # Memory system fields
            "_internal_memories": None,
            "memory_ids_used": [],
            "query_classification": None,
            # Supervisor agent fields
            "execution_plan": None,
            "current_task_id": None,
            "agent_outputs": {},
            "delegation_history": [],
            # Lark operations fields
            "lark_tasks_created": [],
            "lark_base_operations": [],
            "lark_documents_analyzed": [],
            "error": None,
            "response_sent": False,
            "final_response": None,
            "execution_metadata": existing_state.get("execution_metadata", {
                "started_at": datetime.utcnow().isoformat(),
                "user_id": user_id,
                "user_role": user_role,
            }) if existing_state else {
                "started_at": datetime.utcnow().isoformat(),
                "user_id": user_id,
                "user_role": user_role,
            }
        }

        logger.info(f"Processing message for {user_role} user {user_id}")
        logger.info(f"Conversation ID: {conversation_id}")

        # Execute agent
        logger.info(f"Invoking agent for conversation {conversation_id}")
        result = await app.ainvoke(initial_state, config=config)

        logger.info(f"Agent execution completed successfully")
        logger.info(f"Intent: {result.get('intent')}, Response sent: {result.get('response_sent')}")

        # Add assistant response to Redis
        if result.get("final_response"):
            await redis_conversation_service.add_message(
                conversation_id=conversation_id,
                role="assistant",
                content=result["final_response"],
                metadata={
                    "intent": result.get("intent"),
                    "retrieved_docs_count": len(result.get("retrieved_docs", []))
                }
            )
            logger.info(f"Added assistant response to Redis")

        # Check if summarization needed (12 message pairs)
        message_pairs = await redis_conversation_service.get_message_pairs_count(conversation_id)
        logger.info(f"Message pairs count: {message_pairs}")

        if message_pairs >= 12:
            logger.info(f"Reached 12 message pairs, triggering summarization")

            # Import and call summarization service
            from app.services.conversation_summarization_service import summarize_and_save_to_postgres

            try:
                await summarize_and_save_to_postgres(conversation_id)
                # Clear Redis messages after successful summarization
                await redis_conversation_service.clear_messages(conversation_id)
                logger.info(f"Summarized and cleared Redis messages for {conversation_id}")
            except Exception as e:
                logger.error(f"Error during summarization: {e}", exc_info=True)

        return {
            "success": True,
            "state": result,
            "conversation_id": result["conversation_id"],
            "response_sent": result.get("response_sent", False),
            "final_response": result.get("final_response"),
            "error": result.get("error")
        }

    except Exception as e:
        logger.error(f"Agent execution failed: {e}", exc_info=True)
        return {
            "success": False,
            "error": str(e),
            "conversation_id": conversation_id,
            "response_sent": False,
            "final_response": None
        }

    finally:
        # Always release Redis lock
        if lock_acquired:
            await redis_conversation_service.release_conversation_lock(
                user_id=user_id,
                conversation_id=conversation_id
            )
            logger.info(f"Released lock for conversation {conversation_id}")


async def stream_message(
    user_id: str,
    user_role: str,
    lark_chat_id: str,
    message: str,
    lark_message_id: Optional[str] = None,
    conversation_id: Optional[str] = None
):
    """
    Stream agent execution for real-time updates
    
    Args:
        user_id: User ID from Lark OAuth
        user_role: "fc" or "developer"
        lark_chat_id: Lark chat ID for responses
        message: User message content
        lark_message_id: Lark message ID
        conversation_id: Optional conversation ID for memory
        
    Yields:
        Event dictionaries with type and data
    """
    app = await get_agent_app_async()
    
    if not conversation_id:
        conversation_id = f"conv_{user_id}_{lark_chat_id}_{uuid.uuid4().hex[:8]}"
    
    initial_state: AgentState = {
        "messages": [HumanMessage(content=message)],
        "user_id": user_id,
        "user_role": user_role,
        "lark_chat_id": lark_chat_id,
        "lark_message_id": lark_message_id,
        "conversation_id": conversation_id,
        "user_profile": None,
        "profile_complete": False,
        "awaiting_profile_info": False,
        "issue_context": None,
        "retrieved_docs": [],
        "next_action": None,
        "intent": None,
        "entities": {},
        "confidence": 0.0,
        "search_results": [],
        "lark_operation": None,
        "lark_mcp_results": None,
        # Memory system fields (v2.3.0+)
        "_internal_memories": None,
        "memory_ids_used": [],
        "query_classification": None,
        # Supervisor agent fields
        "execution_plan": None,
        "current_task_id": None,
        "agent_outputs": {},
        "delegation_history": [],
        # Lark operations fields
        "lark_tasks_created": [],
        "lark_base_operations": [],
        "lark_documents_analyzed": [],
        "error": None,
        "response_sent": False,
        "final_response": None,  # For admin-console responses
        "execution_metadata": {
            "started_at": datetime.utcnow().isoformat(),
        }
    }
    
    config = {"configurable": {"thread_id": conversation_id}}
    
    logger.info(f"Starting streaming execution for conversation {conversation_id}")
    
    async for event in app.astream_events(initial_state, version="v1", config=config):
        if event["event"] == "on_chat_model_stream":
            # Stream LLM output
            chunk = event["data"]["chunk"]
            yield {
                "type": "llm_stream",
                "content": chunk.content if hasattr(chunk, "content") else str(chunk)
            }
        elif event["event"] == "on_tool_start":
            # Tool execution started
            yield {
                "type": "tool_start",
                "tool_name": event["name"]
            }
        elif event["event"] == "on_tool_end":
            # Tool execution completed
            yield {
                "type": "tool_end",
                "tool_name": event["name"]
            }
        elif event["event"] == "on_chain_start":
            # Node execution started
            yield {
                "type": "node_start",
                "node_name": event.get("name", "unknown")
            }
        elif event["event"] == "on_chain_end":
            # Node execution completed
            yield {
                "type": "node_end",
                "node_name": event.get("name", "unknown")
            }

if __name__ == "__main__":
    
    # Test agent graph visualization
    agent_app = get_agent_app()
    graph_png = agent_app.get_graph().draw_mermaid_png()
    visualize_graph(graph_png)
    