"""VectorStore tests using an in-memory ChromaDB client."""

import pytest

from app.ingestion.vector_store import VectorStore


@pytest.fixture
def store(tmp_path) -> VectorStore:
    return VectorStore(persist_path=str(tmp_path / "chroma"))


def test_add_and_query(store: VectorStore) -> None:
    store.add_chunks(
        doc_id=1,
        chunks=["The engine room has twin diesels.", "The anchor is a 45lb Bruce."],
        metadatas=[{"doc_id": 1, "chunk_index": 0}, {"doc_id": 1, "chunk_index": 1}],
    )
    results = store.query("diesel engines", collection_ids=None, n_results=2)
    assert len(results) >= 1
    assert any("diesel" in r["text"].lower() for r in results)


def test_query_with_collection_filter(store: VectorStore) -> None:
    store.add_chunks(
        doc_id=10,
        chunks=["Fuel capacity is 300 gallons."],
        metadatas=[{"doc_id": 10, "collection_id": 5, "chunk_index": 0}],
    )
    store.add_chunks(
        doc_id=11,
        chunks=["The hull is fiberglass."],
        metadatas=[{"doc_id": 11, "collection_id": 9, "chunk_index": 0}],
    )
    results = store.query("fuel", collection_ids=[5], n_results=5)
    assert all(r["metadata"].get("collection_id") == 5 for r in results)


def test_delete_document_chunks(store: VectorStore) -> None:
    store.add_chunks(
        doc_id=99,
        chunks=["Temporary chunk to delete."],
        metadatas=[{"doc_id": 99, "chunk_index": 0}],
    )
    store.delete_document(doc_id=99)
    results = store.query("temporary chunk", collection_ids=None, n_results=5)
    assert not any(r["metadata"].get("doc_id") == 99 for r in results)


def test_add_empty_chunks_is_noop(store: VectorStore) -> None:
    store.add_chunks(doc_id=200, chunks=[], metadatas=[])  # should not raise
