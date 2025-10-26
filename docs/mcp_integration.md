# MCP Integration Patterns

## Model Context Protocol (MCP) Overview

MCP enables LLMs to interact with external tools and services through a standardized protocol. In Project Clover, MCP is used for:

- **GitHub**: Code search, file retrieval, repository navigation
- **Playwright**: Test generation and execution
- **Lark**: Message sending, Base queries (custom MCP)

## Basic MCP Client Setup

### Installation

```bash
pip install mcp
```

### Client Initialization

```python
from mcp import ClientSession
from mcp.client.stdio import stdio_client
import os

async def connect_to_mcp_server(server_config: dict):
    """Connect to an MCP server via stdio
    
    Args:
        server_config: Configuration with command, args, and env
    
    Returns:
        ClientSession context manager
    """
    return stdio_client(
        server_params={
            "command": server_config["command"],
            "args": server_config.get("args", []),
            "env": server_config.get("env", {})
        }
    )
```

## GitHub MCP Integration

### Configuration

```python
GITHUB_MCP_CONFIG = {
    "command": "npx",
    "args": [
        "-y",
        "@modelcontextprotocol/server-github",
        "--owner", "DirectBusinessTech",
        "--repo", "peoplenavex-backend"
    ],
    "env": {
        "GITHUB_TOKEN": os.getenv("GITHUB_TOKEN")
    }
}
```

### Available Tools

#### 1. github_search_code

```python
async def search_github_code(query: str, path: str | None = None) -> dict:
    """Search code in GitHub repository
    
    Args:
        query: Search query (function names, keywords, etc.)
        path: Optional path filter (e.g., "src/payroll")
    
    Returns:
        Search results with file paths and snippets
    """
    async with stdio_client(server_params=GITHUB_MCP_CONFIG) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            
            args = {"query": query}
            if path:
                args["path"] = path
            
            result = await session.call_tool("github_search_code", arguments=args)
            
            return {
                "items": result.get("items", []),
                "total_count": result.get("total_count", 0)
            }
```

#### 2. github_get_file_contents

```python
async def get_github_file(file_path: str, ref: str = "main") -> dict:
    """Get file contents from GitHub
    
    Args:
        file_path: Path to file in repository
        ref: Branch/tag/commit (default: "main")
    
    Returns:
        File content and metadata
    """
    async with stdio_client(server_params=GITHUB_MCP_CONFIG) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            
            result = await session.call_tool(
                "github_get_file_contents",
                arguments={"path": file_path, "ref": ref}
            )
            
            return {
                "content": result.get("content"),
                "encoding": result.get("encoding"),
                "size": result.get("size"),
                "sha": result.get("sha")
            }
```

#### 3. github_list_commits

```python
async def list_recent_commits(path: str | None = None, limit: int = 10) -> list:
    """List recent commits
    
    Args:
        path: Optional file/directory path filter
        limit: Number of commits to retrieve
    
    Returns:
        List of commit objects
    """
    async with stdio_client(server_params=GITHUB_MCP_CONFIG) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            
            args = {"per_page": limit}
            if path:
                args["path"] = path
            
            result = await session.call_tool("github_list_commits", arguments=args)
            
            return result.get("commits", [])
```

### Caching Strategy

```python
from functools import lru_cache
import hashlib

class GitHubMCPClient:
    """GitHub MCP client with caching"""
    
    def __init__(self):
        self._cache = {}
        self._cache_ttl = 300  # 5 minutes
    
    def _cache_key(self, tool: str, args: dict) -> str:
        """Generate cache key"""
        args_str = json.dumps(args, sort_keys=True)
        return f"{tool}:{hashlib.md5(args_str.encode()).hexdigest()}"
    
    async def search_code_cached(self, query: str, path: str | None = None) -> dict:
        """Search with caching"""
        cache_key = self._cache_key("search_code", {"query": query, "path": path})
        
        # Check cache
        if cache_key in self._cache:
            cached_result, cached_time = self._cache[cache_key]
            if time.time() - cached_time < self._cache_ttl:
                return cached_result
        
        # Fetch from MCP
        result = await search_github_code(query, path)
        
        # Cache result
        self._cache[cache_key] = (result, time.time())
        
        return result
```

## Playwright MCP Integration

### Configuration

```python
PLAYWRIGHT_MCP_CONFIG = {
    "command": "npx",
    "args": [
        "-y",
        "@modelcontextprotocol/server-playwright",
        "--browser", "chromium",
        "--headless"
    ]
}
```

### Available Tools

#### 1. playwright_generate

```python
async def generate_playwright_test(
    description: str,
    context: dict | None = None
) -> dict:
    """Generate Playwright test from description
    
    Args:
        description: Natural language test description
        context: Additional context (issue, docs, code)
    
    Returns:
        Generated test code
    """
    async with stdio_client(server_params=PLAYWRIGHT_MCP_CONFIG) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            
            args = {"description": description}
            if context:
                args["context"] = json.dumps(context)
            
            result = await session.call_tool("playwright_generate", arguments=args)
            
            return {
                "test_code": result.get("code"),
                "test_name": result.get("name"),
                "framework": "playwright"
            }
```

#### 2. playwright_run

```python
async def run_playwright_test(
    test_code: str,
    params: dict | None = None,
    stream_callback: callable | None = None
) -> dict:
    """Execute Playwright test
    
    Args:
        test_code: Test script to execute
        params: Test parameters (base_url, credentials, etc.)
        stream_callback: Optional callback for real-time updates
    
    Returns:
        Test results with artifacts
    """
    async with stdio_client(server_params=PLAYWRIGHT_MCP_CONFIG) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            
            args = {"test_code": test_code}
            if params:
                args["params"] = params
            
            # Execute with streaming if callback provided
            if stream_callback:
                async for event in session.call_tool_stream(
                    "playwright_run",
                    arguments=args
                ):
                    await stream_callback(event)
            
            result = await session.call_tool("playwright_run", arguments=args)
            
            return {
                "status": result.get("status"),  # "passed", "failed", "flaky"
                "duration": result.get("duration"),
                "steps": result.get("steps", []),
                "error": result.get("error"),
                "logs": result.get("logs"),
                "screenshots": result.get("screenshots", []),
                "video": result.get("video")
            }
```

### Streaming Test Execution

```python
async def run_test_with_progress(
    test_code: str,
    lark_chat_id: str
) -> dict:
    """Run test with real-time progress updates to Lark
    
    Args:
        test_code: Test script to execute
        lark_chat_id: Lark chat ID for progress updates
    
    Returns:
        Final test results
    """
    from services.lark_client import LarkMessageClient
    
    lark_client = LarkMessageClient()
    
    async def progress_callback(event: dict):
        """Handle progress events"""
        if event["type"] == "step_start":
            await lark_client.send_message(
                chat_id=lark_chat_id,
                content=f"🔄 {event['step_name']}...",
                streaming=True
            )
        elif event["type"] == "step_complete":
            await lark_client.send_message(
                chat_id=lark_chat_id,
                content=f"✅ {event['step_name']} completed",
                streaming=True
            )
        elif event["type"] == "step_failed":
            await lark_client.send_message(
                chat_id=lark_chat_id,
                content=f"❌ {event['step_name']} failed: {event['error']}",
                streaming=True
            )
    
    result = await run_playwright_test(
        test_code=test_code,
        stream_callback=progress_callback
    )
    
    return result
```

## Custom Lark MCP Server

### Server Implementation

```python
# lark_mcp_server.py
from mcp.server import Server
from mcp.server.stdio import stdio_server
from services.lark_client import LarkClient

server = Server("lark-mcp")

@server.tool()
async def send_lark_message(
    chat_id: str,
    content: str,
    message_type: str = "text"
) -> dict:
    """Send message to Lark chat
    
    Args:
        chat_id: Lark chat ID
        content: Message content
        message_type: "text", "interactive", "post"
    
    Returns:
        Message ID and status
    """
    lark_client = LarkClient()
    result = await lark_client.send_message(chat_id, content, message_type)
    
    return {
        "message_id": result["message_id"],
        "status": "sent"
    }

@server.tool()
async def fetch_lark_base_issue(issue_id: str, user_id: str) -> dict:
    """Fetch issue from Lark Base
    
    Args:
        issue_id: Issue ID (e.g., ISSUE-1234)
        user_id: User ID for access control
    
    Returns:
        Issue details
    """
    lark_client = LarkClient()
    issue = await lark_client.fetch_base_issue(issue_id, user_id)
    
    return issue

if __name__ == "__main__":
    import asyncio
    asyncio.run(stdio_server(server))
```

### Client Usage

```python
LARK_MCP_CONFIG = {
    "command": "python",
    "args": ["lark_mcp_server.py"],
    "env": {
        "LARK_APP_ID": os.getenv("LARK_APP_ID"),
        "LARK_APP_SECRET": os.getenv("LARK_APP_SECRET")
    }
}

async def send_lark_message_via_mcp(chat_id: str, content: str) -> dict:
    """Send Lark message via custom MCP server"""
    async with stdio_client(server_params=LARK_MCP_CONFIG) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            
            result = await session.call_tool(
                "send_lark_message",
                arguments={"chat_id": chat_id, "content": content}
            )
            
            return result
```

## Error Handling & Retries

### Connection Errors

```python
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type
)

class MCPConnectionError(Exception):
    pass

@retry(
    retry=retry_if_exception_type(MCPConnectionError),
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10)
)
async def call_mcp_tool_with_retry(
    server_config: dict,
    tool_name: str,
    arguments: dict
) -> dict:
    """Call MCP tool with automatic retry"""
    try:
        async with stdio_client(server_params=server_config) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.call_tool(tool_name, arguments=arguments)
                return result
    except Exception as e:
        logger.error(f"MCP call failed: {e}")
        raise MCPConnectionError(f"Failed to call {tool_name}") from e
```

### Timeout Handling

```python
import asyncio

async def call_mcp_with_timeout(
    server_config: dict,
    tool_name: str,
    arguments: dict,
    timeout: int = 30
) -> dict:
    """Call MCP tool with timeout"""
    try:
        return await asyncio.wait_for(
            call_mcp_tool_with_retry(server_config, tool_name, arguments),
            timeout=timeout
        )
    except asyncio.TimeoutError:
        logger.error(f"MCP call timed out after {timeout}s")
        raise MCPConnectionError(f"{tool_name} timed out")
```

## Best Practices

1. **Connection Pooling**: Reuse MCP connections when possible
2. **Caching**: Cache frequently accessed data (code files, issue details)
3. **Graceful Degradation**: Provide fallbacks when MCP unavailable
4. **Timeout Management**: Set appropriate timeouts for different operations
5. **Rate Limiting**: Respect API rate limits (GitHub: 5000/hour)
6. **Error Context**: Include relevant context in error messages
7. **Monitoring**: Track MCP call latencies and failures
8. **Testing**: Mock MCP servers for unit tests
9. **Security**: Sanitize user inputs before passing to MCP tools
10. **Streaming**: Use streaming for long-running operations (test execution)
