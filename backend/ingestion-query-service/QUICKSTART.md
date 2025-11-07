# Project Clover - Ingestion Query Service Quickstart

Use this guide when you need to stand up the ingestion-query-service on a fresh laptop or CI runner. It walks through the minimum steps to ingest a file and run a search in less than an hour. Keep the file under version control and update it whenever the bootstrap flow changes.

## Before You Begin
- Python 3.11+, Git, and Make (or PowerShell 5+/bash) installed locally.
- Access to the shared PostgreSQL instance, Redis broker, and ChromaDB (default IPs live in `.env.example`).
- Valid API keys for OpenAI (metadata + embedding), Jina AI (reranker), and the bot/admin JWT secrets from the platform team.
- Ensure the `admin-api` service is reachable; the ingestion service depends on it for authentication checks.

## 1. Install Dependencies
```bash
cd backend/ingestion-query-service
python -m venv .venv
.\.venv\Scripts\activate   # Windows
# source .venv/bin/activate  # macOS/Linux
pip install --upgrade pip
pip install -r requirements.txt
```

## 2. Configure Environment
```bash
cp .env.example .env
# Required edits:
# OPENAI_API_KEY=********
# JINA_API_KEY=******** (optional but needed for reranking)
# DATABASE_* fields that point to your Postgres instance
# REDIS_HOST / PORT / PASSWORD
# ADMIN_API_URL and JWT_SECRET_KEY to match admin-api
# BOT_API_SECRET for agent orchestrator calls
```
Key directories in `.env`:
- `UPLOAD_DIR` must exist and be writable by the FastAPI process.
- `MAX_FILE_SIZE` (bytes) guards uploads; lower it for dev boxes if needed.

## 3. Apply Schema Changes (one time per database)
1. Verify connectivity: `python -c "from app.database import init_db; init_db()"`
2. Run the latest SQL migration:
   ```bash
   python migrations/run_migration.py
   ```
3. If you are validating an existing environment, run `python migrations/verify_and_fix.py` to make sure `doc_ingest_jobs.format` is VARCHAR(50) and the `doc_ingestion_status` view is correct.

## 4. Start Required Services
Run the supporting infrastructure locally or confirm remote endpoints are up.
- **Redis**: `redis-server --port 7030` or the Docker Compose equivalent.
- **ChromaDB**: `docker run -p 7000:8000 chromadb/chroma:latest --path /data`.
- **Celery worker** (if you do not use `start.py`): `celery -A app.tasks worker --loglevel=info`.

## 5. Launch the API
```bash
python start.py
# or start the bits manually:
uvicorn app.main:app --host 0.0.0.0 --port 7020 --reload
celery -A app.tasks worker --loglevel=info
```
`start.py` performs Redis/ChromaDB health checks, spawns Celery, and then the FastAPI server. Logs stream to stdout; use `start.ps1` if you prefer PowerShell jobs.

## 6. Smoke Tests
```bash
curl -H "Authorization: Bearer <ADMIN_JWT>" http://localhost:7020/api/v1/health
curl -H "Authorization: Bearer <ADMIN_JWT>" http://localhost:7020/
```
Expected result: `status: "healthy"` with `chromadb_connected` true once the vector DB heartbeat endpoint responds.

## 7. Upload & Ingest a Document
1. Upload one or more files:
   ```bash
   curl -X POST http://localhost:7020/api/v1/upload ^
     -H "Authorization: Bearer <ADMIN_JWT>" ^
     -F "files=@docs/sample.pdf" ^
     -F "collection_name=clover_docs"
   ```
   Response contains `job_id` per file.
2. Trigger ingestion (runs Celery pipeline: parse -> chunk -> metadata -> embeddings -> ChromaDB):
   ```bash
   curl -X POST http://localhost:7020/api/v1/ingest ^
     -H "Authorization: Bearer <ADMIN_JWT>" ^
     -H "Content-Type: application/json" ^
     -d "{\"job_id\":\"<JOB_ID>\",\"collection_name\":\"clover_docs\",\"user_role\":\"fc\"}"
   ```
3. Monitor progress:
   ```bash
   curl -H "Authorization: Bearer <ADMIN_JWT>" ^
     http://localhost:7020/api/v1/jobs/<JOB_ID>
   ```
4. Roll back a problematic run: `curl -X DELETE .../api/v1/jobs/<JOB_ID>`.

## 8. Query the Collection
### Admin query (full hybrid pipeline)
```bash
curl -X POST http://localhost:7020/api/v1/query ^
  -H "Authorization: Bearer <ADMIN_JWT>" ^
  -H "Content-Type: application/json" ^
  -d "{\"query\":\"How do GL mappings work?\",\"collection_name\":\"clover_docs\",\"top_k\":5}"
```
### Bot query (shared secret, no admin JWT)
```bash
curl -X POST http://localhost:7020/api/v1/query/bot ^
  -H "Authorization: Bearer <BOT_API_SECRET>" ^
  -d "{\"query\":\"Payroll cutoff\",\"collection_name\":\"clover_docs\"}"
```
Use `/api/v1/query/simple` to run dense-only searches when debugging embeddings or latency.

## 9. Background Jobs & Monitoring
- Celery logs show each pipeline stage; look for `status="chunking"`, `status="embedding"`, etc.
- Redis caching (via `app/services/cache_service.py`) stores query results -- clear with `redis-cli FLUSHDB` when troubleshooting stale answers.
- Use `/api/v1/collections/<collection>/stats` to inspect vector counts and embedding dimensionality.

## 10. Tests & Quality Gates
```bash
pytest tests -q
black --check app
ruff check app
```
Add `pytest -k ingestion` when validating parser/metadata changes only. The CI workflow expects green pytest + lint before allowing a deploy tag.

## 11. Common Issues
- **401 Unauthorized**: JWT secret mismatch with admin-api; refresh tokens via `/auth/login` on admin-api.
- **429 or OpenAI errors**: confirm `OPENAI_API_KEY` and watch org-level rate limits; the metadata extractor uses GPT-4o mini with temperature 0.
- **ChromaDB heartbeat fails**: update `CHROMADB_HOST`/`PORT` or ensure the container exposes `/api/v2/heartbeat`.
- **Large file rejection**: adjust `MAX_FILE_SIZE` and restart FastAPI so settings reload.
- **GitHub repository ingestion**: call `/api/v1/ingest/github` with `repo_url`, `branch`, and optional `metadata_tags`; check logs for Docling parser output.

## 12. Shut Down
Press `Ctrl+C` in the `start.py` terminal to stop both Celery and Uvicorn. When running processes separately, terminate Celery before FastAPI to avoid orphaned tasks still trying to hit Redis.
