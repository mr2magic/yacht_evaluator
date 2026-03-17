"""Checklist router tests — TDD."""

import itertools

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.database import Base, get_db
from app.main import app
from app.models.checklist import ChecklistGroup, ChecklistItem
from app.models.yacht import Yacht

# Unique item-number counter avoids UNIQUE violations across test runs
_item_counter = itertools.count(50000)


@pytest.fixture(scope="module")
def cl_engine():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)


@pytest.fixture
def cl_db(cl_engine):
    with Session(cl_engine) as session:
        yield session
        session.rollback()


@pytest.fixture
def seeded(cl_db: Session):
    """Seed one group, three items, and one yacht."""
    group = ChecklistGroup(name="Engines & Transmission", sort_order=2)
    cl_db.add(group)
    cl_db.flush()

    items = [
        ChecklistItem(
            group_id=group.id, item_number=next(_item_counter), item_text="Check engine hours"
        ),
        ChecklistItem(
            group_id=group.id, item_number=next(_item_counter), item_text="Inspect raw water pump"
        ),
        ChecklistItem(
            group_id=group.id, item_number=next(_item_counter), item_text="Check transmission fluid"
        ),
    ]
    for item in items:
        cl_db.add(item)
    cl_db.flush()

    yacht = Yacht(name="Test Yacht")
    cl_db.add(yacht)
    cl_db.flush()

    return {"group": group, "items": items, "yacht": yacht}


@pytest.fixture
def client(cl_db: Session) -> TestClient:
    app.dependency_overrides[get_db] = lambda: cl_db
    yield TestClient(app)
    app.dependency_overrides.clear()


# ── Groups & Items ────────────────────────────────────────────────────────────


def test_get_groups_returns_list(client: TestClient, seeded: dict) -> None:
    response = client.get("/checklist/groups")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_get_groups_includes_items(client: TestClient, seeded: dict) -> None:
    response = client.get("/checklist/groups")
    groups = response.json()
    engine_group = next((g for g in groups if g["name"] == "Engines & Transmission"), None)
    assert engine_group is not None
    assert len(engine_group["items"]) == 3


def test_groups_sorted_by_sort_order(client: TestClient, cl_db: Session) -> None:
    g1 = ChecklistGroup(name="ZZZ Last", sort_order=99)
    g2 = ChecklistGroup(name="AAA First", sort_order=1)
    cl_db.add_all([g1, g2])
    cl_db.flush()
    response = client.get("/checklist/groups")
    groups = response.json()
    orders = [g["sort_order"] for g in groups]
    assert orders == sorted(orders)


# ── Responses ─────────────────────────────────────────────────────────────────


def test_get_responses_empty(client: TestClient, seeded: dict) -> None:
    yacht_id = seeded["yacht"].id
    response = client.get(f"/checklists/{yacht_id}")
    assert response.status_code == 200
    assert response.json() == []


def test_put_response(client: TestClient, seeded: dict) -> None:
    yacht_id = seeded["yacht"].id
    item_id = seeded["items"][0].id
    response = client.put(
        f"/checklists/{yacht_id}/items/{item_id}",
        json={"response": "pass", "notes": "Looks great"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["response"] == "pass"
    assert body["notes"] == "Looks great"


def test_put_response_updates_existing(client: TestClient, seeded: dict) -> None:
    yacht_id = seeded["yacht"].id
    item_id = seeded["items"][1].id
    client.put(f"/checklists/{yacht_id}/items/{item_id}", json={"response": "pass"})
    r = client.put(
        f"/checklists/{yacht_id}/items/{item_id}", json={"response": "fail", "notes": "Leaking"}
    )
    assert r.status_code == 200
    assert r.json()["response"] == "fail"


def test_get_responses_after_put(client: TestClient, seeded: dict) -> None:
    yacht_id = seeded["yacht"].id
    item_id = seeded["items"][2].id
    client.put(f"/checklists/{yacht_id}/items/{item_id}", json={"response": "na"})
    response = client.get(f"/checklists/{yacht_id}")
    responses = response.json()
    item_responses = [r for r in responses if r["item_id"] == item_id]
    assert len(item_responses) == 1
    assert item_responses[0]["response"] == "na"


def test_put_response_invalid_value(client: TestClient, seeded: dict) -> None:
    yacht_id = seeded["yacht"].id
    item_id = seeded["items"][0].id
    response = client.put(
        f"/checklists/{yacht_id}/items/{item_id}",
        json={"response": "invalid"},
    )
    assert response.status_code == 422


def test_put_response_yacht_not_found(client: TestClient, seeded: dict) -> None:
    item_id = seeded["items"][0].id
    response = client.put(f"/checklists/99999/items/{item_id}", json={"response": "pass"})
    assert response.status_code == 404


def test_put_response_item_not_found(client: TestClient, seeded: dict) -> None:
    yacht_id = seeded["yacht"].id
    response = client.put(f"/checklists/{yacht_id}/items/99999", json={"response": "pass"})
    assert response.status_code == 404


# ── Export ────────────────────────────────────────────────────────────────────


def test_export_json(client: TestClient, seeded: dict) -> None:
    yacht_id = seeded["yacht"].id
    item_id = seeded["items"][0].id
    client.put(f"/checklists/{yacht_id}/items/{item_id}", json={"response": "pass"})
    response = client.get(f"/checklists/{yacht_id}/export?format=json")
    assert response.status_code == 200
    body = response.json()
    assert "yacht_id" in body
    assert "groups" in body


def test_export_default_is_json(client: TestClient, seeded: dict) -> None:
    yacht_id = seeded["yacht"].id
    response = client.get(f"/checklists/{yacht_id}/export")
    assert response.status_code == 200
    assert "groups" in response.json()


def test_export_progress_counts(client: TestClient, seeded: dict, cl_db: Session) -> None:
    # Fresh yacht for clean count
    yacht = Yacht(name="Progress Yacht")
    cl_db.add(yacht)
    cl_db.flush()
    item_id = seeded["items"][0].id
    client.put(f"/checklists/{yacht.id}/items/{item_id}", json={"response": "pass"})
    response = client.get(f"/checklists/{yacht.id}/export")
    body = response.json()
    assert body["total_items"] > 0
    assert body["responded_items"] >= 1
