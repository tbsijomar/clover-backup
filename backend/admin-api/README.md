# Project Clover Admin API

### **Module Documentation: `admin-api`**

#### **Document Metadata**
- **Document Version:** 1.2.0
- **Last Updated Date:** November 7, 2025
- **Current Clover Version:** 2.1.0
- **Service Build:** 3.0.0 (FastAPI)

---

#### **1. Module Overview**
**Purpose:** Provide the secure backend for the Project Clover Admin Console by centralizing identity, audit, orchestration health, and administrative insights in one FastAPI surface.

**Key Features:**
- JWT-based login with refresh tokens, strict `UserRole.ADMIN` RBAC, and disabled-account enforcement (`UserStatus`).
- `/api/v1/users`, `/api/v1/auth`, `/api/v1/audit`, and `/api/v1/dashboard` routers that cover provisioning, token refresh, audit retrieval, metrics, and service health probes.
- `health_checks.py` async clients that fan out to Agent Orchestrator, Ingestion, ChromaDB, OCR, PostgreSQL, and Redis so dashboards show latency/error-rate telemetry.
- Automatic audit logging middleware plus structured logging to `logs/backend/admin-api/YYYY_MM_DD_admin_api.log`.
- `start.py` pre-flight assistant that validates dependencies, `.env`, database reachability, and the presence of at least one admin before starting Uvicorn.

**Target Clients:** React 18 Admin Console, regression harnesses under `tests/`, and internal automation (CSV-driven auth tests, admin CLI scripts).

---

#### **2. Dependencies**
- **Python Libraries:** `fastapi`, `uvicorn[standard]`, `sqlalchemy`, `psycopg2-binary`, `alembic`, `redis`, `python-jose[cryptography]`, `passlib[bcrypt]`, `bcrypt<4.0`, `pydantic[email]`, `pydantic-settings`, `python-dotenv`, `httpx`, `aiohttp`, `python-dateutil`, `pytz`, `pytest`, `pytest-asyncio`, `pytest-cov`.
- **Runtime Services:** PostgreSQL `project_clover` (192.168.2.70:5432), optional Redis (latency cards), Agent Orchestrator, Ingestion, ChromaDB, OCR endpoints (hit through `/dashboard` health probes).
- **Tooling:** Python 3.11+, Git, Docker (for container deployments), PowerShell 7+ or Bash for scripts, OpenSSL/secrets CLI for key generation.

---

#### **3. Folder Structure**
```text
backend/admin-api
 |-- app/
 |   |-- __init__.py           # Logging bootstrap + package metadata
 |   |-- main.py               # FastAPI app, lifespan hooks, middleware
 |   |-- config.py             # Pydantic settings and helper properties
 |   |-- database.py           # SQLAlchemy engine/session helpers
 |   |-- dependencies.py       # JWT dependencies + audit middleware
 |   |-- auth.py               # Token encode/decode helpers
 |   |-- health_checks.py      # Redis/PostgreSQL async probes
 |   |-- models.py             # SQLAlchemy models (User, Conversation, etc.)
 |   |-- schemas.py            # Pydantic models returned to clients
 |   |-- routes/
 |       |-- __init__.py       # Aggregates the versioned API router
 |       |-- auth.py           # Login, refresh, password reset hooks
 |       |-- users.py          # Admin lifecycle endpoints
 |       |-- dashboard.py      # Metrics aggregations + service health
 |       |-- audit.py          # Audit log filters and pagination
 |-- tests/
 |   |-- test_auth.py          # pytest suite w/ CSV-driven cases
 |   |-- conftest.py           # Fixtures (db session, token helpers)
 |   |-- auth_test_cases.csv   # Source-of-truth scenarios
 |   |-- csv_updater.py        # Utility to sync CSV fixtures
 |   |-- README.md             # QA-specific handbook
 |-- QUICKSTART.md             # Hands-on startup guide (new)
 |-- start.py                  # Interactive setup + launch assistant
 |-- create_admin.py           # CLI to seed/rotate admin users
 |-- run_auth_tests.ps1        # Convenience wrapper for regression runs
 |-- requirements.txt          # Dependency specification
 |-- Dockerfile                # Container image definition
 |-- .env.example              # Sample configuration
```

---

#### **4. Data Flow & Architecture**
- **Core Models:** `User` (RBAC accounts), `Conversation` + `Message` (chat telemetry), `TestRun` (Playwright/QA runs), `DocumentIngestJob` (knowledge base ingestion states), `APIKey` (service auth), and `AuditLog` (immutable activity trail). `ActiveConversation`, `RecentTestRun`, and `DocumentIngestionStatus` provide read-optimized projections.
- **User Interaction Flow:** (1) Admin hits `/api/v1/auth/login`, obtains access + refresh tokens, (2) performs CRUD via `/api/v1/users` or fetches `/api/v1/dashboard/**`, (3) each mutating call logs via `AuditLogMiddleware`, (4) dashboards concurrently query PostgreSQL metrics and remote services via `httpx`, (5) responses serialize via `schemas.py` before reaching the console.
- **Data Logic Diagram:**
```mermaid
graph TD
    UI[Admin Console / CLI] -->|POST /auth/login| AUTH[Auth Router]
    AUTH -->|Verify credentials| DB[(PostgreSQL)]
    AUTH -->|JWT access + refresh| UI
    UI -->|/users, /audit| CORE[Users & Audit Routers]
    CORE --> DB
    UI -->|/dashboard/**| DASH[Dashboard Router]
    DASH --> METRICS[health_checks.py]
    METRICS -->|redis ping| REDIS[(Redis)]
    METRICS -->|httpx probes| EXT[Agent/Chroma/OCR]
    subgraph Middleware
        AUDIT[AuditLogMiddleware] --> DB
    end
```

---

#### **5. Security & Access Control**
- `HTTPBearer` + `get_current_user` decode/validate JWTs, ensure token type `access`, and reject disabled/suspended users.
- `get_current_admin_user` gates every admin router; only `UserRole.ADMIN` may mutate records, while read-only telemetry uses optional auth dependencies.
- Access windows follow config defaults: access tokens expire after 60 minutes, refresh tokens after 7 days; rotation requires `JWT_SECRET_KEY` parity between issuers and verifiers.
- `AuditLogMiddleware.log_request` records actor, action, IP, user agent, and resource metadata for all mutating endpoints except whitelisted ones (login/refresh/docs).
- Logging funnels to both stdout and `logs/backend/admin-api/` daily files, enabling SIEM ingestion with minimal extra configuration.
- Optional rate limiting toggles via `RATE_LIMIT_ENABLED`/`ADMIN_RATE_LIMIT`, complementing gateway-level throttles.

---

#### **6. Configuration & Setup**
1. **Clone & Environment**
   ```bash
   git clone git@github.com:project-clover/project_clover.git
   cd project_clover/backend/admin-api
   python -m venv .venv
   source .venv/bin/activate  # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. **Configure `.env`:** Copy `.env.example`, set `ENV`, `DEBUG`, `DATABASE_*`, `JWT_SECRET_KEY`, `CORS_ORIGINS`, and external service URLs. Use `python -c "import secrets; print(secrets.token_urlsafe(32))"` for secrets.
3. **Validate Connectivity:** `python -c "from app.database import init_db; init_db()"` ensures PostgreSQL credentials are correct.
4. **Seed Admin Users:** `python create_admin.py` prompts for name/email/password and stores a hashed credential in PostgreSQL.
5. **Start the Service:** Prefer `python start.py` (runs requirements/.env/DB/admin checks) or run `uvicorn app.main:app --reload --host 0.0.0.0 --port 7010`.
6. **Container Option:** `docker build -t project-clover-admin-api .` then `docker run --env-file .env -p 7010:7010 project-clover-admin-api`. Mount logs or use a sidecar to ship them.
7. **Need a walkthrough?** Follow `backend/admin-api/QUICKSTART.md` for screenshots, PowerShell commands, and troubleshooting tips.

---

#### **7. Security & Best Practices**
- Rotate `JWT_SECRET_KEY`, database credentials, and API keys per environment; never keep defaults from `.env.example`.
- Force TLS termination at the ingress layer and keep `DEBUG=False` + docs disabled outside local development.
- Limit PostgreSQL/Redis access to admin subnets and enable auditing on both services for parity with API logs.
- Review `/api/v1/audit` exports regularly, archive logs to immutable storage, and alert on suspicious actions (mass deactivations, token failures).
- Keep dependencies patched (`pip install -r requirements.txt --upgrade`) and rerun `pytest` + `run_auth_tests.ps1` before deploying.
- Enable infrastructure rate limiting and WAF rules to backstop API-level throttles.

---

#### **8. Testing Strategy**
- **Unit & Utility Tests:** Extend `tests/test_auth.py` with fixtures in `conftest.py` for token helpers, hashing, and validation logic; run `pytest -k auth --maxfail=1`.
- **CSV-driven Regression:** `tests/auth_test_cases.csv` + `csv_updater.py` keep login/refresh edge cases synchronized; `pwsh .\run_auth_tests.ps1` exercises all rows.
- **Integration/API Tests:** Use `pytest-asyncio` + `httpx.AsyncClient` to hit `/api/v1/users`, `/api/v1/dashboard/**`, and `/api/v1/audit` with seeded data.
- **Manual Verification:** Visit `/docs` (only with `DEBUG=True`), inspect `/health`, and test dashboard cards after toggling downstream service availability.
- **Coverage Reporting:** `pytest --cov=app --cov-report=term-missing` ensures new modules (health checks, middleware) remain covered.

---

#### **9. Deployment & Configuration**
- Base image (Python slim) builds via `Dockerfile`; set `APP_VERSION` and env vars at runtime using secrets managers (e.g., Azure Key Vault, AWS Secrets Manager).
- Configure logging mounts or ship to CloudWatch/ELK; files land under `logs/backend/admin-api/` by default.
- Run behind an API gateway that adds TLS, mTLS (if needed), and HTTP rate limiting; expose only `/health` publicly.
- Ensure the `project_clover` schema (see root `clover_schema.sql`) is loaded; Alembic is available for future migrations but not yet required.
- Horizontal scaling is stateless once JWT secrets and database connections are shared; rely on Postgres pool settings in `config.py`.

---

#### **10. Extensibility Ideas**
- Introduce scoped API keys + service accounts (non-human) leveraging the existing `APIKey` model.
- Add observer/auditor roles with read-only `/audit` and `/dashboard` access plus better pagination filters.
- Emit Prometheus metrics for login attempts, downstream latency, and audit volume to align with platform monitoring.
- Integrate webhook or Slack notifications for high-risk audit events (bulk deactivation, repeated failed logins).

---

#### **11. Changelog**
| Version | Date       | Author                    | Notes                                                |
| ------- | ---------- | ------------------------- | ---------------------------------------------------- |
| 1.2.0   | 2025-11-07 | Project Clover Docs Team  | README refreshed per SOP; added standalone QUICKSTART |
| 1.0.0   | 2025-10-26 | Jomar Talambayan          | README realigned to documentation SOP.               |

---

#### **12. License**
Internal use only - Project Clover by Research & Development.

---

#### **13. Quick Start**
1. Work through `backend/admin-api/QUICKSTART.md` for prerequisites, `.env` setup, and smoke tests.
2. Run `python start.py` to validate dependencies, DB connectivity, and admin accounts before launching.
3. Use `uvicorn app.main:app --reload --port 7010` for local dev or `docker run --env-file .env -p 7010:7010 project-clover-admin-api` for container smoke tests.
4. Confirm `/health`, `/api/v1/auth/login`, and `/api/v1/dashboard/overview` respond as expected prior to handing off to QA.
