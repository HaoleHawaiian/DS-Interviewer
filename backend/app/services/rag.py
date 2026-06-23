from dataclasses import dataclass

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import DocType, Persona
from app.services.llm import get_llm_client


@dataclass
class RetrievedChunk:
    content: str
    filename: str
    chunk_index: int
    doc_type: str
    score: float


async def retrieve_chunks(
    db: AsyncSession,
    job_id: str,
    query: str,
    persona: Persona,
    top_k: int | None = None,
) -> list[RetrievedChunk]:
    top_k = top_k or settings.retrieval_top_k
    llm = get_llm_client()
    query_embedding = await llm.embed(query)
    embedding_literal = "[" + ",".join(str(v) for v in query_embedding) + "]"

    preferred_doc_type = (
        DocType.interview_questions.value
        if persona == Persona.recruiter
        else DocType.job_description.value
    )

    sql = text("""
        SELECT
            dc.content,
            dc.metadata,
            dc.metadata->>'doc_type' AS doc_type,
            1 - (dc.embedding <=> :embedding::vector) AS score
        FROM document_chunks dc
        WHERE dc.job_id = :job_id
        ORDER BY
            CASE WHEN dc.metadata->>'doc_type' = :preferred_doc_type THEN 0 ELSE 1 END,
            dc.embedding <=> :embedding::vector
        LIMIT :top_k
    """)

    result = await db.execute(
        sql,
        {
            "embedding": embedding_literal,
            "job_id": job_id,
            "preferred_doc_type": preferred_doc_type,
            "top_k": top_k,
        },
    )

    chunks: list[RetrievedChunk] = []
    for row in result:
        metadata = row.metadata or {}
        chunks.append(
            RetrievedChunk(
                content=row.content,
                filename=metadata.get("filename", "unknown"),
                chunk_index=metadata.get("chunk_index", 0),
                doc_type=row.doc_type or metadata.get("doc_type", "unknown"),
                score=float(row.score),
            )
        )
    return chunks


def format_retrieved_context(chunks: list[RetrievedChunk]) -> str:
    if not chunks:
        return "No specific job documents were retrieved. Ask general questions appropriate for the role."
    parts = []
    for i, chunk in enumerate(chunks, 1):
        parts.append(
            f"[Source {i}: {chunk.filename}, chunk {chunk.chunk_index}, type={chunk.doc_type}]\n{chunk.content}"
        )
    return "\n\n".join(parts)
