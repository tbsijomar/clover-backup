"""
Supervisor Agent Node
Coordinates complex multi-step workflows by analyzing queries and delegating to specialized agents
"""
import logging
import json
import uuid
from typing import Dict, Any, List
from datetime import datetime

from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage

from app.config import settings
from app.services.agent_state import AgentState, ExecutionPlan, TaskItem
from app.services.prompt_loader import get_prompt

logger = logging.getLogger(__name__)


async def supervisor_agent_node(state: AgentState) -> Dict[str, Any]:
    """
    Unified Supervisor Agent - Classifies queries, determines routing, and creates execution plans

    Responsibilities:
    1. Classify query type (9 types: SIMPLE_GREETING, GENERAL_KNOWLEDGE, etc.)
    2. Determine routing decision (which agent or response_builder)
    3. Create execution plans for complex/moderate queries
    4. Decide if user guidance (Lark tasks) is needed
    5. Coordinate multi-step workflows

    Args:
        state: Current agent state

    Returns:
        Updated state with query_classification, routing_decision, and execution_plan
    """
    logger.info("=== Supervisor Agent Node (Unified Classifier + Router) ===")

    try:
        # Get latest user message
        user_message = state["messages"][-1].content if state["messages"] else ""
        user_role = state.get("user_role", "fc")
        issue_context = state.get("issue_context")
        user_profile = state.get("user_profile")

        # Extract user context from profile
        company = "Not specified"
        department = "Not specified"
        handled_clients = []
        recent_topics = []

        if user_profile:
            company = user_profile.company or "Not specified"
            department = user_profile.department or "Not specified"
            handled_clients = user_profile.handled_clients or []

        # Get recent topics from execution metadata (if available)
        if "recent_topics" in state.get("execution_metadata", {}):
            recent_topics = state["execution_metadata"]["recent_topics"]

        logger.info(f"Analyzing query from {user_role}: {user_message[:100]}...")

        # Load unified supervisor prompt with all context
        supervisor_prompt = get_prompt(
            "supervisor_analysis_prompt",
            user_role=user_role,
            user_message=user_message,
            company=company,
            department=department,
            handled_clients=", ".join(handled_clients) if handled_clients else "None",
            recent_topics=", ".join(recent_topics) if recent_topics else "None",
            issue_context=json.dumps(issue_context) if issue_context else "None",
            user_profile=json.dumps(user_profile.__dict__) if user_profile else "None"
        )

        # Create LLM for analysis (use mini for simple queries, full for complex)
        llm = ChatOpenAI(
            model=settings.OPENAI_MODEL_MINI,  # Start with mini, upgrade if needed
            temperature=0.1,  # Low temperature for consistent classification
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_BASE_URL
        )

        # Analyze query
        messages = [
            SystemMessage(content=supervisor_prompt),
            HumanMessage(content=f"Classify and route this query:\n\n{user_message}")
        ]

        logger.info("Invoking supervisor LLM for classification and routing")
        response = await llm.ainvoke(messages)
        analysis_text = response.content

        logger.info(f"Supervisor decided: {analysis_text}")

        # Parse JSON response from LLM
        analysis = _extract_json_from_response(analysis_text)

        if not analysis:
            logger.warning("Failed to parse supervisor analysis, using fallback")
            return _create_simple_fallback(user_message, user_role, state)

        # Extract classification info
        query_type = analysis.get("query_type", "GENERAL_KNOWLEDGE")
        routing_decision = analysis.get("routing_decision", "rag_retriever")
        complexity = analysis.get("complexity", "simple")
        confidence = analysis.get("confidence", 0.0)
        reasoning = analysis.get("reasoning", "")

        logger.info(f"Query classified as {query_type} → {routing_decision}")
        logger.info(f"Complexity: {complexity}, Confidence: {confidence:.2f}")
        logger.debug(f"Reasoning: {reasoning}")

        # Store query classification in state
        query_classification = {
            "query_type": query_type,
            "confidence": confidence,
            "routing_decision": routing_decision,
            "complexity": complexity,
            "reasoning": reasoning
        }

        # For simple queries (SIMPLE_GREETING, SIMPLE_CONFIRMATION), return minimal state
        if query_type in ["SIMPLE_GREETING", "SIMPLE_CONFIRMATION"]:
            logger.info("Simple query - direct to response_builder")
            return {
                "query_classification": query_classification,
                "intent": query_type,
                "confidence": confidence,
                "next_action": "response_builder",
                "execution_metadata": {
                    **state.get("execution_metadata", {}),
                    "supervisor_routing": routing_decision,
                    "classification_reasoning": reasoning
                }
            }

        # For ALL other queries (GENERAL_KNOWLEDGE, CLIENT_SPECIFIC, etc.), build execution plan
        # These ALL go through task_executor
        logger.info(f"Building execution plan for {query_type} query (complexity: {complexity})")
        execution_plan = await _build_execution_plan_from_analysis(
            analysis=analysis,
            user_message=user_message,
            user_role=user_role,
            issue_context=issue_context
        )
        logger.info(f"Execution plan created: {len(execution_plan.get('tasks', []))} tasks")
        logger.info(f"User guidance needed: {execution_plan.get('requires_user_guidance', False)}")

        # Update state with classification and routing
        return {
            "query_classification": query_classification,
            "intent": query_type,
            "confidence": confidence,
            "next_action": "task_executor",  # All non-greeting queries go to task_executor
            "execution_plan": execution_plan,
            "agent_outputs": {},
            "delegation_history": [],
            "execution_metadata": {
                **state.get("execution_metadata", {}),
                "supervisor_routing": "task_executor",
                "classification_reasoning": reasoning,
                "query_complexity": complexity
            }
        }

    except Exception as e:
        logger.error(f"Supervisor agent error: {e}", exc_info=True)
        return _create_simple_fallback(user_message, user_role, state)


def _create_simple_fallback(user_message: str, user_role: str, state: AgentState) -> Dict[str, Any]:
    """
    Create simple fallback classification when supervisor fails

    Args:
        user_message: User query
        user_role: User role
        state: Current agent state

    Returns:
        Fallback state update with safe routing
    """
    logger.info("Creating simple fallback classification")

    return {
        "query_classification": {
            "query_type": "GENERAL_KNOWLEDGE",
            "confidence": 0.0,
            "routing_decision": "rag_retriever",
            "complexity": "simple",
            "reasoning": "Fallback classification due to supervisor error"
        },
        "intent": "GENERAL_KNOWLEDGE",
        "confidence": 0.0,
        "next_action": "rag_retriever",
        "error": "Supervisor classification failed, using fallback routing",
        "execution_metadata": {
            **state.get("execution_metadata", {}),
            "supervisor_routing": "rag_retriever",
            "classification_reasoning": "Fallback"
        }
    }


def _extract_json_from_response(text: str) -> Dict[str, Any]:
    """
    Extract JSON from LLM response

    Args:
        text: LLM response text

    Returns:
        Parsed JSON dict or None
    """
    try:
        # Try direct JSON parse
        return json.loads(text)
    except json.JSONDecodeError:
        # Try to extract JSON from code blocks
        import re
        json_match = re.search(r'```json\s*(\{.*?\})\s*```', text, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group(1))
            except json.JSONDecodeError:
                pass

        # Try to find JSON object in text
        json_match = re.search(r'\{.*\}', text, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group(0))
            except json.JSONDecodeError:
                pass

    logger.warning("Could not extract JSON from supervisor response")
    return None


def _create_fallback_plan(user_message: str, user_role: str) -> ExecutionPlan:
    """
    Create fallback execution plan if supervisor analysis fails

    Args:
        user_message: User query
        user_role: User role

    Returns:
        Basic execution plan
    """
    logger.info("Creating fallback execution plan")

    task_id = str(uuid.uuid4())

    return ExecutionPlan(
        query_analysis=f"Fallback plan for query: {user_message[:100]}",
        complexity="moderate",
        tasks=[
            TaskItem(
                id=task_id,
                description="Retrieve relevant documentation",
                assigned_agent="rag_agent",
                status="pending",
                dependencies=[],
                result=None,
                error=None
            ),
            TaskItem(
                id=str(uuid.uuid4()),
                description="Build response from findings",
                assigned_agent="response_builder",
                status="pending",
                dependencies=[task_id],
                result=None,
                error=None
            )
        ],
        user_task_list=None,
        requires_user_guidance=False
    )


async def _build_execution_plan_from_analysis(
    analysis: Dict[str, Any],
    user_message: str,
    user_role: str,
    issue_context: Dict[str, Any] = None
) -> ExecutionPlan:
    """
    Build execution plan from supervisor analysis

    Args:
        analysis: Parsed supervisor analysis JSON
        user_message: Original user query
        user_role: User's role
        issue_context: Optional issue context

    Returns:
        Structured execution plan
    """
    logger.info("Building execution plan from supervisor analysis")

    complexity = analysis.get("complexity", "moderate")
    requires_user_guidance = analysis.get("requires_user_guidance", False)
    execution_steps = analysis.get("execution_steps", [])
    user_tasks_raw = analysis.get("user_tasks", [])

    # Convert execution steps to TaskItems
    tasks: List[TaskItem] = []
    task_dependencies = {}

    for step in execution_steps:
        task_id = str(uuid.uuid4())
        step_num = step.get("step", len(tasks) + 1)

        # Determine dependencies (previous tasks)
        dependencies = []
        if step_num > 1:
            # Depend on all previous tasks except response_builder
            dependencies = [
                t["id"] for t in tasks
                if t["assigned_agent"] != "response_builder"
            ]

        task = TaskItem(
            id=task_id,
            description=step.get("description", f"Step {step_num}"),
            assigned_agent=step.get("assigned_agent", "rag_agent"),
            status="pending",
            dependencies=dependencies,
            result=None,
            error=None
        )

        tasks.append(task)
        task_dependencies[task_id] = dependencies

    # If no tasks generated, create default RAG task
    if not tasks:
        logger.warning("No tasks in supervisor analysis, creating default task")
        default_task_id = str(uuid.uuid4())
        tasks.append(TaskItem(
            id=default_task_id,
            description="Retrieve relevant information",
            assigned_agent="rag_agent",
            status="pending",
            dependencies=[],
            result=None,
            error=None
        ))

    # Add final response synthesis task
    response_task_id = str(uuid.uuid4())
    tasks.append(TaskItem(
        id=response_task_id,
        description="Synthesize findings into comprehensive response",
        assigned_agent="response_builder",
        status="pending",
        dependencies=[t["id"] for t in tasks if t["assigned_agent"] != "response_builder"],
        result=None,
        error=None
    ))

    # Process user tasks if needed
    user_task_list = None
    if requires_user_guidance and user_tasks_raw:
        user_task_list = await _process_user_tasks(
            user_tasks_raw=user_tasks_raw,
            user_message=user_message,
            user_role=user_role,
            issue_context=issue_context
        )

    execution_plan = ExecutionPlan(
        query_analysis=analysis.get("query_understanding", "Query analysis"),
        complexity=complexity,
        tasks=tasks,
        user_task_list=user_task_list,
        requires_user_guidance=requires_user_guidance
    )

    return execution_plan


async def _process_user_tasks(
    user_tasks_raw: List[Dict[str, Any]],
    user_message: str,
    user_role: str,
    issue_context: Dict[str, Any] = None
) -> List[Dict[str, Any]]:
    """
    Process and enhance user tasks for Lark task creation

    Args:
        user_tasks_raw: Raw user tasks from supervisor
        user_message: User query
        user_role: User role
        issue_context: Optional issue context

    Returns:
        Processed user tasks
    """
    logger.info(f"Processing {len(user_tasks_raw)} user tasks")

    processed_tasks = []

    for raw_task in user_tasks_raw:
        processed_task = {
            "summary": raw_task.get("summary", "Task"),
            "description": raw_task.get("description", ""),
            "priority": raw_task.get("priority", "medium"),
            "estimated_time_minutes": raw_task.get("estimated_time_minutes", 10),
            "expected_outcome": raw_task.get("expected_outcome", ""),
            "due_date": None,  # Will be set when creating Lark task
            "collaborators": []
        }

        processed_tasks.append(processed_task)

    logger.info(f"Processed {len(processed_tasks)} user tasks successfully")
    return processed_tasks


async def detect_odoo_query(state: AgentState) -> bool:
    """
    Detect if query requires Odoo agent

    Args:
        state: Current agent state

    Returns:
        True if Odoo agent is needed
    """
    try:
        user_message = state["messages"][-1].content if state["messages"] else ""

        # Load Odoo detection prompt
        odoo_prompt = get_prompt(
            "supervisor_odoo_detection_prompt",
            user_query=user_message
        )

        llm = ChatOpenAI(
            model=settings.OPENAI_MODEL_MINI,
            temperature=0,
            api_key=settings.OPENAI_API_KEY
        )

        response = await llm.ainvoke([
            SystemMessage(content=odoo_prompt),
            HumanMessage(content=f"Analyze: {user_message}")
        ])

        result = _extract_json_from_response(response.content)

        if result:
            requires_odoo = result.get("requires_odoo_agent", False)
            logger.info(f"Odoo detection: {requires_odoo} (confidence: {result.get('confidence', 0)})")
            return requires_odoo

        return False

    except Exception as e:
        logger.error(f"Odoo detection error: {e}", exc_info=True)
        return False


# Routing function
def route_from_supervisor(state: AgentState) -> str:
    """
    Route from supervisor based on classification

    Supervisor routes to ONLY two destinations:
    1. response_builder - for greetings/confirmations (no retrieval needed)
    2. task_executor - for ALL other queries (single or multi-agent)

    task_executor handles calling specialized agents as functions (rag_agent, lark_mcp, etc.)

    Args:
        state: Current agent state

    Returns:
        Next node to execute: "response_builder" or "task_executor"
    """
    query_classification = state.get("query_classification", {})
    query_type = query_classification.get("query_type", "GENERAL_KNOWLEDGE")
    
    # Only SIMPLE_GREETING and SIMPLE_CONFIRMATION go directly to response_builder
    # Everything else goes through task_executor
    if query_type in ["SIMPLE_GREETING", "SIMPLE_CONFIRMATION"]:
        logger.info(f"Routing {query_type} directly to response_builder (no retrieval needed)")
        return "response_builder"
    
    # All other queries go to task_executor (which will call appropriate agents as functions)
    logger.info(f"Routing {query_type} to task_executor for agent coordination")
    return "task_executor"


def should_execute_plan(state: AgentState) -> str:
    """
    Determine next step after task_executor completes tasks

    This router handles return from task_executor:
    - If tasks complete → return to supervisor for synthesis
    - If more tasks → continue in task_executor loop

    Note: Initial routing from supervisor now uses route_from_supervisor()

    Args:
        state: Current agent state

    Returns:
        Next node to execute
    """
    execution_plan = state.get("execution_plan")
    current_task_id = state.get("current_task_id")

    if not execution_plan:
        logger.warning("No execution plan found, routing to response builder")
        return "response_builder"

    tasks = execution_plan.get("tasks", [])

    if not tasks:
        logger.warning("No tasks in execution plan, routing to response builder")
        return "response_builder"

    # Check if returning from task_executor (all tasks complete)
    if current_task_id is None:
        # All tasks complete - check if any are actually completed
        completed_tasks = [t for t in tasks if t.get("status") == "completed"]
        if completed_tasks:
            logger.info(f"All {len(completed_tasks)} tasks completed, routing to response_builder")
            return "response_builder"
        else:
            logger.warning("No completed tasks, routing to response builder")
            return "response_builder"

    # Should not reach here in normal flow
    logger.warning("Unexpected state in should_execute_plan, routing to response builder")
    return "response_builder"
