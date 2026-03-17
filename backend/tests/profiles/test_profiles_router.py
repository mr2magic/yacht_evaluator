"""Use-case profile router tests — TDD."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.database import Base, get_db
from app.main import app


@pytest.fixture(scope="module")
def profile_engine():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)


@pytest.fixture
def profile_db(profile_engine):
    with Session(profile_engine) as session:
        yield session
        session.rollback()


@pytest.fixture
def client(profile_db: Session) -> TestClient:
    app.dependency_overrides[get_db] = lambda: profile_db
    yield TestClient(app)
    app.dependency_overrides.clear()


_CRITERIA = [
    {"name": "range", "description": "Fuel range for long passages", "weight": 0.4},
    {"name": "comfort", "description": "Liveaboard comfort", "weight": 0.6},
]


# ── Profile CRUD ──────────────────────────────────────────────────────────────


def test_list_profiles_empty(client: TestClient) -> None:
    response = client.get("/profiles")
    assert response.status_code == 200
    assert response.json() == []


def test_create_profile(client: TestClient) -> None:
    response = client.post(
        "/profiles",
        json={
            "name": "Great America Loop",
            "description": "Long-range liveaboard",
            "criteria": _CRITERIA,
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Great America Loop"
    assert len(body["criteria"]) == 2


def test_create_profile_name_required(client: TestClient) -> None:
    response = client.post("/profiles", json={"criteria": []})
    assert response.status_code == 422


def test_list_profiles_returns_created(client: TestClient) -> None:
    client.post("/profiles", json={"name": "Lake Cruising", "criteria": []})
    response = client.get("/profiles")
    assert response.status_code == 200
    names = [p["name"] for p in response.json()]
    assert "Lake Cruising" in names


def test_get_profile(client: TestClient) -> None:
    r = client.post("/profiles", json={"name": "Live-aboard Retirement", "criteria": _CRITERIA})
    profile_id = r.json()["id"]
    response = client.get(f"/profiles/{profile_id}")
    assert response.status_code == 200
    assert response.json()["name"] == "Live-aboard Retirement"


def test_get_profile_not_found(client: TestClient) -> None:
    response = client.get("/profiles/99999")
    assert response.status_code == 404


def test_update_profile(client: TestClient) -> None:
    r = client.post("/profiles", json={"name": "Draft Profile", "criteria": []})
    profile_id = r.json()["id"]
    response = client.put(
        f"/profiles/{profile_id}",
        json={"name": "Updated Profile", "criteria": _CRITERIA},
    )
    assert response.status_code == 200
    assert response.json()["name"] == "Updated Profile"
    assert len(response.json()["criteria"]) == 2


def test_update_profile_not_found(client: TestClient) -> None:
    response = client.put("/profiles/99999", json={"name": "X", "criteria": []})
    assert response.status_code == 404


def test_delete_profile(client: TestClient) -> None:
    r = client.post("/profiles", json={"name": "To Delete", "criteria": []})
    profile_id = r.json()["id"]
    response = client.delete(f"/profiles/{profile_id}")
    assert response.status_code == 204
    assert client.get(f"/profiles/{profile_id}").status_code == 404


def test_delete_profile_not_found(client: TestClient) -> None:
    response = client.delete("/profiles/99999")
    assert response.status_code == 404


def test_criteria_weights_stored(client: TestClient) -> None:
    r = client.post(
        "/profiles",
        json={"name": "Weight Test", "criteria": _CRITERIA},
    )
    body = r.json()
    assert body["criteria"][0]["weight"] == 0.4
    assert body["criteria"][1]["weight"] == 0.6
