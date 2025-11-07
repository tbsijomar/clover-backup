# Agent Orchestrator Quickstart

Fast path for running the LangGraph-based Agent Orchestrator locally. Use the full `README.md` for architecture, data flow, and extensibility guidance.

## Who Should Use This
- Backend engineers wiring Project Clover services.
- QA or solutions engineers verifying Lark bot behaviour.
- DevOps engineers provisioning lower environments.

## 1. Pre-Flight Checklist
- Python 3.11 with `pip` and `venv`.
- Node.js 18+ for running the Lark MCP server when profile enrichment is enabled.
- PostgreSQL 14+ instance reachable from your workstation.
- Running `ingestion-query-service` (port `8001` by default) for RAG calls.
- Lark Developer account with Bot, OAuth, and Base access (client ID/secret plus Base table tokens).
- `OPENAI_API_KEY` (or Azure/Open-source LLM endpoint) if you intend to execute full agent flows.

## 2. Environment Setup
```bash
cd backend/agent-orchestrator
python -m venv .venv
. .venv/Scripts/activate  # use source .venv/bin/activate on macOS/Linux
pip install --upgrade pip
pip install -r requirements.txt
```

Create a working copy of the environment template:
```bash
cp .env.example .env
```

Fill in, at minimum, the following blocks inside `.env`:
- **Lark App**: `LARK_APP_ID`, `LARK_APP_SECRET`, `LARK_WEBHOOK_VERIFICATION_TOKEN`, `LARK_WEBHOOK_ENCRYPT_KEY`.
- **OAuth**: `LARK_OAUTH_REDIRECT_URI`, `LARK_OAUTH_SCOPES`, `LARK_OAUTH_STATE_TTL`.
- **Lark Base**: `LARK_BASE_APP_TOKEN`, `LARK_BASE_TABLE_ID`, `LARK_BASE_PROFILE_VIEW_ID`.
- **Database**: `DATABASE_HOST`, `DATABASE_PORT`, `DATABASE_NAME`, `DATABASE_USER`, `DATABASE_PASSWORD`.
- **Agent Runtime**: `OPENAI_API_KEY`, `INGESTION_SERVICE_URL`, `AGENT_TIMEOUT_SECONDS`, `HOST`, `PORT`.

> Tip: Keep `.env` scoped per environment and never commit credentials. Use `.env.staging`, `.env.prod`, etc., plus a secrets manager in CI.

## 3. Database Preparation
1. Ensure PostgreSQL is running and that the configured user can create tables.
2. Seed or verify the database schema with the provided migration runner:
   ```bash
   python run_migrations.py            # applies migrations in order
   # optional checks
   python run_migrations.py --verify-only
   python run_migrations.py --rollback # reverts last batch
   ```
3. Inspect the `migrations/` directory if you need to audit changes before applying.

## 4. External Service Hooks
- **Ingestion Query Service**: confirm `curl http://localhost:8001/api/v1/health` returns `ok`.
- **Lark Bot Webhook**: expose your local port (8002) via `ngrok http 8002` and register the HTTPS webhook in the Lark developer console.
- **OAuth Redirect**: match `LARK_OAUTH_REDIRECT_URI` with your tunnel URL plus `/oauth/callback`.
- **Lark Base**: verify the service account has read/write access to the user profile table; store the app token/table ID in `.env`.
- **MCP Server (Optional)**:
  ```bash
  npm install -g @larksuiteoapi/mcp-server-lark
  mcp-server-lark --help
  ```

## 5. Run the Service
```bash
. .venv/Scripts/activate
python start.py           # uses app.config settings
# or run uvicorn directly for fine-grained control
uvicorn app.main:app --host 0.0.0.0 --port 8002 --reload
```

Startup checklist:
- `INFO` logs should show database connectivity and registered LangGraph nodes.
- `GET /api/v1/health` must return `{"status":"ok"}`.
- `POST /webhooks/lark/events` should log signature verification before dispatching nodes.

## 6. Manual Validation
1. Trigger the OAuth flow by messaging the bot without prior authorization; confirm the auth link arrives and the callback stores tokens.
2. Allow the orchestrator to ask profiling questions once; ensure records appear in Lark Base and the service caches the profile.
3. Send a slash command (e.g., `/client <name>`) and observe the RAG retrieval against ingestion-query-service.
4. Confirm all responses include citation blocks when contextual docs are found.

## 7. Test & QA Commands
```bash
pytest tests -q                         # backend tests (expand as the suite grows)
pytest tests/test_admin_router.py -k health
curl http://localhost:8002/api/v1/health
curl -X POST http://localhost:8002/webhooks/lark/events `
  -H "Content-Type: application/json" `
  -d @tests/fixtures/sample_event.json
```

Recommended local linting:
```bash
ruff check app tests
ruff format app tests
```

## 8. Troubleshooting Cheatsheet
- **401 during OAuth callback**: Ensure the redirect URI in Lark console matches `.env` exactly and your tunnel is still active.
- **Webhook signature errors**: Double-check `LARK_WEBHOOK_ENCRYPT_KEY` and `LARK_WEBHOOK_VERIFICATION_TOKEN`; regenerate secrets if compromised.
- **`INGESTION_SERVICE_URL` timeouts**: Start `backend/ingestion-query-service` or point to a reachable environment.
- **`psycopg2` import failure**: Install OS-level PostgreSQL headers (`brew install postgresql` or `sudo apt install libpq-dev`) before reinstalling dependencies.
- **No profile questions asked**: Confirm the Base table is reachable and the MCP server is configured; failures appear in `ProfileChecker` logs.

## 9. Next Steps
- Review `README.md` for architecture, security, and extensibility guidelines.
- Wire logs/metrics into your centralized observability stack before deploying to shared environments.
- Coordinate with the Admin API team for shared OAuth secrets and webhook routing if running multiple environments.
