"""
Task Executor Node
Orchestrates execution of tasks from supervisor's execution plan
"""
import logging
from typing import Dict, Any, Optional

from app.config import settings
from app.services.agent_state import AgentState, TaskItem
from app.services.nodes import rag_retriever_node
from app.services.nodes.odoo_agent import odoo_agent_node
from app.services.prompt_loader import get_prompt

logger = logging.getLogger(__name__)


async def task_executor_node(state: AgentState) -> Dict[str, Any]:
    """
    Execute tasks from execution plan

    This node:
    1. Finds the next pending task
    2. Delegates to appropriate specialized agent
    3. Updates task status and results
    4. Continues until all tasks complete

    Args:
        state: Current agent state

    Returns:
        Updated state with task execution results
    """
    logger.info("=== Task Executor Node ===")

    try:
        execution_plan = state.get("execution_plan")

        if not execution_plan:
            logger.warning("No execution plan found")
            return {"error": "No execution plan"}

        tasks = execution_plan.get("tasks", [])

        if not tasks:
            logger.warning("No tasks in execution plan")
            return {}

        # Find next pending task with no unmet dependencies
        next_task = _find_next_task(tasks, state.get("agent_outputs", {}))

        if not next_task:
            logger.info("All tasks completed")
            return {
                "current_task_id": None
            }

        logger.info(f"Executing task: {next_task['id']}")
        logger.info(f"Assigned agent: {next_task['assigned_agent']}")
        logger.info(f"Description: {next_task['description']}")

        # Mark task as in progress
        next_task["status"] = "in_progress"

        # Execute task with appropriate agent
        task_result = await _execute_task(
            task=next_task,
            state=state
        )

        # Update task with result
        if task_result.get("success"):
            next_task["status"] = "completed"
            next_task["result"] = task_result.get("result")
            logger.info(f"Task {next_task['id']} completed successfully")
        else:
            next_task["status"] = "failed"
            next_task["error"] = task_result.get("error", "Unknown error")
            logger.error(f"Task {next_task['id']} failed: {next_task['error']}")

        # Update execution plan
        execution_plan["tasks"] = tasks

        # Check if more tasks remain
        remaining_tasks = [
            t for t in tasks
            if t["status"] in ["pending", "in_progress"]
        ]

        logger.info(f"Remaining tasks: {len(remaining_tasks)}")
        
        # Get updated agent_outputs from state (populated by specialized agents)
        agent_outputs = state.get("agent_outputs", {})
        delegation_history = state.get("delegation_history", [])

        return {
            "execution_plan": execution_plan,
            "current_task_id": next_task["id"] if remaining_tasks else None,
            "agent_outputs": agent_outputs,  # Pass back to supervisor
            "delegation_history": delegation_history  # Pass back delegation history
        }

    except Exception as e:
        logger.error(f"Task executor error: {e}", exc_info=True)
        return {
            "error": f"Task execution failed: {str(e)}"
        }


def _find_next_task(
    tasks: list,
    agent_outputs: Dict[str, Any]
) -> Optional[TaskItem]:
    """
    Find next pending task with no unmet dependencies

    Args:
        tasks: List of tasks
        agent_outputs: Current agent outputs (tracks completed tasks)

    Returns:
        Next task to execute or None
    """
    for task in tasks:
        if task["status"] != "pending":
            continue

        # Check if all dependencies are met
        dependencies = task.get("dependencies", [])
        dependencies_met = all(
            any(
                t["id"] == dep_id and t["status"] == "completed"
                for t in tasks
            )
            for dep_id in dependencies
        )

        if not dependencies or dependencies_met:
            return task

    return None


async def _execute_task(
    task: TaskItem,
    state: AgentState
) -> Dict[str, Any]:
    """
    Execute a specific task by delegating to appropriate agent

    Args:
        task: Task to execute
        state: Current agent state

    Returns:
        Task execution result
    """
    assigned_agent = task.get("assigned_agent", "rag_agent")

    logger.info(f"Delegating task to {assigned_agent}")

    # Update state with current task
    state["current_task_id"] = task["id"]

    try:
        if assigned_agent == "rag_agent":
            # Retrieve documentation
            result = await rag_retriever_node(state)
            return {
                "success": True,
                "result": {
                    "agent": "rag_agent",
                    "retrieved_docs": result.get("retrieved_docs", [])
                }
            }

        elif assigned_agent == "odoo_agent":
            # Search Odoo documentation
            result = await odoo_agent_node(state)
            return {
                "success": True,
                "result": {
                    "agent": "odoo_agent",
                    "agent_outputs": result.get("agent_outputs", {})
                }
            }

        elif assigned_agent == "lark_base_agent":
            # Query Lark Base
            result = await _execute_lark_base_task(state)
            return {
                "success": True,
                "result": {
                    "agent": "lark_base_agent",
                    "base_data": result
                }
            }

        elif assigned_agent == "github_agent":
            # Search GitHub code
            result = await _execute_github_task(state)
            return {
                "success": True,
                "result": {
                    "agent": "github_agent",
                    "code_results": result
                }
            }

        elif assigned_agent == "playwright_agent":
            # Generate/run tests
            result = await _execute_playwright_task(state)
            return {
                "success": True,
                "result": {
                    "agent": "playwright_agent",
                    "test_results": result
                }
            }

        elif assigned_agent == "response_builder":
            # Response synthesis is handled separately
            return {
                "success": True,
                "result": {
                    "agent": "response_builder",
                    "note": "Response will be built in response_builder node"
                }
            }

        else:
            logger.warning(f"Unknown agent: {assigned_agent}")
            return {
                "success": False,
                "error": f"Unknown agent: {assigned_agent}"
            }

    except Exception as e:
        logger.error(f"Task execution error: {e}", exc_info=True)
        return {
            "success": False,
            "error": str(e)
        }


async def _execute_lark_base_task(state: AgentState) -> Dict[str, Any]:
    """
    Execute Lark Base query task

    Args:
        state: Current agent state

    Returns:
        Lark Base query results
    """
    from app.services.lark_mcp_client import get_lark_mcp_client

    try:
        lark_client = await get_lark_mcp_client()

        # Determine what to query based on context
        issue_context = state.get("issue_context")

        if issue_context:
            table_id = issue_context.get("table_id")
            record_id = issue_context.get("record_id")

            if table_id and record_id:
                # Query specific record
                result = await lark_client.query_base_records(
                    table_id=table_id,
                    filter_condition=f"record_id='{record_id}'"
                )
                return result

        # Default: return empty result
        return {
            "success": True,
            "records": []
        }

    except Exception as e:
        logger.error(f"Lark Base task error: {e}", exc_info=True)
        return {
            "success": False,
            "error": str(e)
        }


async def _execute_github_task(state: AgentState) -> Dict[str, Any]:
    """
    Execute GitHub code search task

    Args:
        state: Current agent state

    Returns:
        GitHub search results
    """
    # Placeholder for GitHub MCP integration
    # TODO: Implement GitHub MCP client integration

    logger.info("GitHub task execution (placeholder)")

    return {
        "success": True,
        "files": [],
        "note": "GitHub MCP integration pending"
    }


async def _execute_playwright_task(state: AgentState) -> Dict[str, Any]:
    """
    Execute Playwright test generation/execution task

    Args:
        state: Current agent state

    Returns:
        Test results
    """
    # Placeholder for Playwright MCP integration
    # TODO: Implement Playwright MCP client integration

    logger.info("Playwright task execution (placeholder)")

    return {
        "success": True,
        "tests_generated": 0,
        "note": "Playwright MCP integration pending"
    }


# Routing function
def should_continue_execution(state: AgentState) -> str:
    """
    Determine if more tasks need execution or move to supervisor_synthesis

    New architecture flow:
    - supervisor → task_executor → supervisor_synthesis → response_builder
    - task_executor loops until all tasks complete
    - supervisor_synthesis generates final response using LLM
    - response_builder formats for channel (Lark vs admin-console)

    Args:
        state: Current agent state

    Returns:
        Next node name: "task_executor" or "supervisor_synthesis"
    """
    current_task_id = state.get("current_task_id")

    if current_task_id:
        # More tasks to execute
        logger.info("More tasks remaining, continuing execution")
        return "task_executor"
    else:
        # All tasks complete, go to supervisor_synthesis
        logger.info("All tasks complete, routing to supervisor_synthesis for response generation")
        return "supervisor_synthesis"
