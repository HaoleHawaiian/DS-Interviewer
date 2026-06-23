from app.services.chunking import chunk_text


def test_chunk_text_splits_long_content():
    text = "First sentence. " * 50 + "Final sentence."
    chunks = chunk_text(text, chunk_size=200, overlap=20)
    assert len(chunks) >= 2
    assert all(len(c) <= 250 for c in chunks)


def test_chunk_text_empty():
    assert chunk_text("") == []
