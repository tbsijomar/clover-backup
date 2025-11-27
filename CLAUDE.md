# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

---

## Documentation Standards

**IMPORTANT:** When creating or updating documentation files (README.md, CHANGELOG, SOP documents, or any other markdown files):

- **Never use emojis** in documentation unless explicitly requested by the user
- **Never create unnecessary documentation** unless explicitly prompted or undeniably needed
- Only create new documentation files when:
  - The user explicitly requests it
  - It is absolutely critical for the project functionality
  - Updating existing documentation is not sufficient
- Always prefer editing existing documentation over creating new files
- Follow the project's documentation standards found in `docs/[SOP]WritingREADME.md` and `docs/[SOP]WritingCHANGELOG.md`

---

## Project Overview

**Project Clover** is an AI-powered copilot platform accessible through **Lark Bot messaging**, designed for Functional Consultants (FCs) and Developers. It provides conversational AI assistance for issue validation, code navigation, and automated test generation.

**Primary Interface:** Lark Bot (conversational messaging)
**Admin Interface:** React web console (admin-console)
**Core Technology:** LangGraph Deep Agents with FastAPI backend

---

## Repository Structure

```
project_clover/
├── backend/
│   ├── agent-orchestrator/          # Main LangGraph agent service (Port 8000)
│   ├── ingestion-query-service/     # Document processing with Celery (Port 8001)
│   └── admin-api/                   # Admin console backend (Port 8002)
├── frontend/
│   └── admin-console/               # React + Vite + Tailwind admin UI
├── infrastructure/
│   ├── docker-compose.yml           # Local development stack
│   └── kubernetes/                  # K8s deployment manifests
└── docs/                            # Project documentation
```

---

## Development Commands

### Local Development Setup

**Start infrastructure services:**
```bash
cd infrastructure
docker-compose up -d postgres chromadb
```

**Backend Services (Python 3.11+):**

```bash
# Agent Orchestrator (Main Service)
cd backend/agent-orchestrator
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Ingestion Query Service (Document Processing)
cd backend/ingestion-query-service
pip install -r requirements.txt
# Terminal 1: Start FastAPI server
uvicorn app.main:app --reload --port 8001
# Terminal 2: Start Celery worker
celery -A app.tasks worker --loglevel=info

# Admin API
cd backend/admin-api
pip install -r requirements.txt
# Optional: Run pre-flight checks before starting
python start.py                        # Interactive startup helper
# Or start directly:
uvicorn app.main:app --reload --port 8002

# Create initial admin user (first-time setup only)
python create_admin.py
```

**Frontend (Node.js 18+):**

```bash
cd frontend/admin-console
npm install
npm run dev          # Start dev server (http://localhost:5173)
npm run build        # Production build
npm run lint         # ESLint check
npm run preview      # Preview production build
```

### Testing

**Backend Tests:**
```bash
# Run all tests with coverage
cd backend/agent-orchestrator
pytest tests/ -v --cov=app

# Run specific test file
pytest tests/test_agent.py -v

# Run integration tests
pytest tests/integration/ -v
```

**Admin API Tests:**
```bash
cd backend/admin-api
pytest -c pytest.ini -v                # Run all tests
pwsh ./run_auth_tests.ps1             # Windows helper for auth suite (optional)
```

**Frontend Tests:**
```bash
cd frontend/admin-console
# Note: Test scripts are not yet configured in package.json
# Tests should be added as the project matures
```

### Database Management

**Initialize database:**
```bash
cd backend/agent-orchestrator
python -m alembic upgrade head
```

**Create new migration:**
```bash
python -m alembic revision --autogenerate -m "description"
```

**Reset database (dev only):**
```bash
docker-compose down -v
docker-compose up -d postgres
python -m alembic upgrade head
```

---

## Architecture Overview

### Three-Service Backend Architecture

**1. Agent Orchestrator** (`backend/agent-orchestrator/`)
- **Purpose:** Core LangGraph agent orchestration and webhook handling
- **Key Components:**
  - `app/main.py` - FastAPI application entry point
  - `app/api/webhooks.py` - Lark webhook handlers (`/api/webhooks/lark`)
  - `app/api/agent.py` - Direct agent endpoints (`/api/agent/chat`)
  - `app/services/agent.py` - LangGraph state machine implementation
  - `app/services/chromadb.py` - Vector database client for RAG
  - `app/services/lark.py` - Lark API integration
  - `app/services/auth.py` - OAuth/SSO authentication
- **Dependencies:** FastAPI, LangChain, LangGraph, SQLAlchemy, chromadb, asyncpg

**2. Ingestion Query Service** (`backend/ingestion-query-service/`)
- **Purpose:** Async document processing, ChromaDB ingestion, and hybrid query service
- **Key Components:**
  - `app/main.py` - FastAPI endpoints for upload, ingestion, and query
  - `app/tasks.py` - Celery tasks for document and GitHub repository processing
  - `app/services/query_service.py` - Hybrid search combining BM25 + semantic + RRF + Jina reranking
- **Pipeline:** Upload → Parse (Docling/PyMuPDF/python-docx) → Chunk (500 tokens, 50 overlap) → Metadata extraction (GPT-4o-mini) → Embed (OpenAI text-embedding-3-large) → Store (ChromaDB)
- **Dependencies:** FastAPI, Celery, Redis, docling, rank-bm25, jina, langchain, chromadb

**3. Admin API** (`backend/admin-api/`)
- **Purpose:** Backend for React admin console with JWT authentication and system management
- **Key Components:**
  - `app/main.py` - FastAPI application entry point
  - `app/routes/auth.py` - Login, token refresh, password reset
  - `app/routes/users.py` - User lifecycle management endpoints
  - `app/routes/dashboard.py` - Metrics aggregation and service health checks
  - `app/routes/audit.py` - Audit log retrieval endpoints
  - `app/auth.py` - JWT utilities and password helpers
  - `create_admin.py` - Utility for seeding first admin user
  - `start.py` - Interactive pre-flight checks and launcher
- **Features:** User management, health dashboards, API key rotation, audit logging
- **Dependencies:** FastAPI, SQLAlchemy, python-jose, passlib, httpx

### Frontend Architecture

**Admin Console** (`frontend/admin-console/`)
- **Framework:** React 19 + TypeScript + Vite
- **Styling:** Tailwind CSS 4 + shadcn/ui components
- **Key Features:**
  - Document upload and management
  - System health monitoring
  - User management
  - API key rotation
- **Entry Point:** `src/main.tsx`
- **Components:** `src/components/` (shadcn/ui-based)
- **Pages:** `src/pages/`

### External Integrations

**Lark Platform:**
- Bot API for messaging (`im:message`, `im:message:send` permissions)
- Lark Base for issue tracking
- OAuth/SSO for authentication
- Interactive cards for UI elements

**ChromaDB (Vector Database):**
- HTTP client connection to `chromadb-server:8001`
- Collections: `direc_docs_main_v1`, `direc_docs_pnx_v1`, `direc_docs_sap_v1`
- Embedding: OpenAI `text-embedding-3-small` (1536 dims)
- See `docs/chromadb_patterns.md` for usage patterns

**GitHub MCP (Model Context Protocol):**
- Real-time repository search without pre-embedding
- Tools: `github_search_code`, `github_get_file_contents`, `github_list_commits`
- Config: Uses `@modelcontextprotocol/server-github` via npx

**Playwright MCP:**
- Test generation: `playwright_generate` (natural language → JS test)
- Test execution: `playwright_run` (captures logs, screenshots, videos)
- Config: Uses `@modelcontextprotocol/server-playwright` via npx

**PostgreSQL:**
- Database: `project_clover` (default user: `clover`, password: `clover` in dev)
- Tables: `users`, `conversations`, `messages`, `documents`, `test_runs`, `api_keys`, `semantic_memory`, `episodic_memory`, `user_profiles`
- Connection pooling: pool_size=10, max_overflow=20
- pgvector extension for memory embeddings

**Redis:**
- Celery task broker for ingestion service
- Cache for Lark API responses (5-minute TTL)
- Session storage
- LangGraph state checkpointing (v3.0.0)

---

## LangGraph Agent Architecture

### State Machine Pattern (v3.0.0)

The agent uses a supervisor-led conditional routing state machine with **7 core nodes**:

1. **Admin Router** - Entry point that routes admin console vs. Lark bot traffic
2. **Profile Checker** - Validates user profile completeness
3. **User Profiling** - Collects missing user profile data
4. **Memory Loader** - Loads semantic + episodic memory from PostgreSQL
5. **Supervisor Agent** - Classifies intents, builds execution plans, delegates to specialized agents (RAG, Lark MCP, GitHub/Odoo, Playwright) as functions
6. **Response Builder** - Final response compilation with citations
7. **Memory Writer** - Persists conversation facts and episodic summaries

**Simplified Architecture:**
- Supervisor calls specialized agents as functions (not separate nodes)
- Iterative loop within supervisor (max 3 iterations)
- Context evaluation after each iteration
- No separate task_executor or supervisor_synthesis nodes

### Agent State Structure

```python
class AgentState(TypedDict):
    messages: list                       # Conversation history
    user_id: str                         # Lark user ID or admin console user
    session_id: str                      # Unique session identifier
    conversation_id: Optional[str]       # Database conversation ID
    user_profile: Optional[dict]         # User profile from Lark Base
    _internal_memories: Optional[list]   # Loaded semantic + episodic memories
    retrieved_docs: list[dict]           # ChromaDB/RAG results
    supervisor_plan: Optional[dict]      # Execution plan from supervisor
    agent_outputs: Optional[list]        # Results from specialized agents
    next_action: Optional[str]           # Routing decision
    is_admin_request: bool              # True if from admin console
```

### Key Files

- **Agent Graph:** `backend/agent-orchestrator/app/services/agent_graph.py`
- **Agent State:** `backend/agent-orchestrator/app/services/agent_state.py`
- **Supervisor Node:** `backend/agent-orchestrator/app/services/nodes/supervisor_agent_simplified.py`
- **Memory Service:** `backend/agent-orchestrator/app/services/memory_service.py`
- **Memory Nodes:** `backend/agent-orchestrator/app/services/nodes/memory_loader.py`, `memory_writer.py`
- **LangGraph Patterns:** `docs/langgraph_patterns.md`

---

## Memory System Architecture (v3.0.0)

### Memory Types

**Semantic Memory:**
- Long-term facts about users, preferences, and domain knowledge
- Stored in `semantic_memory` PostgreSQL table with pgvector embeddings
- Retrieved via similarity search during `memory_loader_node`
- Privacy-gated by user_id to prevent cross-user leakage

**Episodic Memory:**
- Conversation history and interaction patterns
- Stored in `episodic_memory` PostgreSQL table
- Summarized every 6 message pairs to manage context window size
- Used for personalization and context continuity

### Memory Pipeline

```
1. memory_loader_node
   ↓ Load semantic + episodic slices per user
   ↓ Enforce privacy filters
   ↓ Prepare _internal_memories for graph

2. supervisor_agent
   ↓ Use memories to inform intent classification
   ↓ Build execution plans with memory context

3. response_builder
   ↓ Include relevant memories in response

4. memory_writer_node
   ↓ Extract structured facts from interaction
   ↓ Update PostgreSQL semantic_memory
   ↓ Track which memories informed reply

5. conversation_summarizer_node
   ↓ Auto-summarize every 6 message pairs
   ↓ Store summaries in episodic_memory
   ↓ Keep context windows manageable
```

### Key Memory Service Functions

- `memory_service.py:load_relevant_memories()` - Retrieves memories for user
- `memory_service.py:save_semantic_memory()` - Persists new facts
- `memory_service.py:save_episodic_memory()` - Stores conversation summaries
- `memory_service.py:search_similar_memories()` - Vector similarity search

---

## ChromaDB Integration

### Collection Naming Convention

```python
# Pattern: {domain}_{purpose}_v{version}
"direc_docs_main_v1"       # General documentation
"direc_docs_pnx_v1"        # PeopleNaveeX-specific
"direc_docs_sap_v1"        # SAP-specific
```

### Standard Metadata Schema

```python
{
    "source_filename": "Payroll_Config.pdf",
    "source_uri": "s3://docs/payroll_config.pdf",
    "system": "PeopleNaveeX",           # PeopleNaveeX, SAP, Custom
    "module": "Payroll",                # GL, AP, AR, Payroll, etc.
    "version": "17.8.6.47",
    "page": 42,
    "section": "Account Mapping",
    "chunk_index": 78,
    "ingest_job_id": "uuid",
    "ingested_at": "2025-10-21T14:32Z",
    "user_role": "fc",                  # "fc", "developer", or None
    "tags": ["configuration", "gl-mapping"]
}
```

### Query Patterns

**Basic query:**
```python
collection.query(
    query_texts=["How do I configure GL mapping?"],
    n_results=5,
    where={"system": "PeopleNaveeX", "module": "GL"},
    include=["documents", "metadatas", "distances"]
)
```

**Role-based access control:**
```python
where_filter = {
    "$or": [
        {"user_role": user_role},
        {"user_role": {"$exists": False}}  # Public docs
    ]
}
```

**See:** `docs/chromadb_patterns.md` for comprehensive examples

---

## Authentication & Authorization

### User Roles

- **FC (Functional Consultant):** Read docs, search conversations, view tests
- **Developer:** All FC permissions + GitHub access + test execution
- **Admin:** Full system access via web console

### Lark OAuth Flow

1. User messages Lark Bot → Webhook to `/api/webhooks/lark`
2. Verify webhook signature (`app/services/lark.py:verify_webhook_signature()`)
3. Extract `user_id` from Lark event
4. Validate OAuth token with Lark API (`app/services/auth.py:validate_lark_token()`)
5. Map job title to role (`app/services/auth.py:get_user_role()`)
6. Create/retrieve session (`app/services/auth.py:create_session()`)

### Admin Console Authentication

- Email/password with bcrypt hashing
- JWT token (1-hour expiry) + refresh token (7-day expiry)
- Token rotation on refresh

---

## Data Flow Examples

### FC Documentation Query

```
User: "How do I configure GL mapping?"
  ↓
Lark → Webhook → Agent Orchestrator
  ↓
[Intent Parser] → "configuration" intent
  ↓
[RAG Retriever] → ChromaDB query
  - Filter: system="PeopleNaveeX", module="GL"
  - Returns: Top-5 docs with citations
  ↓
[Response Builder] → Format response with citations
  ↓
Send to Lark → Display to user
  ↓
Store in PostgreSQL (conversation history)
```

### Developer Test Generation

```
User: "Generate test for payroll posting"
  ↓
[RAG Retriever] → ChromaDB: "payroll posting"
  ↓
[Code Searcher] → GitHub MCP: "payroll posting"
  ↓
[Test Generator] → Playwright MCP
  - Input: description + docs + code
  - Output: JavaScript Playwright test
  ↓
Display test in Lark with [▶️ Run Test] button
  ↓
User clicks Run → [Test Runner] → Execute & capture artifacts
  ↓
Results sent to Lark as interactive card
```

### Document Ingestion

```
Admin uploads PDF via web console
  ↓
Admin API: POST /api/admin/documents/upload
  ↓
Ingestion Service: Celery task queued
  ↓
[parse_pdf] → Extract text (or DeepSeek-OCR if complex)
  ↓
[chunk_text] → Split with 200-char overlap
  ↓
[generate_embeddings] → OpenAI embeddings
  ↓
[store_in_chromadb] → Batch insert with metadata
  ↓
Sync metadata to Lark Base
  ↓
Update job status in PostgreSQL
```

---

## Environment Variables

**Required for all services:**

```bash
# Lark Integration
LARK_APP_ID=<app-id>
LARK_APP_SECRET=<secret>

# OpenAI
OPENAI_API_KEY=<key>

# GitHub
GITHUB_TOKEN=<personal-access-token>

# Database
DATABASE_URL=postgresql://clover:clover@localhost:5432/clover

# Redis
REDIS_URL=redis://localhost:6379/0

# ChromaDB
CHROMADB_URL=http://localhost:8001

# Optional
MODAL_TOKEN=<for-ocr-service>
LOG_LEVEL=INFO
ENV=development|staging|production
```

---

## Error Handling & Resilience

### Graceful Degradation

**ChromaDB unavailable:**
- Falls back to empty document list
- Agent responds with general knowledge only
- User notified: "Documentation search unavailable"

**GitHub MCP timeout:**
- Retries up to 3 times with exponential backoff
- Falls back to suggesting file paths based on naming patterns
- Error message: "Code search unavailable"

**Lark API errors:**
- Response queued in PostgreSQL
- Retry mechanism via Celery
- Fallback: Direct DM to user

### Retry Logic

Uses `tenacity` library for exponential backoff:

```python
@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10)
)
async def call_external_service():
    ...
```

---

## Key Design Patterns

1. **State Machine with Conditional Routing** - LangGraph agents for multi-step workflows
2. **Supervisor Pattern** - Single supervisor node delegates to specialized agent functions
3. **Memory-Augmented Generation** - Semantic + episodic memory enhances responses
4. **Async/Await Throughout** - FastAPI + asyncio for I/O-bound operations
5. **Task Queue Pattern** - Celery for long-running document processing
6. **MCP (Model Context Protocol)** - Standardized tool integration (GitHub, Playwright, Lark)
7. **RAG (Retrieval-Augmented Generation)** - Hybrid search (BM25 + semantic + RRF + reranking)
8. **Redis Checkpointing** - LangGraph state persistence for conversation continuity
9. **Hybrid Query Fusion** - Combining dense and sparse retrieval with Reciprocal Rank Fusion

---

## Important Code Locations

**Agent orchestration logic:**
- `backend/agent-orchestrator/app/services/agent_graph.py:build_agent_graph()`
- `backend/agent-orchestrator/app/services/agent_graph.py:get_compiled_graph()`
- `backend/agent-orchestrator/app/services/nodes/supervisor_agent_simplified.py:supervisor_agent_node_simplified()`

**Memory management:**
- `backend/agent-orchestrator/app/services/memory_service.py` - Memory operations
- `backend/agent-orchestrator/app/services/nodes/memory_loader.py:memory_loader_node()`
- `backend/agent-orchestrator/app/services/nodes/memory_writer.py:memory_writer_node()`
- `backend/agent-orchestrator/app/services/nodes/conversation_summarizer.py:conversation_summarizer_node()`

**Document processing:**
- `backend/ingestion-query-service/app/tasks.py:ingest_document_task()`
- `backend/ingestion-query-service/app/tasks.py:process_github_repo()`
- `backend/ingestion-query-service/app/services/chunking_service.py`

**Lark integration:**
- `backend/agent-orchestrator/app/services/lark.py:verify_webhook_signature()`
- `backend/agent-orchestrator/app/services/lark.py:send_message()`
- `backend/agent-orchestrator/app/services/lark.py:fetch_issue_from_base()`

**ChromaDB and query operations:**
- `backend/ingestion-query-service/app/services/chromadb_service.py`
- `backend/ingestion-query-service/app/services/query_service.py` - Hybrid search (BM25 + semantic + RRF)
- See `docs/chromadb_patterns.md` for patterns

**Authentication:**
- `backend/agent-orchestrator/app/services/auth.py:validate_lark_token()`
- `backend/agent-orchestrator/app/services/auth.py:get_user_role()`

**Admin API:**
- `backend/admin-api/app/routes/auth.py` - JWT authentication endpoints
- `backend/admin-api/app/routes/users.py` - User management CRUD
- `backend/admin-api/app/routes/dashboard.py` - System health metrics
- `backend/admin-api/app/routes/audit.py` - Audit log queries
- `backend/admin-api/create_admin.py` - First admin user creation
- `backend/admin-api/start.py` - Startup diagnostics

---

## Common Development Tasks

### Adding a New Agent Node

1. Define node function in `backend/agent-orchestrator/app/services/agent.py`
2. Add node to graph: `graph.add_node("node_name", node_function)`
3. Define conditional edges for routing
4. Update `AgentState` TypedDict if adding new state fields
5. Add unit tests in `backend/agent-orchestrator/tests/`

### Adding a New ChromaDB Collection

1. Define collection name in config following pattern: `{domain}_{purpose}_v{version}`
2. Create collection with proper embedding function (OpenAI recommended)
3. Set HNSW parameters in metadata: `{"hnsw:space": "cosine", "hnsw:M": 16}`
4. Update ingestion service to target new collection
5. Update query logic to include new collection

### Adding a New MCP Tool

1. Install MCP server: `npm install -g @modelcontextprotocol/server-{tool}`
2. Configure in `app/config.py` with command and args
3. Add connection logic in `app/services/agent.py`
4. Create node function to invoke tool
5. Add to LangGraph routing logic
6. Test connection and error handling

### Modifying Database Schema

1. Update SQLAlchemy models in `backend/agent-orchestrator/app/models/`
2. Generate migration: `alembic revision --autogenerate -m "description"`
3. Review generated migration in `alembic/versions/`
4. Test migration: `alembic upgrade head`
5. Update relevant service code to use new schema

---

## Performance Considerations

**ChromaDB Batching:**
- Use batch_size=100-500 for ingestion
- See `docs/chromadb_patterns.md:add_documents_batch()` for implementation

**Database Connection Pooling:**
- SQLAlchemy pool_size=10, max_overflow=20
- Enable `pool_pre_ping=True` for connection health checks

**Caching Strategy:**
- Lark API responses: Redis 5-minute TTL
- User sessions: Redis for fast lookup
- Query results: LRU cache with MD5 hash keys

**Rate Limiting:**
- User: 60 requests/minute
- Admin: 300 requests/minute
- Webhook: 1000 requests/minute

---

## Deployment

### Docker Compose (Local)

```bash
cd infrastructure
docker-compose up -d
# Access:
# - PostgreSQL: localhost:5432
# - ChromaDB: localhost:8001
# - Redis: localhost:6379
```

### Systemd Services (Production)

The project includes systemd service files for production deployment:

```bash
# Agent Orchestrator
sudo cp backend/agent-orchestrator/clover-agent-orchestrator.service /etc/systemd/system/
sudo systemctl enable clover-agent-orchestrator
sudo systemctl start clover-agent-orchestrator

# Ingestion Service
sudo cp backend/ingestion-query-service/clover-ingestion-service.service /etc/systemd/system/
sudo systemctl enable clover-ingestion-service
sudo systemctl start clover-ingestion-service

# Celery Worker
sudo cp backend/ingestion-query-service/clover-celery-worker.service /etc/systemd/system/
sudo systemctl enable clover-celery-worker
sudo systemctl start clover-celery-worker

# Admin API
sudo cp backend/admin-api/clover-admin-api.service /etc/systemd/system/
sudo systemctl enable clover-admin-api
sudo systemctl start clover-admin-api

# Check status
sudo systemctl status clover-*

# Or use the Celery worker management script
cd backend/ingestion-query-service
./manage_celery_service.sh install   # Install and enable service
./manage_celery_service.sh start     # Start worker
./manage_celery_service.sh status    # Check status
./manage_celery_service.sh logs      # View logs
./manage_celery_service.sh follow    # Follow logs in real-time
```

**Utility Scripts:**

```bash
# Quick service health check
./quick_port_check.sh       # Check if all services are responding on their ports

# Fix port conflicts
./fix_service_ports.sh      # Resolve port conflicts and restart services
```

### Kubernetes (Production)

```bash
# Build images
docker build -t project-clover/agent-orchestrator:latest backend/agent-orchestrator
docker build -t project-clover/ingestion-service:latest backend/ingestion-query-service
docker build -t project-clover/admin-api:latest backend/admin-api
docker build -t project-clover/admin-console:latest frontend/admin-console

# Deploy
kubectl apply -f infrastructure/kubernetes/
```

---

## Documentation References

- **Executive Summary:** `docs/[ES]ProjectClover.md` - Leadership overview
- **Requirements Specification:** `docs/[SRS]ProjectClover.md` - Detailed technical specs
- **ChromaDB Patterns:** `docs/chromadb_patterns.md` - Vector DB usage guide
- **FastAPI Patterns:** `docs/fastapi_patterns.md` - FastAPI best practices and patterns
- **LangGraph Patterns:** `docs/langgraph_patterns.md` - Agent design patterns
- **MCP Integration:** `docs/mcp_integration.md` - GitHub/Playwright MCP setup
- **Agent Nodes:** `docs/agent_nodes.md` - Node-by-node documentation
- **SOP: Writing README:** `docs/[SOP]WritingREADME.md` - Documentation standards
- **SOP: Writing CHANGELOG:** `docs/[SOP]WritingCHANGELOG.md` - Changelog standards

---

## Project Versioning

**Current Version:** 3.0.0

**Release Date:** November 7, 2025

**Major Changes from v2.2.0 to v3.0.0:**
- Deep-Agent supervisor pipeline that classifies intents, builds execution plans, and delegates to specialized agents
- Memory-driven context combining semantic facts, episodic successes, and rolling conversation summaries
- Memory service with privacy-gated loaders/writers persisting to PostgreSQL
- Admin console entry point routing sessions directly into LangGraph flow via `/api/v1/agent/*` endpoints
- Supervisor nodes: planner/executor/synthesis that classify intents and stitch final answers with citations
- Redis-based LangGraph checkpointing for state persistence
- Simplified agent graph architecture (supervisor calls specialized agents as functions)

**Major Changes from v2.1.0 to v2.2.0:**
- Complete ingestion service POC with multi-format parsing (PDF/DOCX/PPTX/MD)
- Token-based chunking and AI-powered metadata extraction via GPT-4o-mini
- ChromaDB integration with batch upsert operations and async Celery processing
- Advanced query service with hybrid search (BM25 + semantic + RRF)
- Jina AI reranking for context-aware relevance scoring

**Major Changes from v2.0.0 to v2.1.0:**
- FastAPI-powered Admin API with JWT auth, refresh tokens, and health dashboards
- React + Vite admin console with end-to-end auth flows and system management
- Comprehensive audit logging for administrative actions
- User lifecycle management with RBAC enforcement
- Service health aggregation across all backend services

See `CHANGELOG` for detailed commit history.
