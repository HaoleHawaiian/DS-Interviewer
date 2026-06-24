from app.models import Level, Role
from app.services import job_url


def test_match_role_from_title():
    text = "Senior Data Scientist - Machine Learning at Acme Corp"
    role = job_url._match_enum(text, job_url.ROLE_PATTERNS, Role.data_analyst)
    level = job_url._match_enum(text, job_url.LEVEL_PATTERNS, Level.mid)
    assert role == Role.data_scientist
    assert level == Level.senior


def test_match_ml_engineer():
    text = "Machine Learning Engineer | TechCo"
    role = job_url._match_enum(text, job_url.ROLE_PATTERNS, Role.data_scientist)
    assert role == Role.ml_engineer
