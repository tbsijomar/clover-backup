"""
Unit tests for supervisor_synthesis node
"""
import pytest
from unittest.mock import Mock, AsyncMock, patch
from langchain_core.messages import HumanMessage, AIMessage

from app.services.nodes.supervisor_synthesis import supervisor_synthesis_node
from app.services.agent_state import AgentState


@pytest.mark.asyncio
async def test_supervisor_synthesis_basic():
    """Test basic supervisor synthesis with retrieved docs"""

    # Mock state with gathered context
    state = {
        "messages": [HumanMessage(content="How do I configure payroll?")],
        "user_id": "test_user",
        "user_role": "fc",
        "user_profile": None,
        "query_classification": {
            "query_type": "GENERAL_KNOWLEDGE",
            "complexity": "simple",
            "confidence": 0.9
        },
        "execution_plan": {
            "tasks": [
                {
                    "id": "task_1",
                    "description": "Retrieve payroll documentation",
                    "assigned_agent": "rag_agent",
                    "status": "completed",
                    "result": {"docs": 3}
                }
            ],
            "user_task_list": []
        },
        "retrieved_docs": [
            {
                "content": "Payroll configuration guide...",
                "metadata": {
                    "filename": "payroll_config.pdf",
                    "system": "PeopleNaveeX",
                    "module": "Payroll"
                }
            }
        ],
        "agent_outputs": {},
        "execution_metadata": {}
    }

    # Mock the ChatOpenAI LLM
    with patch("app.services.nodes.supervisor_synthesis.ChatOpenAI") as mock_llm_class:
        mock_llm = AsyncMock()
        mock_llm.ainvoke = AsyncMock(return_value=Mock(
            content="To configure payroll, follow these steps: 1. Go to Payroll module..."
        ))
        mock_llm_class.return_value = mock_llm

        # Execute node
        result = await supervisor_synthesis_node(state)

        # Assertions
        assert "final_response" in result
        assert len(result["final_response"]) > 0
        assert "Sources" in result["final_response"]  # Citations should be added
        assert "payroll_config.pdf" in result["final_response"]
        assert result["execution_metadata"]["synthesis_completed"] is True
        assert result["execution_metadata"]["sources_count"] == 1


@pytest.mark.asyncio
async def test_supervisor_synthesis_no_docs():
    """Test supervisor synthesis with no retrieved docs - citations should not be added"""

    state = {
        "messages": [HumanMessage(content="Test query")],
        "user_id": "test_user",
        "user_role": "fc",
        "user_profile": None,
        "query_classification": {
            "query_type": "GENERAL_KNOWLEDGE",
            "complexity": "simple",
            "confidence": 0.9
        },
        "execution_plan": {
            "tasks": [],
            "user_task_list": []
        },
        "retrieved_docs": [],  # No docs
        "agent_outputs": {},
        "execution_metadata": {}
    }

    with patch("app.services.nodes.supervisor_synthesis.ChatOpenAI") as mock_llm_class:
        mock_llm = AsyncMock()
        mock_llm.ainvoke = AsyncMock(return_value=Mock(
            content="I don't have specific documentation available."
        ))
        mock_llm_class.return_value = mock_llm

        result = await supervisor_synthesis_node(state)

        # Citations should NOT be added when no docs
        assert "final_response" in result
        assert "Sources" not in result["final_response"]
        assert result["execution_metadata"]["sources_count"] == 0


@pytest.mark.asyncio
async def test_supervisor_synthesis_complex_with_user_tasks():
    """Test supervisor synthesis for complex query with user tasks"""

    state = {
        "messages": [HumanMessage(content="Feature X not working")],
        "user_id": "test_user",
        "user_role": "fc",
        "user_profile": None,
        "query_classification": {
            "query_type": "COMPLEX_MULTI_STEP",
            "complexity": "complex",
            "confidence": 0.85
        },
        "execution_plan": {
            "tasks": [
                {
                    "id": "task_1",
                    "description": "Check issue in lark_base_agent",
                    "assigned_agent": "lark_base_agent",
                    "status": "completed"
                },
                {
                    "id": "task_2",
                    "description": "Find related documentation",
                    "assigned_agent": "rag_agent",
                    "status": "completed"
                }
            ],
            "user_task_list": [
                {
                    "summary": "Verify system configuration",
                    "description": "Check if feature X is enabled in settings",
                    "priority": "high"
                }
            ]
        },
        "retrieved_docs": [
            {
                "content": "Feature X configuration...",
                "metadata": {"filename": "feature_x.pdf", "system": "System"}
            }
        ],
        "agent_outputs": {
            "lark_base_agent": {"issue_found": True}
        },
        "execution_metadata": {}
    }

    with patch("app.services.nodes.supervisor_synthesis.ChatOpenAI") as mock_llm_class:
        mock_llm = AsyncMock()
        mock_llm.ainvoke = AsyncMock(return_value=Mock(
            content="I've analyzed your issue. Here's what I found... Please complete the tasks."
        ))
        mock_llm_class.return_value = mock_llm

        result = await supervisor_synthesis_node(state)

        assert "final_response" in result
        assert result["execution_metadata"]["synthesis_completed"] is True


@pytest.mark.asyncio
async def test_supervisor_synthesis_error_handling():
    """Test supervisor synthesis error handling"""

    state = {
        "messages": [HumanMessage(content="Test")],
        "user_id": "test_user",
        "user_role": "fc",
        "user_profile": None,
        "query_classification": {},
        "execution_plan": {},
        "retrieved_docs": [],
        "agent_outputs": {},
        "execution_metadata": {}
    }

    # Mock LLM to raise exception
    with patch("app.services.nodes.supervisor_synthesis.ChatOpenAI") as mock_llm_class:
        mock_llm = AsyncMock()
        mock_llm.ainvoke = AsyncMock(side_effect=Exception("LLM API error"))
        mock_llm_class.return_value = mock_llm

        result = await supervisor_synthesis_node(state)

        # Should return error response
        assert "final_response" in result
        assert "Error" in result["final_response"]
        assert "error" in result
        assert result["execution_metadata"]["synthesis_error"] is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
