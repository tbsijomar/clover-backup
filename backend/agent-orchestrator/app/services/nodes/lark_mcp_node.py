"""
Lark MCP Node
Handles user-specific Lark operations via MCP (documents, files, Bitable, etc.)
"""
import logging
import json
from typing import Dict, Any, List, Optional
from langchain_core.messages import AIMessage

from app.services.agent_state import AgentState
from app.services.lark_mcp_user_client import get_user_mcp_client

logger = logging.getLogger(__name__)


async def lark_mcp_node(state: AgentState) -> Dict[str, Any]:
    """
    Execute Lark MCP operations using user's authenticated client

    This node:
    1. Gets the user's MCP client
    2. Analyzes the user's request to determine which Lark operation to perform
    3. Calls the appropriate MCP tool with user authentication
    4. Returns the results to be included in the response

    Supported operations:
    - Get/search documents (docx, wiki)
    - Query Bitable (Base) tables
    - Create/update Bitable records
    - Get user information
    - List/create tasks

    Args:
        state: Current agent state

    Returns:
        Updated state with MCP results
    """
    logger.info("Executing Lark MCP node")

    user_id = state.get("user_id")
    messages = state.get("messages", [])
    lark_operation = state.get("lark_operation", {})

    if not user_id:
        logger.error("No user_id in state")
        return {
            "lark_mcp_results": {
                "success": False,
                "error": "User ID not found"
            }
        }

    # Get the last user message
    last_message = messages[-1] if messages else None
    if not last_message:
        logger.error("No messages in state")
        return {
            "lark_mcp_results": {
                "success": False,
                "error": "No message to process"
            }
        }

    user_query = last_message.content if hasattr(last_message, 'content') else str(last_message)

    try:
        # Get user's MCP client
        mcp_client = await get_user_mcp_client(user_id)

        if not mcp_client:
            logger.warning(f"No MCP client available for user {user_id}")
            return {
                "lark_mcp_results": {
                    "success": False,
                    "error": "User not authenticated for Lark MCP access. Please complete OAuth authorization first."
                }
            }

        # Determine which operation to perform based on the request
        operation_type = lark_operation.get("type") if lark_operation else None

        if not operation_type:
            # Parse the operation from the user query
            operation_type = _parse_operation_type(user_query)

        logger.info(f"Performing Lark MCP operation: {operation_type}")

        # Execute the appropriate operation
        if operation_type == "get_document":
            result = await _get_document(mcp_client, lark_operation, user_query)
        elif operation_type == "search_documents":
            result = await _search_documents(mcp_client, lark_operation, user_query)
        elif operation_type == "query_bitable":
            result = await _query_bitable(mcp_client, lark_operation, user_query)
        elif operation_type == "create_bitable_record":
            result = await _create_bitable_record(mcp_client, lark_operation)
        elif operation_type == "list_chats":
            result = await _list_chats(mcp_client)
        else:
            # Default: list available tools
            result = await _list_available_tools(mcp_client)

        logger.info(f"Lark MCP operation completed: {operation_type}")

        return {
            "lark_mcp_results": result,
            "messages": messages + [
                AIMessage(content=f"Retrieved Lark data via MCP: {operation_type}")
            ]
        }

    except Exception as e:
        logger.error(f"Error in Lark MCP node: {e}", exc_info=True)
        return {
            "lark_mcp_results": {
                "success": False,
                "error": str(e)
            }
        }


def _parse_operation_type(query: str) -> str:
    """
    Parse the operation type from user query

    Args:
        query: User query text

    Returns:
        Operation type string
    """
    query_lower = query.lower()

    # Document operations
    if any(word in query_lower for word in ["document", "doc", "docx", "wiki"]):
        if any(word in query_lower for word in ["search", "find", "look for"]):
            return "search_documents"
        else:
            return "get_document"

    # Bitable operations
    if any(word in query_lower for word in ["bitable", "base", "table"]):
        if any(word in query_lower for word in ["create", "add", "insert"]):
            return "create_bitable_record"
        else:
            return "query_bitable"

    # Chat operations
    if any(word in query_lower for word in ["chat", "conversation", "group"]):
        return "list_chats"

    # Default: list tools
    return "list_tools"


async def _get_document(
    client,
    operation: Dict[str, Any],
    query: str
) -> Dict[str, Any]:
    """
    Get document content from Lark Docs

    Args:
        client: User MCP client
        operation: Operation parameters
        query: User query

    Returns:
        Document content result
    """
    try:
        doc_token = operation.get("doc_token")

        if not doc_token:
            logger.warning("No document token provided")
            return {
                "success": False,
                "error": "Please provide a document token or URL"
            }

        # Call MCP tool to get document content
        result = await client.call_tool(
            "docx.v1.document.rawContent",
            {
                "document_id": doc_token
            }
        )

        return {
            "success": True,
            "operation": "get_document",
            "doc_token": doc_token,
            "content": result
        }

    except Exception as e:
        logger.error(f"Error getting document: {e}")
        return {
            "success": False,
            "error": str(e)
        }


async def _search_documents(
    client,
    operation: Dict[str, Any],
    query: str
) -> Dict[str, Any]:
    """
    Search documents in Lark

    Args:
        client: User MCP client
        operation: Operation parameters
        query: User query

    Returns:
        Search results
    """
    try:
        search_query = operation.get("search_query", query)

        # Call MCP tool to search documents
        result = await client.call_tool(
            "docx.builtin.search",
            {
                "search_key": search_query
            }
        )

        return {
            "success": True,
            "operation": "search_documents",
            "query": search_query,
            "results": result
        }

    except Exception as e:
        logger.error(f"Error searching documents: {e}")
        return {
            "success": False,
            "error": str(e)
        }


async def _query_bitable(
    client,
    operation: Dict[str, Any],
    query: str
) -> Dict[str, Any]:
    """
    Query Bitable (Base) table

    Args:
        client: User MCP client
        operation: Operation parameters
        query: User query

    Returns:
        Query results
    """
    try:
        app_token = operation.get("app_token")
        table_id = operation.get("table_id")

        if not app_token or not table_id:
            logger.warning("Missing app_token or table_id for Bitable query")
            return {
                "success": False,
                "error": "Please provide both app_token and table_id"
            }

        # Call MCP tool to search Bitable records
        result = await client.call_tool(
            "bitable.v1.appTableRecord.search",
            {
                "app_token": app_token,
                "table_id": table_id
            }
        )

        return {
            "success": True,
            "operation": "query_bitable",
            "app_token": app_token,
            "table_id": table_id,
            "records": result
        }

    except Exception as e:
        logger.error(f"Error querying Bitable: {e}")
        return {
            "success": False,
            "error": str(e)
        }


async def _create_bitable_record(
    client,
    operation: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Create new record in Bitable

    Args:
        client: User MCP client
        operation: Operation parameters with fields

    Returns:
        Created record result
    """
    try:
        app_token = operation.get("app_token")
        table_id = operation.get("table_id")
        fields = operation.get("fields", {})

        if not app_token or not table_id or not fields:
            logger.warning("Missing parameters for Bitable record creation")
            return {
                "success": False,
                "error": "Please provide app_token, table_id, and fields"
            }

        # Call MCP tool to create record
        result = await client.call_tool(
            "bitable.v1.appTableRecord.create",
            {
                "app_token": app_token,
                "table_id": table_id,
                "fields": fields
            }
        )

        return {
            "success": True,
            "operation": "create_bitable_record",
            "app_token": app_token,
            "table_id": table_id,
            "record": result
        }

    except Exception as e:
        logger.error(f"Error creating Bitable record: {e}")
        return {
            "success": False,
            "error": str(e)
        }


async def _list_chats(client) -> Dict[str, Any]:
    """
    List user's chats

    Args:
        client: User MCP client

    Returns:
        Chat list result
    """
    try:
        # Call MCP tool to list chats
        result = await client.call_tool(
            "im.v1.chat.list",
            {}
        )

        return {
            "success": True,
            "operation": "list_chats",
            "chats": result
        }

    except Exception as e:
        logger.error(f"Error listing chats: {e}")
        return {
            "success": False,
            "error": str(e)
        }


async def _list_available_tools(client) -> Dict[str, Any]:
    """
    List all available MCP tools for the user

    Args:
        client: User MCP client

    Returns:
        Tools list result
    """
    try:
        tools = await client.list_tools()

        return {
            "success": True,
            "operation": "list_tools",
            "tools": tools,
            "count": len(tools)
        }

    except Exception as e:
        logger.error(f"Error listing tools: {e}")
        return {
            "success": False,
            "error": str(e)
        }
