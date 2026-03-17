"""Chat service tests — TDD. Mocks Anthropic client and VectorStore."""

from unittest.mock import MagicMock

import pytest

from app.chat.service import ChatService


@pytest.fixture
def mock_store():
    store = MagicMock()
    store.query.return_value = [
        {
            "text": "The Mainship 390 has a 300 gallon fuel tank.",
            "metadata": {"doc_id": 1, "collection_id": 1, "chunk_index": 0},
            "distance": 0.15,
        },
        {
            "text": "Twin diesel engines provide a range of 400nm at trawler speed.",
            "metadata": {"doc_id": 2, "collection_id": 1, "chunk_index": 2},
            "distance": 0.22,
        },
    ]
    return store


@pytest.fixture
def mock_anthropic():
    client = MagicMock()
    message = MagicMock()
    message.content = [
        MagicMock(text="The Mainship 390 has a 300 gallon fuel tank giving a 400nm range.")
    ]
    client.messages.create.return_value = message
    return client


@pytest.fixture
def service(mock_store, mock_anthropic) -> ChatService:
    return ChatService(vector_store=mock_store, anthropic_client=mock_anthropic)


# ── Context retrieval ─────────────────────────────────────────────────────────


def test_retrieves_context_before_calling_claude(
    service: ChatService, mock_store: MagicMock
) -> None:
    service.chat(
        messages=[{"role": "user", "content": "What is the fuel range?"}],
        collection_id=1,
    )
    mock_store.query.assert_called_once()
    call = mock_store.query.call_args
    assert call.kwargs["text"] == "What is the fuel range?"
    assert call.kwargs["collection_ids"] == [1]


def test_context_passed_in_system_prompt(service: ChatService, mock_anthropic: MagicMock) -> None:
    service.chat(
        messages=[{"role": "user", "content": "Fuel range?"}],
        collection_id=1,
    )
    call = mock_anthropic.messages.create.call_args
    system = call.kwargs.get("system", "")
    assert "300 gallon fuel tank" in system
    assert "twin diesel" in system.lower() or "Twin diesel" in system


def test_returns_text_and_citations(service: ChatService) -> None:
    result = service.chat(
        messages=[{"role": "user", "content": "What is the range?"}],
        collection_id=1,
    )
    assert "text" in result
    assert "citations" in result
    assert isinstance(result["citations"], list)
    assert len(result["citations"]) == 2


def test_citation_structure(service: ChatService) -> None:
    result = service.chat(
        messages=[{"role": "user", "content": "Range?"}],
        collection_id=1,
    )
    citation = result["citations"][0]
    assert "doc_id" in citation
    assert "chunk_index" in citation
    assert "text" in citation
    assert "score" in citation


def test_chat_without_collection_queries_all(service: ChatService, mock_store: MagicMock) -> None:
    service.chat(
        messages=[{"role": "user", "content": "Best trawlers?"}],
        collection_id=None,
    )
    call = mock_store.query.call_args
    assert call.kwargs.get("collection_ids") is None


def test_chat_passes_full_history(service: ChatService, mock_anthropic: MagicMock) -> None:
    messages = [
        {"role": "user", "content": "What is the range?"},
        {"role": "assistant", "content": "The range is 400nm."},
        {"role": "user", "content": "What about speed?"},
    ]
    service.chat(messages=messages, collection_id=1)
    call = mock_anthropic.messages.create.call_args
    passed_messages = call.kwargs.get("messages", [])
    assert len(passed_messages) == 3


def test_empty_context_still_calls_claude(
    service: ChatService, mock_store: MagicMock, mock_anthropic: MagicMock
) -> None:
    mock_store.query.return_value = []
    service.chat(messages=[{"role": "user", "content": "Hello?"}], collection_id=1)
    mock_anthropic.messages.create.assert_called_once()


# ── Summarize ─────────────────────────────────────────────────────────────────


def test_summarize_calls_claude(service: ChatService, mock_anthropic: MagicMock) -> None:
    mock_anthropic.messages.create.return_value.content[0].text = "This is a summary."
    result = service.summarize(text="Long document text here...", title="My Doc")
    assert result == "This is a summary."
    mock_anthropic.messages.create.assert_called_once()


def test_summarize_includes_title_in_prompt(
    service: ChatService, mock_anthropic: MagicMock
) -> None:
    service.summarize(text="Some content.", title="Mainship 390 Specs")
    call = mock_anthropic.messages.create.call_args
    messages = call.kwargs.get("messages", [])
    prompt_text = " ".join(m.get("content", "") for m in messages)
    assert "Mainship 390 Specs" in prompt_text


# ── Extract ───────────────────────────────────────────────────────────────────


def test_extract_returns_dict(service: ChatService, mock_anthropic: MagicMock) -> None:
    mock_anthropic.messages.create.return_value.content[
        0
    ].text = '{"engine_brand": "Cummins", "fuel_capacity": "300 gallons"}'
    result = service.extract(
        text="The boat has Cummins engines and a 300 gallon tank.",
        fields=["engine_brand", "fuel_capacity"],
    )
    assert result["engine_brand"] == "Cummins"
    assert result["fuel_capacity"] == "300 gallons"


def test_extract_handles_invalid_json_gracefully(
    service: ChatService, mock_anthropic: MagicMock
) -> None:
    mock_anthropic.messages.create.return_value.content[0].text = "Could not extract fields."
    result = service.extract(text="Some text", fields=["field1"])
    assert isinstance(result, dict)
    assert "raw" in result
