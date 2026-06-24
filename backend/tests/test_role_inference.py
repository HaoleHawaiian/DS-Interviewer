from app.models import Level, Role
from app.services.role_inference import infer_level_from_path, infer_role_from_path


def test_infer_role_from_path():
    assert infer_role_from_path("senior-data-scientist/job_descriptions/foo.md") == Role.data_scientist
    assert infer_role_from_path("mid-data-engineer/jd.txt") == Role.data_engineer
    assert infer_role_from_path("misc/readme.txt") is None


def test_infer_level_from_path():
    assert infer_level_from_path("senior-data-scientist/jd.md") == Level.senior
    assert infer_level_from_path("mid/ml_engineer/post.md") == Level.mid
    assert infer_level_from_path("staff-ai-engineer/jd.pdf") == Level.staff
    assert infer_level_from_path("unknown/jd.md") is None
