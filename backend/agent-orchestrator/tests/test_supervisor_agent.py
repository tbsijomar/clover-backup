"""
Unit tests for supervisor_agent node
Tests correct agent assignment (lark_base_agent, not lark_mcp) and routing
"""
import pytest
import json
from unittest.mock import Mock, AsyncMock, patch
from langchain_core.messages import HumanMessage

from app.services.nodes.supervisor_agent import supervisor_agent_node, route_from_supervisor
from app.services.agent_state import AgentState


@pytest.mark.asyncio
async def test_supervisor_simple_greeting():
    """Test supervisor routes greetings directly to response_builder"""

    state = {
        "messages": [HumanMessage(content="Hello")],
        "user_id": "test_user",
        "user_role": "fc",
        "user_profile": None,
        "execution_metadata": {}
    }

    # Mock LLM response for greeting
    with patch("app.services.nodes.supervisor_agent.ChatOpenAI") as mock_llm_class:
        mock_llm = AsyncMock()
        mock_llm.ainvoke = AsyncMock(return_value=Mock(
            content=json.dumps({
                "query_type": "SIMPLE_GREETING",
                "confidence": 0.95,
                "complexity": "simple",
                "reasoning": "User is greeting"
            })
        ))
        mock_llm_class.return_value = mock_llm

        result = await supervisor_agent_node(state)

        assert result["query_classification"]["query_type"] == "SIMPLE_GREETING"
        assert result["next_action"] == "response_builder"
        assert result["intent"] == "SIMPLE_GREETING"
        assert "execution_plan" not in result  # No execution plan for greetings


@pytest.mark.asyncio
async def test_supervisor_assigns_lark_base_agent_correctly():
    """
    CRITICAL TEST: Ensure supervisor assigns to lark_base_agent (not lark_mcp)
    for issue tracking queries
    """

    state = {
        "messages": [HumanMessage(content="Show me issue #123")],
        "user_id": "test_user",
        "user_role": "fc",
        "user_profile": None,
        "execution_metadata": {}
    }

    # Mock LLM response with correct agent assignment
    with patch("app.services.nodes.supervisor_agent.ChatOpenAI") as mock_llm_class:
        mock_llm = AsyncMock()
        mock_llm.ainvoke = AsyncMock(return_value=Mock(
            content=json.dumps({
                "query_type": "ISSUE_TRACKING",
                "confidence": 0.9,
                "complexity": "simple",
                "reasoning": "User wants to view issue data",
                "requires_user_guidance": False,
                "execution_steps": [
                    {
                        "step": 1,
                        "description": "Fetch issue #123 from Lark Base",
                        "assigned_agent": "lark_base_agent",  # Correct agent name
                        "why": "Need to retrieve issue data"
                    }
                ],
                "user_tasks": []
            })
        ))
        mock_llm_class.return_value = mock_llm

        result = await supervisor_agent_node(state)

        # Check execution plan
        assert result["query_classification"]["query_type"] == "ISSUE_TRACKING"
        assert result["next_action"] == "task_executor"
        assert "execution_plan" in result

        tasks = result["execution_plan"]["tasks"]
        # Should have at least 1 task (plus response_builder task)
        assert len(tasks) >= 1

        # First task should be assigned to lark_base_agent
        first_task = tasks[0]
        assert first_task["assigned_agent"] == "lark_base_agent"


@pytest.mark.asyncio
async def test_supervisor_does_not_assign_invalid_tasks_to_lark_base_agent():
    """
    CRITICAL TEST: Ensure supervisor does NOT assign tasks like
    "validate data format" or "execute bulk upload" to lark_base_agent
    """

    state = {
        "messages": [HumanMessage(content="I need help uploading bulk employees")],
        "user_id": "test_user",
        "user_role": "fc",
        "user_profile": None,
        "execution_metadata": {}
    }

    # Mock LLM response - should NOT assign validation/upload to lark_base_agent
    with patch("app.services.nodes.supervisor_agent.ChatOpenAI") as mock_llm_class:
        mock_llm = AsyncMock()
        mock_llm.ainvoke = AsyncMock(return_value=Mock(
            content=json.dumps({
                "query_type": "COMPLEX_MULTI_STEP",
                "confidence": 0.85,
                "complexity": "complex",
                "reasoning": "User needs guidance on bulk upload process",
                "requires_user_guidance": True,
                "execution_steps": [
                    {
                        "step": 1,
                        "description": "Retrieve bulk upload documentation and guidelines",
                        "assigned_agent": "rag_agent",  # Correct - documentation lookup
                        "why": "Need to find documentation on bulk upload process"
                    }
                ],
                "user_tasks": [
                    {
                        "summary": "Prepare employee data in correct format",
                        "description": "Format data according to template",
                        "priority": "high",
                        "why_needed": "Data must be properly formatted"
                    }
                ]
            })
        ))
        mock_llm_class.return_value = mock_llm

        result = await supervisor_agent_node(state)

        tasks = result["execution_plan"]["tasks"]
        # Check that NO task is assigned invalid operations to lark_base_agent
        for task in tasks:
            if task["assigned_agent"] == "lark_base_agent":
                # lark_base_agent should only do READ/WRITE operations
                description_lower = task["description"].lower()
                # These should NOT appear in lark_base_agent tasks
                assert "validate" not in description_lower
                assert "execute bulk" not in description_lower
                assert "upload" not in description_lower


@pytest.mark.asyncio
async def test_supervisor_code_search_uses_rag_agent():
    """
    CRITICAL TEST: Ensure code search uses rag_agent (not github_agent)
    since GitHub content is ingested
    """

    state = {
        "messages": [HumanMessage(content="Find the payroll posting code")],
        "user_id": "test_user",
        "user_role": "developer",
        "user_profile": None,
        "execution_metadata": {}
    }

    with patch("app.services.nodes.supervisor_agent.ChatOpenAI") as mock_llm_class:
        mock_llm = AsyncMock()
        mock_llm.ainvoke = AsyncMock(return_value=Mock(
            content=json.dumps({
                "query_type": "CODE_SEARCH",
                "confidence": 0.9,
                "complexity": "simple",
                "reasoning": "Developer searching for code",
                "requires_user_guidance": False,
                "execution_steps": [
                    {
                        "step": 1,
                        "description": "Search for payroll posting code in repository",
                        "assigned_agent": "rag_agent",  # Should use rag_agent, not github_agent
                        "why": "GitHub content is ingested to RAG"
                    }
                ],
                "user_tasks": []
            })
        ))
        mock_llm_class.return_value = mock_llm

        result = await supervisor_agent_node(state)

        tasks = result["execution_plan"]["tasks"]
        # Ensure no github_agent references
        for task in tasks:
            assert task["assigned_agent"] != "github_agent"


@pytest.mark.asyncio
async def test_supervisor_routing_logic():
    """Test route_from_supervisor routing function"""

    # Test 1: Greeting should route to response_builder
    state_greeting = {
        "query_classification": {
            "query_type": "SIMPLE_GREETING"
        }
    }
    assert route_from_supervisor(state_greeting) == "response_builder"

    # Test 2: Confirmation should route to response_builder
    state_confirm = {
        "query_classification": {
            "query_type": "SIMPLE_CONFIRMATION"
        }
    }
    assert route_from_supervisor(state_confirm) == "response_builder"

    # Test 3: All other queries should route to task_executor
    state_query = {
        "query_classification": {
            "query_type": "GENERAL_KNOWLEDGE"
        }
    }
    assert route_from_supervisor(state_query) == "task_executor"

    state_complex = {
        "query_classification": {
            "query_type": "COMPLEX_MULTI_STEP"
        }
    }
    assert route_from_supervisor(state_complex) == "task_executor"


@pytest.mark.asyncio
async def test_supervisor_test_generation_workflow():
    """Test supervisor creates correct workflow for test generation"""

    state = {
        "messages": [HumanMessage(content="Generate test for TC001 from test_cases table")],
        "user_id": "test_user",
        "user_role": "developer",
        "user_profile": None,
        "execution_metadata": {}
    }

    with patch("app.services.nodes.supervisor_agent.ChatOpenAI") as mock_llm_class:
        mock_llm = AsyncMock()
        mock_llm.ainvoke = AsyncMock(return_value=Mock(
            content=json.dumps({
                "query_type": "TEST_GENERATION",
                "confidence": 0.9,
                "complexity": "moderate",
                "reasoning": "User wants to generate test from test case data",
                "requires_user_guidance": False,
                "execution_steps": [
                    {
                        "step": 1,
                        "description": "Fetch TC001 from test_cases table in Lark Base",
                        "assigned_agent": "lark_base_agent",
                        "why": "Need test case data"
                    },
                    {
                        "step": 2,
                        "description": "Generate Playwright test script",
                        "assigned_agent": "playwright_agent",
                        "why": "Generate test code"
                    }
                ],
                "user_tasks": []
            })
        ))
        mock_llm_class.return_value = mock_llm

        result = await supervisor_agent_node(state)

        assert result["query_classification"]["query_type"] == "TEST_GENERATION"
        tasks = result["execution_plan"]["tasks"]

        # Should have lark_base_agent task and playwright_agent task
        agent_names = [t["assigned_agent"] for t in tasks if t["assigned_agent"] != "response_builder"]
        assert "lark_base_agent" in agent_names
        assert "playwright_agent" in agent_names


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
