"""Evaluation service tests — TDD. Mocks Anthropic client and VectorStore."""

from unittest.mock import MagicMock

import pytest

from app.evaluation.service import EvaluationService


@pytest.fixture
def mock_store():
    store = MagicMock()
    store.query.return_value = [
        {
            "text": "The Mainship 390 has a 300 gallon fuel tank giving 400nm range.",
            "metadata": {"doc_id": 1, "chunk_index": 0},
            "distance": 0.12,
        }
    ]
    return store


@pytest.fixture
def mock_anthropic():
    client = MagicMock()
    msg = MagicMock()
    msg.content = [
        MagicMock(
            text='{"score": 8.5, "reasoning": "Excellent range for the Great Loop.", "citations": [{"doc_id": 1, "chunk_index": 0, "text": "300 gallon fuel tank"}]}'
        )
    ]
    client.messages.create.return_value = msg
    return client


@pytest.fixture
def service(mock_store, mock_anthropic) -> EvaluationService:
    return EvaluationService(vector_store=mock_store, anthropic_client=mock_anthropic)


_CRITERIA = [
    {"name": "range", "description": "Fuel range for long passages", "weight": 0.6},
    {"name": "comfort", "description": "Liveaboard comfort", "weight": 0.4},
]

_CHECKLIST_RESPONSES = [
    {"item_text": "Check engine hours", "response": "pass", "notes": None},
    {"item_text": "Inspect raw water pump", "response": "fail", "notes": "Leaking"},
]


# ── evaluate() ────────────────────────────────────────────────────────────────


def test_evaluate_returns_score(service: EvaluationService, mock_store: MagicMock) -> None:
    result = service.evaluate(
        yacht_name="Mainship 390",
        collection_ids=[1],
        criteria=_CRITERIA,
        checklist_responses=_CHECKLIST_RESPONSES,
    )
    assert "overall_score" in result
    assert isinstance(result["overall_score"], float)


def test_evaluate_returns_summary(service: EvaluationService) -> None:
    result = service.evaluate(
        yacht_name="Mainship 390",
        collection_ids=[1],
        criteria=_CRITERIA,
        checklist_responses=_CHECKLIST_RESPONSES,
    )
    assert "summary" in result
    assert isinstance(result["summary"], str)


def test_evaluate_returns_criteria_detail(service: EvaluationService) -> None:
    result = service.evaluate(
        yacht_name="Mainship 390",
        collection_ids=[1],
        criteria=_CRITERIA,
        checklist_responses=_CHECKLIST_RESPONSES,
    )
    assert "criteria_scores" in result
    assert len(result["criteria_scores"]) == len(_CRITERIA)


def test_evaluate_queries_vector_store_per_criterion(
    service: EvaluationService, mock_store: MagicMock
) -> None:
    service.evaluate(
        yacht_name="Test",
        collection_ids=[1],
        criteria=_CRITERIA,
        checklist_responses=[],
    )
    # One query per criterion
    assert mock_store.query.call_count == len(_CRITERIA)


def test_evaluate_calls_claude_per_criterion(
    service: EvaluationService, mock_anthropic: MagicMock
) -> None:
    mock_anthropic.messages.create.reset_mock()
    service.evaluate(
        yacht_name="Test",
        collection_ids=[1],
        criteria=_CRITERIA,
        checklist_responses=[],
    )
    # One call per criterion + one summary call
    assert mock_anthropic.messages.create.call_count == len(_CRITERIA) + 1


def test_evaluate_score_bounded_0_to_10(service: EvaluationService) -> None:
    result = service.evaluate(
        yacht_name="Test",
        collection_ids=None,
        criteria=_CRITERIA,
        checklist_responses=[],
    )
    assert 0.0 <= result["overall_score"] <= 10.0


def test_evaluate_criterion_score_structure(service: EvaluationService) -> None:
    result = service.evaluate(
        yacht_name="Test",
        collection_ids=[1],
        criteria=_CRITERIA,
        checklist_responses=_CHECKLIST_RESPONSES,
    )
    cs = result["criteria_scores"][0]
    assert "name" in cs
    assert "score" in cs
    assert "reasoning" in cs
    assert "weight" in cs


def test_evaluate_includes_sources(service: EvaluationService) -> None:
    result = service.evaluate(
        yacht_name="Test",
        collection_ids=[1],
        criteria=_CRITERIA,
        checklist_responses=[],
    )
    assert "sources" in result
    assert isinstance(result["sources"], list)


def test_evaluate_handles_invalid_json_from_claude(
    service: EvaluationService, mock_anthropic: MagicMock
) -> None:
    mock_anthropic.messages.create.return_value.content[0].text = "Score is about 7 out of 10."
    result = service.evaluate(
        yacht_name="Test",
        collection_ids=[1],
        criteria=[_CRITERIA[0]],
        checklist_responses=[],
    )
    # Should not raise; falls back gracefully
    assert "overall_score" in result


def test_evaluate_no_criteria_returns_zero(service: EvaluationService) -> None:
    result = service.evaluate(
        yacht_name="Test",
        collection_ids=[1],
        criteria=[],
        checklist_responses=[],
    )
    assert result["overall_score"] == 0.0
