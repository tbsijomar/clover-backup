"""
Lark Task Manager Node
Creates and manages user tasks in Lark for user guidance
"""
import logging
from typing import Dict, Any, List
from datetime import datetime, timedelta

from app.config import settings
from app.services.agent_state import AgentState
from app.services.lark_mcp_client import get_lark_mcp_client
from app.services.lark_client import send_message

logger = logging.getLogger(__name__)


async def lark_task_creator_node(state: AgentState) -> Dict[str, Any]:
    """
    Create Lark tasks for user guidance

    This node creates actionable tasks in Lark that guide users
    through troubleshooting or configuration processes.

    Args:
        state: Current agent state

    Returns:
        Updated state with created tasks
    """
    logger.info("=== Lark Task Creator Node ===")

    try:
        execution_plan = state.get("execution_plan")
        user_id = state.get("user_id")
        lark_chat_id = state.get("lark_chat_id")

        if not execution_plan:
            logger.warning("No execution plan found")
            return {"lark_tasks_created": []}

        user_task_list = execution_plan.get("user_task_list")

        if not user_task_list:
            logger.info("No user tasks to create")
            return {"lark_tasks_created": []}

        logger.info(f"Creating {len(user_task_list)} Lark tasks for user {user_id}")

        # Get Lark MCP client
        lark_client = await get_lark_mcp_client()

        # Create tasks
        created_tasks = []
        task_creation_result = await lark_client.create_task_list(
            user_id=user_id,
            tasks=user_task_list,
            context=execution_plan.get("query_analysis", "")
        )

        if task_creation_result.get("success"):
            created_tasks = task_creation_result.get("tasks", [])
            logger.info(f"Successfully created {len(created_tasks)} Lark tasks")

            # Send notification message to user
            await _send_task_creation_notification(
                lark_chat_id=lark_chat_id,
                task_count=len(created_tasks),
                tasks=created_tasks
            )

        else:
            logger.error(f"Failed to create Lark tasks: {task_creation_result.get('error')}")

        return {
            "lark_tasks_created": created_tasks
        }

    except Exception as e:
        logger.error(f"Lark task creator error: {e}", exc_info=True)
        return {
            "lark_tasks_created": [],
            "error": f"Task creation failed: {str(e)}"
        }


async def _send_task_creation_notification(
    lark_chat_id: str,
    task_count: int,
    tasks: List[Dict[str, Any]]
) -> None:
    """
    Send notification about created tasks

    Args:
        lark_chat_id: Lark chat ID
        task_count: Number of tasks created
        tasks: Created task details
    """
    try:
        # Build task summary message
        message_parts = [
            f"I've created {task_count} tasks to help you resolve this issue:\n"
        ]

        for idx, task in enumerate(tasks, 1):
            priority_emoji = {
                "high": "🔴",
                "medium": "🟡",
                "low": "🟢"
            }.get(task.get("priority", "medium"), "⚪")

            message_parts.append(
                f"\n{priority_emoji} **Task {idx}: {task.get('summary', 'Task')}**"
            )
            message_parts.append(f"{task.get('description', '')[:100]}...")

        message_parts.append(
            "\n\nComplete these tasks in order and let me know your findings. I'll help you interpret the results."
        )

        message = "\n".join(message_parts)

        await send_message(
            chat_id=lark_chat_id,
            content=message,
            msg_type="text"
        )

        logger.info("Sent task creation notification")

    except Exception as e:
        logger.error(f"Failed to send task notification: {e}", exc_info=True)


async def lark_base_updater_node(state: AgentState) -> Dict[str, Any]:
    """
    Update Lark Base with workflow results

    This node updates Lark Base tables with issue resolutions,
    configuration changes, or other workflow outcomes.

    Args:
        state: Current agent state

    Returns:
        Updated state with Base operations logged
    """
    logger.info("=== Lark Base Updater Node ===")

    try:
        issue_context = state.get("issue_context")
        execution_plan = state.get("execution_plan")
        agent_outputs = state.get("agent_outputs", {})

        base_operations = []

        if not issue_context:
            logger.info("No issue context to update")
            return {"lark_base_operations": base_operations}

        # Get Lark client
        lark_client = await get_lark_mcp_client()

        # Determine if we should update the issue
        if execution_plan and execution_plan.get("complexity") == "complex":
            # Update issue with resolution steps
            logger.info("Updating issue in Lark Base with resolution steps")

            # Build resolution summary from agent outputs
            resolution_summary = _build_resolution_summary(
                execution_plan=execution_plan,
                agent_outputs=agent_outputs
            )

            # Update Lark Base record (placeholder - actual implementation needed)
            update_result = {
                "success": True,
                "operation": "update_issue",
                "issue_id": issue_context.get("issue_id"),
                "summary": resolution_summary
            }

            base_operations.append(update_result)

        return {"lark_base_operations": base_operations}

    except Exception as e:
        logger.error(f"Lark Base updater error: {e}", exc_info=True)
        return {
            "lark_base_operations": [],
            "error": f"Base update failed: {str(e)}"
        }


def _build_resolution_summary(
    execution_plan: Dict[str, Any],
    agent_outputs: Dict[str, Any]
) -> str:
    """
    Build resolution summary from execution plan and agent outputs

    Args:
        execution_plan: Execution plan
        agent_outputs: Agent outputs

    Returns:
        Resolution summary text
    """
    summary_parts = [
        f"**Analysis**: {execution_plan.get('query_analysis', 'N/A')}\n"
    ]

    # Add agent findings
    if "rag_agent" in agent_outputs:
        rag_output = agent_outputs["rag_agent"]
        doc_count = len(rag_output.get("documents", []))
        summary_parts.append(f"**Documentation**: Found {doc_count} relevant documents")

    if "odoo_agent" in agent_outputs:
        odoo_output = agent_outputs["odoo_agent"]
        topics = odoo_output.get("topics", [])
        summary_parts.append(f"**Odoo Topics**: {', '.join(topics)}")

    # Add user tasks if created
    user_tasks = execution_plan.get("user_task_list", [])
    if user_tasks:
        summary_parts.append(f"**User Tasks**: {len(user_tasks)} tasks created for verification")

    return "\n".join(summary_parts)


# Routing function
def should_continue_to_execution(state: AgentState) -> str:
    """
    Determine next step after task creation

    Args:
        state: Current agent state

    Returns:
        Next node name
    """
    execution_plan = state.get("execution_plan")

    if not execution_plan:
        return "response_builder"

    tasks = execution_plan.get("tasks", [])

    if tasks:
        # Continue to task execution
        return "task_executor"
    else:
        # No tasks to execute, go to response
        return "response_builder"
