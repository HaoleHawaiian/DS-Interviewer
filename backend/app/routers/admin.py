import json
import uuid

import httpx
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.dependencies import verify_admin_key
from app.models import DocType, Document, DocumentChunk, Job, format_job_title
from app.schemas import (
    BatchUploadResponse,
    DocumentResponse,
    GoogleDriveIngestRequest,
    JobCreate,
    JobResponse,
    UploadError,
)
from app.services.google_drive import download_drive_file, list_folder_files, parse_folder_id
from app.services.ingest import ingest_document, ingest_documents_batch
from app.utils import generate_unique_slug

router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(verify_admin_key)])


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


async def _chunk_count(db: AsyncSession, document_id: uuid.UUID) -> int:
    count = await db.scalar(
        select(func.count()).select_from(DocumentChunk).where(DocumentChunk.document_id == document_id)
    )
    return count or 0


def _to_document_response(document: Document, chunk_count: int) -> DocumentResponse:
    return DocumentResponse(
        id=document.id,
        job_id=document.job_id,
        doc_type=document.doc_type,
        filename=document.filename,
        uploaded_at=document.uploaded_at,
        chunk_count=chunk_count,
    )


async def _get_job_or_404(db: AsyncSession, job_id: uuid.UUID) -> Job:
    result = await db.execute(select(Job).where(Job.id == job_id))
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.post("/jobs", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
async def create_job(payload: JobCreate, db: AsyncSession = Depends(get_db)) -> JobResponse:
    slug = await generate_unique_slug(
        db,
        payload.role,
        payload.level,
        payload.company_name,
        payload.industry.value,
    )
    job = Job(
        slug=slug,
        role=payload.role,
        level=payload.level,
        industry=payload.industry,
        company_name=payload.company_name,
        external_job_url=payload.external_job_url,
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)
    return _job_response(job)


@router.get("/jobs", response_model=list[JobResponse])
async def list_jobs(db: AsyncSession = Depends(get_db)) -> list[JobResponse]:
    result = await db.execute(select(Job).order_by(Job.created_at.desc()))
    jobs = result.scalars().all()
    return [_job_response(job) for job in jobs]


@router.post("/jobs/{job_id}/documents", response_model=DocumentResponse)
async def upload_document(
    job_id: uuid.UUID,
    doc_type: DocType = Form(...),
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
) -> DocumentResponse:
    job = await _get_job_or_404(db, job_id)

    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is required")

    content = await file.read()
    document = await ingest_document(db, job, doc_type, file.filename, content)
    chunk_count = await _chunk_count(db, document.id)
    return _to_document_response(document, chunk_count)


@router.post("/jobs/{job_id}/documents/batch", response_model=BatchUploadResponse)
async def upload_documents_batch(
    job_id: uuid.UUID,
    doc_type: DocType = Form(...),
    infer_doc_type: bool = Form(True),
    relative_paths: str = Form("[]"),
    files: list[UploadFile] = File(...),
    db: AsyncSession = Depends(get_db),
) -> BatchUploadResponse:
    job = await _get_job_or_404(db, job_id)

    if not files:
        raise HTTPException(status_code=400, detail="No files provided")

    try:
        paths = json.loads(relative_paths)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail="Invalid relative_paths JSON") from exc

    if not isinstance(paths, list):
        raise HTTPException(status_code=400, detail="relative_paths must be a JSON array")

    file_payloads: list[tuple[str, str, bytes]] = []
    for index, upload in enumerate(files):
        if not upload.filename:
            continue
        relative_path = paths[index] if index < len(paths) else upload.filename
        content = await upload.read()
        file_payloads.append((relative_path, upload.filename, content))

    results = await ingest_documents_batch(db, job, file_payloads, doc_type, infer_doc_type)

    documents: list[DocumentResponse] = []
    errors: list[UploadError] = []

    for result in results:
        if result.document:
            chunk_count = await _chunk_count(db, result.document.id)
            documents.append(_to_document_response(result.document, chunk_count))
        elif result.error:
            errors.append(UploadError(filename=result.filename, error=result.error))

    return BatchUploadResponse(
        documents=documents,
        succeeded=len(documents),
        failed=len(errors),
        errors=errors,
    )


@router.post("/jobs/{job_id}/documents/google-drive", response_model=BatchUploadResponse)
async def ingest_google_drive_folder(
    job_id: uuid.UUID,
    payload: GoogleDriveIngestRequest,
    db: AsyncSession = Depends(get_db),
) -> BatchUploadResponse:
    job = await _get_job_or_404(db, job_id)

    try:
        folder_id = parse_folder_id(payload.folder_url)
        drive_files = await list_folder_files(payload.access_token, folder_id)
    except httpx.HTTPStatusError as exc:
        raise HTTPException(
            status_code=400,
            detail="Google Drive access failed. Check your token and folder permissions.",
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not drive_files:
        raise HTTPException(status_code=400, detail="No supported files found in that folder")

    file_payloads: list[tuple[str, str, bytes]] = []
    prefetch_errors: list[UploadError] = []

    for drive_file in drive_files:
        try:
            filename, content = await download_drive_file(payload.access_token, drive_file)
            file_payloads.append((drive_file.relative_path, filename, content))
        except Exception as exc:
            prefetch_errors.append(
                UploadError(filename=drive_file.relative_path, error=str(exc))
            )

    results = await ingest_documents_batch(
        db,
        job,
        file_payloads,
        payload.doc_type,
        payload.infer_doc_type,
    )

    documents: list[DocumentResponse] = []
    errors: list[UploadError] = list(prefetch_errors)

    for result in results:
        if result.document:
            chunk_count = await _chunk_count(db, result.document.id)
            documents.append(_to_document_response(result.document, chunk_count))
        elif result.error:
            errors.append(UploadError(filename=result.filename, error=result.error))

    return BatchUploadResponse(
        documents=documents,
        succeeded=len(documents),
        failed=len(errors),
        errors=errors,
    )


@router.get("/jobs/{job_id}/documents", response_model=list[DocumentResponse])
async def list_documents(job_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> list[DocumentResponse]:
    result = await db.execute(
        select(Document, func.count(DocumentChunk.id))
        .outerjoin(DocumentChunk, DocumentChunk.document_id == Document.id)
        .where(Document.job_id == job_id)
        .group_by(Document.id)
        .order_by(Document.uploaded_at.desc())
    )
    docs = []
    for document, chunk_count in result.all():
        docs.append(_to_document_response(document, chunk_count))
    return docs


@router.delete("/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(document_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> None:
    result = await db.execute(select(Document).where(Document.id == document_id))
    document = result.scalar_one_or_none()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    await db.delete(document)
    await db.commit()
