import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.models import DocType, Industry, Level, Persona, Role


class JobCreate(BaseModel):
    role: Role
    level: Level
    industry: Industry
    company_name: str | None = None
    external_job_url: str | None = None


class JobResponse(BaseModel):
    id: uuid.UUID
    slug: str
    role: Role
    level: Level
    industry: Industry
    company_name: str | None
    external_job_url: str | None
    title: str
    share_url: str
    created_at: datetime
    inferred_title: str | None = None

    model_config = {"from_attributes": True}


class StartInterviewRequest(BaseModel):
    job_url: str = Field(min_length=1)


class LibraryUploadRequest(BaseModel):
    role: Role
    level: Level
    doc_type: DocType = DocType.job_description
    infer_doc_type: bool = True


class DocumentResponse(BaseModel):
    id: uuid.UUID
    job_id: uuid.UUID | None
    doc_type: DocType
    filename: str
    uploaded_at: datetime
    chunk_count: int = 0

    model_config = {"from_attributes": True}


class UploadError(BaseModel):
    filename: str
    error: str


class BatchUploadResponse(BaseModel):
    documents: list[DocumentResponse]
    succeeded: int
    failed: int
    errors: list[UploadError]


class GitHubLibrarySyncRequest(BaseModel):
    default_role: Role = Role.data_scientist
    default_level: Level = Level.senior
    doc_type: DocType = DocType.job_description
    infer_doc_type: bool = True
    clear_existing: bool = True


class GitHubLibraryStatus(BaseModel):
    configured: bool
    source: str
    repo: str
    branch: str
    library_path: str
    local_path: str


class RoleOption(BaseModel):
    role: Role
    level: Level
    value: str
    label: str


class IndustryOption(BaseModel):
    value: Industry
    label: str


class ChatRequest(BaseModel):
    persona: Persona
    message: str = Field(min_length=1)
    session_id: uuid.UUID | None = None


class ChatMessage(BaseModel):
    role: str
    content: str


class SourceCitation(BaseModel):
    filename: str
    chunk_index: int
    doc_type: str
    score: float
    preview: str


class SessionResponse(BaseModel):
    id: uuid.UUID
    job_id: uuid.UUID
    persona: Persona
    messages: list[ChatMessage]
    created_at: datetime

    model_config = {"from_attributes": True}
