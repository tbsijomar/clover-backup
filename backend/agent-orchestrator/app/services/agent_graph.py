"""
LangGraph Agent Orchestrator
Main agent graph construction and execution
"""
import logging
import uuid
from uuid import UUID
from typing import Optional, Literal, Union
from datetime import datetime

from langgraph.graph import StateGraph, END
# from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.checkpoint.memory import InMemorySaver
from langchain_core.messages import HumanMessage
from langgraph.graph.state import CompiledStateGraph

from app.config import settings
from app.services.utils import visualize_graph
from app.services.agent_state import AgentState
from app.services.conversation_service import get_conversation_service
from app.services.nodes import (
    parse_intent_node,
    rag_retriever_node,
    response_builder_node,
    admin_router_node,
    route_from_admin_router,
    memory_loader_node,
    memory_writer_node,
    conversation_summarizer_node,
    supervisor_agent_node,
    route_from_supervisor,
)
from app.services.nodes.profile_checker import profile_checker_node_sync, should_profile_user
from app.services.nodes.user_profiling import user_profiling_node
from app.services.nodes.lark_mcp_node import lark_mcp_node
from app.services.nodes.task_executor import task_executor_node, should_continue_execution
from app.services.nodes.supervisor_synthesis import supervisor_synthesis_node

logger = logging.getLogger(__name__)

# Global agent app instance
_agent_app = None


def build_agent_graph() -> StateGraph:
    """
    Construct the LangGraph agent workflow

    Architecture Flow (Refactored v2.4.0):

    1. admin_router → profile_checker/memory_loader
    2. profile_checker → user_profiling/memory_loader
    3. memory_loader → supervisor_agent
    4. supervisor_agent → response_builder (greetings) OR task_executor (all other queries)
    5. task_executor → supervisor_synthesis (after gathering context)
    6. supervisor_synthesis → response_builder (generates final response using LLM)
    7. response_builder → memory_writer → conversation_summarizer → END

    Key Changes:
    - supervisor_synthesis: NEW node that generates final response using LLM after context gathering
    - response_builder: NOW pure formatter (no LLM), only handles channel routing (Lark vs admin-console)
    - Supervisor correctly delegates to lark_base_agent (not lark_mcp) and uses rag_agent for code search

    Returns:
        Compiled StateGraph
    """
    logger.info("Building agent graph")

    # Initialize graph with agent state
    workflow = StateGraph(AgentState)

    # Add nodes
    workflow.add_node("admin_router", admin_router_node)
    workflow.add_node("profile_checker", profile_checker_node_sync)
    workflow.add_node("user_profiling", user_profiling_node)
    workflow.add_node("memory_loader", memory_loader_node)
    workflow.add_node("supervisor_agent", supervisor_agent_node)  # Unified classifier + execution planner
    workflow.add_node("task_executor", task_executor_node)  # Calls specialized agents as functions
    workflow.add_node("supervisor_synthesis", supervisor_synthesis_node)  # Generates final response from gathered context
    workflow.add_node("response_builder", response_builder_node)  # Pure formatter for channel routing
    workflow.add_node("memory_writer", memory_writer_node)
    workflow.add_node("conversation_summarizer", conversation_summarizer_node)

    # Set entry point - admin router is now the first node
    workflow.set_entry_point("admin_router")

    # Add conditional routing from admin router
    # Admin users go directly to memory_loader (skip profiling), regular users go to profile_checker
    workflow.add_conditional_edges(
        "admin_router",
        route_from_admin_router,
        {
            "profile_checker": "profile_checker",
            "memory_loader": "memory_loader",
        }
    )

    # Add conditional routing from profile checker
    workflow.add_conditional_edges(
        "profile_checker",
        should_profile_user,
        {
            "user_profiling": "user_profiling",
            "memory_loader": "memory_loader",
        }
    )

    # User profiling ends the flow (user will send responses, then continue)
    workflow.add_edge("user_profiling", END)

    # Memory loader → supervisor_agent (unified classification + execution planning)
    workflow.add_edge("memory_loader", "supervisor_agent")

    # Supervisor agent routes to ONLY two destinations:
    # 1. response_builder (for greetings/confirmations - no agents needed)
    # 2. task_executor (for all other queries - calls agents as functions)
    workflow.add_conditional_edges(
        "supervisor_agent",
        route_from_supervisor,
        {
            "response_builder": "response_builder",
            "task_executor": "task_executor",
        }
    )

    # Task executor loops until all tasks complete, then goes to supervisor_synthesis
    workflow.add_conditional_edges(
        "task_executor",
        should_continue_execution,
        {
            "task_executor": "task_executor",  # More tasks to execute
            "supervisor_synthesis": "supervisor_synthesis",  # All tasks complete, synthesize response
        }
    )

    # Supervisor synthesis generates final response, then goes to response_builder for formatting
    workflow.add_edge("supervisor_synthesis", "response_builder")

    # Connect response builder to memory writer
    workflow.add_edge("response_builder", "memory_writer")

    # Connect memory writer to conversation summarizer
    workflow.add_edge("memory_writer", "conversation_summarizer")

    # Connect conversation summarizer to END
    workflow.add_edge("conversation_summarizer", END)

    logger.info("Agent graph constructed")
    return workflow


def compile_agent(checkpointer: Optional[InMemorySaver] = None) -> CompiledStateGraph:
    """
    Compile the agent graph with optional checkpointing
    
    Args:
        checkpointer: Optional PostgreSQL checkpointer for conversation memory
        
    Returns:
        Compiled agent application
    """
    workflow = build_agent_graph()
    
    if checkpointer:
        logger.info("Compiling agent with PostgreSQL checkpointer")
        return workflow.compile(checkpointer=checkpointer)
    
    logger.info("Compiling agent without checkpointer")
    return workflow.compile()


def get_agent_app():
    """
    Get or create agent application instance
    
    Returns:
        Compiled agent application
    """
    global _agent_app
    
    if _agent_app is None:
        logger.info("Initializing agent application")
        
        # Setup PostgreSQL checkpointer for conversation memory
        # Note: Checkpointer requires specific schema setup
        # For now, we'll use without checkpointer
        # checkpointer = PostgresSaver(conn_string=settings.DATABASE_URL)
        checkpointer = InMemorySaver()
        
        _agent_app = compile_agent(checkpointer=checkpointer)
        logger.info("Agent application initialized")
        
        # Visualize graph for debugging
        # graph_bytes = _agent_app.get_graph().draw_mermaid_png()
        
        # visualize_graph(graph_bytes)
    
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
    Process incoming message through agent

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
    app = get_agent_app()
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

    # Create initial state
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
            "user_id": user_id,
            "user_role": user_role,
        }
    }

    # Configure execution
    config = {
        "configurable": {
            "thread_id": conversation_id
        }
    }

    logger.info(f"Processing message for {user_role} user {user_id}")
    logger.info(f"Conversation ID: {conversation_id}")

    try:
        # Execute agent
        result = await app.ainvoke(initial_state, config=config)

        logger.info(f"Agent execution completed successfully")
        logger.info(f"Intent: {result.get('intent')}, Response sent: {result.get('response_sent')}")

        # Increment message pairs count for this conversation
        try:
            await conversation_service.increment_message_pairs(UUID(conversation_id))
            logger.debug(f"Incremented message pairs count for conversation {conversation_id}")
        except Exception as e:
            logger.error(f"Error incrementing message pairs: {e}")

        # Save messages to database (optional - for persistence)
        try:
            assistant_response = ""
            if result.get("messages"):
                last_message = result["messages"][-1]
                if hasattr(last_message, "content"):
                    assistant_response = last_message.content

            if assistant_response:
                await conversation_service.save_messages(
                    conversation_id=UUID(conversation_id),
                    user_message=message,
                    assistant_message=assistant_response,
                    lark_message_id=lark_message_id,
                    retrieved_docs=result.get("retrieved_docs", []),
                    metadata={
                        "intent": result.get("intent"),
                        "confidence": result.get("confidence", 0.0)
                    }
                )
                logger.debug(f"Saved messages to database for conversation {conversation_id}")
        except Exception as e:
            logger.error(f"Error saving messages: {e}")

        return {
            "success": True,
            "state": result,
            "conversation_id": result["conversation_id"],
            "response_sent": result.get("response_sent", False),
            "final_response": result.get("final_response"),  # For admin-console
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
    app = get_agent_app()
    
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
    import asyncio
    
    async def test():
        result = await process_message(
            user_id="user_123",
            user_role="developer",
            lark_chat_id="chat_456",
            message="How do I reset my password?"
        )
        print(result)
    
    asyncio.run(test())
    