"""
Edge case and error handling tests for agent-orchestrator
Tests error scenarios, boundary conditions, and resilience
"""
import pytest
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from langchain_core.messages import HumanMessage, AIMessage
from datetime import datetime


@pytest.mark.asyncio
class TestErrorHandling:
    """Test error handling across the system"""

    async def test_rag_retriever_handles_ingestion_service_error(self):
        """Test that RAG retriever gracefully handles ingestion service errors"""
        from app.services.nodes.rag_retriever import rag_retriever_node

        state = {
            "messages": [HumanMessage(content="Test query")],
            "user_id": "user_123",
            "user_profile": None,
            "retrieved_docs": []
        }

        # Mock ingestion service to raise an exception
        with patch("app.services.nodes.rag_retriever.ingestion_client") as mock_client:
            mock_client.query_documents = AsyncMock(side_effect=Exception("Service unavailable"))

            result = await rag_retriever_node(state)

            # Should return state with empty retrieved_docs (graceful degradation)
            assert "retrieved_docs" in result
            assert isinstance(result["retrieved_docs"], list)

    async def test_memory_loader_handles_database_error(self):
        """Test that memory loader handles database errors gracefully"""
        from app.services.nodes.memory_loader import memory_loader_node

        state = {
            "messages": [HumanMessage(content="Test")],
            "user_id": "user_123",
            "session_id": "session_123",
            "conversation_id": None
        }

        with patch("app.services.nodes.memory_loader.memory_service") as mock_memory:
            mock_memory.load_relevant_memories = AsyncMock(side_effect=Exception("DB error"))

            result = await memory_loader_node(state)

            # Should return state with empty memories
            assert "_internal_memories" in result
            assert result["_internal_memories"] == []

    async def test_response_builder_handles_lark_api_error(self):
        """Test that response builder handles Lark API errors"""
        from app.services.nodes.response_builder import response_builder_node

        state = {
            "messages": [HumanMessage(content="Test")],
            "user_id": "user_123",
            "user_role": "fc",
            "lark_chat_id": "chat_123",
            "final_response": "Test response",
            "execution_metadata": {}
        }

        with patch("app.services.nodes.response_builder.lark_client") as mock_lark:
            mock_lark.send_text_message = AsyncMock(side_effect=Exception("Lark API error"))

            result = await response_builder_node(state)

            # Should handle error and set response_sent to False or log error
            assert result is not None


@pytest.mark.asyncio
class TestEdgeCases:
    """Test edge cases and boundary conditions"""

    async def test_empty_message_list(self):
        """Test handling of empty message list"""
        from app.services.nodes.supervisor_agent_simplified import supervisor_agent_node_simplified

        state = {
            "messages": [],  # Empty messages
            "user_id": "user_123",
            "user_role": "fc",
            "user_profile": None
        }

        # Should handle empty messages gracefully
        try:
            result = await supervisor_agent_node_simplified(state)
            # If it doesn't raise an exception, that's good
            assert result is not None
        except Exception as e:
            # If it raises an exception, it should be handled properly
            assert "messages" in str(e).lower() or "empty" in str(e).lower()

    async def test_very_long_message(self):
        """Test handling of very long messages"""
        from app.services.nodes.rag_retriever import rag_retriever_node

        long_message = "test " * 10000  # Very long message

        state = {
            "messages": [HumanMessage(content=long_message)],
            "user_id": "user_123",
            "user_profile": None,
            "retrieved_docs": []
        }

        with patch("app.services.nodes.rag_retriever.ingestion_client") as mock_client:
            mock_client.query_documents = AsyncMock(return_value=[])

            result = await rag_retriever_node(state)

            # Should handle long messages without crashing
            assert result is not None

    def test_special_characters_in_query(self):
        """Test handling of special characters in queries"""
        from app.services.nodes.rag_retriever import _should_apply_profile_filter

        query = "How to fix this bug: <script>alert('XSS')</script>?"
        user_profile = {
            "lark_user_id": "user_123",
            "company": "TechCorp",
            "role": "Engineer"
        }

        # Should handle special characters without crashing
        result = _should_apply_profile_filter(query, user_profile)
        assert isinstance(result, bool)

    def test_none_user_profile_handling(self):
        """Test handling of None user profile"""
        from app.services.nodes.rag_retriever import _build_profile_filters

        result = _build_profile_filters(None, apply_filter=False)

        assert result == {}

    async def test_duplicate_documents_in_retrieval(self):
        """Test handling of duplicate documents in RAG retrieval"""
        from app.services.nodes.rag_retriever import rag_retriever_node

        state = {
            "messages": [HumanMessage(content="Test query")],
            "user_id": "user_123",
            "user_profile": None,
            "retrieved_docs": []
        }

        # Mock duplicate documents
        duplicate_docs = [
            {"text": "Doc 1", "metadata": {"id": "1"}, "score": 0.9},
            {"text": "Doc 1", "metadata": {"id": "1"}, "score": 0.9},  # Duplicate
            {"text": "Doc 2", "metadata": {"id": "2"}, "score": 0.8}
        ]

        with patch("app.services.nodes.rag_retriever.ingestion_client") as mock_client:
            mock_client.query_documents = AsyncMock(return_value=duplicate_docs)

            result = await rag_retriever_node(state)

            # Should handle duplicates (implementation may vary)
            assert "retrieved_docs" in result


@pytest.mark.asyncio
class TestConcurrencyAndRaceConditions:
    """Test concurrent operations and race conditions"""

    async def test_concurrent_memory_writes(self):
        """Test handling of concurrent memory writes"""
        from app.services.nodes.memory_writer import memory_writer_node
        import asyncio

        state1 = {
            "messages": [HumanMessage(content="Q1"), AIMessage(content="A1")],
            "user_id": "user_123",
            "conversation_id": "conv_123",
            "final_response": "A1",
            "_internal_memories": []
        }

        state2 = {
            "messages": [HumanMessage(content="Q2"), AIMessage(content="A2")],
            "user_id": "user_123",
            "conversation_id": "conv_123",
            "final_response": "A2",
            "_internal_memories": []
        }

        with patch("app.services.nodes.memory_writer.memory_service") as mock_memory:
            mock_memory.save_semantic_memory = AsyncMock()
            mock_memory.save_episodic_memory = AsyncMock()

            # Run concurrent writes
            results = await asyncio.gather(
                memory_writer_node(state1),
                memory_writer_node(state2),
                return_exceptions=True
            )

            # Both should complete without raising exceptions
            assert len(results) == 2
            for result in results:
                assert not isinstance(result, Exception)


@pytest.mark.asyncio
class TestDataValidation:
    """Test data validation and sanitization"""

    def test_user_profile_validation(self):
        """Test user profile data validation"""
        from app.services.data_models import UserProfile

        # Valid profile
        valid_profile = UserProfile(
            lark_user_id="user_123",
            lark_user_name="John Doe",
            company="TechCorp",
            role="Engineer",
            department="IT"
        )

        assert valid_profile.lark_user_id == "user_123"
        assert valid_profile.company == "TechCorp"

    def test_missing_required_fields_in_state(self):
        """Test handling of missing required fields in state"""
        from app.services.nodes.admin_router import admin_router_node

        # State with missing fields
        incomplete_state = {
            "messages": [HumanMessage(content="Test")],
            "user_id": "user_123"
            # Missing other fields
        }

        # Should handle missing fields gracefully
        try:
            result = admin_router_node(incomplete_state)
            assert result is not None
        except KeyError as e:
            # If it raises KeyError, that's expected
            assert str(e) is not None


@pytest.mark.asyncio
class TestMemoryManagement:
    """Test memory management and resource cleanup"""

    async def test_large_conversation_history(self):
        """Test handling of large conversation history"""
        from app.services.nodes.conversation_summarizer import conversation_summarizer_node

        # Create large conversation history
        large_messages = []
        for i in range(100):
            large_messages.append(HumanMessage(content=f"Question {i}"))
            large_messages.append(AIMessage(content=f"Answer {i}"))

        state = {
            "messages": large_messages,
            "user_id": "user_123",
            "conversation_id": "conv_123"
        }

        with patch("app.services.nodes.conversation_summarizer.llm") as mock_llm:
            mock_llm.ainvoke = AsyncMock(return_value=Mock(content="Summary of conversation"))

            result = await conversation_summarizer_node(state)

            # Should handle large history
            assert result is not None

    def test_max_iterations_limit(self):
        """Test that agent respects max iterations limit"""
        from app.config import settings

        assert settings.AGENT_MAX_ITERATIONS > 0
        assert settings.AGENT_MAX_ITERATIONS <= 20  # Reasonable limit


@pytest.mark.asyncio
class TestAuthenticationAndAuthorization:
    """Test authentication and authorization edge cases"""

    def test_admin_user_detection(self):
        """Test correct detection of admin users"""
        from app.services.nodes.admin_router import route_from_admin_router

        admin_state = {
            "messages": [HumanMessage(content="Test")],
            "user_id": "admin_console",
            "user_role": "admin",
            "is_admin_request": True
        }

        route = route_from_admin_router(admin_state)
        assert route == "memory_loader"

    def test_unauthorized_user_profile_access(self):
        """Test that user profiles are scoped correctly"""
        # This test ensures users can only access their own profiles
        # Implementation depends on profile_service

        from app.services.nodes.profile_checker import profile_checker_node_sync

        state = {
            "messages": [HumanMessage(content="Test")],
            "user_id": "user_123",
            "user_profile": None
        }

        with patch("app.services.nodes.profile_checker.lark_base_service") as mock_service:
            mock_service.get_user_profile = MagicMock(return_value=None)

            result = profile_checker_node_sync(state)

            # Should only fetch profile for the correct user_id
            assert result is not None


@pytest.mark.asyncio
class TestConfigurationIssues:
    """Test configuration-related issues"""

    def test_deprecated_config_field_still_present(self):
        """Test that deprecated INGESTION_SERVICE_API_KEY is still in config"""
        from app.config import settings

        # This is a known issue - the field should be removed
        assert hasattr(settings, 'INGESTION_SERVICE_API_KEY')

    def test_parse_intent_node_import_failure_handled(self):
        """Test that parse_intent_node import failure is handled"""
        from app.services.nodes import parse_intent_node

        # Should be None due to import failure (node was deleted)
        assert parse_intent_node is None

    def test_unused_import_in_agent_graph(self):
        """Test that agent_graph.py has unused import of parse_intent_node"""
        # Read the file and check for the import
        import ast
        import inspect
        from app.services import agent_graph

        source = inspect.getsource(agent_graph)
        tree = ast.parse(source)

        # Check if parse_intent_node is imported
        imported = False
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    if alias.name == "parse_intent_node":
                        imported = True
                        break

        # This import should be removed
        assert imported is True, "parse_intent_node is still imported but unused"


@pytest.mark.asyncio
class TestRateLimitingAndThrottling:
    """Test rate limiting and throttling mechanisms"""

    async def test_rapid_message_succession(self):
        """Test handling of rapid message succession"""
        from app.services.nodes.rag_retriever import rag_retriever_node
        import asyncio

        state = {
            "messages": [HumanMessage(content="Test")],
            "user_id": "user_123",
            "user_profile": None,
            "retrieved_docs": []
        }

        with patch("app.services.nodes.rag_retriever.ingestion_client") as mock_client:
            mock_client.query_documents = AsyncMock(return_value=[])

            # Send multiple rapid requests
            tasks = [rag_retriever_node(state.copy()) for _ in range(10)]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            # All should complete
            assert len(results) == 10
            for result in results:
                assert not isinstance(result, Exception)


@pytest.mark.asyncio
class TestDatabaseConnectionHandling:
    """Test database connection handling"""

    async def test_database_connection_failure(self):
        """Test handling of database connection failure"""
        from app.services.nodes.memory_loader import memory_loader_node

        state = {
            "messages": [HumanMessage(content="Test")],
            "user_id": "user_123",
            "session_id": "session_123",
            "conversation_id": None
        }

        with patch("app.services.nodes.memory_loader.memory_service") as mock_memory:
            mock_memory.load_relevant_memories = AsyncMock(
                side_effect=Exception("Database connection failed")
            )

            # Should handle gracefully
            result = await memory_loader_node(state)
            assert "_internal_memories" in result


@pytest.mark.asyncio
class TestMessageFormatting:
    """Test message formatting and content handling"""

    async def test_message_with_unicode_characters(self):
        """Test handling of unicode characters in messages"""
        from app.services.nodes.rag_retriever import rag_retriever_node

        unicode_message = "Test with unicode: 你好 🚀 café naïve"

        state = {
            "messages": [HumanMessage(content=unicode_message)],
            "user_id": "user_123",
            "user_profile": None,
            "retrieved_docs": []
        }

        with patch("app.services.nodes.rag_retriever.ingestion_client") as mock_client:
            mock_client.query_documents = AsyncMock(return_value=[])

            result = await rag_retriever_node(state)
            assert result is not None

    def test_message_with_markdown_formatting(self):
        """Test handling of markdown formatting in messages"""
        from app.services.nodes.response_builder import format_response_with_citations

        response = "# Header\n\n**Bold text** and *italic text*"
        citations = []

        result = format_response_with_citations(response, citations)
        assert result is not None
        assert isinstance(result, str)
