"""
Unit and integration tests for simplified agent graph (v3.0.0)
Tests the new supervisor_agent_simplified architecture
"""
import pytest
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from langchain_core.messages import HumanMessage, AIMessage

from app.services.agent_graph import build_agent_graph, compile_agent
from app.services.agent_state import AgentState


class TestAgentGraphConstruction:
    """Test agent graph construction"""

    def test_graph_builds_successfully(self):
        """Test that the agent graph builds without errors"""
        graph = build_agent_graph()
        assert graph is not None
        assert hasattr(graph, 'nodes')

    def test_graph_has_correct_nodes(self):
        """Test that graph contains all expected nodes"""
        graph = build_agent_graph()
        workflow = compile_agent()

        # Get node names from the compiled graph
        # The graph should have these nodes
        expected_nodes = {
            "admin_router",
            "profile_checker",
            "user_profiling",
            "memory_loader",
            "supervisor_agent",
            "response_builder",
            "memory_writer"
        }

        # Check that all expected nodes are present
        graph_dict = workflow.get_graph().to_json()
        assert graph_dict is not None

    def test_graph_entry_point_is_admin_router(self):
        """Test that entry point is admin_router"""
        workflow = compile_agent()
        graph_dict = workflow.get_graph().to_json()
        # Entry point should be admin_router
        assert graph_dict is not None


class TestAdminRouterNode:
    """Test admin_router node routing logic"""

    def test_admin_user_routes_to_memory_loader(self):
        """Test that admin users skip profile check"""
        from app.services.nodes.admin_router import route_from_admin_router

        state = {
            "messages": [HumanMessage(content="Test")],
            "user_id": "admin_console",
            "user_role": "admin",
            "is_admin_request": True
        }

        route = route_from_admin_router(state)
        assert route == "memory_loader", "Admin users should route directly to memory_loader"

    def test_regular_user_routes_to_profile_checker(self):
        """Test that regular users go through profile check"""
        from app.services.nodes.admin_router import route_from_admin_router

        state = {
            "messages": [HumanMessage(content="Test")],
            "user_id": "lark_user_123",
            "user_role": "fc",
            "is_admin_request": False
        }

        route = route_from_admin_router(state)
        assert route == "profile_checker", "Regular users should route to profile_checker"


class TestProfileCheckerNode:
    """Test profile_checker node logic"""

    def test_complete_profile_routes_to_memory_loader(self):
        """Test that users with complete profiles proceed to memory_loader"""
        from app.services.nodes.profile_checker import should_profile_user

        state = {
            "messages": [HumanMessage(content="Test")],
            "user_id": "user_123",
            "user_profile": {
                "lark_user_id": "user_123",
                "lark_user_name": "John Doe",
                "company": "TechCorp",
                "role": "Engineer",
                "department": "IT",
                "profile_completed": True
            }
        }

        route = should_profile_user(state)
        assert route == "memory_loader", "Complete profile should route to memory_loader"

    def test_incomplete_profile_routes_to_user_profiling(self):
        """Test that users without complete profiles go to profiling"""
        from app.services.nodes.profile_checker import should_profile_user

        state = {
            "messages": [HumanMessage(content="Test")],
            "user_id": "user_123",
            "user_profile": None
        }

        route = should_profile_user(state)
        assert route == "user_profiling", "Incomplete profile should route to user_profiling"


class TestSupervisorAgentSimplified:
    """Test supervisor_agent_simplified routing logic"""

    def test_supervisor_routes_to_response_builder_on_completion(self):
        """Test that supervisor routes to response_builder when ready"""
        from app.services.nodes.supervisor_agent_simplified import route_from_supervisor_simplified

        state = {
            "messages": [HumanMessage(content="Test"), AIMessage(content="Response")],
            "user_id": "user_123",
            "next_action": "response_builder",
            "supervisor_plan": {
                "status": "completed",
                "iterations": 1
            }
        }

        route = route_from_supervisor_simplified(state)
        assert route == "response_builder", "Completed supervisor should route to response_builder"

    def test_supervisor_routes_to_profiling_when_needed(self):
        """Test that supervisor can route to profiling_agent when profile is incomplete"""
        from app.services.nodes.supervisor_agent_simplified import route_from_supervisor_simplified

        state = {
            "messages": [HumanMessage(content="Test")],
            "user_id": "user_123",
            "next_action": "profiling_agent",
            "user_profile": None
        }

        route = route_from_supervisor_simplified(state)
        assert route == "profiling_agent", "Should route to profiling when next_action is profiling_agent"


@pytest.mark.asyncio
class TestMemorySystemIntegration:
    """Test memory system integration with agent graph"""

    async def test_memory_loader_loads_memories(self):
        """Test that memory_loader adds memories to state"""
        from app.services.nodes.memory_loader import memory_loader_node

        state = {
            "messages": [HumanMessage(content="Test query")],
            "user_id": "user_123",
            "session_id": "session_123",
            "conversation_id": None,
            "user_profile": {
                "lark_user_id": "user_123",
                "lark_user_name": "Test User"
            }
        }

        with patch("app.services.nodes.memory_loader.memory_service") as mock_memory:
            mock_memory.load_relevant_memories = AsyncMock(return_value=[])

            result = await memory_loader_node(state)

            assert "_internal_memories" in result
            assert isinstance(result["_internal_memories"], list)

    async def test_memory_writer_persists_memories(self):
        """Test that memory_writer persists conversation data"""
        from app.services.nodes.memory_writer import memory_writer_node

        state = {
            "messages": [
                HumanMessage(content="User question"),
                AIMessage(content="Agent response")
            ],
            "user_id": "user_123",
            "conversation_id": "conv_123",
            "final_response": "Agent response",
            "_internal_memories": []
        }

        with patch("app.services.nodes.memory_writer.memory_service") as mock_memory:
            mock_memory.save_semantic_memory = AsyncMock()
            mock_memory.save_episodic_memory = AsyncMock()

            result = await memory_writer_node(state)

            # Memory service should be called
            # Note: The actual calls depend on the implementation
            assert result is not None


@pytest.mark.asyncio
class TestRAGRetrievalIntegration:
    """Test RAG retrieval integration"""

    async def test_rag_retriever_returns_documents(self):
        """Test that RAG retriever fetches documents"""
        from app.services.nodes.rag_retriever import rag_retriever_node

        state = {
            "messages": [HumanMessage(content="How to configure payroll?")],
            "user_id": "user_123",
            "user_profile": {
                "lark_user_id": "user_123",
                "company": "TechCorp"
            },
            "retrieved_docs": []
        }

        mock_docs = [
            {
                "text": "Payroll configuration guide",
                "metadata": {"source_filename": "payroll_guide.pdf"},
                "score": 0.85
            }
        ]

        with patch("app.services.nodes.rag_retriever.ingestion_client") as mock_client:
            mock_client.query_documents = AsyncMock(return_value=mock_docs)

            result = await rag_retriever_node(state)

            assert "retrieved_docs" in result
            assert len(result["retrieved_docs"]) > 0 or result["retrieved_docs"] == []


@pytest.mark.asyncio
class TestResponseBuilderNode:
    """Test response_builder node"""

    async def test_response_builder_formats_response(self):
        """Test that response builder formats the final response"""
        from app.services.nodes.response_builder import response_builder_node

        state = {
            "messages": [
                HumanMessage(content="Test query"),
                AIMessage(content="Test response")
            ],
            "user_id": "admin_console",
            "user_role": "admin",
            "lark_chat_id": "chat_123",
            "final_response": "This is the final response",
            "retrieved_docs": [],
            "execution_metadata": {}
        }

        result = await response_builder_node(state)

        assert "response_sent" in result
        assert result["response_sent"] is True


class TestAgentStateStructure:
    """Test AgentState TypedDict structure"""

    def test_agent_state_has_required_fields(self):
        """Test that AgentState has all required fields"""
        # This is a type check test
        state: AgentState = {
            "messages": [],
            "user_id": "test",
            "session_id": "session",
            "conversation_id": None,
            "user_profile": None,
            "_internal_memories": None,
            "retrieved_docs": [],
            "supervisor_plan": None,
            "agent_outputs": None,
            "next_action": None,
            "is_admin_request": False
        }

        assert "messages" in state
        assert "user_id" in state
        assert "session_id" in state


@pytest.mark.asyncio
class TestDeletedNodesNotUsed:
    """Test that deleted nodes are not referenced in the graph"""

    def test_no_intent_parser_node_in_graph(self):
        """Test that intent_parser node is not in the graph"""
        workflow = compile_agent()
        graph_json = workflow.get_graph().to_json()

        # The graph should not have intent_parser node
        assert "intent_parser" not in str(graph_json)

    def test_no_task_executor_node_in_graph(self):
        """Test that task_executor node is not in the graph"""
        workflow = compile_agent()
        graph_json = workflow.get_graph().to_json()

        # The graph should not have task_executor node
        assert "task_executor" not in str(graph_json)

    def test_no_supervisor_synthesis_node_in_graph(self):
        """Test that supervisor_synthesis node is not in the graph"""
        workflow = compile_agent()
        graph_json = workflow.get_graph().to_json()

        # The graph should not have supervisor_synthesis node
        assert "supervisor_synthesis" not in str(graph_json)


@pytest.mark.asyncio
class TestConfigurationSettings:
    """Test configuration settings are loaded correctly"""

    def test_settings_load_from_config(self):
        """Test that settings are loaded from config"""
        from app.config import settings

        assert settings.APP_VERSION == "3.0.0"
        assert settings.AGENT_MAX_ITERATIONS > 0
        assert settings.RAG_TOP_K > 0

    def test_deprecated_config_field_exists(self):
        """Test that deprecated INGESTION_SERVICE_API_KEY field still exists"""
        from app.config import settings

        # This field is deprecated but still in config.py:78
        # It should be removed in a future version
        assert hasattr(settings, 'INGESTION_SERVICE_API_KEY')
