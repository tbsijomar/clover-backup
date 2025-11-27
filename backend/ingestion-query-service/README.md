# Project Clover - Ingestion Query Service

FastAPI plus Celery service that ingests multi-format content, extracts semantic metadata, stores embeddings in ChromaDB, and exposes hybrid dense/sparse query endpoints for the rest of Project Clover.

## Document Metadata
- **Document Version:** 3.1
- **Last Updated:** 2025-11-24
- **Service Version:** 3.0.0

## 1. Module Overview
- **Purpose:** Automate document and GitHub repository ingestion for Clover knowledge bases, ensuring searchable, metadata-rich paragraphs land in ChromaDB collections with consistent provenance.
- **Key Features:**
  - Multi-format parsing (Docling plus legacy fallbacks) with 500-token/50-overlap chunking.
  - Metadata extraction via GPT-4o-mini and deterministic schema enforcement.
  - High-dimensional embeddings using OpenAI `text-embedding-3-large`.
  - Background processing with Celery/Redis and PostgreSQL job tracking.
  - Hybrid retrieval (ChromaDB dense search plus BM25 plus Reciprocal Rank Fusion plus Jina reranker) exposed through `/query`, `/query/simple`, and `/query/bot`.

## 2. Dependencies
- **Python Libraries:** FastAPI, Uvicorn, SQLAlchemy, Celery[redis], langchain plus docling stack, rank-bm25, requests, python-jose, tenacity, Pydantic v2, langchain-openai, langchain-community, tiktoken, gitingest.
- **External Services:** PostgreSQL (job state and metadata audits), Redis (Celery broker and query cache), ChromaDB (vector store), OpenAI API (metadata and embeddings), Jina AI (reranker), Admin API (JWT issuance), optional GitHub token for private repos.
- **CLIs / Tools:** `redis-cli`, `celery`, `uvicorn`, `docker`, `pytest`, `black`, `ruff`.

## 3. Folder Structure
```text
backend/ingestion-query-service
|-- app/
|   |-- main.py              # FastAPI routes and dependency wiring
|   |-- tasks.py             # Celery ingestion plus GitHub ingestion pipelines
|   |-- config.py            # Pydantic Settings (env-driven)
|   |-- database.py          # SQLAlchemy engine and session helpers
|   |-- models.py            # DocIngestJob ORM model
|   |-- parsers/             # Docling plus legacy parser adapters
|   |-- services/            # Chunking, metadata, embeddings, Chroma, query orchestration
|   |-- schemas.py           # Pydantic request/response models
|-- migrations/              # Raw SQL migrations plus verification scripts
|-- tests/                   # Pytest suites for ingestion and services
|-- requirements.txt         # Runtime dependencies
|-- start.py / start.ps1     # Local dev bootstrap scripts
|-- Dockerfile               # Service container definition
|-- QUICKSTART.md            # Hands-on setup guide (<=250 lines)
`-- ARCHITECTURE.md          # Deep dive diagrams and decisions
```

## 4. Data Flow & Architecture
- **Core Models:**
  - `DocIngestJob`: persists filename, format, state machine fields, chunk counters, and Celery tracking IDs.
  - `UploadFileResponse`, `IngestionJobRequest`, `QueryRequest/Response`: enforce API contracts.
- **Ingestion Pipeline:** upload -> parse (`parser_factory` selecting Docling or PyMuPDF or python-docx) -> chunk (`chunking_service`) -> metadata (`metadata_extractor` calling GPT-4o-mini) -> embeddings (`embedding_service` calling OpenAI) -> vector upsert (`chromadb_service`) -> job audit in Postgres.
- **Query Pipeline:** optional query expansion (GPT-4o-mini) -> dense search (ChromaDB multi-query) -> sparse search (BM25 over cached corpus) -> Reciprocal Rank Fusion -> Jina reranking -> Redis caching.
- **Mermaid Overview:**
```mermaid
graph TD
    A[Upload API] --> B[DocIngestJob row]
    B --> C[Celery process_document]
    C --> D[Parsers]
    D --> E[Chunking and Metadata]
    E --> F[OpenAI Embeddings]
    F --> G[ChromaDB Collection]
    G --> H[Query Service]
    H --> I[/api/v1/query, /query/bot]
```

## 4a. API Endpoints & Usage

### Base URL
- **Local Dev:** `http://localhost:7040`
- **Production:** `http://192.168.2.70:8040
- **API Prefix:** `/api/v1`

### Ingestion Endpoints

#### 1. Upload Files
```http
POST /api/v1/upload
Authorization: Bearer <ADMIN_JWT>
Content-Type: multipart/form-data

files: [file1.pdf, file2.docx]
collection_name: "my_collection" (optional)
```
**Returns:** Array of `{job_id, filename, status, message}`

#### 2. Start Ingestion
```http
POST /api/v1/ingest
Authorization: Bearer <ADMIN_JWT>
Content-Type: application/json

{
  "job_id": "uuid-from-upload",
  "collection_name": "my_collection",
  "user_role": "engineer",
  "additional_metadata": {"department": "IT"}
}
```
**Returns:** `{job_id, status, message}`

#### 3. Ingest GitHub Repository
```http
POST /api/v1/ingest/github
Authorization: Bearer <ADMIN_JWT>
Content-Type: application/json

{
  "repo_url": "https://github.com/owner/repo",
  "collection_name": "my_collection",
  "branch": "main",
  "include_patterns": ["*.py", "*.md"],
  "exclude_patterns": ["tests/*", "*.log"],
  "user_role": "developer",
  "system": "backend"
}
```
**Returns:** `{job_id, repo_url, status, message}`

### Job Management Endpoints

#### 4. Get All Jobs
```http
GET /api/v1/jobs
Authorization: Bearer <ADMIN_JWT>
```
**Returns:** Array of job statuses

#### 5. Get Job Status
```http
GET /api/v1/jobs/{job_id}
Authorization: Bearer <ADMIN_JWT>
```
**Returns:** `{job_id, status, files, progress, created_at, completed_at, error}`

#### 6. Retry Failed Job
```http
POST /api/v1/jobs/{job_id}/retry
Authorization: Bearer <ADMIN_JWT>
```
**Returns:** `{message, job_id, status}`

#### 7. Delete Job (Rollback)
```http
DELETE /api/v1/jobs/{job_id}
Authorization: Bearer <ADMIN_JWT>
```
**Returns:** `{message, job_id, collection}`

### Query Endpoints

#### 8. Hybrid Query (Full Pipeline)
```http
POST /api/v1/query
Authorization: Bearer <ADMIN_JWT>
Content-Type: application/json

{
  "query": "How to deploy the service?",
  "collection_name": "my_collection",
  "top_k": 10,
  "filters": {"user_role": "engineer"}
}
```
**Pipeline:** Query Expansion → Dense Search → BM25 → RRF → JINA Reranker  
**Returns:** `{query, expanded_queries, results[], total_results, processing_time_ms, cache_hit}`

#### 9. Simple Query (Dense Only)
```http
POST /api/v1/query/simple
Authorization: Bearer <ADMIN_JWT>
Content-Type: application/json

{
  "query": "deployment steps",
  "collection_name": "my_collection",
  "top_k": 5
}
```
**Pipeline:** Dense Search only (fast, no expansion/BM25/reranking)  
**Returns:** Same as hybrid query

#### 10. Bot Query (For Agent Orchestrator)
```http
POST /api/v1/query/bot
Authorization: Bearer <BOT_API_SECRET>
Content-Type: application/json

{
  "query": "user authentication flow",
  "collection_name": "my_collection",
  "top_k": 10
}
```
**Pipeline:** Same as hybrid query  
**Auth:** Uses `BOT_API_SECRET` instead of admin JWT

### Utility Endpoints

#### 11. Collection Stats
```http
GET /api/v1/collections/{collection_name}/stats
Authorization: Bearer <ADMIN_JWT>
```
**Returns:** `{collection_name, document_count, metadata}`

#### 12. Health Check
```http
GET /api/v1/health
Authorization: Bearer <ADMIN_JWT>
```
**Returns:** `{status, chromadb_connected, redis_connected, database_connected}`

### Usage Examples

**Complete Ingestion Flow with Admin-Defined Metadata Tags:**
```bash
# 1. Upload file
curl -X POST http://localhost:7040/api/v1/upload \
  -H "Authorization: Bearer $ADMIN_JWT" \
  -F "files=@deployment-guide.pdf" \
  -F "collection_name=technical_docs"

# Response: {"job_id": "abc-123", "filename": "deployment-guide.pdf", "status": "pending"}

# 2. Start ingestion with custom metadata tags (set by admin)
curl -X POST http://localhost:7040/api/v1/ingest \
  -H "Authorization: Bearer $ADMIN_JWT" \
  -H "Content-Type: application/json" \
  -d '{
    "job_id": "abc-123",
    "collection_name": "technical_docs",
    "user_role": "devops",
    "additional_metadata": {
      "department": "infrastructure",
      "system": "kubernetes",
      "environment": "production",
      "document_type": "deployment_guide",
      "classification": "internal",
      "team": "platform",
      "region": "us-west-2"
    }
  }'

# 3. Check status
curl http://localhost:7040/api/v1/jobs/abc-123 \
  -H "Authorization: Bearer $ADMIN_JWT"

# 4. Query using the admin-defined metadata tags
curl -X POST http://localhost:7040/api/v1/query \
  -H "Authorization: Bearer $ADMIN_JWT" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "how to deploy to production",
    "collection_name": "technical_docs",
    "top_k": 5,
    "filters": {
      "user_role": "devops",
      "department": "infrastructure",
      "system": "kubernetes",
      "environment": "production"
    }
  }'
```

**Ingestion with Role-Based Access Tags:**
```bash
# Ingest HR Policy Document with access restrictions
curl -X POST http://localhost:7040/api/v1/ingest \
  -H "Authorization: Bearer $ADMIN_JWT" \
  -H "Content-Type: application/json" \
  -d '{
    "job_id": "hr-doc-456",
    "collection_name": "company_policies",
    "user_role": "hr_manager",
    "additional_metadata": {
      "department": "human_resources",
      "access_level": "confidential",
      "policy_type": "compensation",
      "effective_date": "2025-01-01",
      "approval_status": "approved"
    }
  }'

# Query restricted to HR managers only
curl -X POST http://localhost:7040/api/v1/query \
  -H "Authorization: Bearer $ADMIN_JWT" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "salary adjustment guidelines",
    "collection_name": "company_policies",
    "top_k": 10,
    "filters": {
      "user_role": "hr_manager",
      "access_level": "confidential"
    }
  }'
```

**GitHub Ingestion with Custom Metadata Tags:**
```bash
# Ingest backend service repository with detailed tags
curl -X POST http://localhost:7040/api/v1/ingest/github \
  -H "Authorization: Bearer $ADMIN_JWT" \
  -H "Content-Type: application/json" \
  -d '{
    "repo_url": "https://github.com/company/backend-services",
    "collection_name": "codebase",
    "branch": "main",
    "include_patterns": ["*.py", "*.md", "*.yaml"],
    "exclude_patterns": ["tests/*", "__pycache__/*"],
    "user_role": "backend_engineer",
    "system": "microservices",
    "metadata_tags": [
      "python",
      "fastapi",
      "postgresql",
      "redis"
    ],
    "additional_metadata": {
      "service_name": "user-auth-service",
      "team": "identity",
      "tech_stack": "python-fastapi",
      "maintained_by": "platform-team"
    }
  }'

# Query the ingested codebase using admin-defined tags
curl -X POST http://localhost:7040/api/v1/query \
  -H "Authorization: Bearer $ADMIN_JWT" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "authentication middleware implementation",
    "collection_name": "codebase",
    "top_k": 10,
    "filters": {
      "system": "microservices",
      "service_name": "user-auth-service",
      "user_role": "backend_engineer"
    }
  }'
```

**Multi-Document Ingestion with Different Access Levels:**
```bash
# Scenario: Ingest multiple documents with different access tags

# 1. Public documentation (accessible by all)
curl -X POST http://localhost:7040/api/v1/ingest \
  -H "Authorization: Bearer $ADMIN_JWT" \
  -H "Content-Type: application/json" \
  -d '{
    "job_id": "public-001",
    "collection_name": "knowledge_base",
    "user_role": "public",
    "additional_metadata": {
      "access_level": "public",
      "category": "getting_started",
      "audience": "all_users"
    }
  }'

# 2. Developer documentation (accessible by developers)
curl -X POST http://localhost:7040/api/v1/ingest \
  -H "Authorization: Bearer $ADMIN_JWT" \
  -H "Content-Type: application/json" \
  -d '{
    "job_id": "dev-002",
    "collection_name": "knowledge_base",
    "user_role": "developer",
    "additional_metadata": {
      "access_level": "internal",
      "category": "api_reference",
      "audience": "developers",
      "requires_training": false
    }
  }'

# 3. Executive reports (restricted access)
curl -X POST http://localhost:7040/api/v1/ingest \
  -H "Authorization: Bearer $ADMIN_JWT" \
  -H "Content-Type: application/json" \
  -d '{
    "job_id": "exec-003",
    "collection_name": "knowledge_base",
    "user_role": "executive",
    "additional_metadata": {
      "access_level": "confidential",
      "category": "financial_reports",
      "audience": "c_suite",
      "requires_training": true,
      "compliance": "sox"
    }
  }'

# Query based on access level
# Public query (returns only public docs)
curl -X POST http://localhost:7040/api/v1/query \
  -H "Authorization: Bearer $ADMIN_JWT" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "getting started guide",
    "collection_name": "knowledge_base",
    "filters": {
      "access_level": "public"
    }
  }'

# Developer query (returns internal dev docs)
curl -X POST http://localhost:7040/api/v1/query \
  -H "Authorization: Bearer $ADMIN_JWT" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "API authentication endpoints",
    "collection_name": "knowledge_base",
    "filters": {
      "user_role": "developer",
      "category": "api_reference"
    }
  }'

# Executive query (returns confidential reports)
curl -X POST http://localhost:7040/api/v1/query \
  -H "Authorization: Bearer $ADMIN_JWT" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "quarterly revenue analysis",
    "collection_name": "knowledge_base",
    "filters": {
      "user_role": "executive",
      "access_level": "confidential",
      "compliance": "sox"
    }
  }'
```

**Bot Query with Admin-Defined Metadata Tags:**
```bash
# Bot queries using metadata tags set during ingestion

# 1. Query production deployment docs (devops role)
curl -X POST http://localhost:7040/api/v1/query/bot \
  -H "Authorization: Bearer $BOT_API_SECRET" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "kubernetes deployment rollback procedure",
    "collection_name": "technical_docs",
    "top_k": 10,
    "filters": {
      "user_role": "devops",
      "system": "kubernetes",
      "environment": "production",
      "document_type": "deployment_guide"
    }
  }'

# 2. Query backend codebase (developer role)
curl -X POST http://localhost:7040/api/v1/query/bot \
  -H "Authorization: Bearer $BOT_API_SECRET" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "user authentication implementation",
    "collection_name": "codebase",
    "top_k": 15,
    "filters": {
      "user_role": "backend_engineer",
      "system": "microservices",
      "service_name": "user-auth-service",
      "team": "identity"
    }
  }'

# 3. Query API documentation (multiple filters)
curl -X POST http://localhost:7040/api/v1/query/bot \
  -H "Authorization: Bearer $BOT_API_SECRET" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "REST API endpoint specifications",
    "collection_name": "knowledge_base",
    "top_k": 10,
    "filters": {
      "user_role": "developer",
      "category": "api_reference",
      "access_level": "internal",
      "audience": "developers"
    }
  }'

# 4. Query with source type filter (GitHub repos only)
curl -X POST http://localhost:7040/api/v1/query/bot \
  -H "Authorization: Bearer $BOT_API_SECRET" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "configuration files and environment variables",
    "collection_name": "codebase",
    "top_k": 5,
    "filters": {
      "source_type": "github_repository",
      "tech_stack": "python-fastapi",
      "maintained_by": "platform-team"
    }
  }'

# 5. Query with compliance requirements
curl -X POST http://localhost:7040/api/v1/query/bot \
  -H "Authorization: Bearer $BOT_API_SECRET" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "financial data handling procedures",
    "collection_name": "knowledge_base",
    "top_k": 8,
    "filters": {
      "user_role": "executive",
      "compliance": "sox",
      "access_level": "confidential",
      "requires_training": true
    }
  }'

# 6. Query by team and region
curl -X POST http://localhost:7040/api/v1/query/bot \
  -H "Authorization: Bearer $BOT_API_SECRET" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "infrastructure provisioning scripts",
    "collection_name": "technical_docs",
    "top_k": 10,
    "filters": {
      "team": "platform",
      "region": "us-west-2",
      "classification": "internal",
      "system": "kubernetes"
    }
  }'
```

**Admin-Defined Metadata Tags Reference:**

**Standard Tags** (set via `user_role` parameter):
- `user_role`: Primary access control (e.g., "developer", "devops", "hr_manager", "executive", "public")

**Custom Tags** (set via `additional_metadata` object):
- **Access & Security:**
  - `access_level`: "public", "internal", "confidential", "restricted"
  - `classification`: "public", "internal", "confidential"
  - `compliance`: "sox", "gdpr", "hipaa", "pci-dss"
  - `requires_training`: true/false
  
- **Organizational:**
  - `department`: "infrastructure", "human_resources", "engineering", "finance"
  - `team`: "platform", "identity", "data", "devops"
  - `audience`: "all_users", "developers", "c_suite", "managers"
  
- **Technical:**
  - `system`: "kubernetes", "microservices", "backend", "frontend", "database"
  - `service_name`: Specific service identifier
  - `tech_stack`: "python-fastapi", "react-typescript", "java-spring"
  - `environment`: "production", "staging", "development"
  
- **Content Type:**
  - `document_type`: "deployment_guide", "api_reference", "policy", "report"
  - `category`: "getting_started", "api_reference", "financial_reports"
  - `source_type`: "document", "github_repository" (auto-set)
  
- **Metadata:**
  - `region`: "us-west-2", "eu-central-1", "ap-southeast-1"
  - `maintained_by`: "platform-team", "security-team"
  - `effective_date`: ISO 8601 date string
  - `approval_status`: "draft", "approved", "archived"

**Query Filter Operators** (ChromaDB):
- `{"field": "value"}` - Exact match
- `{"field": {"$eq": "value"}}` - Equals
- `{"field": {"$ne": "value"}}` - Not equals
- `{"field": {"$contains": "substring"}}` - Contains substring
- `{"field": {"$in": ["val1", "val2"]}}` - In list
- `{"field": {"$nin": ["val1", "val2"]}}` - Not in list
- `{"field": {"$gt": value}}` - Greater than (numbers/dates)
- `{"field": {"$gte": value}}` - Greater than or equal
- `{"field": {"$lt": value}}` - Less than
- `{"field": {"$lte": value}}` - Less than or equal

**Common Metadata Filter Patterns:**
- `user_role`: Filter by role (e.g., "developer", "engineer", "admin")
- `system`: Filter by system/component (e.g., "backend", "frontend", "database")
- `department`: Filter by department (e.g., "platform", "devops", "qa")
- `source_type`: Filter by source ("document", "github_repository")
- `filename`: Filter by filename patterns using `$contains`, `$eq`, etc.
- `created_at`: Filter by timestamp ranges

## 5. Security & Access Control
- **Authentication:** Admin-facing routes depend on `get_current_admin_user`, which verifies JWT tokens issued by `admin-api`. Bot-specific queries use `Authorization: Bearer <BOT_API_SECRET>` validated by `verify_bot_secret`.
- **Authorization:** `user_role` metadata tags each chunk, enabling downstream filtering by role or department; `additional_metadata` is sanitized before Chroma writes.
- **Transport Protections:** Enable HTTPS and locked-down CORS origins outside dev (`settings.DEBUG=False` disables swagger UI by default).
- **File Handling:** Uploads are restricted to `.pdf`, `.docx`, `.pptx`, `.md` and capped by `MAX_FILE_SIZE`. Files land in `UPLOAD_DIR` with UUID prefixes to avoid collisions.
- **Secrets Management:** `.env` contains OpenAI, Jina, Redis, Postgres, JWT, and bot secrets; never commit the file. Production deployments should source these from the secret manager selected by infrastructure (Azure Key Vault or AWS Secrets Manager).

## 6. Configuration & Setup
1. Copy `.env.example` to `.env`, then fill keys (`OPENAI_API_KEY`, `DATABASE_*`, `REDIS_*`, `CHROMADB_*`, `JWT_SECRET_KEY`, `BOT_API_SECRET`, `JINA_API_KEY`).
2. Create and activate a Python 3.11 virtual environment, then run `pip install -r requirements.txt`.
3. Run `python migrations/run_migration.py` (or `verify_and_fix.py`) against the shared Postgres instance.
4. Start infrastructure: Redis, ChromaDB, and (optionally) the admin API.
5. Launch services via `python start.py` or run Uvicorn plus Celery manually.
6. Validate with `curl http://localhost:7040/api/v1/health -H "Authorization: Bearer <ADMIN_JWT>"`.
Detailed automation is documented in `QUICKSTART.md`.

## 7. Security & Best Practices
- **Input Validation:** Pydantic schemas guard request payloads; maintain explicit allowed metadata fields when extending schemas.
- **Error Handling:** Celery tasks wrap each stage, persist errors in `DocIngestJob.error_message`, and bubble meaningful HTTP errors from FastAPI.
- **Rate and Cost Controls:** Metadata extraction temperature 0 avoids hallucinations; `MAX_RETRIES` plus exponential backoff in `tenacity` protects upstream OpenAI usage.
- **Performance:** `chunking_service` enforces token-aware splits to stay under embedding limits; `BATCH_SIZE` prevents massive writes to ChromaDB.
- **Observability:** Logging uses JSON format (configurable via `.env`) so Loki/ELK stacks can ingest structured traces.

## 8. Testing Strategy
- **Unit Tests:** `pytest tests -q` covers parsers, metadata sanitizers, job lifecycle transitions, and query fusion logic (BM25, RRF, caching).
- **Integration Tests:** Use `pytest -m integration` (if markers exist) after standing up Redis/ChromaDB containers; run before tagging releases.
- **Manual Validation:** Upload sample files, trigger ingestion, and verify `/api/v1/jobs/{id}` plus `/query/simple` for deterministic output.
- **CI Hooks:** Enforce `black --check app`, `ruff check app`, and `pytest` prior to merge; optionally add markdownlint for doc edits.

## 9. Deployment & Configuration
- **Container Build:**
  ```bash
  docker build -t clover-ingestion-service .
  docker run -p 7040:7040 --env-file .env clover-ingestion-service
  ```
- **Runtime Options:** Override host/port with `APP_NAME`, `HOST`, `PORT` env vars; toggle docs via `DEBUG`.
- **Process Supervision:** `start.py` orchestrates Redis health checks, Celery, and Uvicorn for local dev. In production, run Celery workers and Uvicorn/Gunicorn under systemd, Docker Compose, or Kubernetes Deployments with horizontal scaling for `/query`.
- **Migrations:** Use the raw SQL scripts under `migrations/` until Alembic is introduced; each release must document new files in this folder.

## 10. Extensibility Ideas
- Add virus scanning or ClamAV hooks before parsing uploads.
- Introduce automatic language detection and route non-English content through locale-specific chunkers.
- Persist OpenAI/Jina costs per job for observability dashboards.
- Implement streaming ingestion progress via WebSockets or Server-Sent Events.
- Support optional Azure OpenAI or AWS Bedrock backends selected per collection.

## 11. Changelog
| Version | Date       | Author        | Notes                                   |
| ------- | ---------- | ------------- | --------------------------------------- |
| 3.1     | 2025-11-24 | Platform Team | Updated endpoints and usage documentation. |
| 3.0     | 2025-11-07 | Platform Team | Added GitHub ingestion and hybrid queries. |
| 2.6     | 2025-10-15 | Platform Team | Switched to Docling parser stack.       |
| 2.0     | 2025-09-01 | Platform Team | Initial FastAPI plus Celery rewrite.    |

## 12. License
Internal-only intellectual property. Do not distribute outside Project Clover without written approval from the Chief Architect.

## 13. Quick Start
Minimal commands:
```bash
cd backend/ingestion-query-service
python -m venv .venv && .\.venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env  # fill secrets
python migrations/run_migration.py
python start.py
```
Then upload a sample file using `/api/v1/upload` followed by `/api/v1/ingest`, and run `/api/v1/query/simple` to confirm retrieval. For complete walkthroughs (GitHub ingestion, bot queries, troubleshooting), read `QUICKSTART.md`.
