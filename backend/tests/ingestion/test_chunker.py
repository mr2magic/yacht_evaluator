"""Chunker tests — TDD."""

from app.ingestion.chunker import chunk_text


def test_short_text_returns_single_chunk() -> None:
    text = "Short text that fits in one chunk."
    chunks = chunk_text(text, chunk_size=500, overlap=50)
    assert len(chunks) == 1
    assert chunks[0] == text


def test_long_text_splits_into_multiple_chunks() -> None:
    text = "word " * 1000  # 5000 chars
    chunks = chunk_text(text, chunk_size=500, overlap=50)
    assert len(chunks) > 1


def test_chunk_size_respected() -> None:
    text = "x" * 2000
    chunks = chunk_text(text, chunk_size=500, overlap=50)
    for chunk in chunks:
        assert len(chunk) <= 500


def test_overlap_between_chunks() -> None:
    text = "abcde" * 300  # 1500 chars
    chunks = chunk_text(text, chunk_size=200, overlap=50)
    assert len(chunks) >= 2
    # The end of chunk[0] should appear at the start of chunk[1]
    overlap_text = chunks[0][-50:]
    assert chunks[1].startswith(overlap_text)


def test_empty_text_returns_empty_list() -> None:
    assert chunk_text("") == []
    assert chunk_text("   ") == []


def test_chunks_cover_all_content() -> None:
    text = "Hello world. " * 200
    chunks = chunk_text(text, chunk_size=300, overlap=30)
    # All words should appear in at least one chunk
    combined = " ".join(chunks)
    assert "Hello world" in combined
