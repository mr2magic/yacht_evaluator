from typing import Any

import chromadb
from chromadb.config import Settings


class VectorStore:
    def __init__(self, persist_path: str) -> None:
        self._client = chromadb.Client(
            Settings(
                is_persistent=True,
                persist_directory=persist_path,
                anonymized_telemetry=False,
            )
        )
        self._collection = self._client.get_or_create_collection("yacht_advisor")

    def add_chunks(
        self,
        doc_id: int,
        chunks: list[str],
        metadatas: list[dict[str, Any]],
    ) -> None:
        if not chunks:
            return
        ids = [f"doc{doc_id}_chunk{i}" for i in range(len(chunks))]
        self._collection.add(documents=chunks, metadatas=metadatas, ids=ids)  # type: ignore[arg-type]

    def query(
        self,
        text: str,
        collection_ids: list[int] | None,
        n_results: int = 10,
    ) -> list[dict[str, Any]]:
        where: dict[str, Any] | None = None
        if collection_ids:
            where = {"collection_id": {"$in": collection_ids}}

        results = self._collection.query(
            query_texts=[text],
            n_results=n_results,
            where=where,
        )

        output: list[dict[str, Any]] = []
        docs = results.get("documents") or [[]]
        metas = results.get("metadatas") or [[]]
        distances = results.get("distances") or [[]]

        for doc, meta, dist in zip(docs[0], metas[0], distances[0], strict=False):
            output.append({"text": doc, "metadata": meta, "distance": dist})

        return output

    def delete_document(self, doc_id: int) -> None:
        existing = self._collection.get(where={"doc_id": doc_id})
        if existing["ids"]:
            self._collection.delete(ids=existing["ids"])
