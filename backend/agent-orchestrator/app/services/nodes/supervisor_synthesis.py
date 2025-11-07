"""
Supervisor Synthesis Node
Generates final response after gathering context from sub-agents
"""
import logging
import json
from typing import Dict, Any

from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage

from app.config import settings
from app.services.agent_state import AgentState
from app.services.prompt_loader import get_prompt

logger = logging.getLogger(__name__)


async def supervisor_synthesis_node(state: AgentState) -> Dict[str, Any]:
    """
    Synthesize final response from gathered context using LLM

    This node:
    1. Takes all context gathered by sub-agents (retrieved_docs, issue_context, agent_outputs)
    2. Uses LLM to synthesize a comprehensive, formatted response
    3. Adds citations automatically if retrieved docs exist
    4. Stores the final response in state["final_response"]
    5. Routes to response_builder for channel-specific formatting (Lark vs admin-console)

    Args:
        state: Current agent state with completed task execution

    Returns:
        Updated state with final_response
    """
    logger.info("=== Supervisor Synthesis Node ===")
    logger.info("Synthesizing final response from gathered context")

    try:
        # Get user query and context
        user_message = state["messages"][-1].content if state["messages"] else ""
        user_role = state.get("user_role", "fc")
        user_profile = state.get("user_profile")

        # Get execution plan and classification
        execution_plan = state.get("execution_plan", {})
        query_classification = state.get("query_classification", {})
        query_type = query_classification.get("query_type", "GENERAL_KNOWLEDGE")
        complexity = query_classification.get("complexity", "simple")

        # Get all gathered context
        retrieved_docs = state.get("retrieved_docs", [])
        issue_context = state.get("issue_context")
        agent_outputs = state.get("agent_outputs", {})

        # Get user tasks if created
        user_tasks = execution_plan.get("user_task_list", [])

        logger.info(f"Context: {len(retrieved_docs)} docs, {len(agent_outputs)} agent outputs")
        logger.info(f"Query type: {query_type}, Complexity: {complexity}")

        # Build context summaries
        retrieved_docs_summary = _build_docs_summary(retrieved_docs)
        execution_summary = _build_execution_summary(execution_plan)
        user_profile_str = _format_user_profile(user_profile)

        # Load synthesis prompt from prompts.yaml
        synthesis_prompt = get_prompt(
            "supervisor_response_synthesis_prompt",
            user_role=user_role,
            user_profile=user_profile_str,
            user_query=user_message,
            query_type=query_type,
            complexity=complexity,
            execution_plan_summary=execution_summary,
            retrieved_docs_summary=retrieved_docs_summary,
            agent_outputs=json.dumps(agent_outputs, indent=2) if agent_outputs else "None",
            user_tasks=json.dumps(user_tasks, indent=2) if user_tasks else "None"
        )

        # Create LLM for synthesis
        llm = ChatOpenAI(
            model=settings.OPENAI_MODEL,  # Use main model for synthesis
            temperature=0.7,  # Slightly creative for natural language
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_BASE_URL
        )

        # Invoke LLM for synthesis
        messages = [
            SystemMessage(content=synthesis_prompt),
            HumanMessage(content="Generate the comprehensive response now.")
        ]

        logger.info("Invoking LLM for response synthesis")
        response = await llm.ainvoke(messages)

        final_response = response.content
        logger.info(f"Final response generated ({len(final_response)} chars)")

        # Add citations ONLY if we have retrieved docs
        if retrieved_docs:
            final_response = _add_citations(final_response, retrieved_docs)
            logger.info(f"Added citations from {len(retrieved_docs)} documents")

        # Store final response in state
        return {
            "final_response": final_response,
            "execution_metadata": {
                **state.get("execution_metadata", {}),
                "synthesis_completed": True,
                "response_length": len(final_response),
                "sources_count": len(retrieved_docs)
            },
            # Add AI message to conversation history
            "messages": state["messages"] + [AIMessage(content=final_response)]
        }

    except Exception as e:
        logger.error(f"Supervisor synthesis error: {e}", exc_info=True)

        # Fallback: Create basic error response
        error_response = f"""I encountered an issue while processing your request.

**Error:** {str(e)}

Please try rephrasing your question or contact support if the issue persists."""

        return {
            "final_response": error_response,
            "error": f"Synthesis failed: {str(e)}",
            "execution_metadata": {
                **state.get("execution_metadata", {}),
                "synthesis_error": True
            }
        }


def _build_docs_summary(retrieved_docs: list) -> str:
    """
    Build summary of retrieved documentation

    Args:
        retrieved_docs: Documents from RAG

    Returns:
        Formatted documentation summary
    """
    if not retrieved_docs:
        return "No documentation retrieved"

    summary_parts = [f"Retrieved {len(retrieved_docs)} relevant documents:\n"]

    for i, doc in enumerate(retrieved_docs[:5], 1):  # Show top 5
        metadata = doc.get("metadata", {})
        content_preview = doc.get("content", "")[:300].strip()

        filename = metadata.get("filename", "Unknown")
        system = metadata.get("system", "")
        module = metadata.get("module", "")

        doc_info = f"**Document {i}: {filename}**"
        if system:
            doc_info += f" ({system}"
            if module:
                doc_info += f" / {module}"
            doc_info += ")"

        summary_parts.append(f"{doc_info}\n{content_preview}...\n")

    return "\n".join(summary_parts)


def _build_execution_summary(execution_plan: Dict[str, Any]) -> str:
    """
    Build execution plan summary

    Args:
        execution_plan: Execution plan from supervisor

    Returns:
        Formatted execution summary
    """
    if not execution_plan:
        return "No execution plan"

    tasks = execution_plan.get("tasks", [])
    completed_tasks = [t for t in tasks if t.get("status") == "completed"]
    failed_tasks = [t for t in tasks if t.get("status") == "failed"]

    summary = f"Executed {len(completed_tasks)}/{len(tasks)} tasks"

    if failed_tasks:
        summary += f" ({len(failed_tasks)} failed)"

    summary += ":\n\n"

    for task in completed_tasks:
        agent = task.get('assigned_agent', 'unknown')
        description = task.get('description', 'No description')
        summary += f"✅ **{agent}**: {description}\n"

    if failed_tasks:
        summary += "\n"
        for task in failed_tasks:
            agent = task.get('assigned_agent', 'unknown')
            description = task.get('description', 'No description')
            error = task.get('error', 'Unknown error')
            summary += f"❌ **{agent}**: {description} (Error: {error})\n"

    return summary


def _format_user_profile(user_profile: Any) -> str:
    """
    Format user profile for context

    Args:
        user_profile: User profile object

    Returns:
        Formatted profile string
    """
    if not user_profile:
        return "No profile information"

    profile_parts = []

    if hasattr(user_profile, 'company') and user_profile.company:
        profile_parts.append(f"Company: {user_profile.company}")

    if hasattr(user_profile, 'department') and user_profile.department:
        profile_parts.append(f"Department: {user_profile.department}")

    if hasattr(user_profile, 'role') and user_profile.role:
        profile_parts.append(f"Role: {user_profile.role}")

    if hasattr(user_profile, 'handled_clients') and user_profile.handled_clients:
        profile_parts.append(f"Handled Clients: {', '.join(user_profile.handled_clients)}")

    return ", ".join(profile_parts) if profile_parts else "No profile information"


def _add_citations(response: str, documents: list) -> str:
    """
    Add citation footnotes to response following the project's citation structure

    ONLY called when retrieved documents exist

    Args:
        response: Generated response text
        documents: Retrieved documents (guaranteed to be non-empty)

    Returns:
        Response with citation footnotes
    """
    # Add citations section with clean formatting (matching response_builder.py structure)
    citations = "\n\n---\n\n### Sources\n\n"

    seen_sources = set()
    citation_count = 0

    for doc in documents[:5]:  # Limit to top 5
        metadata = doc.get("metadata", {})
        filename = metadata.get("filename", "Unknown")

        if filename not in seen_sources:
            seen_sources.add(filename)
            citation_count += 1
            system = metadata.get("system", "")
            module = metadata.get("module", "")

            source_info = f"**{filename}**"
            if system:
                source_info += f" - {system}"
                if module:
                    source_info += f" / {module}"

            citations += f"{citation_count}. {source_info}\n"

    return response + citations
