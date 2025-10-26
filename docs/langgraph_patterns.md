# LangGraph Deep Agents Patterns

## Core Architecture

LangGraph Deep Agents use a state machine approach with nodes (functions) and edges (transitions). The agent maintains state throughout execution and can loop, branch, and handle complex workflows.

### State Management

```python
from typing import TypedDict, Annotated
from langgraph.graph.message import add_messages

class AgentState(TypedDict):
    """Define the agent's state structure"""
    messages: Annotated[list, add_messages]  # Conversation history
    user_id: str
    user_role: str  # "fc" or "developer"
    issue_context: dict | None  # Lark Base issue data
    retrieved_docs: list[dict]  # ChromaDB results
    code_snippets: list[dict]  # GitHub MCP results
    test_runs: list[dict]  # Playwright execution results
    next_action: str | None  # Routing decision
```

### Graph Construction

```python
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode

# Initialize graph
workflow = StateGraph(AgentState)

# Add nodes
workflow.add_node("intent_parser", parse_intent)
workflow.add_node("issue_fetcher", fetch_issue)
workflow.add_node("rag_retriever", retrieve_docs)
workflow.add_node("code_searcher", search_code)
workflow.add_node("test_generator", generate_test)
workflow.add_node("response_builder", build_response)

# Add edges
workflow.set_entry_point("intent_parser")
workflow.add_conditional_edges(
    "intent_parser",
    route_by_intent,  # Function that returns next node name
    {
        "issue": "issue_fetcher",
        "search": "rag_retriever",
        "code": "code_searcher",
        "test": "test_generator",
        "response": "response_builder"
    }
)
workflow.add_edge("issue_fetcher", "response_builder")
workflow.add_edge("rag_retriever", "response_builder")
workflow.add_edge("code_searcher", "response_builder")
workflow.add_edge("test_generator", "response_builder")
workflow.add_edge("response_builder", END)

# Compile
app = workflow.compile()
```

## Intent Parsing & Routing

### Slash Command Detection

```python
def parse_intent(state: AgentState) -> AgentState:
    """Parse user message and determine intent"""
    last_message = state["messages"][-1].content
    
    # Slash command detection
    if last_message.startswith("/issue "):
        issue_id = last_message.split(" ", 1)[1]
        state["next_action"] = "issue"
        state["issue_context"] = {"id": issue_id}
    elif last_message.startswith("/search "):
        query = last_message.split(" ", 1)[1]
        state["next_action"] = "search"
        state["search_query"] = query
    elif last_message.startswith("/help"):
        state["next_action"] = "response"
        state["help_requested"] = True
    else:
        # Use LLM to classify intent
        intent = classify_intent_with_llm(last_message, state["user_role"])
        state["next_action"] = intent
    
    return state
```

### LLM-Based Intent Classification

```python
from langchain_openai import ChatOpenAI

def classify_intent_with_llm(message: str, user_role: str) -> str:
    """Use LLM to classify user intent"""
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    
    prompt = f"""Classify the user's intent from the message below.
    
User role: {user_role}

Available intents:
- "config": Questions about system configuration or documentation
- "code": Questions about code implementation or debugging
- "test": Requests to generate or run tests
- "escalate": Request to escalate to developer
- "general": General conversation

Message: {message}

Respond with ONLY the intent name."""
    
    response = llm.invoke(prompt)
    return response.content.strip().lower()
```

### Conditional Routing

```python
def route_by_intent(state: AgentState) -> str:
    """Route to appropriate node based on intent"""
    intent = state.get("next_action")
    
    if intent == "issue":
        return "issue"
    elif intent == "search":
        return "search"
    elif intent in ["config", "documentation"]:
        return "rag"
    elif intent in ["code", "debug", "implementation"]:
        return "code"
    elif intent == "test":
        return "test"
    else:
        return "response"
```

## Memory & Context Management

### Conversation Memory

```python
from langgraph.checkpoint.postgres import PostgresSaver

# Use PostgreSQL for checkpointing
checkpointer = PostgresSaver(conn_string="postgresql://...")

# Compile with checkpointer for persistent memory
app = workflow.compile(checkpointer=checkpointer)

# Invoke with thread_id for conversation continuity
result = app.invoke(
    {"messages": [HumanMessage(content="...")]},
    config={"configurable": {"thread_id": conversation_id}}
)
```

### Context Accumulation

```python
def retrieve_docs(state: AgentState) -> AgentState:
    """Retrieve and accumulate documentation context"""
    query = state["messages"][-1].content
    
    # Search ChromaDB
    results = chromadb_client.query(
        query_texts=[query],
        n_results=5,
        where={"user_role": state["user_role"]}
    )
    
    # Accumulate results (don't overwrite)
    if "retrieved_docs" not in state:
        state["retrieved_docs"] = []
    state["retrieved_docs"].extend(results)
    
    return state
```

## Tool Integration with LangGraph

### Defining Tools

```python
from langchain_core.tools import tool
from typing import Literal

@tool
def fetch_issue_from_base(issue_id: str) -> dict:
    """Fetch issue details from Lark Base
    
    Args:
        issue_id: The issue ID (e.g., ISSUE-1234)
    
    Returns:
        Dictionary with issue details
    """
    # Implementation
    return lark_base_client.get_issue(issue_id)

@tool
def search_chromadb(
    query: str,
    top_k: int = 5,
    filter_system: str | None = None
) -> list[dict]:
    """Search documentation in ChromaDB
    
    Args:
        query: Search query
        top_k: Number of results to return
        filter_system: Optional system filter (PeopleNaveeX, SAP, etc.)
    
    Returns:
        List of relevant document chunks with metadata
    """
    # Implementation
    return chromadb_client.query(query, top_k, filter_system)
```

### Tool Node Pattern

```python
from langgraph.prebuilt import ToolNode

# Create tool node with available tools
tools = [fetch_issue_from_base, search_chromadb, search_github_code]
tool_node = ToolNode(tools)

# Add to graph
workflow.add_node("tools", tool_node)

# Agent decides which tools to call
def agent_node(state: AgentState) -> AgentState:
    """Agent decides which tools to call"""
    llm_with_tools = llm.bind_tools(tools)
    response = llm_with_tools.invoke(state["messages"])
    
    # Add AI message to state
    state["messages"].append(response)
    return state

# Route based on whether tools are called
def should_continue(state: AgentState) -> Literal["tools", "response"]:
    last_message = state["messages"][-1]
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"
    return "response"

workflow.add_node("agent", agent_node)
workflow.add_node("tools", tool_node)
workflow.add_conditional_edges("agent", should_continue)
workflow.add_edge("tools", "agent")  # Loop back to agent after tools
```

## Error Handling & Retries

### Graceful Degradation

```python
def rag_retriever_with_fallback(state: AgentState) -> AgentState:
    """RAG retrieval with fallback"""
    try:
        results = chromadb_client.query(state["query"])
        state["retrieved_docs"] = results
    except Exception as e:
        # Log error
        logger.error(f"ChromaDB unavailable: {e}")
        
        # Fallback: Use cached results or skip RAG
        state["retrieved_docs"] = []
        state["error"] = "Documentation search unavailable"
    
    return state
```

### Retry Logic

```python
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10)
)
def fetch_issue_with_retry(issue_id: str) -> dict:
    """Fetch issue with automatic retry"""
    return lark_base_client.get_issue(issue_id)
```

## Streaming Responses

### Real-Time Updates

```python
# Stream agent execution
async for event in app.astream_events(
    {"messages": [HumanMessage(content="Generate a test")]},
    version="v1",
    config={"configurable": {"thread_id": conversation_id}}
):
    if event["event"] == "on_chat_model_stream":
        # Stream LLM output
        chunk = event["data"]["chunk"]
        await send_lark_message(chunk.content, streaming=True)
    elif event["event"] == "on_tool_start":
        # Notify tool execution
        tool_name = event["name"]
        await send_lark_message(f"🔄 Running {tool_name}...")
```

## Best Practices

1. **State Immutability**: Always return new state objects, don't mutate in place
2. **Minimal State**: Only store what's needed; compute derived values on-the-fly
3. **Clear Node Responsibilities**: Each node should have a single, clear purpose
4. **Explicit Routing**: Use typed routing functions, avoid complex conditionals
5. **Error Boundaries**: Wrap external calls in try-except, provide fallbacks
6. **Memory Management**: Use checkpointer for long conversations, clear old threads
7. **Testing**: Test each node independently before integrating into graph
8. **Logging**: Add structured logging at node entry/exit for debugging
