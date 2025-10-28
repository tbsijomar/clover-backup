# Project Clover Admin API

### **Module Documentation: `admin-api`**

#### **Document Metadata**
- **Document Version:** 1.1.0
- **Last Updated Date:** October 28, 2025
- **Current Clover Version:** 2.1.0

---

#### **1. Module Overview**
- **Purpose:** The Admin API powers the Project Clover admin console, exposing secure endpoints for identity, user lifecycle, health diagnostics, and audit reporting across the platform.
- **Key Features:**
  - JWT-based authentication with refresh tokens and admin-only RBAC.
  - User provisioning, invitation, deactivation, and audit log retrieval via REST endpoints.
  - Dashboard metrics that poll dependent services (Agent Orchestrator, Ingestion, ChromaDB, OCR) and surface latency KPIs.
  - Comprehensive audit logging with IP, user agent, and resource metadata for every mutating call.
- **Target Clients:** Project Clover Admin Console (React 18) and internal automation tooling.

---

#### **2. Dependencies**
- **Python Libraries:** `fastapi`, `uvicorn[standard]`, `sqlalchemy`, `psycopg2-binary`, `alembic`, `python-jose[cryptography]`, `passlib[bcrypt]`, `pydantic[email]`, `pydantic-settings`, `python-dotenv`, `httpx`, `aiohttp`, `python-dateutil`, `pytz`.

---

#### **3. Folder Structure**
```text
backend/admin-api
 |-- app/
 |   |-- __init__.py              # Package marker
 |   |-- main.py                  # FastAPI application entry point
 |   |-- config.py                # Environment-driven configuration settings
 |   |-- database.py              # SQLAlchemy engine/session lifecycle
 |   |-- dependencies.py          # Authentication dependencies and audit helpers
 |   |-- auth.py                  # JWT utilities and password helpers
 |   |-- models.py                # SQLAlchemy models aligned with clover_schema.sql
 |   |-- schemas.py               # Pydantic request/response schemas
 |   |-- routes/                  # API routers grouped by domain
 |       |-- auth.py              # Login, token refresh, password reset
 |       |-- users.py             # Admin user management endpoints
 |       |-- dashboard.py         # Metrics aggregation and service health checks
 |       |-- audit.py             # Audit log retrieval endpoints
 |-- .env.example                 # Sample environment configuration
 |-- requirements.txt             # Python dependencies lock
 |-- Dockerfile                   # Container image definition
 |-- start.py                     # Interactive quick start checks and launcher
 |-- create_admin.py              # Utility for seeding the first admin user
 |-- IMPLEMENTATION_SUMMARY.md    # Engineering notes about business rules
 |-- README.md                    # Module documentation (this file)
```

---

#### **4. Data Flow & Architecture**
- **Core Models:** `User` (RBAC accounts with Lark attributes), `Conversation` and `Message` (chat audit trail), `TestRun` (Playwright executions), `DocumentIngestJob` (knowledge base ingestion status), `APIKey` (credential vault), and `AuditLog` (admin activity tracking).
- **User Interaction Flow:** Admins authenticate via `/api/v1/auth/login`, receive JWT access/refresh tokens, then manage users, monitor health dashboards, and inspect audit logs through protected endpoints. Each mutating request records an audit entry that can be queried under `/api/v1/audit`.
- **Data Logic Diagram:**
```mermaid
graph TD
    A[Admin Console / CLI] -->|POST /api/v1/auth/login| B(Auth Router)
    B -->|Verify credentials| C[(PostgreSQL)]
    B -->|Issue JWT tokens| A
    A -->|CRUD /api/v1/users| D(User Router)
    D --> C
    A -->|GET /api/v1/dashboard/*| E(Dashboard Router)
    E -->|Health probes| F[Agent & Ingestion Services]
    E --> C
    A -->|GET /api/v1/audit| G(Audit Router)
    G --> C
    subgraph Middleware
        H[AuditLogMiddleware] --> C
    end
```

---

#### **5. Security & Access Control**
- **Access Control:** JWT-based authentication enforced by `HTTPBearer` with `get_current_user` and `get_current_admin_user` dependencies; only `UserRole.ADMIN` may invoke management endpoints.
- **Public vs. Authenticated Access:** `/health`, `/` root, and OpenAPI docs (when `DEBUG=True`) are unauthenticated; all `/api/v1/**` routes require a valid access token with active status.
- **Audit Coverage:** Mutating operations automatically persist audit records including actor, resource, IP, and user agent; manual logging helpers are available for custom events.

---

#### **6. Configuration & Setup**
1. **Prerequisites:** Python 3.11+, access to PostgreSQL `project_clover` database at `192.168.2.70:5432`, and network reachability to dependent services for health checks.
2. **Install Dependencies:**
   ```bash
   cd backend/admin-api
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. **Configure Environment:**
   ```bash
   cp .env.example .env
   # Update JWT_SECRET_KEY and override database credentials for your environment
   ```
4. **Verify Connectivity:**
   ```bash
   python -c "from app.database import init_db; init_db()"
   ```
5. **Create Initial Admin (if none exists):**
   ```bash
   python create_admin.py
   ```
6. **Run the API in Development:**
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 7010
   # or use the interactive helper
   python start.py
   ```
7. **Optional Docker Build:**
   ```bash
   docker build -t project-clover-admin-api .
   docker run --env-file .env -p 7010:7010 project-clover-admin-api
   ```

---

#### **7. Security & Best Practices**
- Rotate `JWT_SECRET_KEY` per environment and store secrets in a vault (e.g., AWS Secrets Manager).
- Force HTTPS/TLS termination and set `DEBUG=False` in staging and production.
- Apply network policies so only trusted subnets reach the database on `192.168.2.70`.
- Monitor rate limiting via `RATE_LIMIT_ENABLED` and upstream ingress controllers.
- Review audit logs regularly and archive them according to compliance requirements.
- Keep dependencies patched; rerun `pip install -r requirements.txt --upgrade` during maintenance windows.

---

#### **8. Testing Strategy**
- **Unit Tests:** Build pytest suites targeting utility modules (`auth`, `dependencies`) with database fixtures.
- **API Tests:** Use `httpx.AsyncClient` or `pytest-asyncio` to validate authentication flows and RBAC on `/api/v1/users`, `/api/v1/dashboard`, and `/api/v1/audit`.
- **Manual Verification:** Exercise the interactive documentation at `/docs`, confirm health endpoints, and validate token refresh using HTTPie or curl scripts.
- **Smoke Tests:** After deployment, call `/health`, `/api/v1/dashboard/metrics/summary`, and a user CRUD endpoint to verify database access.

---

#### **9. Deployment & Configuration**
- Package the service with the provided `Dockerfile` and run behind an API gateway (NGINX/Traefik) that handles TLS, logging, and rate limiting.
- Load environment configuration via `.env` or platform-specific secrets injection, overriding database host/user/password per environment.
- Ensure the PostgreSQL schema (`clover_schema.sql`) is provisioned before the first deployment; no runtime migrations are bundled.
- Integrate container logging with centralized observability (e.g., CloudWatch, ELK) and expose Prometheus scraping via a sidecar if required.

---

#### **10. Extensibility Ideas**
- Introduce fine-grained RBAC (e.g., auditor role with read-only access) and scoped API keys.
- Surface Prometheus metrics and alerts for health checks and token issuance rates.
- Add asynchronous tasks to retry failed document ingestion jobs directly from the admin console.

---

#### **11. Changelog**
| Version | Date       | Author                | Notes                               |
| ------- | ---------- | --------------------- | ----------------------------------- |
| 1.0.0   | 2025-10-26 | Jomar Talambayan      | README realigned to documentation SOP.|

---

#### **12. License**
Internal use only - Project Clover by Research & Development.

---

#### **13. Quick Start**
1. Clone the Project Clover repository and switch to `backend/admin-api`.
2. Create a virtual environment, install requirements, and copy `.env.example` to `.env`.
3. Generate a secure `JWT_SECRET_KEY`, confirm database connectivity, and seed an admin account with `python create_admin.py`.
4. Launch the API via `uvicorn app.main:app --reload --port 7010` and sign in through the Admin Console to verify token issuance, dashboard metrics, and audit logging.
