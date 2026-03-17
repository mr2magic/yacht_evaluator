"""Tests for all SQLAlchemy models — written before implementation (TDD)."""

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.checklist import ChecklistGroup, ChecklistItem
from app.models.checklist_response import ChecklistResponse
from app.models.collection import Collection
from app.models.document import Document
from app.models.evaluation import Evaluation
from app.models.profile import UseCaseProfile
from app.models.yacht import Yacht, YachtDocument

# ── Collection ────────────────────────────────────────────────────────────────


def test_create_collection(db: Session) -> None:
    col = Collection(name="Reference Docs", description="General reference material")
    db.add(col)
    db.flush()
    assert col.id is not None
    assert col.name == "Reference Docs"
    assert col.created_at is not None


def test_collection_name_required(db: Session) -> None:
    with pytest.raises((IntegrityError, TypeError)):
        col = Collection()
        db.add(col)
        db.flush()


# ── Document ──────────────────────────────────────────────────────────────────


def test_create_document_file(db: Session) -> None:
    col = Collection(name="Specs")
    db.add(col)
    db.flush()

    doc = Document(
        collection_id=col.id,
        title="Mainship 390 Brochure",
        source_type="file",
        source_path="/uploads/mainship390.pdf",
        format="pdf",
    )
    db.add(doc)
    db.flush()
    assert doc.id is not None
    assert doc.collection_id == col.id
    assert doc.ingested_at is not None


def test_create_document_url(db: Session) -> None:
    col = Collection(name="Web")
    db.add(col)
    db.flush()

    doc = Document(
        collection_id=col.id,
        title="Cruisers Forum Thread",
        source_type="url",
        source_path="https://cruisersforum.com/forums/f151/mainship-390.html",
        format="html",
    )
    db.add(doc)
    db.flush()
    assert doc.source_type == "url"


# ── ChecklistGroup & ChecklistItem ────────────────────────────────────────────


def test_create_checklist_group(db: Session) -> None:
    group = ChecklistGroup(name="Engines & Transmission", sort_order=3)
    db.add(group)
    db.flush()
    assert group.id is not None


def test_create_checklist_item(db: Session) -> None:
    group = ChecklistGroup(name="Hull", sort_order=105)
    db.add(group)
    db.flush()

    item = ChecklistItem(
        group_id=group.id,
        item_number=9730,
        item_text="Color",
        active=True,
    )
    db.add(item)
    db.flush()
    assert item.id is not None
    assert item.item_number == 9730
    assert item.active is True


def test_checklist_item_default_active(db: Session) -> None:
    group = ChecklistGroup(name="Safety", sort_order=104)
    db.add(group)
    db.flush()

    item = ChecklistItem(group_id=group.id, item_number=9515, item_text="Halon?")
    db.add(item)
    db.flush()
    assert item.active is True


# ── Yacht & YachtDocument ─────────────────────────────────────────────────────


def test_create_yacht(db: Session) -> None:
    yacht = Yacht(
        name="Mainship 390",
        make="Mainship",
        model="390 Trawler",
        year=2005,
        asking_price=185000.00,
        location="Annapolis, MD",
    )
    db.add(yacht)
    db.flush()
    assert yacht.id is not None
    assert yacht.created_at is not None


def test_yacht_document_link(db: Session) -> None:
    col = Collection(name="Boat Docs")
    db.add(col)
    db.flush()

    doc = Document(
        collection_id=col.id,
        title="Survey",
        source_type="file",
        source_path="/uploads/survey.pdf",
        format="pdf",
    )
    yacht = Yacht(name="Grand Banks 42", make="Grand Banks", model="42")
    db.add_all([doc, yacht])
    db.flush()

    link = YachtDocument(yacht_id=yacht.id, document_id=doc.id)
    db.add(link)
    db.flush()
    assert link.id is not None


# ── ChecklistResponse ─────────────────────────────────────────────────────────


def test_create_checklist_response(db: Session) -> None:
    group = ChecklistGroup(name="General", sort_order=1)
    db.add(group)
    db.flush()

    item = ChecklistItem(group_id=group.id, item_number=9100, item_text="Warranty")
    yacht = Yacht(name="Nordhavn 40", make="Nordhavn", model="40")
    db.add_all([item, yacht])
    db.flush()

    resp = ChecklistResponse(
        yacht_id=yacht.id,
        item_id=item.id,
        response="pass",
        notes="Transferable 1-year warranty included",
    )
    db.add(resp)
    db.flush()
    assert resp.id is not None
    assert resp.updated_at is not None


def test_checklist_response_values(db: Session) -> None:
    group = ChecklistGroup(name="G", sort_order=99)
    db.add(group)
    db.flush()
    item = ChecklistItem(group_id=group.id, item_number=9999, item_text="Test item")
    yacht = Yacht(name="Test Yacht", make="Test", model="M1")
    db.add_all([item, yacht])
    db.flush()

    for value in ("pass", "fail", "na", "note"):
        resp = ChecklistResponse(yacht_id=yacht.id, item_id=item.id, response=value)
        db.add(resp)
        db.flush()
        assert resp.response == value


# ── UseCaseProfile ────────────────────────────────────────────────────────────


def test_create_profile(db: Session) -> None:
    profile = UseCaseProfile(
        name="Great America Loop",
        description="Ocean-capable, long range, anchor systems",
        criteria=[
            {"name": "Range", "weight": 0.3, "description": "Fuel range in nautical miles"},
            {"name": "Safety", "weight": 0.25, "description": "Safety equipment completeness"},
        ],
    )
    db.add(profile)
    db.flush()
    assert profile.id is not None
    assert len(profile.criteria) == 2
    assert profile.criteria[0]["name"] == "Range"


# ── Evaluation ────────────────────────────────────────────────────────────────


def test_create_evaluation(db: Session) -> None:
    yacht = Yacht(name="Ranger Tug 29", make="Ranger Tug", model="29")
    profile = UseCaseProfile(
        name="Lake Cruising",
        description="Day use, shallow draft",
        criteria=[{"name": "Draft", "weight": 0.5, "description": "Shallow draft preferred"}],
    )
    db.add_all([yacht, profile])
    db.flush()

    evaluation = Evaluation(
        yacht_id=yacht.id,
        profile_id=profile.id,
        score=82.5,
        summary="Good fit for lake cruising with minor concerns about beam width.",
        detail={"Range": {"score": 90, "reasoning": "300nm range is adequate"}},
        sources=[{"document_id": 1, "chunk": "The Ranger Tug 29 has a 4.5ft draft"}],
    )
    db.add(evaluation)
    db.flush()
    assert evaluation.id is not None
    assert evaluation.score == 82.5
    assert evaluation.created_at is not None
