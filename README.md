# DS-Interviewer

RAG-powered mock interview prep for data roles. Paste a job posting URL, practice with three interviewer personas, and get questions grounded in a shared library of role-specific job descriptions stored in this repository.

## Features

- **Job URL flow** — users paste a job posting URL; the app parses it and starts a mock interview
- **General job description library** — role-specific docs live in `job-descriptions/` and sync from GitHub
- **Three personas** — Company Recruiter, Hiring Manager, Stakeholder (VP)
- **18 role/level combos** — Business Analyst, Data Analyst, Data Scientist, Data Engineer, AI Engineer, ML Engineer × Mid/Senior/Staff
- **12 industries** — Technology, Financial Services, Healthcare, and more
- **RAG retrieval** — pgvector cosine search over the general library, boosted by role/level

## Architecture

```
Admin syncs job-descriptions/ from GitHub → chunk + embed (Ollama) → pgvector
User pastes job URL → parse posting → chat with RAG from general library
```

## Prerequisites

1. [Docker Desktop](https://www.docker.com/products/docker-desktop/)
2. [Ollama](https://ollama.com) (or use the Docker Compose Ollama service)
3. Python 3.11+ and Node 20+ for local dev without Docker

## Quick Start (Local)

### 1. Start infrastructure

```bash
docker compose up -d
```

Pull Ollama models (first time only):

```bash
ollama pull llama3.2
ollama pull nomic-embed-text
```

If using Docker Ollama instead of local install:

```bash
docker compose exec ollama ollama pull llama3.2
docker compose exec ollama ollama pull nomic-embed-text
```

### 2. Configure environment

```bash
cp .env.example .env
```

### 3. Backend

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

### 4. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) to paste a job posting URL and start a mock interview.

Open [http://localhost:3000/admin](http://localhost:3000/admin), enter your `ADMIN_API_KEY` from `.env`, and click **Sync from GitHub** to index the `job-descriptions/` folder.

### GitHub library setup

1. Add job descriptions under `job-descriptions/` (see `job-descriptions/README.md` for folder conventions)
2. Set in your root `.env`:
   ```
   GITHUB_REPO=owner/repo
   GITHUB_TOKEN=          # optional for public repos
   GITHUB_BRANCH=main
   GITHUB_LIBRARY_PATH=job-descriptions
   ```
3. Restart the backend and sync from `/admin`

## Learning RAG

### What is RAG?

**Retrieval-Augmented Generation** combines search with LLM generation. Instead of hoping the model knows your job posting, you:

1. **Retrieve** relevant chunks from your uploaded documents
2. **Augment** the LLM prompt with that context
3. **Generate** interview questions grounded in your materials

### Embeddings

Text is converted to a vector (list of numbers). Similar meaning → similar vectors. pgvector stores these and finds nearest neighbors with cosine distance (`<=>` operator).

### Chunking

Documents are split into ~800-character chunks with ~100-character overlap. Too large = noisy retrieval; too small = lost context. Toggle "Show retrieved sources" in the interview UI to debug.

### Persona prompting

Each persona uses a different system prompt template (`backend/app/prompts/personas.py`). The same retrieved context produces different question styles depending on whether you're talking to a recruiter vs. a VP.

### Debugging retrieval

If questions feel generic:

- Add more role-specific files under `job-descriptions/` and re-sync from `/admin`
- Check source citations in debug mode
- Confirm the job posting URL was parsed correctly (role/level inference)

## API Overview

| Endpoint | Auth | Description |
|----------|------|-------------|
| `GET /api/meta/roles` | Public | Role/level dropdown options |
| `GET /api/meta/industries` | Public | Industry dropdown options |
| `POST /api/interview/from-url` | Public | Create interview from job posting URL |
| `GET /api/jobs/{slug}` | Public | Job metadata |
| `POST /api/interview/{slug}/chat` | Public | Streaming chat (NDJSON) |
| `POST /api/admin/jobs` | Admin key | Create job (optional) |
| `POST /api/admin/jobs/{id}/documents/batch` | Admin key | Upload local folder to a job |
| `POST /api/admin/library/documents/github-sync` | Admin key | Sync `job-descriptions/` from GitHub |
| `GET /api/admin/library/github-status` | Admin key | GitHub library configuration status |

Admin requests require header: `X-Admin-Key: your-key`

## Deploy to Render

1. Push this repo to GitHub
2. In Render, create a **Blueprint** from `render.yaml`
3. Set sync=false env vars:
   - `OLLAMA_BASE_URL` — URL to a reachable Ollama instance, **or**
   - `LLM_PROVIDER=groq` + `GROQ_API_KEY` for hosted inference
4. After deploy, run migrations (handled by `preDeployCommand`) and note the generated `ADMIN_API_KEY`

**Note:** Render web services cannot run Ollama efficiently. For production, either:

- Point `OLLAMA_BASE_URL` at a home server/VPS running Ollama, or
- Set `LLM_PROVIDER=groq` with a free Groq API key (embeddings still use Ollama unless you host it)

Enable pgvector on Render Postgres by running the Alembic migration (`CREATE EXTENSION vector`).

## Project Structure

```
backend/          FastAPI + SQLAlchemy + pgvector + Alembic
frontend/         Next.js 14 + Tailwind
docker-compose.yml Postgres + Ollama for local dev
render.yaml       Render blueprint
```

## Tests

```bash
cd backend
pip install pytest
pytest tests/
```
