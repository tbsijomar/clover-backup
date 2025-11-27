"""
Agent state definition for LangGraph
"""
from typing import Annotated, Optional, List, Dict, Any
from typing_extensions import TypedDict
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage

from app.services.data_models import UserProfile


class TaskItem(TypedDict):
    """Individual task in execution plan"""
    id: str
    description: str
    assigned_agent: Optional[str]  # Which specialized agent handles this
    status: str  # "pending", "in_progress", "completed", "failed"
    dependencies: List[str]  # Task IDs that must complete first
    result: Optional[Dict[str, Any]]  # Task execution result
    error: Optional[str]


class ExecutionPlan(TypedDict):
    """Execution plan created by supervisor"""
    query_analysis: str  # Supervisor's understanding of the query
    complexity: str  # "simple", "moderate", "complex"
    tasks: List[TaskItem]  # Ordered list of tasks
    user_task_list: Optional[List[Dict[str, Any]]]  # Tasks for user to perform (Lark tasks)
    requires_user_guidance: bool  # Whether to create tasks for user


class AgentState(TypedDict):
    """
    State structure for the Project Clover agent

    This state is passed between nodes in the LangGraph workflow
    """
    # Conversation
    messages: Annotated[List[BaseMessage], add_messages]

    # User context
    user_id: str
    user_role: str  # "fc", "developer", "qa"
    lark_chat_id: str
    lark_message_id: Optional[str]
    conversation_id: str

    # User profiling (NEW - replaces client_context)
    user_profile: Optional[UserProfile]  # Complete user profile from Lark Base
    profile_complete: bool  # Whether user has completed profiling
    awaiting_profile_info: bool  # Whether we're collecting profile info
    profiling_step: Optional[str]  # Current profiling step: "company", "role", "clients", "pn_version", "confirm"

    # Retrieved context
    issue_context: Optional[Dict[str, Any]]
    retrieved_docs: List[Dict[str, Any]]

    # Routing and intent
    next_action: Optional[str]
    intent: Optional[str]
    entities: Dict[str, Any]
    confidence: float

    # Search and history
    search_results: List[Dict[str, Any]]

    # Multi-agent coordination (NEW)
    execution_plan: Optional[ExecutionPlan]  # Supervisor's execution plan
    current_task_id: Optional[str]  # Currently executing task
    agent_outputs: Dict[str, Any]  # Outputs from specialized agents
    delegation_history: List[Dict[str, Any]]  # Track of agent delegations

    # Lark operations (NEW)
    lark_tasks_created: List[Dict[str, Any]]  # Lark tasks created for user
    lark_base_operations: List[Dict[str, Any]]  # Lark Base operations performed
    lark_documents_analyzed: List[Dict[str, Any]]  # Documents analyzed

    # Lark MCP operations (NEW)
    lark_operation: Optional[Dict[str, Any]]  # Current Lark MCP operation parameters
    lark_mcp_results: Optional[Dict[str, Any]]  # Results from Lark MCP operations

    # Memory system (v2.3.0+)
    _internal_memories: Optional[Dict[str, Any]]  # INTERNAL ONLY - semantic + episodic memories
    memory_ids_used: List[str]  # UUIDs of memories accessed
    query_classification: Optional[Dict[str, Any]]  # Query classification result

    # Response handling
    error: Optional[str]
    response_sent: bool
    final_response: Optional[str]  # Final response for admin-console (admin users only)

    # Metadata
    execution_metadata: Dict[str, Any]

