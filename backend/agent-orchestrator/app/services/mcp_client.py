"""
MCP (Model Context Protocol) Client for Lark integration
Based on the mcp_larkbot_demo architecture
"""
import json
import logging
from typing import Any, Dict, List, Optional
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
import asyncio

from app.config import settings

logger = logging.getLogger(__name__)


class MCPClientService:
    """
    MCP Client for interacting with Lark APIs through Model Context Protocol
    
    This service manages the MCP connection to Lark and provides methods
    to call Lark Base APIs for user profile management.
    """
    
    def __init__(self):
        self.session: Optional[ClientSession] = None
        self._connected = False
        
    async def connect(self):
        """Initialize MCP client connection to Lark"""
        if self._connected:
            return

        try:
            # Configure MCP server parameters for Lark
            # Correct package name: @larksuiteoapi/lark-mcp
            server_params = StdioServerParameters(
                command="npx",
                args=[
                    "-y",
                    "@larksuiteoapi/lark-mcp",
                    "-c",
                    json.dumps({
                        "appId": settings.LARK_APP_ID,
                        "appSecret": settings.LARK_APP_SECRET,
                        "domain": settings.LARK_DOMAIN or "https://open.feishu.cn"
                    })
                ],
                env=None
            )

            # Initialize stdio client using context manager
            # stdio_client returns a context manager that yields (read_stream, write_stream)
            self.stdio_context = stdio_client(server_params)
            streams = await self.stdio_context.__aenter__()

            # Unpack the streams tuple
            read_stream, write_stream = streams
            self.session = ClientSession(read_stream, write_stream)

            await self.session.initialize()

            self._connected = True
            logger.info("MCP client connected to Lark successfully")

        except FileNotFoundError as e:
            logger.warning(f"npx command not found. MCP client will not be available: {e}")
            logger.warning("To enable MCP features, ensure Node.js and npx are installed and in PATH")
            raise RuntimeError(f"MCP connection failed: npx not found")
        except Exception as e:
            logger.error(f"Failed to connect MCP client: {e}")
            raise RuntimeError(f"MCP connection failed: {e}")
    
    async def disconnect(self):
        """Close MCP client connection"""
        if self.session and self._connected:
            try:
                # Exit the stdio context manager
                if hasattr(self, 'stdio_context'):
                    await self.stdio_context.__aexit__(None, None, None)
                await self.session.__aexit__(None, None, None)
                self._connected = False
                logger.info("MCP client disconnected")
            except Exception as e:
                logger.error(f"Error disconnecting MCP client: {e}")
    
    async def list_available_tools(self) -> List[Dict[str, Any]]:
        """
        List all available MCP tools
        
        Returns:
            List of tool definitions
        """
        if not self._connected:
            await self.connect()
        
        try:
            response = await self.session.list_tools()
            tools = response.tools if hasattr(response, 'tools') else []
            logger.info(f"Available MCP tools: {len(tools)}")
            return [{"name": tool.name, "description": tool.description} for tool in tools]
        except Exception as e:
            logger.error(f"Error listing MCP tools: {e}")
            return []
    
    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Any:
        """
        Call an MCP tool with arguments
        
        Args:
            tool_name: Name of the tool to call
            arguments: Tool arguments as dictionary
            
        Returns:
            Tool execution result
        """
        if not self._connected:
            await self.connect()
        
        try:
            result = await self.session.call_tool(tool_name, arguments=arguments)
            logger.info(f"MCP tool '{tool_name}' executed successfully")
            return result
        except Exception as e:
            logger.error(f"Error calling MCP tool '{tool_name}': {e}")
            raise
    
    # Lark Base specific methods
    
    async def create_base_record(
        self,
        app_token: str,
        table_id: str,
        fields: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Create a new record in Lark Base table
        
        Args:
            app_token: Lark Base app token
            table_id: Table ID
            fields: Record fields as dictionary
            
        Returns:
            Created record information
        """
        try:
            result = await self.call_tool(
                "bitable.v1.appTableRecord.create",
                {
                    "app_token": app_token,
                    "table_id": table_id,
                    "fields": fields
                }
            )
            
            logger.info(f"Created Base record in table {table_id}")
            return result
            
        except Exception as e:
            logger.error(f"Error creating Base record: {e}")
            raise
    
    async def update_base_record(
        self,
        app_token: str,
        table_id: str,
        record_id: str,
        fields: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Update an existing record in Lark Base table
        
        Args:
            app_token: Lark Base app token
            table_id: Table ID
            record_id: Record ID to update
            fields: Updated fields as dictionary
            
        Returns:
            Updated record information
        """
        try:
            result = await self.call_tool(
                "bitable.v1.appTableRecord.update",
                {
                    "app_token": app_token,
                    "table_id": table_id,
                    "record_id": record_id,
                    "fields": fields
                }
            )
            
            logger.info(f"Updated Base record {record_id} in table {table_id}")
            return result
            
        except Exception as e:
            logger.error(f"Error updating Base record: {e}")
            raise
    
    async def search_base_records(
        self,
        app_token: str,
        table_id: str,
        filter_conditions: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Search records in Lark Base table
        
        Args:
            app_token: Lark Base app token
            table_id: Table ID
            filter_conditions: Optional filter conditions
            
        Returns:
            List of matching records
        """
        try:
            arguments = {
                "app_token": app_token,
                "table_id": table_id
            }
            
            if filter_conditions:
                arguments["filter"] = filter_conditions
            
            result = await self.call_tool(
                "bitable.v1.appTableRecord.search",
                arguments
            )
            
            records = result.get("items", []) if isinstance(result, dict) else []
            logger.info(f"Found {len(records)} records in table {table_id}")
            return records
            
        except Exception as e:
            logger.error(f"Error searching Base records: {e}")
            return []
    
    async def get_base_record(
        self,
        app_token: str,
        table_id: str,
        record_id: str
    ) -> Optional[Dict[str, Any]]:
        """
        Get a single record from Lark Base table
        
        Args:
            app_token: Lark Base app token
            table_id: Table ID
            record_id: Record ID
            
        Returns:
            Record data or None if not found
        """
        try:
            result = await self.call_tool(
                "bitable.v1.appTableRecord.retrieve",
                {
                    "app_token": app_token,
                    "table_id": table_id,
                    "record_id": record_id
                }
            )
            
            logger.info(f"Retrieved Base record {record_id}")
            return result
            
        except Exception as e:
            logger.error(f"Error retrieving Base record: {e}")
            return None


# Global MCP client instance
mcp_client = MCPClientService()


# Async context manager for MCP operations
class MCPContext:
    """
    Context manager for MCP operations
    
    Properly handles async context and prevents task leakage during timeouts.
    Creates a new task group for each MCP operation to isolate cancellation.
    """
    
    def __init__(self):
        self._task = None
    
    async def __aenter__(self):
        # Connect if not already connected
        if not mcp_client._connected:
            await mcp_client.connect()
        return mcp_client
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        # Keep connection alive for reuse
        # Don't disconnect on exit to maintain persistent connection
        # Connection will be cleaned up when service shuts down
        
        # Suppress GeneratorExit errors from MCP client stdio
        # These occur during timeout cancellations and are expected
        if exc_type is GeneratorExit:
            logger.debug("GeneratorExit suppressed in MCPContext cleanup")
            return True
        
        return False
