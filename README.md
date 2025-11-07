# Project Clover

**An AI-powered copilot and diagnostic intelligence platform for Functional Consultants and Developers, accessible through Lark Bot messaging.**

---

## Document Metadata
- **Document Version:** 3.0.0
- **Last Updated Date:** November 7, 2025
- **Project Status:** Draft
- **Implementing Department:** Research & Development

---

## What's New in 3.0.0
- **Deep-Agent supervisor pipeline** now owns intent classification, execution planning, and multi-agent delegation across RAG, Lark MCP, GitHub/Odoo, and future Playwright nodes (`backend/agent-orchestrator/app/services/nodes/supervisor_agent.py`, `task_executor.py`, `supervisor_synthesis.py`).
- **Memory-driven context** combines semantic facts, episodic successes, and rolling conversation summaries through the new memory service and nodes, giving every reply durable personalization without leaking sensitive state (`backend/agent-orchestrator/app/services/memory_service.py`, `nodes/memory_loader.py`, `memory_writer.py`, `conversation_summarizer.py`).
- **Admin console entry point** routes console sessions directly into the same LangGraph flow via the `admin_router` node and `/api/v1/agent/*` endpoints, so administrators can test workflows without Lark OAuth (`backend/agent-orchestrator/app/services/nodes/admin_router.py`, `app/api/admin_agent.py`).

---

## 1. Module Overview

**Purpose:** Project Clover is an internal copilot that unifies organizational knowledge with on-demand GitHub retrieval and automated test generation. It serves as a conversational AI assistant accessible through Lark messaging, helping Functional Consultants validate issues against documentation and enabling Developers to navigate code and generate Playwright tests automatically.

**Key Features:**
- **Deep-Agent Supervisor (NEW v3.0.0)** - Unified node that classifies intent, builds execution plans, and delegates to specialized agents (RAG, Lark MCP, GitHub/Odoo, Playwright).
- **Memory System (NEW v3.0.0)** - Semantic + episodic stores, rolling summaries, and privacy-preserving loaders/writers that keep user context inside PostgreSQL.
- **Admin console agent (NEW v3.0.0)** - `/api/v1/agent` endpoints and the `admin_router` node let console sessions bypass OAuth while sharing orchestration, telemetry, and memory.
- 💬 **Lark Bot Interface** - Primary interaction through natural conversation in Lark
- 📚 **Knowledge Base RAG** - Document ingestion (PDF/DOCX/PPTX/MD) with ChromaDB vector search
  - Multi-format parsing with intelligent text extraction
  - Token-based chunking (500 tokens, 50 overlap) respecting document structure
  - AI-powered metadata extraction via GPT-4o-mini with explicit schema
  - High-quality embeddings using OpenAI text-embedding-3-large (3072 dimensions)
  - Async Celery processing with job tracking and rollback capabilities
- 🔍 **Hybrid Query System** - Advanced search combining multiple retrieval methods
  - BM25 keyword search for exact term matching
  - Semantic similarity search via ChromaDB vector database
  - Reciprocal Rank Fusion (RRF) for result merging
  - Jina AI reranking for relevance optimization
  - Query expansion with synonyms and related terms
- 🔗 **Lark Base Integration** - Issue tracking with slash commands (`/issue ISSUE-1234`) and interactive cards
- 🔍 **GitHub MCP Integration** - Real-time repository search and code navigation without embedding
- 🧪 **Automated Test Generation** - Playwright test scripts generated and executed via chat
- 🔐 **OAuth/SSO Authentication** - Lark-based authentication with job-title-based RBAC
- 🎛️ **Admin Web Console** - Separate React interface for system management
- 💾 **Conversation History** - PostgreSQL storage with searchable past conversations
- 📊 **Service Health Monitoring** - Real-time status tracking and metrics

**Target Stakeholders:**
- Functional Consultants (via Lark Bot)
- Developers (via Lark Bot)
- Administrators (via Web Console)

---

## 2. Dependencies

### Backend Services Dependencies

**Agent Orchestrator:**
- Python 3.11+
- FastAPI
- LangChain
- LangGraph
- Pydantic
- SQLAlchemy
- asyncpg (PostgreSQL async driver)
- httpx (HTTP client)
- python-jose (JWT handling)

**Ingestion Service:**
- Python 3.11+
- FastAPI
- Celery (task queue)
- Redis (Celery broker)
- PyMuPDF (PDF parsing)
- python-docx (Word document parsing)
- python-pptx (PowerPoint parsing)
- chromadb (vector database client)
- langchain (text splitting and chunking)
- openai (embeddings and metadata extraction)
- tiktoken (token counting)
- rank_bm25 (BM25 search)
- jina (AI reranking)

**Admin API:**
- Python 3.11+
- FastAPI
- SQLAlchemy
- Pydantic
- python-jose

### Frontend Dependencies

**Admin Console:**
- Node.js 18+
- React 18
- Vite
- TypeScript
- Tailwind CSS
- React Router
- Axios

### External Services & Integrations

- **Lark Platform:** Bot API, OAuth/SSO, Lark Base
- **ChromaDB:** Vector storage and similarity search
- **PostgreSQL:** Relational data storage
- **Redis:** Task queue and caching
- **OpenAI API:** LLM provider for agent reasoning
- **GitHub:** Repository access via MCP
- **Playwright:** Test automation framework

---

## 3. Folder Structure

```
/project_clover
 |-- README.md                          # This file
 |-- CHANGELOG                          # Version history
 |-- LICENSE                            # Project license
 |-- project_setup.py                   # Project initialization script
 |-- docs/                              # Documentation
 |    |-- [ES]ProjectClover.md         # Executive summary
 |    |-- [SRS]ProjectClover.md        # Requirements specification
 |    |-- [SOP]WritingCHANGELOG.md     # Changelog writing standards
 |    |-- [SOP]WritingREADME.md        # README writing standards
 |    |-- agent_nodes.md               # LangGraph node documentation
 |    |-- langgraph_patterns.md        # Agent design patterns
 |    |-- mcp_integration.md           # MCP integration guide
 |    |-- webhook_api.py               # Webhook API specifications
 |-- backend/                           # Backend services
 |    |-- agent-orchestrator/          # Main agent service
 |    |    |-- Dockerfile
 |    |    |-- requirements.txt
 |    |    |-- app/
 |    |    |    |-- __init__.py
 |    |    |    |-- config.py          # Configuration management
 |    |    |    |-- database.py        # Database connections
 |    |    |    |-- main.py            # FastAPI application
 |    |    |    |-- api/               # API endpoints
 |    |    |    |    |-- agent.py      # Agent chat endpoints
 |    |    |    |    |-- webhooks.py   # Lark webhook handlers
 |    |    |    |-- models/            # SQLAlchemy models
 |    |    |    |-- services/          # Business logic
 |    |    |    |    |-- agent.py      # LangGraph agent orchestration
 |    |    |    |    |-- auth.py       # Authentication logic
 |    |    |    |    |-- chromadb.py   # ChromaDB client
 |    |    |    |    |-- lark.py       # Lark API client
 |    |    |    |-- utils/             # Helper functions
 |    |    |-- tests/                  # Unit and integration tests
 |    |-- ingestion-service/           # Document processing service
 |    |    |-- Dockerfile
 |    |    |-- requirements.txt
 |    |    |-- app/
 |    |    |    |-- __init__.py
 |    |    |    |-- main.py            # FastAPI application
 |    |    |    |-- tasks.py           # Celery tasks
 |    |    |    |-- parsers/           # Document parsers (PDF, DOCX, PPTX)
 |    |    |    |-- services/          # ChromaDB ingestion logic
 |    |    |-- tests/
|    |-- admin-api/                   # Admin console backend
 |    |    |-- app/                    # FastAPI application package
 |    |    |-- .env.example            # Environment template
 |    |    |-- create_admin.py         # Seed initial admin user
 |    |    |-- start.py                # Pre-flight diagnostics
 |    |    |-- pytest.ini              # Pytest configuration
 |    |    |-- run_auth_tests.ps1      # Windows helper for auth suite
 |    |    |-- tests/                  # Automated API tests
 |    |    |-- requirements.txt        # Python dependencies
 |    |    |-- Dockerfile              # Container image
|-- frontend/                          # Frontend applications
|    |-- admin-console/               # React admin web interface
 |    |    |-- src/                    # React components and routes
 |    |    |    |-- components/        # Reusable UI building blocks
 |    |    |    |-- pages/             # Routed pages (dashboard, users, profile)
 |    |    |    |-- services/          # API client helpers
 |    |    |-- public/                 # Static assets
 |    |    |-- README_FRONTEND.md      # Module documentation
 |    |    |-- .env.example            # Environment template
 |    |    |-- components.json         # shadcn/ui component registry
 |    |    |-- vite.config.ts          # Vite build configuration
 |    |    |-- package.json            # NPM metadata
 |    |    |    |-- styles/            # Tailwind CSS styles
 |-- infrastructure/                    # Deployment configurations
 |    |-- docker-compose.yml           # Local development stack
 |    |-- kubernetes/                  # K8s manifests
 |-- logs/                              # Application logs
 |    |-- backend/
 |    |-- frontend/
 |-- assets/                            # Static assets
```

---

## 4. Data Flow & Architecture

### Core Components

**1. Lark Bot Interface**
- Primary user interaction channel
- OAuth/SSO authentication via Lark
- Job-title-based RBAC (Functional Consultant, Developer roles)
- Slash commands and interactive cards
- Real-time message streaming

**2. Agent Orchestrator**
- Webhook event receiver from Lark Bot
- LangGraph Deep Agents for multi-step reasoning
- Tool orchestration (ChromaDB, GitHub MCP, Playwright)
- Session memory with PostgreSQL backend
- Response formatting for Lark messages

**3. Knowledge Base (ChromaDB)**
- Vector storage for documents
- Semantic similarity search
- Metadata filtering by system/module/version
- Embedding generation via OpenAI

**4. Ingestion & Query Service**
- **Document Ingestion Pipeline:**
  - Multi-format parsing (PDF via PyMuPDF, DOCX via python-docx, PPTX via python-pptx, Markdown)
  - Token-based chunking with LangChain RecursiveCharacterTextSplitter (500 tokens, 50 overlap)
  - AI-powered metadata extraction using GPT-4o-mini with explicit schema (system, module, version, topics, chunk_type)
  - OpenAI text-embedding-3-large for high-quality vector embeddings (3072 dimensions)
  - Async Celery task queue with Redis for background processing
  - Batch upsert operations to ChromaDB with job tracking and rollback
- **Query Service (Hybrid Search):**
  - BM25 keyword search for exact term matching and lexical relevance
  - Semantic similarity search via ChromaDB vector database
  - Reciprocal Rank Fusion (RRF) for intelligent merging of keyword and semantic results
  - Jina AI reranking for context-aware relevance scoring
  - Query expansion with synonyms and related terms
  - Metadata filtering for targeted search (system, module, version)
- **API Endpoints:**
  - Multi-file upload with format validation
  - Job status tracking and progress monitoring
  - Collection statistics and health checks
  - Document rollback for failed ingestions

**5. Lark Base Integration**
- Issue metadata storage
- Document ingestion audit logs
- Bidirectional sync with agent data

**6. GitHub MCP (Model Context Protocol)**
- Real-time repository search
- File retrieval and code navigation
- No embedding required (on-demand queries)

**7. Playwright Test Agent**
- Test script generation from natural language
- Automated execution via MCP
- Result capture (logs, screenshots, videos)
- Artifact delivery in Lark

**8. Admin Web Console**
- React + Vite + Tailwind frontend
- Email/password authentication (separate from Lark)
- Knowledge base management
- API key rotation per environment
- Service health monitoring
- User management with audit logs

**9. Admin API**
- FastAPI backend for admin console operations
- JWT-based authentication with access and refresh tokens
- Service health aggregation across orchestrator, ingestion, ChromaDB, MCP
- Audit logging for all mutating administrator actions

### User Interaction Flow

**Functional Consultant Flow:**
```
1. FC sends message in Lark Bot
2. Bot authenticates via Lark OAuth token
3. FC uses /issue ISSUE-1234 to load context
4. FC asks: "How do I configure GL mapping?"
5. Agent queries ChromaDB for relevant docs
6. Agent returns stepwise plan with citations
7. FC resolves issue (logged in PostgreSQL)
```

**Developer Flow:**
```
1. Developer receives escalation from FC
2. Developer asks: "Find login validation code"
3. Agent uses GitHub MCP to search repository
4. Agent returns file paths and code snippets
5. Developer requests: "Generate test for this"
6. Agent generates Playwright test script
7. Developer clicks [▶️ Run Test] button
8. Agent executes test and returns results
9. Test run logged with artifacts in PostgreSQL
```

**Admin Flow:**
```
1. Admin logs into web console
2. Admin uploads multiple documents (PDF/DOCX/PPTX/MD)
3. Ingestion Service processes documents asynchronously:
   a. Parse documents with format-specific parsers
   b. Split text into 500-token chunks with 50-token overlap
   c. Extract metadata using GPT-4o-mini (system, module, version, topics)
   d. Generate embeddings with text-embedding-3-large (3072D)
   e. Batch upsert to ChromaDB with full metadata
   f. Update job status in PostgreSQL
4. Admin monitors job progress via dashboard
5. Metadata synced to Lark Base
6. Documents immediately searchable by bot via hybrid search
```

**Query Flow:**
```
1. User asks question via Lark Bot
2. Agent Orchestrator receives query
3. Query Service performs hybrid search:
   a. BM25 keyword search (top 10 results)
   b. Semantic vector search (top 10 results)
   c. Merge with Reciprocal Rank Fusion (RRF)
   d. Rerank with Jina AI (top 5 final results)
4. Agent receives ranked, relevant context
5. Agent generates response with citations
6. Response formatted and sent to user
```

### Data Flow Diagram

```mermaid
graph TD
    A[Lark Bot Users] -->|Messages| B[Lark Platform]
    B -->|Webhooks| C[Agent Orchestrator]
    C -->|Query| D[ChromaDB]
    C -->|Fetch Issue| E[Lark Base]
    C -->|Search Code| F[GitHub MCP]
    C -->|Generate/Run Test| G[Playwright MCP]
    C -->|Store Session| H[PostgreSQL]
    
    I[Admin Web Console] -->|Upload Docs| J[Admin API]
    J -->|Process| K[Ingestion Service]
    K -->|Embed & Store| D
    K -->|Sync Metadata| E
    
    C -->|Response| B
    B -->|Display| A
```

---

## 5. Security & Access Control

### Authentication & Authorization

**Lark Bot Users (FC/Developer):**
- **Authentication:** Lark OAuth/SSO with JWT token validation
- **Authorization:** Job-title-based RBAC
  - "Functional Consultant" role: Read access to docs, issue context, conversation history
  - "Developer" role: All FC permissions + GitHub access + test execution
- **Session Management:** PostgreSQL-backed session store with token refresh

**Admin Web Console:**
- **Authentication:** Email/password with bcrypt hashing
- **Authorization:** Admin role with full system access
- **Session Management:** JWT with 1-hour expiry, refresh token rotation

**Admin API:**
- **Authentication:** Bearer tokens issued by `/api/v1/auth/login` with refresh support
- **Authorization:** `UserRole.ADMIN` enforced via FastAPI dependencies and audit middleware
- **Observability:** `/health` and `/api/v1/dashboard/*` endpoints expose aggregated service metrics
- **Rate Limiting:** Default 300 requests per minute per admin (configurable via settings)

### Model-Level Permissions

- **Conversations:** User can only access their own chat history
- **Documents:** All authenticated users have read access
- **Issues:** Filtered by user's Lark Base access permissions
- **API Keys:** Admin-only access with masked display
- **Test Runs:** Developer-only access to execution logs

### Data Isolation

- **Multi-tenant by Design:** User context isolated per Lark workspace
- **Row-Level Security:** PostgreSQL RLS policies enforce data isolation
- **API Key Scoping:** Keys scoped by environment (dev/staging/prod)

### Security Best Practices

- **Input Validation:** Pydantic models for all API inputs
- **Rate Limiting:** Token bucket algorithm per user
- **Audit Logging:** All admin actions logged with timestamp and IP
- **Secret Management:** Environment variables with Vault integration
- **HTTPS Only:** TLS 1.3 for all external communication

---

## 6. Configuration & Setup

### Prerequisites

- **Development Environment:**
  - Python 3.11+
  - Node.js 18+
  - Docker & Docker Compose
  - PostgreSQL 15+
  - Redis 7+

- **External Accounts:**
  - Lark Developer Account (for bot app creation)
  - OpenAI API Key
  - GitHub Personal Access Token (for MCP)

### Installation Steps

**1. Clone Repository**
```bash
git clone https://github.com/tbsijomar/project_clover.git
cd project_clover
```

**2. Environment Configuration**
```bash
# Copy environment template
cp .env.example .env

# Configure required variables:
# - LARK_APP_ID
# - LARK_APP_SECRET
# - OPENAI_API_KEY
# - DATABASE_URL
# - REDIS_URL
# - GITHUB_TOKEN
```

**3. Start Infrastructure Services**
```bash
cd infrastructure
docker-compose up -d postgres redis chromadb
```

**4. Initialize Database**
```bash
cd backend/agent-orchestrator
python -m alembic upgrade head
```

**5. Start Backend Services**
```bash
# Terminal 1: Agent Orchestrator
cd backend/agent-orchestrator
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Terminal 2: Ingestion Service
cd backend/ingestion-query-service
pip install -r requirements.txt

# Start Celery worker for async processing
celery -A app.tasks worker --loglevel=info --pool=solo  # Windows
# OR
celery -A app.tasks worker --loglevel=info              # Linux/Mac

# Start FastAPI service (in another terminal)
python start.py  # Pre-flight checks
uvicorn app.main:app --reload --port 7020

# Terminal 3: Admin API
cd backend/admin-api
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8002
```

> Tip: run `python start.py` for pre-flight checks and `python create_admin.py` to seed the first admin account before signing in to the console.

**6. Start Frontend**
```bash
cd frontend/admin-console
npm install
npm run dev
```

**7. Configure Lark Bot**
- Create Lark app at https://open.larksuite.com
- Set webhook URL to `https://<your-domain>/api/webhooks/lark`
- Enable bot permissions: `im:message`, `im:message:send`
- Configure OAuth redirect: `https://<your-domain>/auth/callback`

**8. Verify Installation**
- Access admin console: http://localhost:5173
- Send test message to Lark bot
- Check health endpoints:
  - Agent Orchestrator: http://localhost:8000/health
  - Ingestion Service: http://localhost:7020/health
  - Admin API: http://localhost:8002/health
- Test document upload via admin console
- Verify Celery worker is processing jobs

---

## 7. Security & Best Practices

### Error Handling

- **Graceful Degradation:** If ChromaDB is down, agent falls back to basic responses
- **Retry Logic:** Exponential backoff for external API calls (max 3 retries)
- **User-Friendly Messages:** Technical errors translated to plain language in Lark
- **Exception Logging:** All errors logged with context (user_id, request_id, stack trace)

### Performance Considerations

- **Caching Strategy:**
  - Document embeddings cached in ChromaDB
  - BM25 indices cached in memory for fast keyword search
  - Query results cached in Redis (5-minute TTL for repeated queries)
  - Lark API responses cached in Redis (5-minute TTL)
  - User sessions cached in Redis for fast lookup

- **Batch Processing:**
  - Document ingestion processed in background via Celery
  - Batch upsert to ChromaDB (50 chunks per batch)
  - Large file uploads chunked to avoid memory issues
  - Parallel processing for multiple files

- **Database Optimization:**
  - Indexed fields: `user_id`, `conversation_id`, `timestamp`, `issue_id`, `job_id`
  - Connection pooling with SQLAlchemy (pool_size=10, max_overflow=20)
  - Query optimization with EXPLAIN ANALYZE validation
  - Batch queries for metadata extraction

- **Search Optimization:**
  - BM25 pre-computed indices for fast keyword retrieval
  - Vector similarity search optimized with HNSW indices in ChromaDB
  - Parallel execution of BM25 and semantic search
  - Reranking limited to top candidates (5-10 results)

- **Rate Limiting:**
  - User: 60 requests/minute
  - Admin: 300 requests/minute
  - Webhook: 1000 requests/minute
  - Ingestion API: 10 uploads per hour per admin

### Validation & Constraints

- **Input Validation:**
  - Max message length: 4000 characters
  - File upload limits: 50MB per file, 10 files per batch
  - Supported formats: PDF, DOCX, PPTX, MD only

- **Business Logic Constraints:**
  - Conversation history limited to last 50 messages
  - Document chunks: 500 tokens with 50 token overlap
  - Test execution timeout: 5 minutes
  - Ingestion job timeout: 30 minutes per batch

---

## 8. Testing Strategy

### Unit Tests

**Backend Services:**
```bash
# Agent Orchestrator
cd backend/agent-orchestrator
pytest tests/ -v --cov=app

# Ingestion Service
cd backend/ingestion-query-service
pytest test_ingestion.py -v  # Integration tests
pytest tests/ -v --cov=app   # Full test suite

# Admin API
cd backend/admin-api
pytest -c pytest.ini -v
pwsh ./run_auth_tests.ps1  # optional Windows helper for auth suite
```

**Frontend:**
```bash
cd frontend/admin-console
npm run test
```

### Integration Tests

**API Endpoints:**
```bash
# Test webhook handling
pytest tests/integration/test_webhooks.py

# Test agent responses
pytest tests/integration/test_agent.py

# Test document ingestion
pytest tests/integration/test_ingestion.py
```

### End-to-End Tests

**Lark Bot Flow:**
```bash
# Requires test Lark account
pytest tests/e2e/test_lark_bot.py
```

**Admin Console:**
```bash
cd frontend/admin-console
npm run test:e2e
```

### Test Coverage Goals

- **Unit Tests:** ≥80% code coverage
- **Integration Tests:** All critical user flows
- **E2E Tests:** Happy path + 3 common error scenarios

---

## 9. Deployment & Configuration

### Development Environment

```bash
# Start all services with docker-compose
cd infrastructure
docker-compose up -d

# Access services:
# - Agent Orchestrator: http://localhost:8000
# - Ingestion Service: http://localhost:8001
# - Admin API: http://localhost:8002
# - Admin Console: http://localhost:5173
# - ChromaDB: http://localhost:8003
```

### Staging Environment

**Deployment Steps:**
1. Build Docker images:
   ```bash
   docker build -t project-clover/agent-orchestrator:staging backend/agent-orchestrator
   docker build -t project-clover/ingestion-service:staging backend/ingestion-service
   docker build -t project-clover/admin-api:staging backend/admin-api
   docker build -t project-clover/admin-console:staging frontend/admin-console
   ```

2. Push to container registry:
   ```bash
   docker push project-clover/agent-orchestrator:staging
   docker push project-clover/ingestion-service:staging
   docker push project-clover/admin-api:staging
   docker push project-clover/admin-console:staging
   ```

3. Deploy to Kubernetes:
   ```bash
   kubectl apply -f infrastructure/kubernetes/staging/
   ```

### Production Environment

**Pre-deployment Checklist:**
- [ ] All tests passing
- [ ] Security audit completed
- [ ] Load testing performed (≥100 concurrent users)
- [ ] Backup strategy validated
- [ ] Rollback plan documented
- [ ] Monitoring dashboards configured

**Deployment:**
```bash
# Tag production release
git tag -a v2.1.0 -m "Production release v2.1.0"

# Deploy via CI/CD pipeline (GitHub Actions)
# Pipeline automatically runs on tag push
```

### Configuration Parameters

**Environment Variables:**

**Core Services:**
- `ENV`: development | staging | production
- `LOG_LEVEL`: DEBUG | INFO | WARNING | ERROR
- `DATABASE_URL`: PostgreSQL connection string
- `REDIS_URL`: Redis connection string
- `CHROMADB_URL`: ChromaDB API endpoint

**Lark Integration:**
- `LARK_APP_ID`: Lark application ID
- `LARK_APP_SECRET`: Lark application secret

**AI Services:**
- `OPENAI_API_KEY`: OpenAI API key
- `OPENAI_MODEL_METADATA`: Model for metadata extraction (default: gpt-4o-mini)
- `OPENAI_MODEL_EMBEDDING`: Model for embeddings (default: text-embedding-3-large)

**Ingestion Service:**
- `CHUNK_SIZE`: Token count per chunk (default: 500)
- `CHUNK_OVERLAP`: Overlap between chunks (default: 50)
- `MAX_FILE_SIZE`: Maximum file size in MB (default: 50)
- `MAX_BATCH_SIZE`: Maximum files per upload (default: 10)
- `CELERY_BROKER_URL`: Redis URL for Celery
- `CELERY_RESULT_BACKEND`: Redis URL for task results

**Query Service:**
- `BM25_TOP_K`: Number of BM25 results (default: 10)
- `SEMANTIC_TOP_K`: Number of semantic results (default: 10)
- `RRF_K`: RRF constant for fusion (default: 60)
- `RERANK_TOP_K`: Final reranked results (default: 5)
- `JINA_API_KEY`: Jina AI API key for reranking

**External Integrations:**
- `GITHUB_TOKEN`: GitHub personal access token

### Post-Deployment Validation

```bash
# Check service health
curl https://api.projectclover.com/health

# Verify Lark webhook
curl -X POST https://api.projectclover.com/api/webhooks/lark \
  -H "Content-Type: application/json" \
  -d '{"challenge": "test"}'

# Check admin console
curl https://admin.projectclover.com
```

---

## 10. Extensibility Ideas

### Potential Enhancements

**Phase 2 (Q1 2026):**
- 🔄 **Auto-PR Creation:** Agent can create pull requests with generated fixes
- 📊 **Analytics Dashboard:** Pattern detection and heatmaps for common issues
- 🌐 **Multi-Language Support:** Expand beyond English documentation
- 🔗 **API Gateway:** Public API for external integrations
- 🔍 **Advanced Query Features:**
  - Multi-modal search (images, diagrams, tables)
  - Question answering with confidence scores
  - Citation tracking and source validation
  - Temporal search (find documents by date range)

**Phase 3 (Q2 2026):**
- 🧠 **Fine-tuned Models:** Custom LLM trained on organization-specific data
- 📱 **Mobile App:** Native iOS/Android clients (beyond Lark mobile)
- 🎯 **Proactive Alerts:** Bot suggests solutions before users ask
- 🔐 **Advanced RBAC:** Custom roles beyond job titles
- 📚 **Knowledge Graph:** Build relationships between documents and concepts
- 🔄 **Incremental Updates:** Real-time document updates without full reingestion

### Integration Opportunities

- **Jira/Azure DevOps:** Sync issues bidirectionally
- **Confluence/Notion:** Expanded document source support
- **Slack/Teams:** Multi-platform bot deployment
- **CI/CD Pipelines:** Trigger tests from deployment workflows
- **Monitoring Tools:** Integrate with Datadog/New Relic for alerts

---

## 11. Changelog

| Version | Date | Author | Notes |
|---------|------|--------|-------|
| 3.0.0 | 2025-11-07 | Jomar Talambayan | Supervisor-led Deep Agent orchestration, semantic+episodic memory stack, and admin console entry point shareable with Lark traffic |
| 2.2.0 | 2025-11-03 | Jomar Talambayan | Complete ingestion service POC: multi-format document parsing (PDF/DOCX/PPTX/MD), AI metadata extraction, ChromaDB vector storage, async Celery processing, query service with hybrid search (BM25 + semantic + RRF), Jina AI reranking |
| 2.1.0 | 2025-10-28 | Jomar Talambayan | Launched Admin API with JWT auth & health dashboards, delivered React admin console with Tailwind UI, seeded docs & pytest suites for administrative flows |
| 2.0.0 | 2025-10-26 | Jomar Talambayan | Major architectural update: Lark Bot as primary interface, separate Admin Console, webhook architecture, Lark Base integration, MCP for GitHub/Playwright |
| 1.0.0 | 2025-10-01 | Jomar Talambayan | Initial concept and requirements gathering |

For detailed commit-level changes, see [CHANGELOG](./CHANGELOG).

---

## 12. License

This project is licensed under the **MIT License**.

Copyright (c) 2025 TechIgnite Business Solutions

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

---

## 13. Quick Start Guide

### For Functional Consultants

1. **Access Lark Bot:**
   - Open Lark application
   - Search for "Project Clover Bot"
   - Start a conversation

2. **Load Issue Context:**
   - Type: `/issue ISSUE-1234`
   - Or click "Select Issue" button
   - Issue details will be displayed

3. **Ask Questions:**
   - Type your question naturally
   - Example: "How do I configure GL account mapping?"
   - Bot will search documentation and provide step-by-step guidance

4. **Search Past Conversations:**
   - Type: `/search payroll posting error`
   - Bot retrieves relevant past discussions

5. **Escalate to Developer:**
   - Mention developer: `@john.doe can you help with this?`
   - Escalation bundle automatically created with full context

### For Developers

1. **Receive Escalations:**
   - Get Lark notification from bot
   - Review FC conversation history and issue context

2. **Search Code:**
   - Ask: "Find the payroll validation logic"
   - Bot uses GitHub MCP to locate relevant files
   - Code snippets displayed with syntax highlighting

3. **Generate Tests:**
   - Request: "Generate test for GL posting workflow"
   - Review generated Playwright script
   - Click [▶️ Run Test] to execute

4. **Review Results:**
   - View pass/fail status in real-time
   - Download screenshots and logs
   - Re-run with modified parameters if needed

### For Administrators

1. **Access Admin Console:**
   - Navigate to: https://admin.projectclover.com
   - Login with admin credentials

2. **Upload Documentation:**
   - Go to "Knowledge Base" section
   - Drag & drop PDF/DOCX/PPTX files
   - Add metadata tags (system/module/version)
   - Monitor ingestion progress

3. **Manage API Keys:**
   - Navigate to "Settings" → "API Keys"
   - Select environment (dev/staging/prod)
   - Rotate keys as needed
   - Keys auto-reload in services

4. **Monitor System Health:**
   - Dashboard shows service status
   - View response time metrics
   - Check error rates
   - Access service logs

---

## 14. Technical Notes

### Key Functions & Logic

**Agent Orchestration (`backend/agent-orchestrator/app/services/agent.py`):**
- `create_agent_graph()` - Constructs LangGraph workflow with conditional edges
- `process_user_message()` - Main entry point for Lark messages
- `retrieve_context()` - Queries ChromaDB for relevant documents
- `execute_tool()` - Handles tool calls (GitHub MCP, Playwright, etc.)

**Supervisor & Task Execution (`backend/agent-orchestrator/app/services/nodes/supervisor_agent.py`, `task_executor.py`, `supervisor_synthesis.py`):**
- `supervisor_agent_node()` - Classifies every query into 9 types, builds execution plans, and decides whether to short-circuit to `response_builder` or delegate to specialized agents.
- `task_executor_node()` - Walks each plan, executes dependencies in order (RAG, Lark MCP, GitHub/Odoo, Playwright), and aggregates `agent_outputs`.
- `supervisor_synthesis_node()` - Performs the sole LLM response call, merges memory, RAG, and agent outputs, and injects citations before handing off to the formatter.

**Conversation Memory (`backend/agent-orchestrator/app/services/memory_service.py`, `app/services/nodes/memory_loader.py`, `memory_writer.py`, `conversation_summarizer.py`):**
- `memory_loader_node()` - Pulls semantic + episodic slices per user, enforces privacy, and prepares `_internal_memories` for the graph.
- `memory_writer_node()` - Extracts structured facts from each interaction, updates PostgreSQL tables, and tracks which memories informed the reply.
- `conversation_summarizer_node()` - Auto-summarizes every six message pairs to keep context windows under control without losing history.

**Document Ingestion (`backend/ingestion-service/app/tasks.py`):**
- `ingest_document_task()` - Celery task for async processing
- `parse_pdf()` - Extracts text from PDF files
- `chunk_text()` - Splits documents with 200-char overlap
- `generate_embeddings()` - Creates vector embeddings via OpenAI
- `store_in_chromadb()` - Persists chunks with metadata

**Lark Integration (`backend/agent-orchestrator/app/services/lark.py`):**
- `verify_webhook_signature()` - Validates Lark webhook requests
- `send_message()` - Sends formatted messages to Lark
- `fetch_issue_from_base()` - Retrieves issue data from Lark Base
- `create_interactive_card()` - Builds Lark card UI components

**Authentication (`backend/agent-orchestrator/app/services/auth.py`):**
- `validate_lark_token()` - Verifies OAuth token with Lark API
- `get_user_role()` - Maps job title to internal role
- `create_session()` - Initializes PostgreSQL-backed session

### Database Schema

**Key Tables:**
- `users` - User profiles with Lark ID mapping
- `conversations` - Chat history with timestamps
- `messages` - Individual message records
- `documents` - Metadata for ingested files
- `test_runs` - Playwright execution logs
- `api_keys` - Environment-scoped credentials

**Indexes:**
- `idx_conversations_user_id` - Fast user conversation lookup
- `idx_messages_conversation_id` - Efficient message retrieval
- `idx_test_runs_created_at` - Recent test history queries

---

## 15. Support & Contact

**Project Lead:** Jomar Talambayan  
**Email:** jomar.talambayan@techignitebusiness.com  
**Lark Group:** Project Clover Team  
**GitHub:** https://github.com/tbsijomar/project_clover

**For Issues:**
- Technical bugs: Open GitHub issue with `bug` label
- Feature requests: Open GitHub issue with `enhancement` label
- Security concerns: Email directly to project lead

**Resources:**
- [Executive Summary](./docs/[ES]ProjectClover.md)
- [Requirements Document](./docs/[SRS]ProjectClover.md)
- [MCP Integration Guide](./docs/mcp_integration.md)
- [LangGraph Patterns](./docs/langgraph_patterns.md)

---

**🍀 Project Clover - Growing Intelligence, One Conversation at a Time**
