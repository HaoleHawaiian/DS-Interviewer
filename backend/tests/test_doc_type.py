import pytest

from app.services.doc_type import infer_doc_type_from_path, is_supported_filename
from app.models import DocType


def test_infer_doc_type_from_interview_folder():
    assert (
        infer_doc_type_from_path("materials/interview_questions/q1.txt", DocType.job_description)
        == DocType.interview_questions
    )


def test_infer_doc_type_from_job_folder():
    assert (
        infer_doc_type_from_path("acme/job_descriptions/role.pdf", DocType.interview_questions)
        == DocType.job_description
    )


def test_is_supported_filename():
    assert is_supported_filename("notes.md")
    assert not is_supported_filename("slides.pptx")
