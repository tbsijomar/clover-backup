# Agent Orchestrator Service

LangGraph-powered orchestration layer that receives Lark bot events, authenticates users, enriches requests with profile context, and produces cited answers via the Project Clover RAG stack.

## Document Metadata
- **Document Version:** 2.2.0
- **Last Updated Date:** 2025-11-07
- **Current Project Clover Release:** Q4-2025 Sprint 2

## 1. Module Overview
- **Purpose:** Provide a FastAPI service that brokers Lark webhook events into LangGraph Deep Agents, enforcing OAuth authorization, persisting memory in PostgreSQL, and coordinating RAG calls to `ingestion-query-service`.
- **Key Features:**
  - OAuth 2.0 authorization with Lark REST APIs (no SDK dependency).
  - Profile-first onboarding that stores user/company/client facts in Lark Base.
  - Intent parsing with slash-command overrides and free-form questions.
  - Profile-aware retrieval that filters knowledge grounding per user context.
  - Response builder that returns citations and optional admin web console payloads.
  - Health, diagnostics, and migration tooling for observability and upkeep.

## 2. Dependencies
- **Python Libraries:** FastAPI, Uvicorn, LangGraph, LangChain, httpx, SQLAlchemy, pgvector, psycopg2-binary, python-dotenv, pydantic, ruff/pytest (dev).
- **External Services:**
  - PostgreSQL 14+ for session, memory, and execution logs.
  - Lark REST APIs (bot, OAuth, Base) with app + tenant credentials.
  - `ingestion-query-service` (8001) for document retrieval.
  - Lark MCP server (Node.js 18+) when running Base-backed profiling prompts.
  - OpenAI or Azure OpenAI endpoint for LLM completions.
- **System Tooling:** Docker (optional), ngrok or equivalent tunnel for webhook validation, `ruff` for linting.

## 3. Folder Structure
```
backend/agent-orchestrator
├── app
│   ├── api/                 # FastAPI routers (webhooks, health, admin routes)
│   ├── services/            # Agent graph, nodes, clients, and utilities
│   ├── config.py            # Settings loader with Pydantic models
│   ├── database.py          # SQLAlchemy engine/session utilities
│   ├── main.py              # FastAPI bootstrap and router wiring
│   └── models.py            # SQLAlchemy ORM models (sessions, memories, etc.)
├── migrations/              # SQL scripts consumed by run_migrations.py
├── tests/                   # Pytest suites (webhook router, nodes, fixtures)
├── start.py                 # Entry point that runs uvicorn with config defaults
├── run_migrations.py        # Lightweight migration runner (psycopg2)
├── requirements.txt         # Locked runtime dependencies
├── Dockerfile               # Production container image definition
├── .env / .env.example      # Environment configuration (never commit secrets)
├── QUICKSTART.md            # Command-focused setup guide
└── README.md                # This document
```

## 4. Data Flow & Architecture
- **Core Models:**
  - `UserSession`: OAuth tokens, last activity, and profile metadata.
  - `Conversation` / `Message`: Threaded history with citations, retrieved docs, and memory snapshots.
  - `AgentExecution`: Node-by-node telemetry for debugging and cost tracking.
  - `SemanticMemory` / `EpisodicMemory`: Persistent facts and episodic summaries backed by pgvector.
  - `ClientProfile`: Admin-managed mapping between Lark clients and knowledge tags.
- **User Interaction Flow:**
  1. Lark pushes a webhook event → FastAPI validates signature and decrypts payload.
  2. OAuth node ensures the sender authorized the bot; unauthenticated users receive an auth link.
  3. Profile checker queries Lark Base; new users go through profiling nodes that store responses.
  4. Intent parser routes either to command handlers (e.g., `/issue`, `/search`) or to free-form query mode.
  5. RAG retriever calls `ingestion-query-service` with profile filters and memory context.
  6. Response builder composes the final answer, attaches citations, and posts back to Lark.
  7. Execution metrics and conversation context persist to PostgreSQL for future runs or audits.
- **Data Logic Diagram:**
```mermaid
graph TD
    A[Lark Event] --> B[Webhook Router]
    B --> C[OAuth Check Node]
    C -->|Authorized| D[Profile Checker]
    D -->|New User| E[Profiling Questions]
    D -->|Known User| F[Intent Parser]
    E --> F
    F --> G[RAG Retriever]
    G --> H[Response Builder]
    H --> I[Lark Reply]
    H --> J[Conversation + Memory Store]
    G --> K[Ingestion Query Service]
    D --> L[Lark Base MCP]
```

## 5. Security & Access Control
- OAuth 2.0 authorization code grant with state/nonce enforcement and encrypted tokens at rest.
- Webhook verification uses both verification token checks and signature validation with `LARK_WEBHOOK_ENCRYPT_KEY`.
- Admin-only APIs guarded by allow-listed Lark tenant IDs (see `app/api/admin_router.py`).
- Principle of least privilege for Lark Base and PostgreSQL credentials; secrets loaded only through `.env`.
- Optional MCP server pairings run as isolated Node.js processes with scoped API tokens.

## 6. Configuration & Setup
1. Provision prerequisites (Python 3.11, Node 18, PostgreSQL, running ingestion service, ngrok).
2. `cp .env.example .env` and populate Lark, OAuth, Base, DB, and LLM sections.
3. Create a virtual environment and install dependencies: `python -m venv .venv && . .venv/Scripts/activate && pip install -r requirements.txt`.
4. Run `python run_migrations.py` to apply the latest memory/session schema.
5. Start supporting services (MCP server, ingestion API) and expose port 8002 via ngrok for webhook testing.
6. Launch the service with `python start.py` or `uvicorn app.main:app --host 0.0.0.0 --port 8002 --reload`.
7. Walk through the OAuth and profiling flows, then execute `/health` and sample webhook payloads to confirm readiness.
> Need terminal-grade instructions? See `QUICKSTART.md` for detailed commands, troubleshooting, and validation scripts.

## 7. Security & Best Practices
- Centralized error handling ensures Lark never receives raw stack traces; FastAPI responses are normalized JSON.
- Rate limiting is enforced via `AGENT_TIMEOUT_SECONDS` plus httpx request timeouts to protect LLM/ingestion budgets.
- Sensitive tokens are trimmed from logs; use structured logging for auditing and rotate secrets per environment.
- pgvector-backed memory tables should be vacuumed regularly; add partial indexes when onboarding large tenants.
- Use separate `.env` files (dev/stage/prod) and secrets managers for CI/CD; never reuse OAuth state values.

## 8. Testing Strategy
- **Unit Tests:** Pytest modules under `tests/` simulate webhook payloads, admin routers, and node execution outcomes.
- **Integration Tests:** Spin up ephemeral Postgres + ingestion service, then run `pytest -m integration` (marker reserved) to cover LangGraph paths end-to-end.
- **Contract Tests:** Mock Lark REST endpoints with `responses/httpx_mock` to ensure signature handling and OAuth flows.
- **Manual QA:** Exercise OAuth, profiling, and slash commands via ngrok-exposed tunnels before cutting releases.
- **Static Analysis:** `ruff check` and `ruff format` keep code style consistent with the rest of Project Clover.

## 9. Deployment & Configuration
- **Containerization:** The provided `Dockerfile` installs dependencies, copies app code, and runs `uvicorn app.main:app`. Override `APP_MODULE` or `UVICORN_WORKERS` via env vars as needed.
- **Environment Profiles:** `ENVIRONMENT=local|staging|prod` toggles logging levels and webhook target domains.
- **Migrations:** Use `python run_migrations.py --verify-only` as part of CI, then run without flags post-deploy; `--rollback` rolls back the last batch.
- **Observability:** Forward FastAPI access logs and LangGraph node metrics to your centralized stack (e.g., Grafana Loki). Planned Prometheus exporters will expose token and latency metrics.
- **Scaling:** Run multiple uvicorn workers behind nginx; PostgreSQL should enable connection pooling (PgBouncer) once concurrency grows.

## 10. Extensibility Ideas
1. **Conversation Search Node:** Surface historical answers via pgvector similarity search and `/search` command routing.
2. **GitHub MCP Integration:** Allow agents to fetch source files or PR metadata when users ask code-level questions.
3. **Playwright MCP Automation:** Auto-generate and execute browser tests for customer issues flagged via `/issue`.
4. **Self-Service Profile Updates:** Let authorized users modify stored profiles directly from Lark rather than via admin console.
5. **LangGraph Checkpointing:** Persist node checkpoints for long-running sessions to survive restarts.

## 11. Changelog
| Version | Date       | Author        | Notes                                                                    |
| ------- | ---------- | ------------- | ------------------------------------------------------------------------ |
| 2.2.0   | 2025-11-07 | Agent Team    | Added OAuth 2.0 flow, Base-backed profiling, and updated admin router.   |
| 2.1.0   | 2025-10-20 | Agent Team    | Migrated to LangGraph Deep Agents and added ingestion-query integration. |
| 2.0.0   | 2025-09-05 | Agent Team    | Initial FastAPI orchestration layer with basic webhook + RAG support.    |

## 12. License
Internal use only. Refer to the root-level `LICENSE` for full legal terms.

## 13. Quick Start
- Follow `backend/agent-orchestrator/QUICKSTART.md` for the exact shell commands to install dependencies, run migrations, launch the service, and troubleshoot local setups.
- Keep the README handy for architecture, security, and roadmap context while iterating on new nodes or deployment targets.
