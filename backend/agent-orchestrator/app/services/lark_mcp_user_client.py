"""
Per-User Lark MCP Client Manager
Manages individual MCP client instances for each authenticated user
"""
import json
import logging
from typing import Any, Dict, List, Optional
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from datetime import datetime, timedelta
import asyncio

from app.config import settings
from app.database import get_db
from app.models import UserSession
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


class UserMCPClient:
    """
    Individual MCP client instance for a specific user
    Uses user's OAuth access token for authenticated API calls
    """

    def __init__(self, user_id: str, access_token: str, refresh_token: Optional[str] = None):
        """
        Initialize user-specific MCP client

        Args:
            user_id: Lark user ID
            access_token: User's OAuth access token
            refresh_token: User's OAuth refresh token (optional)
        """
        self.user_id = user_id
        self.access_token = access_token
        self.refresh_token = refresh_token
        self.session: Optional[ClientSession] = None
        self._connected = False
        self.last_used = datetime.utcnow()
        self._tools_cache: Optional[List[Dict[str, Any]]] = None

    async def connect(self):
        """Initialize MCP client connection with user authentication"""
        if self._connected:
            self.last_used = datetime.utcnow()
            return

        try:
            logger.info(f"Connecting user MCP client for {self.user_id}")

            # Configure MCP server parameters with user token
            server_params = StdioServerParameters(
                command="npx",
                args=[
                    "-y",
                    "@larksuiteoapi/lark-mcp",
                    "mcp",
                    "-a", settings.LARK_APP_ID,
                    "-s", settings.LARK_APP_SECRET,
                    "-d", settings.LARK_DOMAIN or "https://open.larksuite.com",
                    "-u", self.access_token,  # User access token
                    "--token-mode", "user_access_token",  # Force user token mode
                    "-t", "preset.default"  # Use default preset tools
                ],
                env=None
            )

            # Initialize stdio client
            self.stdio, self.write = await stdio_client(server_params)
            self.session = ClientSession(self.stdio[0], self.stdio[1])

            await self.session.initialize()

            self._connected = True
            self.last_used = datetime.utcnow()
            logger.info(f"User MCP client connected for {self.user_id}")

        except Exception as e:
            logger.error(f"Failed to connect user MCP client for {self.user_id}: {e}")
            raise RuntimeError(f"User MCP connection failed: {e}")

    async def disconnect(self):
        """Close MCP client connection"""
        if self.session and self._connected:
            try:
                await self.session.__aexit__(None, None, None)
                self._connected = False
                logger.info(f"User MCP client disconnected for {self.user_id}")
            except Exception as e:
                logger.error(f"Error disconnecting user MCP client: {e}")

    async def list_tools(self) -> List[Dict[str, Any]]:
        """
        List all available MCP tools for this user

        Returns:
            List of tool definitions
        """
        if not self._connected:
            await self.connect()

        # Return cached tools if available
        if self._tools_cache:
            self.last_used = datetime.utcnow()
            return self._tools_cache

        try:
            response = await self.session.list_tools()
            tools = response.tools if hasattr(response, 'tools') else []

            # Cache the tools list
            self._tools_cache = [
                {
                    "name": tool.name,
                    "description": tool.description,
                    "inputSchema": tool.inputSchema if hasattr(tool, 'inputSchema') else {}
                }
                for tool in tools
            ]

            self.last_used = datetime.utcnow()
            logger.info(f"Listed {len(self._tools_cache)} MCP tools for user {self.user_id}")
            return self._tools_cache

        except Exception as e:
            logger.error(f"Error listing MCP tools for user {self.user_id}: {e}")
            return []

    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Any:
        """
        Call an MCP tool with user authentication

        Args:
            tool_name: Name of the tool to call
            arguments: Tool arguments as dictionary

        Returns:
            Tool execution result
        """
        if not self._connected:
            await self.connect()

        try:
            logger.info(f"User {self.user_id} calling MCP tool: {tool_name}")
            result = await self.session.call_tool(tool_name, arguments=arguments)
            self.last_used = datetime.utcnow()
            logger.info(f"MCP tool '{tool_name}' executed successfully for user {self.user_id}")
            return result

        except Exception as e:
            logger.error(f"Error calling MCP tool '{tool_name}' for user {self.user_id}: {e}")
            raise

    def is_idle(self, max_idle_minutes: int = 30) -> bool:
        """
        Check if client has been idle for too long

        Args:
            max_idle_minutes: Maximum idle time in minutes

        Returns:
            True if client is idle
        """
        idle_time = datetime.utcnow() - self.last_used
        return idle_time > timedelta(minutes=max_idle_minutes)


class UserMCPClientManager:
    """
    Manages MCP client instances for multiple users
    Handles client lifecycle, caching, and cleanup
    """

    def __init__(self):
        """Initialize the client manager"""
        self.clients: Dict[str, UserMCPClient] = {}
        self._cleanup_task: Optional[asyncio.Task] = None
        self._started = False

    async def start(self):
        """Start the client manager and cleanup task"""
        if self._started:
            return

        logger.info("Starting User MCP Client Manager")

        # Start periodic cleanup task
        self._cleanup_task = asyncio.create_task(self._cleanup_idle_clients())
        self._started = True

        logger.info("User MCP Client Manager started")

    async def stop(self):
        """Stop the client manager and close all connections"""
        if not self._started:
            return

        logger.info("Stopping User MCP Client Manager")

        # Cancel cleanup task
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass

        # Disconnect all clients
        for user_id, client in list(self.clients.items()):
            await client.disconnect()
            del self.clients[user_id]

        self._started = False
        logger.info("User MCP Client Manager stopped")

    async def get_client(self, user_id: str) -> Optional[UserMCPClient]:
        """
        Get or create MCP client for a user

        Args:
            user_id: Lark user ID

        Returns:
            UserMCPClient instance or None if user not authenticated
        """
        # Check if client already exists
        if user_id in self.clients:
            client = self.clients[user_id]
            # Reconnect if disconnected
            if not client._connected:
                await client.connect()
            return client

        # Get user session from database
        db: Session = next(get_db())
        try:
            user_session = db.query(UserSession).filter(
                UserSession.user_id == user_id
            ).first()

            if not user_session:
                logger.warning(f"No user session found for {user_id}")
                return None

            # Check if token is expired
            if user_session.token_expires_at and user_session.token_expires_at < datetime.utcnow():
                logger.warning(f"Access token expired for user {user_id}")
                # TODO: Implement token refresh logic
                return None

            if not user_session.lark_access_token:
                logger.warning(f"No access token found for user {user_id}")
                return None

            # Create new client
            client = UserMCPClient(
                user_id=user_id,
                access_token=user_session.lark_access_token,
                refresh_token=user_session.lark_refresh_token
            )

            # Connect the client
            await client.connect()

            # Cache the client
            self.clients[user_id] = client

            logger.info(f"Created and cached MCP client for user {user_id}")
            return client

        except Exception as e:
            logger.error(f"Error getting MCP client for user {user_id}: {e}")
            return None
        finally:
            db.close()

    async def remove_client(self, user_id: str):
        """
        Remove and disconnect a user's MCP client

        Args:
            user_id: Lark user ID
        """
        if user_id in self.clients:
            client = self.clients[user_id]
            await client.disconnect()
            del self.clients[user_id]
            logger.info(f"Removed MCP client for user {user_id}")

    async def _cleanup_idle_clients(self):
        """
        Periodic task to cleanup idle client connections
        Runs every 10 minutes
        """
        while True:
            try:
                await asyncio.sleep(600)  # 10 minutes

                logger.info("Running idle client cleanup")

                idle_users = []
                for user_id, client in self.clients.items():
                    if client.is_idle(max_idle_minutes=30):
                        idle_users.append(user_id)

                for user_id in idle_users:
                    await self.remove_client(user_id)
                    logger.info(f"Cleaned up idle client for user {user_id}")

                if idle_users:
                    logger.info(f"Cleaned up {len(idle_users)} idle clients")

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error during client cleanup: {e}")


# Global user MCP client manager
user_mcp_manager = UserMCPClientManager()


async def get_user_mcp_client(user_id: str) -> Optional[UserMCPClient]:
    """
    Get MCP client for a user

    Args:
        user_id: Lark user ID

    Returns:
        UserMCPClient instance or None if not available
    """
    if not user_mcp_manager._started:
        await user_mcp_manager.start()

    return await user_mcp_manager.get_client(user_id)
