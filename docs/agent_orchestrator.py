#!/usr/bin/env python3
"""
Project Clover Agent Orchestrator
Main agent graph setup and execution
"""

from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.checkpoint.postgres import PostgresSaver
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_openai import ChatOpenAI
import os

# Define agent state
class AgentState(TypedDict):
    """Agent state structure"""
    messages: Annotated[list, add_messages]
    user_id: str
    user_role: str  # "fc" or "developer"
    lark_chat_id: str
    conversation_id: str
    
    # Context data
    issue_context: dict | None
    retrieved_docs: list[dict]
    code_snippets: list[dict]
    generated_test: dict | None
    test_result: dict | None
    search_results: list[dict]
    
    # Routing
    next_action: str | None
    entities: dict
    confidence: float
    
    # Error handling
    error: str | None
    response_sent: bool


# Node implementations (import from modules)
from nodes.intent_parser import parse_intent_node
from nodes.issue_fetcher import fetch_issue_node
from nodes.rag_retriever import rag_retriever_node
from nodes.code_searcher import search_code_node
from nodes.test_generator import generate_test_node
from nodes.test_runner import run_test_node
from nodes.conversation_search import search_conversations_node
from nodes.response_builder import build_response_node


def route_by_intent(state: AgentState) -> str:
    """Route to appropriate node based on intent
    
    Returns:
        Node name to route to
    """
    action = state.get("next_action")
    
    if action == "fetch_issue":
        return "issue_fetcher"
    elif action == "search_conversations":
        return "conversation_search"
    elif action == "retrieve_docs":
        return "rag_retriever"
    elif action == "search_code":
        return "code_searcher"
    elif action == "generate_test":
        return "test_generator"
    elif action == "run_test":
        return "test_runner"
    elif action == "show_help":
        return "response_builder"
    else:
        return "response_builder"


def should_continue_after_test_gen(state: AgentState) -> str:
    """Determine if test should be executed or just displayed
    
    Returns:
        "test_runner" if execution requested, else "response_builder"
    """
    # Check if user wants to run immediately (button click would set this)
    if state.get("execute_test_immediately"):
        return "test_runner"
    return "response_builder"


def build_agent_graph() -> StateGraph:
    """Construct the agent graph
    
    Returns:
        Compiled LangGraph StateGraph
    """
    # Initialize graph
    workflow = StateGraph(AgentState)
    
    # Add nodes
    workflow.add_node("intent_parser", parse_intent_node)
    workflow.add_node("issue_fetcher", fetch_issue_node)
    workflow.add_node("conversation_search", search_conversations_node)
    workflow.add_node("rag_retriever", rag_retriever_node)
    workflow.add_node("code_searcher", search_code_node)
    workflow.add_node("test_generator", generate_test_node)
    workflow.add_node("test_runner", run_test_node)
    workflow.add_node("response_builder", build_response_node)
    
    # Set entry point
    workflow.set_entry_point("intent_parser")
    
    # Add conditional routing from intent parser
    workflow.add_conditional_edges(
        "intent_parser",
        route_by_intent,
        {
            "issue_fetcher": "issue_fetcher",
            "conversation_search": "conversation_search",
            "rag_retriever": "rag_retriever",
            "code_searcher": "code_searcher",
            "test_generator": "test_generator",
            "test_runner": "test_runner",
            "response_builder": "response_builder"
        }
    )
    
    # Connect all nodes to response builder
    workflow.add_edge("issue_fetcher", "response_builder")
    workflow.add_edge("conversation_search", "response_builder")
    workflow.add_edge("rag_retriever", "response_builder")
    workflow.add_edge("code_searcher", "response_builder")
    
    # Test generator can route to runner or response
    workflow.add_conditional_edges(
        "test_generator",
        should_continue_after_test_gen,
        {
            "test_runner": "test_runner",
            "response_builder": "response_builder"
        }
    )
    
    workflow.add_edge("test_runner", "response_builder")
    workflow.add_edge("response_builder", END)
    
    return workflow


def compile_agent(checkpointer=None):
    """Compile the agent graph with optional checkpointing
    
    Args:
        checkpointer: Optional checkpoint saver for conversation memory
    
    Returns:
        Compiled agent application
    """
    workflow = build_agent_graph()
    
    if checkpointer:
        return workflow.compile(checkpointer=checkpointer)
    
    return workflow.compile()


# Global agent instance
_agent_app = None


def get_agent_app():
    """Get or create agent application instance
    
    Returns:
        Compiled agent application
    """
    global _agent_app
    
    if _agent_app is None:
        # Setup PostgreSQL checkpointer for conversation memory
        postgres_url = os.getenv("DATABASE_URL")
        checkpointer = PostgresSaver(conn_string=postgres_url) if postgres_url else None
        
        _agent_app = compile_agent(checkpointer=checkpointer)
    
    return _agent_app


async def process_message(
    user_id: str,
    user_role: str,
    lark_chat_id: str,
    message: str,
    conversation_id: str | None = None
) -> dict:
    """Process incoming message through agent
    
    Args:
        user_id: User ID from Lark OAuth
        user_role: "fc" or "developer"
        lark_chat_id: Lark chat ID for responses
        message: User message content
        conversation_id: Optional conversation ID for memory
    
    Returns:
        Agent response with state
    """
    app = get_agent_app()
    
    # Create initial state
    initial_state = AgentState(
        messages=[HumanMessage(content=message)],
        user_id=user_id,
        user_role=user_role,
        lark_chat_id=lark_chat_id,
        conversation_id=conversation_id or f"conv_{user_id}_{lark_chat_id}",
        issue_context=None,
        retrieved_docs=[],
        code_snippets=[],
        generated_test=None,
        test_result=None,
        search_results=[],
        next_action=None,
        entities={},
        confidence=0.0,
        error=None,
        response_sent=False
    )
    
    # Execute agent
    config = {"configurable": {"thread_id": initial_state["conversation_id"]}}
    
    try:
        result = await app.ainvoke(initial_state, config=config)
        return {
            "success": True,
            "state": result,
            "conversation_id": result["conversation_id"]
        }
    except Exception as e:
        import logging
        logging.error(f"Agent execution failed: {e}")
        return {
            "success": False,
            "error": str(e),
            "conversation_id": initial_state["conversation_id"]
        }


async def stream_message(
    user_id: str,
    user_role: str,
    lark_chat_id: str,
    message: str,
    conversation_id: str | None = None
):
    """Stream agent execution for real-time updates
    
    Args:
        user_id: User ID from Lark OAuth
        user_role: "fc" or "developer"
        lark_chat_id: Lark chat ID for responses
        message: User message content
        conversation_id: Optional conversation ID for memory
    
    Yields:
        Event dictionaries with type and data
    """
    app = get_agent_app()
    
    initial_state = AgentState(
        messages=[HumanMessage(content=message)],
        user_id=user_id,
        user_role=user_role,
        lark_chat_id=lark_chat_id,
        conversation_id=conversation_id or f"conv_{user_id}_{lark_chat_id}",
        issue_context=None,
        retrieved_docs=[],
        code_snippets=[],
        generated_test=None,
        test_result=None,
        search_results=[],
        next_action=None,
        entities={},
        confidence=0.0,
        error=None,
        response_sent=False
    )
    
    config = {"configurable": {"thread_id": initial_state["conversation_id"]}}
    
    async for event in app.astream_events(initial_state, version="v1", config=config):
        if event["event"] == "on_chat_model_stream":
            # Stream LLM output
            chunk = event["data"]["chunk"]
            yield {
                "type": "llm_stream",
                "content": chunk.content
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


if __name__ == "__main__":
    import asyncio
    
    # Example usage
    async def main():
        result = await process_message(
            user_id="test_user",
            user_role="fc",
            lark_chat_id="test_chat",
            message="/issue ISSUE-1234"
        )
        
        print("Agent Result:")
        print(f"Success: {result['success']}")
        if result['success']:
            print(f"Conversation ID: {result['conversation_id']}")
            print(f"Response sent: {result['state']['response_sent']}")
    
    asyncio.run(main())
