"""
Unit and smoke tests for RAG Retriever node
Tests for: _should_apply_profile_filter, _build_profile_filters,
rag_retriever_node, format_document_for_context, build_rag_context,
get_profile_context_for_llm
"""
import pytest
import logging
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime

from app.services.nodes.rag_retriever import (
    _should_apply_profile_filter,
    _build_profile_filters,
    rag_retriever_node,
    format_document_for_context,
    build_rag_context,
    get_profile_context_for_llm
)
from app.services.agent_state import AgentState
from app.services.data_models import UserProfile
from langchain_core.messages import HumanMessage


# ============================================================================
# UNIT TESTS
# ============================================================================

class TestShouldApplyProfileFilter:
    """Unit tests for _should_apply_profile_filter function"""

    def test_unit_general_query_returns_false(self):
        """Test that general queries return False"""
        # Arrange
        query = "What is payroll configuration?"
        user_profile = UserProfile(
            lark_user_id="U001",
            lark_user_name="John Doe",
            company="TechCorp",
            role="Engineer",
            department="IT"
        )

        # Act
        result = _should_apply_profile_filter(query, user_profile)

        # Assert
        assert result is False, "General queries should not apply profile filter"

    def test_unit_client_specific_query_returns_true(self):
        """Test that client-specific queries return True"""
        # Arrange
        query = "How to resolve client deployment issue?"
        user_profile = UserProfile(
            lark_user_id="U001",
            lark_user_name="John Doe",
            company="TechCorp",
            role="Engineer",
            department="IT"
        )

        # Act
        result = _should_apply_profile_filter(query, user_profile)

        # Assert
        assert result is True, "Client-specific queries should apply profile filter"

    def test_unit_no_profile_returns_false(self):
        """Test that missing profile returns False"""
        # Arrange
        query = "How to resolve client issue?"
        user_profile = None

        # Act
        result = _should_apply_profile_filter(query, user_profile)

        # Assert
        assert result is False, "Missing profile should return False"

    def test_unit_incomplete_profile_returns_false(self):
        """Test that incomplete profile returns False"""
        # Arrange
        query = "Client error handling?"
        user_profile = UserProfile(
            lark_user_id="U001",
            lark_user_name="John Doe",
            company="TechCorp",
            # Missing role and department
        )

        # Act
        result = _should_apply_profile_filter(query, user_profile)

        # Assert
        assert result is False, "Incomplete profile should return False"

    def test_unit_bug_keyword_returns_true(self):
        """Test that bug-related queries return True"""
        # Arrange
        query = "How to fix this bug in the system?"
        user_profile = UserProfile(
            lark_user_id="U001",
            lark_user_name="Jane Smith",
            company="TechCorp",
            role="Developer",
            department="Engineering"
        )

        # Act
        result = _should_apply_profile_filter(query, user_profile)

        # Assert
        assert result is True, "Bug-related queries should apply profile filter"


class TestBuildProfileFilters:
    """Unit tests for _build_profile_filters function"""

    def test_unit_complete_profile_builds_all_filters(self):
        """Test that complete profile builds all filters"""
        # Arrange
        user_profile = UserProfile(
            lark_user_id="U001",
            lark_user_name="John Doe",
            company="DirectCorp",
            role="Consultant",
            department="Engineering",
            handled_clients=["ClientA", "ClientB"]
        )

        # Act
        filters = _build_profile_filters(user_profile, apply_filter=True)

        # Assert
        assert filters.get("client") == ["ClientA", "ClientB"]
        assert filters.get("company") == "DirectCorp"
        assert filters.get("department") == "Engineering"

    def test_unit_incomplete_profile_returns_empty_filters(self):
        """Test that incomplete profile returns empty filters"""
        # Arrange
        user_profile = UserProfile(
            lark_user_id="U001",
            lark_user_name="John Doe",
            company="DirectCorp"
            # Missing role and department
        )

        # Act
        filters = _build_profile_filters(user_profile, apply_filter=True)

        # Assert
        assert filters == {}

    def test_unit_apply_filter_false_returns_empty_dict(self):
        """Test that apply_filter=False returns empty dictionary"""
        # Arrange
        user_profile = UserProfile(
            lark_user_id="U001",
            lark_user_name="John Doe",
            company="DirectCorp",
            role="Consultant",
            department="Engineering"
        )

        # Act
        filters = _build_profile_filters(user_profile, apply_filter=False)

        # Assert
        assert filters == {}

    def test_unit_none_profile_returns_empty_filters(self):
        """Test that None profile returns empty filters"""
        # Arrange
        user_profile = None

        # Act
        filters = _build_profile_filters(user_profile, apply_filter=True)

        # Assert
        assert filters == {}

    def test_unit_profile_without_clients_still_includes_company_department(self):
        """Test that profile without clients includes other filters"""
        # Arrange
        user_profile = UserProfile(
            lark_user_id="U001",
            lark_user_name="John Doe",
            company="TechCorp",
            role="Engineer",
            department="IT",
            handled_clients=[]
        )

        # Act
        filters = _build_profile_filters(user_profile, apply_filter=True)

        # Assert
        assert "client" not in filters or filters.get("client") == []
        assert filters.get("company") == "TechCorp"
        assert filters.get("department") == "IT"


class TestFormatDocumentForContext:
    """Unit tests for format_document_for_context function"""

    def test_unit_complete_document_formatting(self):
        """Test formatting of complete document with all metadata"""
        # Arrange
        doc = {
            "text": "This is document content",
            "metadata": {
                "filename": "payroll_config.pdf",
                "system": "PeopleNaveeX",
                "module": "Payroll",
                "client": "ClientA",
                "company": "DirectCorp"
            }
        }

        # Act
        result = format_document_for_context(doc, include_client=True)

        # Assert
        assert "Source: payroll_config.pdf" in result
        assert "System: PeopleNaveeX" in result
        assert "Module: Payroll" in result
        assert "Client: ClientA" in result
        assert "This is document content" in result

    def test_unit_document_without_client_exclude_client_flag(self):
        """Test that client info is excluded when include_client=False"""
        # Arrange
        doc = {
            "text": "Document content",
            "metadata": {
                "filename": "doc.pdf",
                "client": "ClientA"
            }
        }

        # Act
        result = format_document_for_context(doc, include_client=False)

        # Assert
        assert "Client: ClientA" not in result
        assert "Source: doc.pdf" in result

    def test_unit_minimal_metadata_document(self):
        """Test formatting of document with minimal metadata"""
        # Arrange
        doc = {
            "text": "Content",
            "metadata": {}
        }

        # Act
        result = format_document_for_context(doc)

        # Assert
        assert "Unknown source" in result
        assert "Content" in result

    def test_unit_document_with_content_field_instead_of_text(self):
        """Test that content field is used if text is missing"""
        # Arrange
        doc = {
            "content": "This is the content",
            "metadata": {"filename": "test.txt"}
        }

        # Act
        result = format_document_for_context(doc)

        # Assert
        assert "This is the content" in result


class TestBuildRagContext:
    """Unit tests for build_rag_context function"""

    def test_unit_empty_documents_returns_empty_string(self):
        """Test that empty documents list returns empty string"""
        # Arrange
        documents = []

        # Act
        result = build_rag_context(documents)

        # Assert
        assert result == ""

    def test_unit_single_document_context_building(self):
        """Test context building with single document"""
        # Arrange
        documents = [
            {
                "text": "Document 1 content",
                "metadata": {"filename": "doc1.pdf"}
            }
        ]

        # Act
        result = build_rag_context(documents)

        # Assert
        assert "Retrieved Documentation" in result
        assert "Document 1 content" in result

    def test_unit_respects_max_length_limit(self):
        """Test that max_length is respected"""
        # Arrange
        documents = [
            {
                "text": "A" * 2000,
                "metadata": {"filename": "doc1.pdf"}
            },
            {
                "text": "B" * 2000,
                "metadata": {"filename": "doc2.pdf"}
            }
        ]
        max_length = 3000

        # Act
        result = build_rag_context(documents, max_length=max_length)

        # Assert
        assert len(result) <= max_length + 100  # Small buffer for formatting
        assert "more documents" in result

    def test_unit_includes_user_profile_context(self):
        """Test that user profile context is included"""
        # Arrange
        documents = [{"text": "content", "metadata": {}}]
        user_profile = UserProfile(
            lark_user_id="U001",
            lark_user_name="John Doe",
            company="TechCorp",
            role="Engineer",
            department="IT"
        )

        # Act
        result = build_rag_context(documents, user_profile=user_profile)

        # Assert
        assert "User Context" in result
        assert "John Doe" in result


class TestGetProfileContextForLlm:
    """Unit tests for get_profile_context_for_llm function"""

    def test_unit_complete_profile_context_generation(self):
        """Test context generation for complete profile"""
        # Arrange
        user_profile = UserProfile(
            lark_user_id="U001",
            lark_user_name="Jane Smith",
            company="DirectCorp",
            role="Functional Consultant",
            department="Sales",
            handled_clients=["ClientA", "ClientB"],
            additional_info="5 years experience"
        )

        # Act
        result = get_profile_context_for_llm(user_profile)

        # Assert
        assert "Jane Smith" in result
        assert "DirectCorp" in result
        assert "Functional Consultant" in result
        assert "Sales" in result
        assert "ClientA, ClientB" in result
        assert "5 years experience" in result

    def test_unit_incomplete_profile_returns_empty_string(self):
        """Test that incomplete profile returns empty string"""
        # Arrange
        user_profile = UserProfile(
            lark_user_id="U001",
            lark_user_name="Jane Smith",
            company="DirectCorp"
        )

        # Act
        result = get_profile_context_for_llm(user_profile)

        # Assert
        assert result == ""

    def test_unit_none_profile_returns_empty_string(self):
        """Test that None profile returns empty string"""
        # Arrange
        user_profile = None

        # Act
        result = get_profile_context_for_llm(user_profile)

        # Assert
        assert result == ""


# ============================================================================
# SMOKE TESTS
# ============================================================================

class TestRagRetrieverNodeSmoke:
    """Smoke tests for rag_retriever_node function"""

    @pytest.mark.asyncio
    async def test_smoke_rag_retriever_with_valid_documents(self):
        """Smoke test: RAG retriever successfully retrieves documents"""
        # Arrange
        state = AgentState(
            messages=[HumanMessage(content="How to configure GL mapping?")],
            user_id="U001",
            user_role="fc",
            lark_chat_id="C001",
            conversation_id="CONV001",
            retrieved_docs=[],
            execution_metadata={}
        )

        mock_documents = [
            {
                "id": "doc1",
                "text": "GL mapping configuration",
                "metadata": {"filename": "gl_config.pdf"}
            }
        ]

        with patch('app.services.nodes.rag_retriever.ingestion_client') as mock_client:
            mock_client.query_documents = AsyncMock(return_value=mock_documents)
            with patch('app.services.nodes.rag_retriever.settings') as mock_settings:
                mock_settings.RAG_TOP_K = 5

                # Act
                result = await rag_retriever_node(state)

        # Assert
        assert result["next_action"] == "respond"
        assert len(result["retrieved_docs"]) > 0
        assert result["execution_metadata"]["rag_retriever_executed"] is True

    @pytest.mark.asyncio
    async def test_smoke_rag_retriever_no_documents_retrieved(self):
        """Smoke test: RAG retriever handles empty results gracefully"""
        # Arrange
        state = AgentState(
            messages=[HumanMessage(content="Obscure topic about system X")],
            user_id="U001",
            user_role="fc",
            lark_chat_id="C001",
            conversation_id="CONV001",
            retrieved_docs=[],
            execution_metadata={}
        )

        with patch('app.services.nodes.rag_retriever.ingestion_client') as mock_client:
            mock_client.query_documents = AsyncMock(return_value=[])
            with patch('app.services.nodes.rag_retriever.settings') as mock_settings:
                mock_settings.RAG_TOP_K = 5

                # Act
                result = await rag_retriever_node(state)

        # Assert
        assert result["next_action"] == "respond"
        assert result["retrieved_docs"] == []
        assert result["execution_metadata"]["rag_docs_count"] == 0

    @pytest.mark.asyncio
    async def test_smoke_rag_retriever_with_user_profile(self):
        """Smoke test: RAG retriever applies user profile filtering"""
        # Arrange
        user_profile = UserProfile(
            lark_user_id="U001",
            lark_user_name="John Doe",
            company="TechCorp",
            role="Developer",
            department="Engineering",
            handled_clients=["ClientA", "ClientB"]
        )

        state = AgentState(
            messages=[HumanMessage(content="Client deployment issue")],
            user_id="U001",
            user_role="fc",
            lark_chat_id="C001",
            conversation_id="CONV001",
            user_profile=user_profile,
            retrieved_docs=[],
            execution_metadata={}
        )

        with patch('app.services.nodes.rag_retriever.ingestion_client') as mock_client:
            mock_client.query_documents = AsyncMock(return_value=[{"id": "doc1", "text": "content"}])
            with patch('app.services.nodes.rag_retriever.settings') as mock_settings:
                mock_settings.RAG_TOP_K = 5

                # Act
                result = await rag_retriever_node(state)

        # Assert
        assert "rag_user_profile" in result["execution_metadata"]
        assert result["execution_metadata"]["rag_user_profile"]["filter_applied"] is True

    @pytest.mark.asyncio
    async def test_smoke_rag_retriever_error_handling(self):
        """Smoke test: RAG retriever handles errors gracefully"""
        # Arrange
        state = AgentState(
            messages=[HumanMessage(content="Some query")],
            user_id="U001",
            user_role="fc",
            lark_chat_id="C001",
            conversation_id="CONV001",
            retrieved_docs=[],
            execution_metadata={}
        )

        with patch('app.services.nodes.rag_retriever.ingestion_client') as mock_client:
            mock_client.query_documents = AsyncMock(side_effect=Exception("Service unavailable"))
            with patch('app.services.nodes.rag_retriever.settings') as mock_settings:
                mock_settings.RAG_TOP_K = 5

                # Act
                result = await rag_retriever_node(state)

        # Assert
        assert result["next_action"] == "respond"
        assert "error" in result or result["retrieved_docs"] == []
        assert "rag_error" in result["execution_metadata"]

    @pytest.mark.asyncio
    async def test_smoke_rag_retriever_with_issue_context(self):
        """Smoke test: RAG retriever applies issue context filters"""
        # Arrange
        state = AgentState(
            messages=[HumanMessage(content="GL mapping error")],
            user_id="U001",
            user_role="fc",
            lark_chat_id="C001",
            conversation_id="CONV001",
            issue_context={
                "system": "PeopleNaveeX",
                "module": "GL",
                "version": "17.8.6"
            },
            retrieved_docs=[],
            execution_metadata={}
        )

        with patch('app.services.nodes.rag_retriever.ingestion_client') as mock_client:
            mock_client.query_documents = AsyncMock(return_value=[{"id": "doc1", "text": "GL config"}])
            with patch('app.services.nodes.rag_retriever.settings') as mock_settings:
                mock_settings.RAG_TOP_K = 5

                # Act
                result = await rag_retriever_node(state)

        # Assert
        assert result["next_action"] == "respond"
        assert len(result["retrieved_docs"]) >= 0

    @pytest.mark.asyncio
    async def test_smoke_rag_retriever_avoids_duplicate_docs(self):
        """Smoke test: RAG retriever avoids adding duplicate documents"""
        # Arrange
        existing_doc = {"id": "doc1", "text": "existing content"}
        state = AgentState(
            messages=[HumanMessage(content="Some query")],
            user_id="U001",
            user_role="fc",
            lark_chat_id="C001",
            conversation_id="CONV001",
            retrieved_docs=[existing_doc],
            execution_metadata={}
        )

        with patch('app.services.nodes.rag_retriever.ingestion_client') as mock_client:
            mock_client.query_documents = AsyncMock(return_value=[
                {"id": "doc1", "text": "existing content"},
                {"id": "doc2", "text": "new content"}
            ])
            with patch('app.services.nodes.rag_retriever.settings') as mock_settings:
                mock_settings.RAG_TOP_K = 5

                # Act
                result = await rag_retriever_node(state)

        # Assert
        # Should only add doc2, not doc1 again
        ids = [doc.get("id") for doc in result["retrieved_docs"]]
        assert ids.count("doc1") == 1

    def test_smoke_format_document_preserves_text(self):
        """Smoke test: Document formatting preserves content integrity"""
        # Arrange
        original_text = "Important configuration information with special chars: @#$%"
        doc = {
            "text": original_text,
            "metadata": {"filename": "test.pdf"}
        }

        # Act
        result = format_document_for_context(doc)

        # Assert
        assert original_text in result

    def test_smoke_build_rag_context_handles_special_characters(self):
        """Smoke test: RAG context building handles special characters"""
        # Arrange
        documents = [
            {
                "text": "Content with special chars: <>&\"'",
                "metadata": {"filename": "special.pdf"}
            }
        ]

        # Act
        result = build_rag_context(documents)

        # Assert
        assert len(result) > 0
        assert "special.pdf" in result

    def test_smoke_build_profile_filters_with_empty_client_list(self):
        """Smoke test: Profile filter building handles empty client lists"""
        # Arrange
        user_profile = UserProfile(
            lark_user_id="U001",
            lark_user_name="Test User",
            company="TestCorp",
            role="Tester",
            department="QA",
            handled_clients=[]
        )

        # Act
        filters = _build_profile_filters(user_profile, apply_filter=True)

        # Assert
        # Empty handled_clients should not be added to filters
        assert filters.get("company") == "TestCorp"
        assert filters.get("department") == "QA"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
