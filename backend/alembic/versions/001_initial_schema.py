"""initial schema with pgvector

Revision ID: 001
Revises:
Create Date: 2026-06-17
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects.postgresql import ENUM

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _create_enum_if_missing(name: str, values: list[str]) -> None:
    literals = ", ".join(f"'{v}'" for v in values)
    op.execute(
        f"""
        DO $$ BEGIN
            CREATE TYPE {name} AS ENUM ({literals});
        EXCEPTION
            WHEN duplicate_object THEN NULL;
        END $$;
        """
    )


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    _create_enum_if_missing(
        "role_enum",
        ["business_analyst", "data_analyst", "data_scientist", "data_engineer", "ai_engineer"],
    )
    _create_enum_if_missing("level_enum", ["mid", "senior", "staff"])
    _create_enum_if_missing(
        "industry_enum",
        [
            "technology",
            "financial_services",
            "healthcare",
            "retail_ecommerce",
            "consulting",
            "manufacturing",
            "government",
            "education",
            "media",
            "energy",
            "telecommunications",
            "other",
        ],
    )
    _create_enum_if_missing("doc_type_enum", ["job_description", "interview_questions"])
    _create_enum_if_missing("persona_enum", ["recruiter", "hiring_manager", "stakeholder"])

    role_enum = ENUM(name="role_enum", create_type=False)
    level_enum = ENUM(name="level_enum", create_type=False)
    industry_enum = ENUM(name="industry_enum", create_type=False)
    doc_type_enum = ENUM(name="doc_type_enum", create_type=False)
    persona_enum = ENUM(name="persona_enum", create_type=False)

    op.create_table(
        "jobs",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("slug", sa.String(length=255), nullable=False),
        sa.Column("role", role_enum, nullable=False),
        sa.Column("level", level_enum, nullable=False),
        sa.Column("industry", industry_enum, nullable=False),
        sa.Column("company_name", sa.String(length=255), nullable=True),
        sa.Column("external_job_url", sa.String(length=1024), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("slug"),
    )
    op.create_index("ix_jobs_slug", "jobs", ["slug"])

    op.create_table(
        "documents",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("job_id", sa.UUID(), nullable=True),
        sa.Column("doc_type", doc_type_enum, nullable=False),
        sa.Column("filename", sa.String(length=512), nullable=False),
        sa.Column("raw_text", sa.Text(), nullable=False),
        sa.Column("uploaded_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["job_id"], ["jobs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_documents_job_id", "documents", ["job_id"])

    op.create_table(
        "document_chunks",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("document_id", sa.UUID(), nullable=False),
        sa.Column("job_id", sa.UUID(), nullable=True),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("embedding", Vector(768), nullable=True),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("metadata", sa.dialects.postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["job_id"], ["jobs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_document_chunks_document_id", "document_chunks", ["document_id"])
    op.create_index("ix_document_chunks_job_id", "document_chunks", ["job_id"])
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_document_chunks_embedding "
        "ON document_chunks USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100)"
    )

    op.create_table(
        "interview_sessions",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("job_id", sa.UUID(), nullable=False),
        sa.Column("persona", persona_enum, nullable=False),
        sa.Column("messages", sa.dialects.postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["job_id"], ["jobs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_interview_sessions_job_id", "interview_sessions", ["job_id"])


def downgrade() -> None:
    op.drop_table("interview_sessions")
    op.drop_table("document_chunks")
    op.drop_table("documents")
    op.drop_table("jobs")

    op.execute("DROP TYPE IF EXISTS persona_enum")
    op.execute("DROP TYPE IF EXISTS doc_type_enum")
    op.execute("DROP TYPE IF EXISTS industry_enum")
    op.execute("DROP TYPE IF EXISTS level_enum")
    op.execute("DROP TYPE IF EXISTS role_enum")

    op.execute("DROP EXTENSION IF EXISTS vector")
