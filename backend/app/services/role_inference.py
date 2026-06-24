from app.models import Level, Role
from app.services.job_url import LEVEL_PATTERNS, ROLE_PATTERNS


def _normalize_path(relative_path: str) -> str:
    return (
        relative_path.lower()
        .replace("\\", "/")
        .replace("-", " ")
        .replace("_", " ")
    )


def infer_role_from_path(relative_path: str) -> Role | None:
    path = _normalize_path(relative_path)
    for role, keywords in ROLE_PATTERNS:
        if any(keyword in path for keyword in keywords):
            return role
    return None


def infer_level_from_path(relative_path: str) -> Level | None:
    path = _normalize_path(relative_path)
    for level, keywords in LEVEL_PATTERNS:
        if any(keyword in path for keyword in keywords):
            return level
    return None
