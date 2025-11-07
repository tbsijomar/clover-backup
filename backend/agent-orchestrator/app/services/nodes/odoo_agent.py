"""
Odoo 17 Specialized Agent
Searches Odoo 17 framework documentation via ingestion service
"""
import logging
from typing import Dict, Any, List

from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage

from app.config import settings
from app.services.agent_state import AgentState
from app.services.prompt_loader import get_prompt
from app.services.ingestion_client import ingestion_client

logger = logging.getLogger(__name__)

# Odoo 17 GitHub repository information
ODOO_REPO_OWNER = "odoo"
ODOO_REPO_NAME = "odoo"
ODOO_BRANCH = "17.0"
ODOO_DOCS_PATH = "doc"


async def odoo_agent_node(state: AgentState) -> Dict[str, Any]:
    """
    Odoo 17 Agent - Searches Odoo framework documentation

    This agent specializes in:
    - Odoo ORM (models, fields, recordsets)
    - Odoo views (XML, QWeb templates)
    - Odoo controllers and routes
    - Odoo security (access rights, record rules)
    - Framework architecture and design patterns

    Args:
        state: Current agent state

    Returns:
        Updated state with Odoo documentation findings
    """
    logger.info("=== Odoo 17 Agent Node ===")

    try:
        # Get user query
        user_message = state["messages"][-1].content if state["messages"] else ""
        current_task = state.get("current_task_id")

        logger.info(f"Odoo agent processing query: {user_message[:100]}...")
        if current_task:
            logger.info(f"Current task: {current_task}")

        # Extract Odoo-specific topics from query
        odoo_topics = await _extract_odoo_topics(user_message)

        logger.info(f"Detected Odoo topics: {odoo_topics}")

        # Search Odoo documentation
        search_results = await _search_odoo_docs(
            query=user_message,
            topics=odoo_topics
        )

        logger.info(f"Found {len(search_results)} Odoo documentation results")

        # Format results for agent output
        odoo_findings = {
            "topics": odoo_topics,
            "documentation": search_results,
            "repo_info": {
                "owner": ODOO_REPO_OWNER,
                "repo": ODOO_REPO_NAME,
                "branch": ODOO_BRANCH
            }
        }

        # Update agent outputs
        agent_outputs = state.get("agent_outputs", {})
        agent_outputs["odoo_agent"] = odoo_findings

        # Update delegation history
        delegation_history = state.get("delegation_history", [])
        delegation_history.append({
            "agent": "odoo_agent",
            "task_id": current_task,
            "topics": odoo_topics,
            "results_count": len(search_results)
        })

        return {
            "agent_outputs": agent_outputs,
            "delegation_history": delegation_history
        }

    except Exception as e:
        logger.error(f"Odoo agent error: {e}", exc_info=True)

        # Add error to agent outputs
        agent_outputs = state.get("agent_outputs", {})
        agent_outputs["odoo_agent"] = {
            "error": str(e),
            "topics": [],
            "documentation": []
        }

        return {
            "agent_outputs": agent_outputs,
            "error": f"Odoo agent failed: {str(e)}"
        }


async def _extract_odoo_topics(query: str) -> List[str]:
    """
    Extract Odoo-specific topics from query

    Args:
        query: User query

    Returns:
        List of Odoo topics
    """
    # Keyword mapping to Odoo topics
    topic_keywords = {
        "ORM": ["orm", "model", "recordset", "field", "record"],
        "Views": ["view", "qweb", "template", "xml", "form", "tree", "kanban"],
        "Controllers": ["controller", "route", "http", "request", "response"],
        "Security": ["access", "rights", "record rules", "ir.model.access", "security"],
        "API": ["rpc", "api", "xmlrpc", "jsonrpc"],
        "Modules": ["module", "inherit", "depends", "__manifest__"],
        "Workflows": ["workflow", "automation", "server action"],
        "Reports": ["report", "qweb report", "pdf"],
        "JavaScript": ["javascript", "js", "widget", "field widget"]
    }

    query_lower = query.lower()
    detected_topics = []

    for topic, keywords in topic_keywords.items():
        if any(keyword in query_lower for keyword in keywords):
            detected_topics.append(topic)

    # Default to ORM if no specific topic detected but query mentions odoo
    if not detected_topics and "odoo" in query_lower:
        detected_topics.append("General")

    return detected_topics if detected_topics else ["General"]


async def _search_odoo_docs(
    query: str,
    topics: List[str]
) -> List[Dict[str, Any]]:
    """
    Search Odoo 17 documentation via ingestion service

    Args:
        query: Search query
        topics: Odoo topics to focus on

    Returns:
        List of documentation results
    """
    logger.info(f"Searching Odoo docs for topics: {topics}")

    try:
        # Enhance query with topic context
        enhanced_query = f"{query}. Odoo 17 topics: {', '.join(topics)}"
        
        # Use the existing ingestion_client with filters for Odoo documentation
        filters = {
            "source": "odoo_17"  # Filter for Odoo 17 documentation
        }
        
        # Query the ingestion service using the client
        query_results = await ingestion_client.query_documents(
            query=enhanced_query,
            top_k=5,
            filters=filters
        )
        
        # Transform ingestion service results to odoo_agent format
        results = []
        for item in query_results:
            results.append({
                "file": item.get("metadata", {}).get("file_path", "Unknown"),
                "snippet": item.get("text", "")[:200],  # First 200 chars
                "url": item.get("metadata", {}).get("source_url", 
                    f"https://github.com/{ODOO_REPO_OWNER}/{ODOO_REPO_NAME}/blob/{ODOO_BRANCH}"),
                "description": item.get("metadata", {}).get("description", "Odoo Documentation"),
                "score": item.get("score", 0.0),
                "full_text": item.get("text", "")
            })
        
        logger.info(f"Retrieved {len(results)} Odoo docs from ingestion service")
        return results
            
    except Exception as e:
        logger.error(f"Error querying ingestion service for Odoo docs: {e}", exc_info=True)
        
        # Fallback to placeholder results
        logger.warning("Falling back to placeholder Odoo documentation")
        return _get_placeholder_odoo_docs(topics)


def _get_placeholder_odoo_docs(topics: List[str]) -> List[Dict[str, Any]]:
    """
    Fallback placeholder results when ingestion service is unavailable
    
    Args:
        topics: Odoo topics
        
    Returns:
        List of placeholder documentation
    """
    results = []

    topic_examples = {
        "ORM": {
            "file": "odoo/models.py",
            "snippet": "class Model(metaclass=MetaModel):\n    Base class for Odoo models",
            "url": f"https://github.com/{ODOO_REPO_OWNER}/{ODOO_REPO_NAME}/blob/{ODOO_BRANCH}/odoo/models.py",
            "description": "Core ORM Model class definition",
            "score": 0.5,
            "full_text": "Placeholder - Ingestion service unavailable"
        },
        "Views": {
            "file": "doc/developer/reference/backend/views.rst",
            "snippet": "Views define how records are displayed in the web client",
            "url": f"https://github.com/{ODOO_REPO_OWNER}/{ODOO_REPO_NAME}/blob/{ODOO_BRANCH}/doc/developer/reference/backend/views.rst",
            "description": "Complete views documentation",
            "score": 0.5,
            "full_text": "Placeholder - Ingestion service unavailable"
        },
        "Controllers": {
            "file": "odoo/http.py",
            "snippet": "class Controller:\n    Base controller class for HTTP routes",
            "url": f"https://github.com/{ODOO_REPO_OWNER}/{ODOO_REPO_NAME}/blob/{ODOO_BRANCH}/odoo/http.py",
            "description": "HTTP controller framework",
            "score": 0.5,
            "full_text": "Placeholder - Ingestion service unavailable"
        },
        "Security": {
            "file": "doc/developer/reference/backend/security.rst",
            "snippet": "Access rights and record rules documentation",
            "url": f"https://github.com/{ODOO_REPO_OWNER}/{ODOO_REPO_NAME}/blob/{ODOO_BRANCH}/doc/developer/reference/backend/security.rst",
            "description": "Security model documentation",
            "score": 0.5,
            "full_text": "Placeholder - Ingestion service unavailable"
        }
    }

    # Add relevant results based on detected topics
    for topic in topics:
        if topic in topic_examples:
            results.append(topic_examples[topic])

    # If no specific results, add general documentation link
    if not results:
        results.append({
            "file": "doc/README.md",
            "snippet": "Odoo 17 Developer Documentation",
            "url": f"https://github.com/{ODOO_REPO_OWNER}/{ODOO_REPO_NAME}/tree/{ODOO_BRANCH}/doc",
            "description": "Main documentation index",
            "score": 0.5,
            "full_text": "Placeholder - Ingestion service unavailable"
        })

    return results


async def _integrate_github_mcp_search(
    query: str,
    topics: List[str]
) -> List[Dict[str, Any]]:
    """
    Integrate with GitHub MCP for actual code search
    (To be implemented when GitHub MCP is fully integrated)

    Args:
        query: Search query
        topics: Topics to search for

    Returns:
        Search results from GitHub MCP
    """
    # TODO: Implement actual GitHub MCP integration
    # This would use the MCP client to search the Odoo repository
    #
    # Example:
    # from app.services.mcp_client import get_github_mcp_client
    # github_mcp = await get_github_mcp_client()
    # results = await github_mcp.search_code(
    #     repo=f"{ODOO_REPO_OWNER}/{ODOO_REPO_NAME}",
    #     query=query,
    #     path=ODOO_DOCS_PATH
    # )
    # return results

    return []


def format_odoo_response(odoo_findings: Dict[str, Any]) -> str:
    """
    Format Odoo agent findings for display

    Args:
        odoo_findings: Odoo documentation findings

    Returns:
        Formatted response string
    """
    if not odoo_findings or "error" in odoo_findings:
        return "Unable to retrieve Odoo documentation at this time."

    topics = odoo_findings.get("topics", [])
    docs = odoo_findings.get("documentation", [])

    if not docs:
        return "No Odoo documentation found for this query."

    # Build formatted response
    response_parts = [
        f"**Odoo 17 Framework Documentation** (Topics: {', '.join(topics)})\n"
    ]

    for idx, doc in enumerate(docs, 1):
        response_parts.append(
            f"\n**{idx}. {doc.get('description', 'Documentation')}**"
        )
        response_parts.append(f"File: `{doc.get('file', 'N/A')}`")

        if doc.get("snippet"):
            response_parts.append(f"```python\n{doc['snippet']}\n```")

        if doc.get("url"):
            response_parts.append(f"[View on GitHub]({doc['url']})")

    response_parts.append(
        f"\n\nRepository: {ODOO_REPO_OWNER}/{ODOO_REPO_NAME} (branch: {ODOO_BRANCH})"
    )

    return "\n".join(response_parts)
