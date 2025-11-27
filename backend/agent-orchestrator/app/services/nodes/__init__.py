"""
LangGraph Agent Nodes
Simplified architecture with minimal nodes
"""

# Core routing and memory nodes
from app.services.nodes.admin_router import admin_router_node, route_from_admin_router
from app.services.nodes.memory_loader import memory_loader_node
from app.services.nodes.memory_writer import memory_writer_node

# Profiling system
from app.services.nodes.profile_checker import profile_checker_node_sync, should_profile_user
from app.services.nodes.user_profiling_updated import user_profiling_updated_node

# Simplified supervisor (router/orchestrator)
from app.services.nodes.supervisor_agent_simplified import (
    supervisor_agent_node_simplified,
    route_from_supervisor_simplified
)

# Specialized agent nodes (called as functions from supervisor)
from app.services.nodes.rag_retriever import rag_retriever_node
from app.services.nodes.lark_mcp_node import lark_mcp_node
from app.services.nodes.odoo_agent import odoo_agent_node

# Response building and utilities
from app.services.nodes.response_builder import response_builder_node
from app.services.nodes.conversation_summarizer import conversation_summarizer_node

__all__ = [
    # Core flow nodes
    "admin_router_node",
    "route_from_admin_router",
    "memory_loader_node",
    "memory_writer_node",
    
    # Profiling
    "profile_checker_node_sync",
    "should_profile_user",
    "user_profiling_updated_node",
    
    # Supervisor (simplified)
    "supervisor_agent_node_simplified",
    "route_from_supervisor_simplified",
    
    # Specialized agents
    "rag_retriever_node",
    "lark_mcp_node",
    "odoo_agent_node",
    
    # Response & summarization
    "response_builder_node",
    "conversation_summarizer_node",
    
    # Legacy (optional)
    "parse_intent_node",
]
