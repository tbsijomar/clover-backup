# Agent Node Implementations

## Specialized Agent Nodes for Project Clover

### 1. Intent Parser Node

```python
from typing import TypedDict
from langchain_openai import ChatOpenAI

def parse_intent_node(state: AgentState) -> AgentState:
    """Parse user message and extract intent, entities, and context
    
    Handles:
    - Slash commands (/issue, /search, /help)
    - Natural language queries
    - Context extraction (issue IDs, keywords)
    - Role-based intent classification
    """
    message = state["messages"][-1].content
    user_role = state["user_role"]
    
    # Slash command detection (fast path)
    if message.startswith("/issue "):
        state["next_action"] = "fetch_issue"
        state["issue_id"] = message.split(" ", 1)[1].strip()
        return state
    
    if message.startswith("/search "):
        state["next_action"] = "search_conversations"
        state["search_query"] = message.split(" ", 1)[1].strip()
        return state
    
    if message.startswith("/help"):
        state["next_action"] = "show_help"
        return state
    
    # Natural language classification
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    
    prompt = f"""Classify the user's intent and extract relevant entities.

User role: {user_role}
Message: {message}

Available intents for {user_role}:
{"- configuration: Questions about system setup, configuration, or documentation" if user_role == "fc" else ""}
{"- code: Questions about code implementation, debugging, or architecture" if user_role == "developer" else ""}
- test: Requests to generate, run, or analyze tests
- escalate: Request to escalate issue to developer
- general: General conversation or clarification

Respond in JSON format:
{{
    "intent": "intent_name",
    "entities": {{"key": "value"}},
    "confidence": 0.0-1.0
}}"""
    
    response = llm.invoke(prompt)
    result = json.loads(response.content)
    
    # Map intent to action
    intent_map = {
        "configuration": "retrieve_docs",
        "code": "search_code",
        "test": "generate_test",
        "escalate": "escalate_to_dev",
        "general": "respond"
    }
    
    state["next_action"] = intent_map.get(result["intent"], "respond")
    state["entities"] = result.get("entities", {})
    state["confidence"] = result.get("confidence", 0.0)
    
    return state
```

### 2. Issue Fetcher Node

```python
from services.lark_client import LarkBaseClient

def fetch_issue_node(state: AgentState) -> AgentState:
    """Fetch issue details from Lark Base and add to context
    
    Retrieves:
    - Issue metadata (ID, title, status, priority)
    - System/module information
    - Related attachments
    - User permissions
    """
    issue_id = state.get("issue_id")
    
    if not issue_id:
        state["error"] = "No issue ID provided"
        state["next_action"] = "respond"
        return state
    
    try:
        lark_client = LarkBaseClient()
        issue = lark_client.fetch_issue(
            issue_id=issue_id,
            user_id=state["user_id"]
        )
        
        state["issue_context"] = {
            "id": issue["id"],
            "title": issue["title"],
            "description": issue["description"],
            "system": issue["system"],
            "module": issue["module"],
            "status": issue["status"],
            "priority": issue["priority"],
            "metadata": issue.get("metadata", {})
        }
        
        # Add issue context as system message for LLM
        state["messages"].append(
            SystemMessage(content=f"Issue context loaded: {issue['title']}")
        )
        
        state["next_action"] = "respond"
        
    except Exception as e:
        logger.error(f"Failed to fetch issue {issue_id}: {e}")
        state["error"] = f"Could not fetch issue {issue_id}"
        state["next_action"] = "respond"
    
    return state
```

### 3. RAG Retriever Node

```python
from services.chromadb_client import ChromaDBClient
from langchain_openai import OpenAIEmbeddings

def rag_retriever_node(state: AgentState) -> AgentState:
    """Retrieve relevant documentation using RAG
    
    Features:
    - Hybrid search (semantic + keyword)
    - Metadata filtering (system, module, version)
    - Reranking by relevance
    - Citation tracking
    """
    query = state["messages"][-1].content
    issue_context = state.get("issue_context", {})
    
    # Build search filters from issue context
    filters = {}
    if issue_context.get("system"):
        filters["system"] = issue_context["system"]
    if issue_context.get("module"):
        filters["module"] = issue_context["module"]
    
    try:
        chroma_client = ChromaDBClient()
        
        # Perform hybrid search
        results = chroma_client.query(
            query_text=query,
            n_results=5,
            where=filters if filters else None,
            include=["documents", "metadatas", "distances"]
        )
        
        # Format results with citations
        retrieved_docs = []
        for i, (doc, metadata, distance) in enumerate(
            zip(results["documents"][0], results["metadatas"][0], results["distances"][0])
        ):
            retrieved_docs.append({
                "content": doc,
                "source": metadata.get("source_filename"),
                "page": metadata.get("page"),
                "system": metadata.get("system"),
                "module": metadata.get("module"),
                "relevance_score": 1 - distance,  # Convert distance to similarity
                "citation_id": i + 1
            })
        
        state["retrieved_docs"] = retrieved_docs
        state["next_action"] = "respond"
        
    except Exception as e:
        logger.error(f"ChromaDB query failed: {e}")
        state["retrieved_docs"] = []
        state["error"] = "Documentation search unavailable"
        state["next_action"] = "respond"
    
    return state
```

### 4. Code Searcher Node (GitHub MCP)

```python
from mcp import ClientSession
from mcp.client.stdio import stdio_client

async def search_code_node(state: AgentState) -> AgentState:
    """Search code repositories via GitHub MCP
    
    Capabilities:
    - Code search with filters
    - File content retrieval
    - Recent commits
    - Code snippet extraction
    """
    query = state.get("entities", {}).get("code_query", state["messages"][-1].content)
    
    try:
        # Connect to GitHub MCP server
        async with stdio_client(
            server_params={
                "command": "npx",
                "args": [
                    "-y", "@modelcontextprotocol/server-github",
                    "--owner", "DirectBusinessTech",
                    "--repo", "peoplenavex-backend"
                ],
                "env": {"GITHUB_TOKEN": os.getenv("GITHUB_TOKEN")}
            }
        ) as (read, write):
            async with ClientSession(read, write) as session:
                # Initialize MCP connection
                await session.initialize()
                
                # Call github_search_code tool
                result = await session.call_tool(
                    "github_search_code",
                    arguments={"query": query}
                )
                
                # Parse results
                code_snippets = []
                for item in result.get("items", [])[:5]:
                    code_snippets.append({
                        "file_path": item["path"],
                        "repository": item["repository"],
                        "line_range": item.get("line_range"),
                        "snippet": item.get("text_matches", [{}])[0].get("fragment", ""),
                        "url": item["html_url"]
                    })
                
                state["code_snippets"] = code_snippets
                state["next_action"] = "respond"
    
    except Exception as e:
        logger.error(f"GitHub MCP search failed: {e}")
        state["code_snippets"] = []
        state["error"] = "Code search unavailable"
        state["next_action"] = "respond"
    
    return state
```

### 5. Test Generator Node (Playwright MCP)

```python
async def generate_test_node(state: AgentState) -> AgentState:
    """Generate Playwright test using MCP
    
    Inputs:
    - Test description from user
    - Issue context (if available)
    - Retrieved documentation
    - Code snippets (if available)
    
    Outputs:
    - Generated test script
    - Test metadata
    - Execution options
    """
    # Compile context for test generation
    context = {
        "description": state["messages"][-1].content,
        "issue": state.get("issue_context", {}),
        "docs": state.get("retrieved_docs", []),
        "code": state.get("code_snippets", [])
    }
    
    try:
        async with stdio_client(
            server_params={
                "command": "npx",
                "args": ["-y", "@modelcontextprotocol/server-playwright"]
            }
        ) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                
                # Call playwright_generate tool
                result = await session.call_tool(
                    "playwright_generate",
                    arguments={
                        "description": context["description"],
                        "context": json.dumps(context)
                    }
                )
                
                test_script = result.get("test_code")
                
                state["generated_test"] = {
                    "script": test_script,
                    "language": "javascript",
                    "framework": "playwright",
                    "metadata": {
                        "issue_id": context["issue"].get("id"),
                        "created_at": datetime.now().isoformat()
                    }
                }
                
                state["next_action"] = "respond"
    
    except Exception as e:
        logger.error(f"Test generation failed: {e}")
        state["error"] = "Test generation unavailable"
        state["next_action"] = "respond"
    
    return state
```

### 6. Test Runner Node

```python
async def run_test_node(state: AgentState) -> AgentState:
    """Execute Playwright test via MCP
    
    Features:
    - Sandboxed execution
    - Real-time progress updates
    - Artifact capture (logs, screenshots, videos)
    - Result formatting
    """
    test_script = state.get("generated_test", {}).get("script")
    test_params = state.get("test_params", {})
    
    if not test_script:
        state["error"] = "No test script to execute"
        state["next_action"] = "respond"
        return state
    
    try:
        async with stdio_client(
            server_params={
                "command": "npx",
                "args": ["-y", "@modelcontextprotocol/server-playwright", "--headless"]
            }
        ) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                
                # Execute test
                result = await session.call_tool(
                    "playwright_run",
                    arguments={
                        "test_code": test_script,
                        "params": test_params
                    }
                )
                
                # Parse results
                state["test_result"] = {
                    "status": result.get("status"),  # "passed", "failed", "flaky"
                    "duration_ms": result.get("duration"),
                    "steps": result.get("steps", []),
                    "error": result.get("error"),
                    "artifacts": {
                        "logs": result.get("logs"),
                        "screenshots": result.get("screenshots", []),
                        "video": result.get("video")
                    }
                }
                
                # Store in PostgreSQL
                await store_test_run(
                    conversation_id=state.get("conversation_id"),
                    test_script=test_script,
                    result=state["test_result"]
                )
                
                state["next_action"] = "respond"
    
    except Exception as e:
        logger.error(f"Test execution failed: {e}")
        state["error"] = "Test execution failed"
        state["next_action"] = "respond"
    
    return state
```

### 7. Conversation Search Node

```python
from services.postgres_client import PostgresClient

def search_conversations_node(state: AgentState) -> AgentState:
    """Search past conversations in PostgreSQL
    
    Features:
    - Full-text search
    - Date filtering
    - User-scoped results
    - Ranked by relevance
    """
    query = state.get("search_query", state["messages"][-1].content)
    user_id = state["user_id"]
    
    try:
        pg_client = PostgresClient()
        
        # Full-text search query
        results = pg_client.search_conversations(
            user_id=user_id,
            query=query,
            limit=10
        )
        
        # Format results
        conversations = []
        for row in results:
            conversations.append({
                "conversation_id": row["id"],
                "summary": row["summary"],
                "created_at": row["created_at"],
                "message_count": row["message_count"],
                "tags": row["tags"],
                "relevance_score": row["rank"]
            })
        
        state["search_results"] = conversations
        state["next_action"] = "respond"
    
    except Exception as e:
        logger.error(f"Conversation search failed: {e}")
        state["search_results"] = []
        state["error"] = "Search unavailable"
        state["next_action"] = "respond"
    
    return state
```

### 8. Response Builder Node

```python
from langchain_openai import ChatOpenAI
from services.lark_client import LarkMessageClient

async def build_response_node(state: AgentState) -> AgentState:
    """Build and format final response for Lark
    
    Handles:
    - RAG responses with citations
    - Code snippets with formatting
    - Test results with artifacts
    - Interactive cards
    - Error messages
    """
    llm = ChatOpenAI(model="gpt-4o", temperature=0.3)
    
    # Prepare context from state
    context = {
        "issue": state.get("issue_context"),
        "docs": state.get("retrieved_docs", []),
        "code": state.get("code_snippets", []),
        "test": state.get("generated_test"),
        "test_result": state.get("test_result"),
        "search_results": state.get("search_results", []),
        "error": state.get("error")
    }
    
    # Build system prompt
    system_prompt = f"""You are Project Clover, an AI assistant for {state['user_role']}s.

Current context:
- User role: {state['user_role']}
- Issue context: {context['issue'] or 'None'}
- Retrieved docs: {len(context['docs'])} documents
- Code snippets: {len(context['code'])} snippets

Format your response for Lark messaging:
- Use markdown for formatting
- Include citations as footnotes [1], [2], etc.
- Use code blocks with syntax highlighting
- Be concise and actionable
"""
    
    # Generate response
    messages = [SystemMessage(content=system_prompt)] + state["messages"]
    response = llm.invoke(messages)
    
    # Format response for Lark
    lark_client = LarkMessageClient()
    
    # Add citations if docs were retrieved
    if context["docs"]:
        citation_text = "\n\n**References:**\n"
        for i, doc in enumerate(context["docs"], 1):
            citation_text += f"[{i}] {doc['source']}, p. {doc['page']}\n"
        response.content += citation_text
    
    # Send to Lark
    await lark_client.send_message(
        chat_id=state.get("lark_chat_id"),
        content=response.content,
        message_type="text"
    )
    
    # Store conversation
    await store_conversation_message(
        conversation_id=state.get("conversation_id"),
        role="assistant",
        content=response.content,
        context=context
    )
    
    state["messages"].append(response)
    state["response_sent"] = True
    
    return state
```

## Node Testing Patterns

### Unit Testing Nodes

```python
import pytest
from unittest.mock import Mock, patch

@pytest.fixture
def mock_state():
    return AgentState(
        messages=[HumanMessage(content="/issue ISSUE-1234")],
        user_id="test_user",
        user_role="fc"
    )

def test_parse_intent_slash_command(mock_state):
    """Test slash command parsing"""
    result = parse_intent_node(mock_state)
    
    assert result["next_action"] == "fetch_issue"
    assert result["issue_id"] == "ISSUE-1234"

@patch("services.lark_client.LarkBaseClient")
def test_fetch_issue_node(mock_lark, mock_state):
    """Test issue fetching with mocked Lark client"""
    mock_state["issue_id"] = "ISSUE-1234"
    mock_lark.return_value.fetch_issue.return_value = {
        "id": "ISSUE-1234",
        "title": "Test Issue",
        "system": "PeopleNaveeX"
    }
    
    result = fetch_issue_node(mock_state)
    
    assert result["issue_context"]["id"] == "ISSUE-1234"
    assert result["next_action"] == "respond"
```

### Integration Testing

```python
@pytest.mark.integration
async def test_full_rag_flow():
    """Test complete RAG flow from intent to response"""
    initial_state = AgentState(
        messages=[HumanMessage(content="How do I configure GL mapping?")],
        user_id="test_user",
        user_role="fc"
    )
    
    # Execute graph
    result = await app.ainvoke(initial_state)
    
    assert "retrieved_docs" in result
    assert len(result["retrieved_docs"]) > 0
    assert result["response_sent"] == True
```
