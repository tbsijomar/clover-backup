# Project Clover Admin API Quick Start
> Use this guide when you need to bring the Admin API up locally or in a sandbox quickly. For deep dives (architecture, security, extensibility), jump to `backend/admin-api/README.md`.

## Who Should Use This Guide
- Backend engineers validating new features before opening a PR.
- QA engineers needing a predictable checklist for regression runs.
- DevOps engineers performing smoke tests in lower environments.

## 1. Prerequisites
- **Tooling:** Python 3.11+, Git, Docker Desktop (optional for container runs), PowerShell 7+ or Bash.
- **Access:** Reachability to `192.168.2.70` for PostgreSQL (and Redis if health probes are enabled).
- **Credentials:** Vault entry or secure copy of `.env` values (JWT secret, DB password, service URLs).

## 2. Clone & Workspace Setup
```powershell
git clone git@github.com:project-clover/project_clover.git
cd project_clover\backend\admin-api
python -m venv .venv
.venv\Scripts\Activate.ps1
```
```bash
git clone git@github.com:project-clover/project_clover.git
cd project_clover/backend/admin-api
python -m venv .venv
source .venv/bin/activate
```

## 3. Configure Environment Variables
1. Copy the sample file: `Copy-Item .env.example .env` (PowerShell) or `cp .env.example .env`.
2. Update the following keys:
   - `DATABASE_*` → point to the environment you are targeting.
   - `JWT_SECRET_KEY` → generate with `python -c "import secrets; print(secrets.token_urlsafe(32))"`.
   - `CORS_ORIGINS` → include the Admin Console origin you will use.
   - `AGENT_ORCHESTRATOR_URL`, `INGESTION_SERVICE_URL`, `CHROMADB_URL`, `OCR_SERVICE_URL` → match reachable endpoints.
3. Commit `.env` changes to your secure secrets store, **not** to Git.

## 4. Prepare Supporting Services
- **PostgreSQL:** Database `project_clover` with schema from `clover_schema.sql`. Verify port `5432` is reachable.
- **Redis (optional but recommended):** Needed for the `/dashboard` Redis health card. Set `REDIS_HOST`, `REDIS_PORT`.
- **Dependent APIs:** Ensure Agent Orchestrator, Ingestion, ChromaDB, and OCR endpoints return 200 for `/health`.

## 5. Install Python Dependencies
```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```
If you see compilation errors (e.g., `psycopg2`), install build tools (`Visual Studio Build Tools` on Windows or `libpq-dev` on Linux) and rerun the command.

## 6. Run the Interactive Start Script
```powershell
python start.py
```
The script validates installed packages, `.env` safety, PostgreSQL connectivity, and the existence of at least one admin account before launching Uvicorn on port `7010`.

## 7. Manual Launch (Optional)
When you need to override flags, run Uvicorn directly:
```powershell
uvicorn app.main:app --reload --host 0.0.0.0 --port 7010 --log-level info
```
Set `ENV`, `DEBUG`, or `LOG_LEVEL` in `.env` to tune behavior without editing code.

## 8. Seed or Rotate Admin Accounts
```powershell
python create_admin.py
```
- Supply an email, name, and password when prompted.
- Rerun whenever you need to rotate credentials or promote additional admins.

## 9. Run the Auth Regression Suite
```powershell
pytest tests/test_auth.py -q
# or
pwsh .\run_auth_tests.ps1
```
The harness loads fixtures from `tests/auth_test_cases.csv` to cover happy-path and failure-path authentication flows.

## 10. Smoke Test the API
```powershell
Invoke-WebRequest http://localhost:7010/health
Invoke-RestMethod http://localhost:7010/api/v1/dashboard/overview -Headers @{ Authorization = "Bearer <token>" }
```
Minimum checks:
1. `/health` returns `status: "UP"`.
2. `/api/v1/auth/login` issues access + refresh tokens.
3. `/api/v1/dashboard/overview` renders service health metrics without raising exceptions.

## 11. Troubleshooting Cheatsheet
- **`Database connection failed`:** Confirm the host is reachable, firewall allows port 5432, and credentials match `.env`.
- **`JWT secret is default`:** Regenerate the secret and restart; tokens issued with the default key are rejected in shared environments.
- **`Missing redis` import:** Run `pip install -r requirements.txt` (Redis health checks need the optional dependency).
- **`403 Admin access required`:** Ensure you log in with an account assigned to `UserRole.ADMIN`.

## Next Steps
- Need more architectural detail? Review `README.md` sections 4 (Data Flow) and 5 (Security).
- Ready to deploy? Jump to `README.md` section 9 for container guidance.
- Capturing lessons learned? Update `README.md` (Changelog) after merging significant operational tweaks.

