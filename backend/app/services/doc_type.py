from pathlib import PurePosixPath

from app.models import DocType

SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".md"}


def is_supported_filename(filename: str) -> bool:
    return PurePosixPath(filename).suffix.lower() in SUPPORTED_EXTENSIONS


def infer_doc_type_from_path(relative_path: str, default: DocType) -> DocType:
    path = relative_path.lower().replace("\\", "/")
    parts = path.split("/")

    for part in parts:
        if any(k in part for k in ("interview", "questions", "screening")):
            return DocType.interview_questions
        if any(k in part for k in ("job", "description", "posting", "jd")):
            return DocType.job_description

    return default
