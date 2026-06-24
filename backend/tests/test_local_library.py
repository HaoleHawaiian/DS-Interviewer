from app.services.local_library import local_library_available, resolve_library_root


def test_local_library_available():
    assert resolve_library_root().name == "job-descriptions"
    assert local_library_available() is True
