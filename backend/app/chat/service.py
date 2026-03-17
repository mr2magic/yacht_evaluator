"""Chat service — RAG-based chat, summarization, and extraction via Claude."""

import json
from typing import Any

import anthropic

from app.ingestion.vector_store import VectorStore

MODEL = "claude-sonnet-4-6"
MAX_TOKENS = 2048
CONTEXT_CHUNKS = 6

SYSTEM_PROMPT = """You are an expert yacht purchasing advisor helping a buyer evaluate and select the right yacht.
You have deep knowledge of yacht systems, maintenance, usage patterns, and the Great America Loop.

You answer questions based on the documents provided in context below.
Always cite which document you drew information from using [Source: <title>, chunk <n>] notation.
If the context does not contain enough information, say so clearly rather than guessing."""


def _format_context(chunks: list[dict[str, Any]]) -> str:
    if not chunks:
        return "(No relevant documents found in the knowledge base for this query.)"
    parts: list[str] = []
    for i, chunk in enumerate(chunks, start=1):
        doc_id = chunk["metadata"].get("doc_id", "?")
        chunk_idx = chunk["metadata"].get("chunk_index", 0)
        parts.append(f"[Document {i} | doc_id={doc_id} | chunk={chunk_idx}]\n{chunk['text']}")
    return "\n\n---\n\n".join(parts)


class ChatService:
    def __init__(self, vector_store: VectorStore, anthropic_client: anthropic.Anthropic) -> None:
        self.vector_store = vector_store
        self.client = anthropic_client

    def chat(
        self,
        messages: list[dict[str, str]],
        collection_id: int | None,
    ) -> dict[str, Any]:
        # Use the last user message as the search query
        last_user = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")

        # Retrieve context chunks
        chunks = self.vector_store.query(
            text=last_user,
            collection_ids=[collection_id] if collection_id is not None else None,
            n_results=CONTEXT_CHUNKS,
        )

        context = _format_context(chunks)
        system = f"{SYSTEM_PROMPT}\n\n## Knowledge Base Context\n\n{context}"

        response = self.client.messages.create(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            system=system,
            messages=messages,  # type: ignore[arg-type]
        )

        text = response.content[0].text  # type: ignore[union-attr]

        citations = [
            {
                "doc_id": c["metadata"].get("doc_id"),
                "chunk_index": c["metadata"].get("chunk_index", 0),
                "text": c["text"][:200],
                "score": round(max(0.0, 1.0 - c.get("distance", 0.5)), 4),
            }
            for c in chunks
        ]

        return {"text": text, "citations": citations}

    def summarize(self, text: str, title: str) -> str:
        response = self.client.messages.create(
            model=MODEL,
            max_tokens=1024,
            messages=[
                {
                    "role": "user",
                    "content": (
                        f'Please provide a concise summary of the following document titled "{title}".\n\n'
                        f"Focus on yacht-relevant details: specifications, condition, systems, and any notable features or concerns.\n\n"
                        f"Document text:\n{text[:8000]}"
                    ),
                }
            ],
        )
        return response.content[0].text  # type: ignore[union-attr]

    def extract(self, text: str, fields: list[str]) -> dict[str, Any]:
        fields_list = ", ".join(f'"{f}"' for f in fields)
        response = self.client.messages.create(
            model=MODEL,
            max_tokens=1024,
            messages=[
                {
                    "role": "user",
                    "content": (
                        f"Extract the following fields from the document text below and return a JSON object.\n"
                        f"Fields to extract: {fields_list}\n"
                        f"Return ONLY a valid JSON object with these keys. If a field cannot be found, use null.\n\n"
                        f"Document text:\n{text[:8000]}"
                    ),
                }
            ],
        )
        raw = response.content[0].text.strip()  # type: ignore[union-attr]
        # Strip markdown code fences if present
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
        try:
            result: dict[str, Any] = json.loads(raw)
            return result
        except json.JSONDecodeError:
            return {"raw": raw}
