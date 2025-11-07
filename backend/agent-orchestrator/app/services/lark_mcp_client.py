"""
Lark MCP Client Service
Wrapper for @larksuiteoapi/lark-mcp integration
"""
import logging
import json
import asyncio
from typing import Optional, Dict, Any, List
from datetime import datetime

from app.config import settings

logger = logging.getLogger(__name__)


class LarkMCPClient:
    """
    Client for Lark MCP operations
    Provides high-level interface for Lark capabilities via MCP
    """

    def __init__(self):
        """Initialize Lark MCP client"""
        self.app_id = settings.LARK_APP_ID
        self.app_secret = settings.LARK_APP_SECRET
        self.domain = settings.LARK_DOMAIN
        self.base_app_token = settings.LARK_BASE_APP_TOKEN
        self._initialized = False

    async def initialize(self):
        """Initialize MCP connection"""
        if self._initialized:
            return

        logger.info("Initializing Lark MCP client")
        # MCP initialization will be handled by npx command
        # For now, just mark as initialized
        self._initialized = True
        logger.info("Lark MCP client initialized successfully")

    async def close(self):
        """Close MCP connection"""
        logger.info("Closing Lark MCP client")
        self._initialized = False

    # ========== Message Operations ==========

    async def send_text_message(
        self,
        chat_id: str,
        text: str,
        message_type: str = "text"
    ) -> Dict[str, Any]:
        """
        Send text message to Lark chat

        Args:
            chat_id: Lark chat ID
            text: Message text content
            message_type: Type of message ("text", "post", etc.)

        Returns:
            Message send result
        """
        try:
            logger.info(f"Sending message to chat {chat_id}")

            # This will be replaced with actual MCP call
            # For now, use existing Lark client
            from app.services.lark_client import send_message

            result = await send_message(
                chat_id=chat_id,
                content=text,
                msg_type=message_type
            )

            return {
                "success": True,
                "message_id": result.get("message_id"),
                "timestamp": datetime.utcnow().isoformat()
            }

        except Exception as e:
            logger.error(f"Failed to send message: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }

    async def send_card_message(
        self,
        chat_id: str,
        card_content: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Send interactive card message

        Args:
            chat_id: Lark chat ID
            card_content: Card JSON content

        Returns:
            Message send result
        """
        try:
            logger.info(f"Sending card message to chat {chat_id}")

            from app.services.lark_client import send_message

            result = await send_message(
                chat_id=chat_id,
                content=json.dumps(card_content),
                msg_type="interactive"
            )

            return {
                "success": True,
                "message_id": result.get("message_id"),
                "timestamp": datetime.utcnow().isoformat()
            }

        except Exception as e:
            logger.error(f"Failed to send card message: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }

    # ========== Lark Base Operations ==========

    async def query_base_records(
        self,
        table_id: str,
        filter_condition: Optional[str] = None,
        fields: Optional[List[str]] = None,
        page_size: int = 100
    ) -> Dict[str, Any]:
        """
        Query records from Lark Base table

        Args:
            table_id: Table ID in Lark Base
            filter_condition: Filter formula
            fields: Fields to retrieve
            page_size: Number of records per page

        Returns:
            Query results with records
        """
        try:
            logger.info(f"Querying Lark Base table {table_id}")

            from app.services.lark_base_service import query_base_table

            results = await query_base_table(
                app_token=self.base_app_token,
                table_id=table_id,
                filter_formula=filter_condition,
                field_names=fields,
                page_size=page_size
            )

            return {
                "success": True,
                "records": results.get("items", []),
                "total": results.get("total", 0),
                "has_more": results.get("has_more", False)
            }

        except Exception as e:
            logger.error(f"Failed to query base records: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e),
                "records": []
            }

    async def create_base_record(
        self,
        table_id: str,
        fields: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Create new record in Lark Base table

        Args:
            table_id: Table ID
            fields: Field values for new record

        Returns:
            Created record result
        """
        try:
            logger.info(f"Creating record in Lark Base table {table_id}")

            from app.services.lark_base_service import create_base_record

            result = await create_base_record(
                app_token=self.base_app_token,
                table_id=table_id,
                fields=fields
            )

            return {
                "success": True,
                "record_id": result.get("record_id"),
                "fields": result.get("fields", {})
            }

        except Exception as e:
            logger.error(f"Failed to create base record: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }

    async def update_base_record(
        self,
        table_id: str,
        record_id: str,
        fields: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Update existing record in Lark Base

        Args:
            table_id: Table ID
            record_id: Record ID to update
            fields: Fields to update

        Returns:
            Update result
        """
        try:
            logger.info(f"Updating record {record_id} in table {table_id}")

            from app.services.lark_base_service import update_base_record

            result = await update_base_record(
                app_token=self.base_app_token,
                table_id=table_id,
                record_id=record_id,
                fields=fields
            )

            return {
                "success": True,
                "record_id": result.get("record_id"),
                "fields": result.get("fields", {})
            }

        except Exception as e:
            logger.error(f"Failed to update base record: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }

    # ========== Task Management Operations ==========

    async def create_task(
        self,
        summary: str,
        description: Optional[str] = None,
        assignee_id: Optional[str] = None,
        due_date: Optional[str] = None,
        collaborators: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Create task in Lark Tasks

        Args:
            summary: Task title
            description: Task description
            assignee_id: User ID to assign task to
            due_date: Due date (ISO format)
            collaborators: List of collaborator user IDs

        Returns:
            Created task result
        """
        try:
            logger.info(f"Creating Lark task: {summary}")

            # This would use Lark MCP task creation
            # For now, return a placeholder
            task_data = {
                "task_id": f"task_{datetime.utcnow().timestamp()}",
                "summary": summary,
                "description": description,
                "assignee_id": assignee_id,
                "due_date": due_date,
                "collaborators": collaborators or [],
                "status": "pending",
                "created_at": datetime.utcnow().isoformat()
            }

            return {
                "success": True,
                "task": task_data
            }

        except Exception as e:
            logger.error(f"Failed to create task: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }

    async def create_task_list(
        self,
        user_id: str,
        tasks: List[Dict[str, Any]],
        context: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create multiple tasks for user guidance

        Args:
            user_id: User ID to assign tasks to
            tasks: List of task specifications
            context: Context for task creation

        Returns:
            Created tasks result
        """
        try:
            logger.info(f"Creating task list for user {user_id}: {len(tasks)} tasks")

            created_tasks = []
            for task_spec in tasks:
                task_result = await self.create_task(
                    summary=task_spec.get("summary", ""),
                    description=task_spec.get("description"),
                    assignee_id=user_id,
                    due_date=task_spec.get("due_date"),
                    collaborators=task_spec.get("collaborators")
                )

                if task_result.get("success"):
                    created_tasks.append(task_result["task"])

            return {
                "success": True,
                "tasks": created_tasks,
                "count": len(created_tasks),
                "context": context
            }

        except Exception as e:
            logger.error(f"Failed to create task list: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e),
                "tasks": []
            }

    # ========== Document Operations ==========

    async def get_document_content(
        self,
        doc_token: str,
        doc_type: str = "docx"
    ) -> Dict[str, Any]:
        """
        Get document content from Lark Docs

        Args:
            doc_token: Document token
            doc_type: Document type (docx, sheet, bitable, wiki)

        Returns:
            Document content
        """
        try:
            logger.info(f"Fetching document content: {doc_token}")

            # Placeholder for Lark MCP document retrieval
            return {
                "success": True,
                "doc_token": doc_token,
                "doc_type": doc_type,
                "content": "Document content would be retrieved here",
                "metadata": {
                    "title": "Document Title",
                    "owner": "user_id",
                    "created_at": datetime.utcnow().isoformat()
                }
            }

        except Exception as e:
            logger.error(f"Failed to get document content: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }

    async def create_document(
        self,
        title: str,
        content: str,
        folder_token: Optional[str] = None,
        doc_type: str = "docx"
    ) -> Dict[str, Any]:
        """
        Create new document in Lark Docs

        Args:
            title: Document title
            content: Document content
            folder_token: Parent folder token
            doc_type: Document type

        Returns:
            Created document result
        """
        try:
            logger.info(f"Creating document: {title}")

            # Placeholder for Lark MCP document creation
            return {
                "success": True,
                "doc_token": f"doc_{datetime.utcnow().timestamp()}",
                "title": title,
                "url": f"https://example.larksuite.com/docx/xxx",
                "created_at": datetime.utcnow().isoformat()
            }

        except Exception as e:
            logger.error(f"Failed to create document: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }

    # ========== User Operations ==========

    async def get_user_info(
        self,
        user_id: str
    ) -> Dict[str, Any]:
        """
        Get user information

        Args:
            user_id: Lark user ID

        Returns:
            User information
        """
        try:
            logger.info(f"Fetching user info for {user_id}")

            from app.services.lark_client import get_user_info

            user_info = await get_user_info(user_id)

            return {
                "success": True,
                "user": user_info
            }

        except Exception as e:
            logger.error(f"Failed to get user info: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }

    # ========== Calendar Operations ==========

    async def create_calendar_event(
        self,
        summary: str,
        start_time: str,
        end_time: str,
        attendees: Optional[List[str]] = None,
        description: Optional[str] = None,
        location: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create calendar event

        Args:
            summary: Event title
            start_time: Start time (ISO format)
            end_time: End time (ISO format)
            attendees: List of attendee user IDs
            description: Event description
            location: Event location

        Returns:
            Created event result
        """
        try:
            logger.info(f"Creating calendar event: {summary}")

            # Placeholder for Lark MCP calendar creation
            return {
                "success": True,
                "event_id": f"event_{datetime.utcnow().timestamp()}",
                "summary": summary,
                "start_time": start_time,
                "end_time": end_time,
                "attendees": attendees or [],
                "meeting_url": "https://vc.larksuite.com/j/xxx"
            }

        except Exception as e:
            logger.error(f"Failed to create calendar event: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }


# Global instance
_lark_mcp_client: Optional[LarkMCPClient] = None


async def get_lark_mcp_client() -> LarkMCPClient:
    """Get or create Lark MCP client instance"""
    global _lark_mcp_client

    if _lark_mcp_client is None:
        _lark_mcp_client = LarkMCPClient()
        await _lark_mcp_client.initialize()

    return _lark_mcp_client


async def close_lark_mcp_client():
    """Close global Lark MCP client"""
    global _lark_mcp_client

    if _lark_mcp_client is not None:
        await _lark_mcp_client.close()
        _lark_mcp_client = None
