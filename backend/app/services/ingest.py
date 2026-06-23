from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import DocType, Document, DocumentChunk, Job
from app.services.chunking import chunk_text, extract_text_from_file
from app.services.doc_type import infer_doc_type_from_path, is_supported_filename
from app.services.llm import get_llm_client


@dataclass
class IngestResult:
    document: Document | None
    filename: str
    error: str | None = None


async def ingest_document(
    db: AsyncSession,
    job: Job | None,
    doc_type: DocType,
    filename: str,
    content: bytes,
) -> Document:
    raw_text = extract_text_from_file(filename, content)
    document = Document(
        job_id=job.id if job else None,
        doc_type=doc_type,
        filename=filename,
        raw_text=raw_text,
    )
    db.add(document)
    await db.flush()

    chunks = chunk_text(raw_text)
    llm = get_llm_client()

    for index, chunk_content in enumerate(chunks):
        embedding = await llm.embed(chunk_content)
        chunk = DocumentChunk(
            document_id=document.id,
            job_id=job.id if job else None,
            content=chunk_content,
            embedding=embedding,
            chunk_index=index,
            chunk_metadata={"filename": filename, "chunk_index": index, "doc_type": doc_type.value},
        )
        db.add(chunk)

    await db.commit()
    await db.refresh(document)
    return document


async def ingest_documents_batch(
    db: AsyncSession,
    job: Job,
    files: list[tuple[str, str, bytes]],
    default_doc_type: DocType,
    infer_doc_type: bool = True,
) -> list[IngestResult]:
    results: list[IngestResult] = []

    for relative_path, filename, content in files:
        if not is_supported_filename(filename):
            results.append(
                IngestResult(
                    document=None,
                    filename=relative_path or filename,
                    error=f"Unsupported file type: {filename}",
                )
            )
            continue

        doc_type = (
            infer_doc_type_from_path(relative_path, default_doc_type)
            if infer_doc_type
            else default_doc_type
        )

        try:
            document = await ingest_document(db, job, doc_type, filename, content)
            results.append(IngestResult(document=document, filename=relative_path or filename))
        except Exception as exc:
            results.append(
                IngestResult(
                    document=None,
                    filename=relative_path or filename,
                    error=str(exc),
                )
            )

    return results
