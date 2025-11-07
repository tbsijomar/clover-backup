"""
Unit tests for task_executor node
"""
import pytest
from unittest.mock import Mock, AsyncMock, patch
from langchain_core.messages import HumanMessage

from app.services.nodes.task_executor import (
    task_executor_node,
    should_continue_execution,
    _find_next_task
)
from app.services.agent_state import AgentState, TaskItem


@pytest.mark.asyncio
async def test_task_executor_single_task():
    """Test task executor with single task"""

    task_1 = TaskItem(
        id="task_1",
        description="Retrieve documentation",
        assigned_agent="rag_agent",
        status="pending",
        dependencies=[],
        result=None,
        error=None
    )

    state = {
        "messages": [HumanMessage(content="Test query")],
        "user_id": "test_user",
        "user_role": "fc",
        "execution_plan": {
            "tasks": [task_1]
        },
        "agent_outputs": {},
        "delegation_history": []
    }

    # Mock rag_retriever_node
    with patch("app.services.nodes.task_executor.rag_retriever_node") as mock_rag:
        mock_rag.return_value = {"retrieved_docs": [{"content": "doc1"}]}

        result = await task_executor_node(state)

        # Task should be completed
        assert result["execution_plan"]["tasks"][0]["status"] == "completed"
        assert result["current_task_id"] is None  # All tasks complete


@pytest.mark.asyncio
async def test_task_executor_multiple_tasks_sequential():
    """Test task executor with multiple sequential tasks"""

    task_1 = TaskItem(
        id="task_1",
        description="Fetch issue from Lark Base",
        assigned_agent="lark_base_agent",
        status="pending",
        dependencies=[],
        result=None,
        error=None
    )

    task_2 = TaskItem(
        id="task_2",
        description="Retrieve related documentation",
        assigned_agent="rag_agent",
        status="pending",
        dependencies=["task_1"],  # Depends on task_1
        result=None,
        error=None
    )

    state = {
        "messages": [HumanMessage(content="Test query")],
        "user_id": "test_user",
        "user_role": "fc",
        "execution_plan": {
            "tasks": [task_1, task_2]
        },
        "agent_outputs": {},
        "delegation_history": []
    }

    # Mock agents
    with patch("app.services.nodes.task_executor._execute_lark_base_task") as mock_lark:
        mock_lark.return_value = {"success": True, "records": []}

        # Execute first task
        result1 = await task_executor_node(state)

        # First task should complete, second should still be pending
        assert result1["execution_plan"]["tasks"][0]["status"] == "completed"
        assert result1["execution_plan"]["tasks"][1]["status"] == "pending"
        # current_task_id should be set to task_1 initially, then will be task_2 on next execution
        assert result1["current_task_id"] == "task_1"  # Just completed task_1


@pytest.mark.asyncio
async def test_task_executor_handles_unknown_agent():
    """Test task executor handles unknown agent gracefully"""

    task_1 = TaskItem(
        id="task_1",
        description="Invalid task",
        assigned_agent="unknown_agent",  # Invalid agent
        status="pending",
        dependencies=[],
        result=None,
        error=None
    )

    state = {
        "messages": [HumanMessage(content="Test query")],
        "user_id": "test_user",
        "user_role": "fc",
        "execution_plan": {
            "tasks": [task_1]
        },
        "agent_outputs": {},
        "delegation_history": []
    }

    result = await task_executor_node(state)

    # Task should be marked as failed
    assert result["execution_plan"]["tasks"][0]["status"] == "failed"
    assert "Unknown agent" in result["execution_plan"]["tasks"][0]["error"]


@pytest.mark.asyncio
async def test_should_continue_execution_routing():
    """
    CRITICAL TEST: Verify routing goes to supervisor_synthesis (not response_builder)
    """

    # Test 1: More tasks remaining - should continue
    state_with_tasks = {
        "current_task_id": "task_2",
        "execution_plan": {
            "tasks": [
                {"id": "task_1", "status": "completed"},
                {"id": "task_2", "status": "pending"}
            ]
        }
    }
    assert should_continue_execution(state_with_tasks) == "task_executor"

    # Test 2: All tasks complete - should go to supervisor_synthesis
    state_complete = {
        "current_task_id": None,  # No more tasks
        "execution_plan": {
            "tasks": [
                {"id": "task_1", "status": "completed"},
                {"id": "task_2", "status": "completed"}
            ]
        }
    }
    assert should_continue_execution(state_complete) == "supervisor_synthesis"


@pytest.mark.asyncio
async def test_find_next_task_with_dependencies():
    """Test _find_next_task respects task dependencies"""

    tasks = [
        {
            "id": "task_1",
            "status": "pending",
            "dependencies": []
        },
        {
            "id": "task_2",
            "status": "pending",
            "dependencies": ["task_1"]  # Depends on task_1
        },
        {
            "id": "task_3",
            "status": "pending",
            "dependencies": ["task_1", "task_2"]  # Depends on both
        }
    ]

    agent_outputs = {}

    # Should return task_1 (no dependencies)
    next_task = _find_next_task(tasks, agent_outputs)
    assert next_task["id"] == "task_1"

    # Mark task_1 as completed
    tasks[0]["status"] = "completed"

    # Should now return task_2
    next_task = _find_next_task(tasks, agent_outputs)
    assert next_task["id"] == "task_2"

    # Mark task_2 as completed
    tasks[1]["status"] = "completed"

    # Should now return task_3
    next_task = _find_next_task(tasks, agent_outputs)
    assert next_task["id"] == "task_3"


@pytest.mark.asyncio
async def test_task_executor_with_lark_base_agent():
    """Test task executor correctly delegates to lark_base_agent"""

    task_1 = TaskItem(
        id="task_1",
        description="Fetch issue #123",
        assigned_agent="lark_base_agent",
        status="pending",
        dependencies=[],
        result=None,
        error=None
    )

    state = {
        "messages": [HumanMessage(content="Show issue #123")],
        "user_id": "test_user",
        "user_role": "fc",
        "execution_plan": {
            "tasks": [task_1]
        },
        "agent_outputs": {},
        "delegation_history": [],
        "issue_context": {
            "table_id": "tbl_123",
            "record_id": "rec_456"
        }
    }

    with patch("app.services.nodes.task_executor._execute_lark_base_task") as mock_lark:
        mock_lark.return_value = {
            "success": True,
            "records": [{"id": "rec_456", "title": "Test Issue"}]
        }

        result = await task_executor_node(state)

        # lark_base_agent task should execute
        mock_lark.assert_called_once()
        assert result["execution_plan"]["tasks"][0]["status"] == "completed"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
