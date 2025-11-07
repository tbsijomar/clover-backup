"""
Test script for admin router functionality
"""
import asyncio
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.services.utils import visualize_graph
from app.services.agent_graph import build_agent_graph, compile_agent
from langgraph.checkpoint.memory import InMemorySaver

def test_graph_compilation():
    """Test that the graph compiles successfully with admin router"""
    print("Testing graph compilation...")

    try:
        # Build the graph
        workflow = build_agent_graph()
        print("[OK] Graph built successfully")

        # Compile the graph
        checkpointer = InMemorySaver()
        app = compile_agent(checkpointer=checkpointer)
        print("[OK] Graph compiled successfully")
        
        # Display Compiled Grapg Visualization
        graph_bytes = app.get_graph().draw_mermaid_png()
        
        visualize_graph(graph_bytes)

        # Get graph structure
        graph = app.get_graph()
        print("\n=== Graph Structure ===")
        print(f"Entry point: {graph.nodes}")

        # Print node connections
        print("\n=== Node Connections ===")
        for node_name in graph.nodes:
            print(f"- {node_name}")

        print("\n[OK] All tests passed!")
        return True

    except Exception as e:
        print(f"[ERROR] Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_admin_routing():
    """Test admin user routing logic"""
    print("\n\nTesting admin routing logic...")

    from app.services.nodes.admin_router import admin_router_node, route_from_admin_router
    from app.services.agent_state import AgentState

    # Test admin user
    print("\n1. Testing admin user (user_role='admin')...")
    admin_state: AgentState = {
        "user_id": "test_admin",
        "user_role": "admin",
        "lark_chat_id": "test_chat",
        "conversation_id": "test_conv",
        "messages": [],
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
        "error": None,
        "response_sent": False,
        "execution_metadata": {},
        "lark_message_id": None,
        "execution_plan": None,
        "current_task_id": None,
        "agent_outputs": {},
        "delegation_history": [],
        "lark_tasks_created": [],
        "lark_base_operations": [],
        "lark_documents_analyzed": [],
    }

    result = admin_router_node(admin_state)
    routing_decision = result.get("next_action")
    print(f"   Routing decision: {routing_decision}")

    if routing_decision == "memory_loader":
        print("   [OK] Admin correctly routed to rag_retriever")
    else:
        print(f"   [ERROR] Admin incorrectly routed to {routing_decision}")
        return False

    # Test admin user with admin_ prefix
    print("\n2. Testing admin user (user_id='admin_123')...")
    admin_state2: AgentState = {
        "user_id": "admin_123",
        "user_role": "fc",
        "lark_chat_id": "test_chat",
        "conversation_id": "test_conv",
        "messages": [],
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
        "error": None,
        "response_sent": False,
        "execution_metadata": {},
        "lark_message_id": None,
        "execution_plan": None,
        "current_task_id": None,
        "agent_outputs": {},
        "delegation_history": [],
        "lark_tasks_created": [],
        "lark_base_operations": [],
        "lark_documents_analyzed": [],
    }

    result = admin_router_node(admin_state2)
    routing_decision = result.get("next_action")
    print(f"   Routing decision: {routing_decision}")

    if routing_decision == "memory_loader":
        print("   [OK] Admin (with admin_ prefix) correctly routed to rag_retriever")
    else:
        print(f"   [ERROR] Admin incorrectly routed to {routing_decision}")
        return False

    # Test regular user
    print("\n3. Testing regular user (user_role='fc')...")
    regular_state: AgentState = {
        "user_id": "user_123",
        "user_role": "fc",
        "lark_chat_id": "test_chat",
        "conversation_id": "test_conv",
        "messages": [],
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
        "error": None,
        "response_sent": False,
        "execution_metadata": {},
        "lark_message_id": None,
        "execution_plan": None,
        "current_task_id": None,
        "agent_outputs": {},
        "delegation_history": [],
        "lark_tasks_created": [],
        "lark_base_operations": [],
        "lark_documents_analyzed": [],
    }

    result = admin_router_node(regular_state)
    routing_decision = result.get("next_action")
    print(f"   Routing decision: {routing_decision}")

    if routing_decision == "profile_checker":
        print("   [OK] Regular user correctly routed to profile_checker")
    else:
        print(f"   [ERROR] Regular user incorrectly routed to {routing_decision}")
        return False

    print("\n[OK] All routing tests passed!")
    return True


if __name__ == "__main__":
    print("=" * 60)
    print("Admin Router Test Suite")
    print("=" * 60)

    # Run tests
    graph_test = test_graph_compilation()
    routing_test = test_admin_routing()

    # Summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    print(f"Graph Compilation: {'PASSED' if graph_test else 'FAILED'}")
    print(f"Admin Routing Logic: {'PASSED' if routing_test else 'FAILED'}")
    print("=" * 60)

    # Exit with appropriate code
    sys.exit(0 if (graph_test and routing_test) else 1)
