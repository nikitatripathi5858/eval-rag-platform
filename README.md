# EvalRAG — Evaluated RAG & Document Intelligence Platform

An enterprise-grade Retrieval-Augmented Generation (RAG) platform built to compare retrieval strategies, reduce latency with semantic caching, and quantitatively evaluate hallucinations.

## Architecture & Tech Stack
- **Backend:** FastAPI (Python), Async pipelines
- **Frontend:** React / Next.js + Tailwind CSS
- **Vector DB:** PostgreSQL + `pgvector` (Hybrid Dense + BM25 Search)
- **Caching:** Redis (Semantic Caching)
- **Evaluation:** Automated Golden Dataset Runner (Recall@K, Faithfulness, P95 Latency, Token Cost)

## 10-Day Build Progress
- [x] Day 1: Repo skeleton, architecture plan & CI setup
- [x] Day 2: FastAPI + Docker (`pgvector` & Redis)
- [ ] Day 3: Document ingestion & chunking engine
- [ ] Day 4: Embeddings & `pgvector` storage
- [ ] Day 5: Hybrid search & re-ranking
- [ ] Day 6: Redis semantic caching
- [ ] Day 7: Evaluation harness & metrics
- [ ] Day 8: Frontend chat & citation viewer
- [ ] Day 9: Evaluation metrics dashboard
- [ ] Day 10: Automated 9 PM IST benchmark Action & docs

## Day 2 — Run the development stack

Implemented: FastAPI backend, PostgreSQL 16 with the `vector` extension, Redis 7,
Docker Compose networking and volumes, readiness checks and automated tests.
The implementation is complete; run the full-stack verification below on a
machine with Docker Engine available.

### Requirements

- Docker Desktop running (use Linux containers on Windows) with Docker Compose V2.
- Git and VS Code (optional, for development).

From the repository root in the VS Code PowerShell terminal:

```powershell
Copy-Item .env.example .env
docker compose up --build -d --wait
docker compose ps
```

On Linux/macOS, use `cp .env.example .env` instead.
If you already have a `.env` file, keep it rather than overwriting it.
The sample password and loopback-only port bindings are for local development,
not production.

### Verify the backend

- API: http://127.0.0.1:8000/
- Swagger UI: http://127.0.0.1:8000/docs
- Liveness (API process only): http://127.0.0.1:8000/health/live
- Readiness (Postgres + pgvector + Redis): http://127.0.0.1:8000/health

Expected readiness response (HTTP 200 when everything is available):

```json
{
  "status": "healthy",
  "services": {
    "postgres": "up",
    "pgvector": "up",
    "redis": "up"
  }
}
```

If a dependency is unavailable or the vector extension is missing, readiness
returns HTTP 503; liveness still returns HTTP 200 while FastAPI is running.
Verify the database extension and Redis directly (using the default DB/user):

```powershell
docker compose exec postgres psql -U evalrag -d evalrag -c "SELECT '[1,2,3]'::vector;"
docker compose exec redis redis-cli ping
```

The SQL command should return a vector and Redis should return `PONG`.
If using custom DB/user values, substitute them accordingly.

### Local backend development (optional)

To edit Python and get automatic reload in VS Code, run only the two data services
and launch FastAPI on your host. Python 3.12 is recommended.

```powershell
docker compose stop backend
docker compose up -d postgres redis
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m uvicorn app.main:app --reload --env-file ../.env
```

On Linux/macOS, activate with `source .venv/bin/activate`.
The API uses the host-mapped DB/Redis ports from `.env`.
To use a non-default API port locally, pass `--port <API_PORT>`.

Run unit tests from `backend/` (no Docker needed):

```powershell
python -m pytest -q
```

The new Backend CI workflow also runs unit tests and launches the complete Compose
stack on GitHub Actions to test real dependencies. The original daily check remains
unchanged.

### Useful Docker commands

```powershell
docker compose logs -f backend
docker compose down
```

`docker compose down` preserves the named data volumes. PostgreSQL executes
`backend/db/init.sql` the first time it initializes an empty data volume.
If an existing database lacks the extension, enable it manually (default DB/user):

```powershell
docker compose exec postgres psql -U evalrag -d evalrag -c "CREATE EXTENSION IF NOT EXISTS vector;"
```

Do not run `docker compose down -v` unless you intentionally want to delete all
local database and Redis data.

### What comes next?

Day 3 will add document ingestion and chunking. No ingestion, embeddings,
retrieval, caching algorithm or LLM integration is implemented yet.
