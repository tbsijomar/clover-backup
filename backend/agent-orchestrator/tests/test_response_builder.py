"""
Unit tests for response_builder node (Pure Formatter - NO LLM)
"""
import pytest
from unittest.mock import Mock, AsyncMock, patch
from langchain_core.messages import HumanMessage, AIMessage

from app.services.nodes.response_builder import response_builder_node_async
from app.services.agent_state import AgentState


@pytest.mark.asyncio
async def test_response_builder_admin_user():
    """Test response builder for admin user - should store in state"""

    state = {
        "messages": [HumanMessage(content="Test query")],
        "user_id": "admin_test",
        "user_role": "admin",
        "lark_chat_id": "chat_123",
        "final_response": "This is the final response from supervisor_synthesis",
        "execution_metadata": {}
    }

    result = await response_builder_node_async(state)

    # Assertions
    assert result["response_sent"] is True
    assert result["execution_metadata"]["is_admin_user"] is True
    assert result["execution_metadata"]["response_builder_executed"] is True
    # Final response should remain unchanged (no LLM call)
    assert state["final_response"] == "This is the final response from supervisor_synthesis"


@pytest.mark.asyncio
async def test_response_builder_regular_user_lark():
    """Test response builder for regular user - should send to Lark"""

    state = {
        "messages": [HumanMessage(content="Test query")],
        "user_id": "user_123",
        "user_role": "fc",
        "lark_chat_id": "chat_456",
        "final_response": "Response for Lark user",
        "execution_metadata": {}
    }

    # Mock lark_client.send_text_message
    with patch("app.services.nodes.response_builder.lark_client") as mock_lark:
        mock_lark.send_text_message = AsyncMock(return_value="msg_789")

        result = await response_builder_node_async(state)

        # Should call Lark API
        mock_lark.send_text_message.assert_called_once()
        call_args = mock_lark.send_text_message.call_args
        assert call_args[1]["receive_id"] == "chat_456"
        assert call_args[1]["content"] == "Response for Lark user"
        assert call_args[1]["receive_id_type"] == "chat_id"

        assert result["response_sent"] is True
        assert result["execution_metadata"]["is_admin_user"] is False


@pytest.mark.asyncio
async def test_response_builder_no_llm_call():
    """CRITICAL TEST: Ensure NO LLM calls are made"""

    state = {
        "messages": [HumanMessage(content="Test query")],
        "user_id": "admin_test",
        "user_role": "admin",
        "lark_chat_id": "chat_123",
        "final_response": "Pre-generated response",
        "execution_metadata": {}
    }

    # Patch ChatOpenAI to ensure it's never called
    with patch("app.services.nodes.response_builder.ChatOpenAI") as mock_llm_class:
        result = await response_builder_node_async(state)

        # ChatOpenAI should NEVER be instantiated
        mock_llm_class.assert_not_called()

        assert result["response_sent"] is True


@pytest.mark.asyncio
async def test_response_builder_no_final_response_fallback():
    """Test fallback when no final_response in state"""

    state = {
        "messages": [HumanMessage(content="Test query")],
        "user_id": "admin_test",
        "user_role": "admin",
        "lark_chat_id": "chat_123",
        # No final_response key
        "execution_metadata": {}
    }

    result = await response_builder_node_async(state)

    # Should generate fallback message
    assert result["response_sent"] is True
    # Check if fallback message was created (logged as warning)


@pytest.mark.asyncio
async def test_response_builder_help_command():
    """Test help command handling"""

    state = {
        "messages": [HumanMessage(content="/help")],
        "user_id": "admin_test",
        "user_role": "admin",
        "lark_chat_id": "chat_123",
        "intent": "show_help",
        "execution_metadata": {}
    }

    result = await response_builder_node_async(state)

    assert result["response_sent"] is True
    assert "final_response" in result
    assert "Help" in result["final_response"]


@pytest.mark.asyncio
async def test_response_builder_error_handling():
    """Test error handling when final_response exists but error occurred"""

    state = {
        "messages": [HumanMessage(content="Test query")],
        "user_id": "admin_test",
        "user_role": "admin",
        "lark_chat_id": "chat_123",
        "error": "Some error occurred",
        # No final_response - should handle error
        "execution_metadata": {}
    }

    result = await response_builder_node_async(state)

    assert result["response_sent"] is True
    assert "final_response" in result
    assert "Error" in result["final_response"]


@pytest.mark.asyncio
async def test_response_builder_lark_send_failure():
    """Test handling of Lark send failure"""

    state = {
        "messages": [HumanMessage(content="Test query")],
        "user_id": "user_123",
        "user_role": "fc",
        "lark_chat_id": "chat_456",
        "final_response": "Response for Lark user",
        "execution_metadata": {}
    }

    # Mock lark_client.send_text_message to return None (failure)
    with patch("app.services.nodes.response_builder.lark_client") as mock_lark:
        mock_lark.send_text_message = AsyncMock(return_value=None)

        result = await response_builder_node_async(state)

        assert result["response_sent"] is False
        assert "error" in result


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
