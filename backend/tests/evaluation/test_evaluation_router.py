"""Evaluation router tests — TDD."""

from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.database import Base, get_db
from app.evaluation.service import EvaluationService
from app.main import app
from app.models.collection import Collection
from app.models.document import Document
from app.models.profile import UseCaseProfile
from app.models.yacht import Yacht, YachtDocument
from app.routers.evaluation import get_evaluation_service


@pytest.fixture(scope="module")
def eval_engine():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)


@pytest.fixture
def eval_db(eval_engine):
    with Session(eval_engine) as session:
        yield session
        session.rollback()


@pytest.fixture
def mock_eval_service():
    svc = MagicMock(spec=EvaluationService)
    svc.evaluate.return_value = {
        "overall_score": 7.4,
        "summary": "Good candidate for the Great Loop with strong range.",
        "criteria_scores": [
            {
                "name": "range",
                "score": 8.5,
                "reasoning": "300 gallon tank.",
                "weight": 0.6,
                "citations": [],
            },
            {
                "name": "comfort",
                "score": 5.8,
                "reasoning": "Adequate but basic.",
                "weight": 0.4,
                "citations": [],
            },
        ],
        "sources": [{"doc_id": 1, "chunk_index": 0, "text": "300 gallon", "score": 0.88}],
    }
    return svc


@pytest.fixture
def seeded(eval_db: Session):
    col = Collection(name="Eval Test Collection")
    eval_db.add(col)
    eval_db.flush()

    doc = Document(
        collection_id=col.id,
        title="Mainship Manual",
        source_type="file",
        source_path="manual.pdf",
        format="pdf",
        chunk_count=10,
    )
    eval_db.add(doc)
    eval_db.flush()

    yacht = Yacht(name="Mainship 390")
    eval_db.add(yacht)
    eval_db.flush()

    eval_db.add(YachtDocument(yacht_id=yacht.id, document_id=doc.id))
    eval_db.flush()

    profile = UseCaseProfile(
        name="Great Loop",
        criteria=[
            {"name": "range", "weight": 0.6},
            {"name": "comfort", "weight": 0.4},
        ],
    )
    eval_db.add(profile)
    eval_db.flush()

    return {"yacht": yacht, "profile": profile, "doc": doc}


@pytest.fixture
def client(eval_db: Session, mock_eval_service: MagicMock) -> TestClient:
    app.dependency_overrides[get_db] = lambda: eval_db
    app.dependency_overrides[get_evaluation_service] = lambda: mock_eval_service
    yield TestClient(app)
    app.dependency_overrides.clear()


# ── POST /evaluate ────────────────────────────────────────────────────────────


def test_evaluate_returns_200(client: TestClient, seeded: dict) -> None:
    yacht_id = seeded["yacht"].id
    profile_id = seeded["profile"].id
    response = client.post(f"/evaluate/{yacht_id}/profile/{profile_id}")
    assert response.status_code == 200


def test_evaluate_response_structure(client: TestClient, seeded: dict) -> None:
    yacht_id = seeded["yacht"].id
    profile_id = seeded["profile"].id
    body = client.post(f"/evaluate/{yacht_id}/profile/{profile_id}").json()
    assert "overall_score" in body
    assert "summary" in body
    assert "criteria_scores" in body


def test_evaluate_stores_result(client: TestClient, seeded: dict, eval_db: Session) -> None:
    from app.models.evaluation import Evaluation

    yacht_id = seeded["yacht"].id
    profile_id = seeded["profile"].id
    client.post(f"/evaluate/{yacht_id}/profile/{profile_id}")
    stored = (
        eval_db.query(Evaluation)
        .filter(Evaluation.yacht_id == yacht_id, Evaluation.profile_id == profile_id)
        .first()
    )
    assert stored is not None
    assert stored.score == pytest.approx(7.4, abs=0.01)


def test_evaluate_yacht_not_found(client: TestClient, seeded: dict) -> None:
    profile_id = seeded["profile"].id
    response = client.post(f"/evaluate/99999/profile/{profile_id}")
    assert response.status_code == 404


def test_evaluate_profile_not_found(client: TestClient, seeded: dict) -> None:
    yacht_id = seeded["yacht"].id
    response = client.post(f"/evaluate/{yacht_id}/profile/99999")
    assert response.status_code == 404


def test_evaluate_passes_criteria_to_service(
    client: TestClient, seeded: dict, mock_eval_service: MagicMock
) -> None:
    yacht_id = seeded["yacht"].id
    profile_id = seeded["profile"].id
    client.post(f"/evaluate/{yacht_id}/profile/{profile_id}")
    call = mock_eval_service.evaluate.call_args
    assert call.kwargs.get("criteria") is not None
    assert len(call.kwargs["criteria"]) == 2


# ── GET /evaluate/compare ─────────────────────────────────────────────────────


def test_compare_returns_200(client: TestClient, seeded: dict) -> None:
    profile_id = seeded["profile"].id
    response = client.get(f"/evaluate/compare?profile_id={profile_id}")
    assert response.status_code == 200


def test_compare_returns_list(client: TestClient, seeded: dict, eval_db: Session) -> None:
    # First run an evaluation so there's something to compare
    from app.models.evaluation import Evaluation

    yacht_id = seeded["yacht"].id
    profile_id = seeded["profile"].id
    eval_db.add(
        Evaluation(
            yacht_id=yacht_id,
            profile_id=profile_id,
            score=7.4,
            summary="Good",
            detail={"criteria_scores": []},
            sources=[],
        )
    )
    eval_db.commit()

    response = client.get(f"/evaluate/compare?profile_id={profile_id}")
    body = response.json()
    assert isinstance(body, list)
    assert len(body) >= 1


def test_compare_sorted_by_score(client: TestClient, seeded: dict, eval_db: Session) -> None:
    from app.models.evaluation import Evaluation

    profile_id = seeded["profile"].id

    y2 = Yacht(name="Second Yacht")
    eval_db.add(y2)
    eval_db.flush()
    eval_db.add(
        Evaluation(
            yacht_id=y2.id,
            profile_id=profile_id,
            score=9.1,
            summary="Better",
            detail={},
            sources=[],
        )
    )
    eval_db.commit()

    response = client.get(f"/evaluate/compare?profile_id={profile_id}")
    scores = [r["score"] for r in response.json()]
    assert scores == sorted(scores, reverse=True)


def test_compare_profile_not_found(client: TestClient) -> None:
    response = client.get("/evaluate/compare?profile_id=99999")
    assert response.status_code == 404
