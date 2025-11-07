"""
Integration Test for Full Agent Orchestration Flow
Tests the complete refactored architecture from user query to final response
"""
import pytest
import json
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from langchain_core.messages import HumanMessage

from app.services.agent_graph import build_agent_graph
from app.services.agent_state import AgentState


@pytest.mark.asyncio
async def test_full_flow_bulk_employee_upload_query():
    """
    Integration test for the query that had issues in the logs:
    'I need help on uploading bulk employees on employee 201 module in People Navee X'

    Expected Flow:
    1. supervisor_agent: Classify as COMPLEX_MULTI_STEP or GENERAL_KNOWLEDGE
    2. task_executor: Execute rag_agent (search documentation)
    3. supervisor_synthesis: Generate final response with LLM
    4. response_builder: Format for admin-console (pure formatter, no LLM)
    """

    # Build agent graph
    workflow = build_agent_graph()
    app = workflow.compile()

    # Initial state (admin user)
    initial_state = {
        "messages": [HumanMessage(content="I need help on uploading bulk employees on employee 201 module in People Navee X")],
        "user_id": "admin_console",
        "user_role": "admin",
        "lark_chat_id": "admin_chat",
        "conversation_id": "test_conv_123",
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
        "_internal_memories": None,
        "memory_ids_used": [],
        "query_classification": None,
        "execution_plan": None,
        "current_task_id": None,
        "agent_outputs": {},
        "delegation_history": [],
        "lark_tasks_created": [],
        "lark_base_operations": [],
        "lark_documents_analyzed": [],
        "error": None,
        "response_sent": False,
        "final_response": None,
        "execution_metadata": {}
    }

    # Mock all external dependencies
    with patch("app.services.nodes.memory_loader.get_memory_service") as mock_memory_service, \
         patch("app.services.nodes.supervisor_agent.ChatOpenAI") as mock_supervisor_llm, \
         patch("app.services.ingestion_client") as mock_ingestion_client, \
         patch("app.services.nodes.supervisor_synthesis.ChatOpenAI") as mock_synthesis_llm, \
         patch("app.services.nodes.memory_writer.ChatOpenAI") as mock_memory_llm, \
         patch("app.services.conversation_service") as mock_conv_service:

        # Mock memory service
        mock_memory = MagicMock()
        mock_memory.get_semantic_memories = AsyncMock(return_value=[])
        mock_memory.get_episodic_memories = AsyncMock(return_value=[])
        mock_memory.create_episodic_memory = AsyncMock(return_value=None)
        mock_memory.invalidate_cache = AsyncMock(return_value=None)
        mock_memory_service.return_value = mock_memory

        # Mock supervisor LLM (classification)
        supervisor_llm_instance = AsyncMock()
        supervisor_llm_instance.ainvoke = AsyncMock(return_value=Mock(
            content=json.dumps({
                "query_type": "COMPLEX_MULTI_STEP",
                "confidence": 0.85,
                "complexity": "complex",
                "query_understanding": "User needs help with bulk employee upload process",
                "requires_user_guidance": True,
                "reasoning": "Complex process requiring documentation lookup and user tasks",
                "execution_steps": [
                    {
                        "step": 1,
                        "description": "Retrieve bulk employee upload documentation and guidelines",
                        "assigned_agent": "rag_agent",
                        "why": "Need to find documentation on the bulk upload process"
                    }
                ],
                "user_tasks": [
                    {
                        "summary": "Prepare employee data in correct format",
                        "description": "Format employee data according to the template requirements",
                        "priority": "high",
                        "why_needed": "Data must be properly formatted for successful upload"
                    }
                ]
            })
        ))
        mock_supervisor_llm.return_value = supervisor_llm_instance

        # Mock RAG ingestion client (no docs found - same as logs)
        mock_client = MagicMock()
        mock_client.query_documents = AsyncMock(return_value={
            "documents": [],
            "total_count": 0
        })
        mock_ingestion_client.return_value = mock_client

        # Mock synthesis LLM (generates final response)
        synthesis_llm_instance = AsyncMock()
        synthesis_llm_instance.ainvoke = AsyncMock(return_value=Mock(
            content="""I understand you need help with uploading bulk employees to the Employee 201 module in PeopleNavee X.

**Documentation Status:**
I currently don't have specific documentation available for this process. However, here's general guidance:

**Typical Bulk Upload Steps:**
1. Prepare your employee data in the correct format (usually CSV or Excel)
2. Ensure all required fields are populated
3. Navigate to Employee 201 module
4. Look for "Import" or "Bulk Upload" option
5. Follow the on-screen prompts

**Your Action Items:**
✅ **Task 1: Prepare employee data in correct format**
Format employee data according to the template requirements

**Next Steps:**
- Check with your system administrator for the specific template format
- Ensure data validation before upload
- Consider doing a test upload with a small batch first

Please let me know if you have the template format, and I can provide more specific guidance."""
        ))
        mock_synthesis_llm.return_value = synthesis_llm_instance

        # Mock memory extraction
        memory_llm_instance = AsyncMock()
        memory_llm_instance.ainvoke = AsyncMock(return_value=Mock(
            content=json.dumps({
                "facts_to_add": [],
                "facts_to_update": []
            })
        ))
        mock_memory_llm.return_value = memory_llm_instance

        # Mock conversation service
        mock_conv = MagicMock()
        mock_conv.get_conversation = AsyncMock(return_value=Mock(message_pairs_count=4))
        mock_conv.increment_message_pairs = AsyncMock()
        mock_conv_service.return_value = mock_conv

        # Execute agent
        result = await app.ainvoke(initial_state)

        # ASSERTIONS
        print("\n=== Integration Test Results ===")

        # 1. Query should be classified
        assert result["query_classification"] is not None
        print(f"✅ Query classified as: {result['query_classification']['query_type']}")

        # 2. Execution plan should be created
        assert result["execution_plan"] is not None
        assert len(result["execution_plan"]["tasks"]) > 0
        print(f"✅ Execution plan created with {len(result['execution_plan']['tasks'])} tasks")

        # 3. Tasks should reference correct agents (rag_agent, not github_agent; lark_base_agent, not lark_mcp)
        for task in result["execution_plan"]["tasks"]:
            agent = task["assigned_agent"]
            # Should never see these incorrect agents
            assert agent != "github_agent", f"Found github_agent (should use rag_agent)"
            assert agent != "lark_mcp", f"Found lark_mcp (should use lark_base_agent)"
        print("✅ All agents correctly named (no github_agent or lark_mcp)")

        # 4. Final response should be generated by supervisor_synthesis
        assert result["final_response"] is not None
        assert len(result["final_response"]) > 0
        print(f"✅ Final response generated ({len(result['final_response'])} chars)")

        # 5. Response should be marked as sent
        assert result["response_sent"] is True
        print("✅ Response sent flag is True")

        # 6. No errors should occur
        assert result.get("error") is None or result["error"] is None
        print("✅ No errors occurred")

        # 7. Synthesis should have been completed
        assert result["execution_metadata"]["synthesis_completed"] is True
        print("✅ Supervisor synthesis completed")

        # 8. Response builder should have executed (as formatter)
        assert result["execution_metadata"]["response_builder_executed"] is True
        print("✅ Response builder executed (pure formatter)")

        print("\n=== Full Flow Test PASSED ===\n")


@pytest.mark.asyncio
async def test_simple_greeting_flow():
    """Test simple greeting bypasses task_executor and synthesis"""

    workflow = build_agent_graph()
    app = workflow.compile()

    initial_state = {
        "messages": [HumanMessage(content="Hello")],
        "user_id": "admin_console",
        "user_role": "admin",
        "lark_chat_id": "admin_chat",
        "conversation_id": "test_conv_456",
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
        "_internal_memories": None,
        "memory_ids_used": [],
        "query_classification": None,
        "execution_plan": None,
        "current_task_id": None,
        "agent_outputs": {},
        "delegation_history": [],
        "lark_tasks_created": [],
        "lark_base_operations": [],
        "lark_documents_analyzed": [],
        "error": None,
        "response_sent": False,
        "final_response": None,
        "execution_metadata": {}
    }

    with patch("app.services.nodes.memory_loader.get_memory_service") as mock_memory_service, \
         patch("app.services.nodes.supervisor_agent.ChatOpenAI") as mock_supervisor_llm, \
         patch("app.services.nodes.memory_writer.ChatOpenAI") as mock_memory_llm, \
         patch("app.services.conversation_service") as mock_conv_service:

        # Mock memory service
        mock_memory = MagicMock()
        mock_memory.get_semantic_memories = AsyncMock(return_value=[])
        mock_memory.get_episodic_memories = AsyncMock(return_value=[])
        mock_memory.create_episodic_memory = AsyncMock(return_value=None)
        mock_memory.invalidate_cache = AsyncMock(return_value=None)
        mock_memory_service.return_value = mock_memory

        # Mock supervisor (greeting classification)
        supervisor_llm_instance = AsyncMock()
        supervisor_llm_instance.ainvoke = AsyncMock(return_value=Mock(
            content=json.dumps({
                "query_type": "SIMPLE_GREETING",
                "confidence": 0.95,
                "complexity": "simple",
                "reasoning": "User is greeting"
            })
        ))
        mock_supervisor_llm.return_value = supervisor_llm_instance

        # Mock memory extraction
        memory_llm_instance = AsyncMock()
        memory_llm_instance.ainvoke = AsyncMock(return_value=Mock(
            content=json.dumps({
                "facts_to_add": [],
                "facts_to_update": []
            })
        ))
        mock_memory_llm.return_value = memory_llm_instance

        # Mock conversation service
        mock_conv = MagicMock()
        mock_conv.get_conversation = AsyncMock(return_value=Mock(message_pairs_count=1))
        mock_conv.increment_message_pairs = AsyncMock()
        mock_conv_service.return_value = mock_conv

        result = await app.ainvoke(initial_state)

        # Assertions
        assert result["query_classification"]["query_type"] == "SIMPLE_GREETING"
        assert result["response_sent"] is True
        # For greetings, synthesis should NOT run (goes directly to response_builder)
        assert result["execution_metadata"].get("synthesis_completed") is None
        print("✅ Simple greeting flow PASSED")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
