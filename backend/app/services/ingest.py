from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import DocType, Document, DocumentChunk, Job, Level, Role
from app.services.chunking import chunk_text, extract_text_from_file
from app.services.doc_type import infer_doc_type_from_path, is_supported_filename
from app.services.llm import get_llm_client
from app.services.role_inference import infer_level_from_path, infer_role_from_path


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
    role: Role | None = None,
    level: Level | None = None,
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
        metadata = {
            "filename": filename,
            "chunk_index": index,
            "doc_type": doc_type.value,
        }
        if role:
            metadata["role"] = role.value
        if level:
            metadata["level"] = level.value
        chunk = DocumentChunk(
            document_id=document.id,
            job_id=job.id if job else None,
            content=chunk_content,
            embedding=embedding,
            chunk_index=index,
            chunk_metadata=metadata,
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


async def ingest_library_documents_batch(
    db: AsyncSession,
    role: Role,
    level: Level,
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
            document = await ingest_document(
                db,
                None,
                doc_type,
                filename,
                content,
                role=role,
                level=level,
            )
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


async def sync_github_library(
    db: AsyncSession,
    files: list[tuple[str, str, bytes]],
    default_role: Role,
    default_level: Level,
    default_doc_type: DocType,
    infer_doc_type: bool = True,
) -> list[IngestResult]:
    results: list[IngestResult] = []

    for relative_path, filename, content in files:
        if not is_supported_filename(filename):
            results.append(
                IngestResult(
                    document=None,
                    filename=relative_path,
                    error=f"Unsupported file type: {filename}",
                )
            )
            continue

        role = infer_role_from_path(relative_path) or default_role
        level = infer_level_from_path(relative_path) or default_level
        doc_type = (
            infer_doc_type_from_path(relative_path, default_doc_type)
            if infer_doc_type
            else default_doc_type
        )

        try:
            document = await ingest_document(
                db, None, doc_type, relative_path, content, role=role, level=level
            )
            results.append(IngestResult(document=document, filename=relative_path))
        except Exception as exc:
            results.append(
                IngestResult(document=None, filename=relative_path, error=str(exc))
            )

    return results
