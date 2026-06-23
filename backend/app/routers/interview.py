import json
import uuid
from typing import AsyncIterator

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models import INDUSTRY_LABELS, InterviewSession, Job, LEVEL_LABELS, format_job_title
from app.prompts.personas import build_system_prompt
from app.schemas import ChatRequest, JobResponse, SessionResponse, SourceCitation
from app.services.llm import get_llm_client
from app.services.rag import format_retrieved_context, retrieve_chunks

router = APIRouter(tags=["interview"])


def _job_response(job: Job) -> JobResponse:
    return JobResponse(
        id=job.id,
        slug=job.slug,
        role=job.role,
        level=job.level,
        industry=job.industry,
        company_name=job.company_name,
        external_job_url=job.external_job_url,
        title=format_job_title(job.role, job.level),
        share_url=f"{settings.frontend_url}/interview/{job.slug}",
        created_at=job.created_at,
    )


@router.get("/api/jobs/{slug}", response_model=JobResponse)
async def get_job(slug: str, db: AsyncSession = Depends(get_db)) -> JobResponse:
    result = await db.execute(select(Job).where(Job.slug == slug))
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return _job_response(job)


@router.get("/api/interview/{slug}/session/{session_id}", response_model=SessionResponse)
async def get_session(
    slug: str, session_id: uuid.UUID, db: AsyncSession = Depends(get_db)
) -> SessionResponse:
    result = await db.execute(
        select(InterviewSession)
        .join(Job)
        .where(InterviewSession.id == session_id, Job.slug == slug)
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return SessionResponse(
        id=session.id,
        job_id=session.job_id,
        persona=session.persona,
        messages=session.messages,
        created_at=session.created_at,
    )


@router.post("/api/interview/{slug}/chat")
async def chat(
    slug: str, payload: ChatRequest, db: AsyncSession = Depends(get_db)
) -> StreamingResponse:
    result = await db.execute(select(Job).where(Job.slug == slug))
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if payload.session_id:
        session_result = await db.execute(
            select(InterviewSession).where(
                InterviewSession.id == payload.session_id,
                InterviewSession.job_id == job.id,
            )
        )
        session = session_result.scalar_one_or_none()
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
    else:
        session = InterviewSession(job_id=job.id, persona=payload.persona, messages=[])
        db.add(session)
        await db.flush()

    retrieved = await retrieve_chunks(db, str(job.id), payload.message, payload.persona)
    context = format_retrieved_context(retrieved)
    citations = [
        SourceCitation(
            filename=c.filename,
            chunk_index=c.chunk_index,
            doc_type=c.doc_type,
            score=c.score,
            preview=c.content[:200],
        )
        for c in retrieved
    ]

    role_title = format_job_title(job.role, job.level)
    level_label = LEVEL_LABELS[job.level] or "Mid-level"
    industry = INDUSTRY_LABELS[job.industry]
    system_prompt = build_system_prompt(
        persona=payload.persona.value,
        role_title=role_title,
        level_label=level_label,
        industry=industry,
        company_name=job.company_name or "the company",
        retrieved_context=context,
    )

    messages = list(session.messages or [])
    messages.append({"role": "user", "content": payload.message})

    llm = get_llm_client()

    async def event_stream() -> AsyncIterator[str]:
        assistant_parts: list[str] = []
        yield json.dumps({"type": "session", "session_id": str(session.id)}) + "\n"
        yield json.dumps({"type": "sources", "sources": [c.model_dump() for c in citations]}) + "\n"

        async for chunk in llm.chat_stream(messages, system=system_prompt):
            assistant_parts.append(chunk)
            yield json.dumps({"type": "token", "content": chunk}) + "\n"

        full_response = "".join(assistant_parts)
        messages.append({"role": "assistant", "content": full_response})
        session.messages = messages
        await db.commit()
        yield json.dumps({"type": "done"}) + "\n"

    return StreamingResponse(event_stream(), media_type="application/x-ndjson")
