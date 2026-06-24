import enum
import uuid
from datetime import datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Role(str, enum.Enum):
    business_analyst = "business_analyst"
    data_analyst = "data_analyst"
    data_scientist = "data_scientist"
    data_engineer = "data_engineer"
    ai_engineer = "ai_engineer"
    ml_engineer = "ml_engineer"


class Level(str, enum.Enum):
    mid = "mid"
    senior = "senior"
    staff = "staff"


class Industry(str, enum.Enum):
    technology = "technology"
    financial_services = "financial_services"
    healthcare = "healthcare"
    retail_ecommerce = "retail_ecommerce"
    consulting = "consulting"
    manufacturing = "manufacturing"
    government = "government"
    education = "education"
    media = "media"
    energy = "energy"
    telecommunications = "telecommunications"
    other = "other"


class DocType(str, enum.Enum):
    job_description = "job_description"
    interview_questions = "interview_questions"


class Persona(str, enum.Enum):
    recruiter = "recruiter"
    hiring_manager = "hiring_manager"
    stakeholder = "stakeholder"


ROLE_LABELS = {
    Role.business_analyst: "Business Analyst",
    Role.data_analyst: "Data Analyst",
    Role.data_scientist: "Data Scientist",
    Role.data_engineer: "Data Engineer",
    Role.ai_engineer: "AI Engineer",
    Role.ml_engineer: "ML Engineer",
}

LEVEL_LABELS = {
    Level.mid: "",
    Level.senior: "Senior",
    Level.staff: "Staff",
}

INDUSTRY_LABELS = {
    Industry.technology: "Technology",
    Industry.financial_services: "Financial Services",
    Industry.healthcare: "Healthcare",
    Industry.retail_ecommerce: "Retail/E-commerce",
    Industry.consulting: "Consulting",
    Industry.manufacturing: "Manufacturing",
    Industry.government: "Government",
    Industry.education: "Education",
    Industry.media: "Media",
    Industry.energy: "Energy",
    Industry.telecommunications: "Telecommunications",
    Industry.other: "Other",
}


def format_job_title(role: Role, level: Level) -> str:
    role_label = ROLE_LABELS[role]
    level_label = LEVEL_LABELS[level]
    if level_label:
        return f"{level_label} {role_label}"
    return role_label


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    slug: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    role: Mapped[Role] = mapped_column(Enum(Role, name="role_enum"))
    level: Mapped[Level] = mapped_column(Enum(Level, name="level_enum"))
    industry: Mapped[Industry] = mapped_column(Enum(Industry, name="industry_enum"))
    company_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    external_job_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    posting_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    documents: Mapped[list["Document"]] = relationship(back_populates="job", cascade="all, delete-orphan")
    chunks: Mapped[list["DocumentChunk"]] = relationship(back_populates="job", cascade="all, delete-orphan")
    sessions: Mapped[list["InterviewSession"]] = relationship(back_populates="job", cascade="all, delete-orphan")


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("jobs.id", ondelete="CASCADE"), nullable=True, index=True
    )
    doc_type: Mapped[DocType] = mapped_column(Enum(DocType, name="doc_type_enum"))
    filename: Mapped[str] = mapped_column(String(512))
    raw_text: Mapped[str] = mapped_column(Text)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    job: Mapped["Job | None"] = relationship(back_populates="documents")
    chunks: Mapped[list["DocumentChunk"]] = relationship(back_populates="document", cascade="all, delete-orphan")


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), index=True
    )
    job_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("jobs.id", ondelete="CASCADE"), nullable=True, index=True
    )
    content: Mapped[str] = mapped_column(Text)
    embedding = mapped_column(Vector(768), nullable=True)
    chunk_index: Mapped[int] = mapped_column(Integer)
    chunk_metadata: Mapped[dict] = mapped_column("metadata", JSONB, default=dict)

    document: Mapped["Document"] = relationship(back_populates="chunks")
    job: Mapped["Job | None"] = relationship(back_populates="chunks")


class InterviewSession(Base):
    __tablename__ = "interview_sessions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("jobs.id", ondelete="CASCADE"), index=True
    )
    persona: Mapped[Persona] = mapped_column(Enum(Persona, name="persona_enum"))
    messages: Mapped[list] = mapped_column(JSONB, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    job: Mapped["Job"] = relationship(back_populates="sessions")
