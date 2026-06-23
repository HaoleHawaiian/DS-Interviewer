import uuid

from slugify import slugify
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Job, Level, Role, format_job_title


async def generate_unique_slug(
    db: AsyncSession,
    role: Role,
    level: Level,
    company_name: str | None,
    industry_value: str,
) -> str:
    title = format_job_title(role, level)
    parts = [title]
    if company_name:
        parts.append(company_name)
    parts.append(industry_value.replace("_", "-"))
    base = slugify("-".join(parts), max_length=200)

    slug = base
    counter = 1
    while True:
        result = await db.execute(select(Job.id).where(Job.slug == slug))
        if result.scalar_one_or_none() is None:
            return slug
        slug = f"{base}-{counter}"
        counter += 1


def validate_uuid(value: str) -> uuid.UUID:
    return uuid.UUID(value)
