# DS-Interviewer

RAG-powered mock interview prep for data roles. Upload job descriptions and interview questions, share a link, and practice with three interviewer personas powered by local Ollama.

## Features

- **Job-scoped interviews** — each shareable link targets a specific role, level, and industry
- **Three personas** — Company Recruiter, Hiring Manager, Stakeholder (VP)
- **18 role/level combos** — Business Analyst, Data Analyst, Data Scientist, Data Engineer, AI Engineer, ML Engineer × Mid/Senior/Staff
- **12 industries** — Technology, Financial Services, Healthcare, and more
- **Document upload** — local folder upload or Google Drive folder import (PDF, TXT, MD, Google Docs)
- **RAG retrieval** — pgvector cosine search scoped to the job's documents

## Architecture

```
Admin uploads docs → chunk + embed (Ollama) → pgvector
User chats → retrieve job context → persona prompt → Ollama chat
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

Open [http://localhost:3000/admin](http://localhost:3000/admin), enter your `ADMIN_API_KEY` from `.env`, create a job, upload a folder or Google Drive folder, and copy the share link.

For Google Drive imports, set `NEXT_PUBLIC_GOOGLE_CLIENT_ID` in `.env` and enable both APIs in Google Cloud (see below).

### Google Drive & Docs API setup

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create or select a project
3. Enable **Google Drive API** and **Google Docs API** (APIs & Services → Library)
4. Create an **OAuth 2.0 Client ID** (Web application) under APIs & Services → Credentials
5. Add authorized JavaScript origin: `http://localhost:3000` (and your production URL)
6. Copy the Client ID into your root `.env`:
   ```
   NEXT_PUBLIC_GOOGLE_CLIENT_ID=your-client-id.apps.googleusercontent.com
   ```
7. Restart the frontend

Google Docs are fetched via the **Docs API** with `includeTabsContent=true`, so **all tabs** (including nested child tabs) are extracted and indexed. Each tab is prefixed with a `## Tab Title` header in the indexed text.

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

- Upload more specific job descriptions and question docs
- Check source citations in debug mode
- Ensure documents are uploaded to the correct job (chunks are filtered by `job_id`)

## API Overview

| Endpoint | Auth | Description |
|----------|------|-------------|
| `GET /api/meta/roles` | Public | Role/level dropdown options |
| `GET /api/meta/industries` | Public | Industry dropdown options |
| `GET /api/jobs/{slug}` | Public | Job metadata |
| `POST /api/interview/{slug}/chat` | Public | Streaming chat (NDJSON) |
| `POST /api/admin/jobs` | Admin key | Create job |
| `POST /api/admin/jobs/{id}/documents` | Admin key | Upload & index single document |
| `POST /api/admin/jobs/{id}/documents/batch` | Admin key | Upload local folder (multiple files) |
| `POST /api/admin/jobs/{id}/documents/google-drive` | Admin key | Import Google Drive folder |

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
