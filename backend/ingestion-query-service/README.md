# Project Clover - Ingestion Query Service

FastAPI plus Celery service that ingests multi-format content, extracts semantic metadata, stores embeddings in ChromaDB, and exposes hybrid dense/sparse query endpoints for the rest of Project Clover.

## Document Metadata
- **Document Version:** 3.0
- **Last Updated:** 2025-11-07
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
- **Key Endpoints:** `/api/v1/upload`, `/api/v1/ingest`, `/api/v1/ingest/github`, `/api/v1/jobs/{id}`, `/api/v1/collections/{collection}/stats`, `/api/v1/query*`, `/api/v1/health`.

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
6. Validate with `curl http://localhost:7020/api/v1/health -H "Authorization: Bearer <ADMIN_JWT>"`.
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
  docker run -p 7020:7020 --env-file .env clover-ingestion-service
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
