"""Evaluation endpoints — run AI evaluation and compare yachts."""

from typing import Annotated, Any

import anthropic
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.evaluation.service import EvaluationService
from app.ingestion.vector_store import VectorStore
from app.models.checklist import ChecklistItem
from app.models.checklist_response import ChecklistResponse
from app.models.evaluation import Evaluation
from app.models.profile import UseCaseProfile
from app.models.yacht import Yacht, YachtDocument

router = APIRouter(prefix="/evaluate", tags=["evaluation"])


def get_evaluation_service() -> EvaluationService:
    store = VectorStore(persist_path=settings.chroma_persist_path)
    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    return EvaluationService(vector_store=store, anthropic_client=client)


# ── Schemas ───────────────────────────────────────────────────────────────────


class CriterionScore(BaseModel):
    name: str
    score: float
    reasoning: str
    weight: float
    citations: list[dict[str, Any]]


class EvaluationOut(BaseModel):
    id: int
    yacht_id: int
    profile_id: int
    overall_score: float
    summary: str
    criteria_scores: list[CriterionScore]
    sources: list[dict[str, Any]]
    created_at: str


class CompareEntry(BaseModel):
    yacht_id: int
    yacht_name: str
    score: float
    summary: str | None
    criteria_scores: list[dict[str, Any]]
    evaluated_at: str


# ── Helpers ───────────────────────────────────────────────────────────────────


def _get_checklist_responses(yacht_id: int, db: Session) -> list[dict[str, Any]]:
    rows = db.query(ChecklistResponse).filter(ChecklistResponse.yacht_id == yacht_id).all()
    result = []
    for r in rows:
        item = db.get(ChecklistItem, r.item_id)
        result.append(
            {
                "item_text": item.item_text if item else f"Item {r.item_id}",
                "response": r.response,
                "notes": r.notes,
            }
        )
    return result


def _get_collection_ids(yacht_id: int, db: Session) -> list[int] | None:
    links = db.query(YachtDocument).filter(YachtDocument.yacht_id == yacht_id).all()
    if not links:
        return None
    from app.models.document import Document

    doc_ids = [lnk.document_id for lnk in links]
    docs = db.query(Document).filter(Document.id.in_(doc_ids)).all()
    col_ids = list({d.collection_id for d in docs})
    return col_ids if col_ids else None


# ── Endpoints ─────────────────────────────────────────────────────────────────


@router.get("/{yacht_id}/profile/{profile_id}", response_model=EvaluationOut)
def get_latest_evaluation(
    yacht_id: int,
    profile_id: int,
    db: Annotated[Session, Depends(get_db)],
) -> EvaluationOut:
    ev = (
        db.query(Evaluation)
        .filter(Evaluation.yacht_id == yacht_id, Evaluation.profile_id == profile_id)
        .order_by(Evaluation.created_at.desc())
        .first()
    )
    if ev is None:
        raise HTTPException(status_code=404, detail="No evaluation found")
    criteria_scores = (ev.detail or {}).get("criteria_scores", [])
    return EvaluationOut(
        id=ev.id,
        yacht_id=yacht_id,
        profile_id=profile_id,
        overall_score=ev.score or 0.0,
        summary=ev.summary or "",
        criteria_scores=[CriterionScore(**cs) for cs in criteria_scores],
        sources=ev.sources or [],
        created_at=ev.created_at.isoformat(),
    )


@router.post("/{yacht_id}/profile/{profile_id}", response_model=EvaluationOut)
def run_evaluation(
    yacht_id: int,
    profile_id: int,
    db: Annotated[Session, Depends(get_db)],
    service: Annotated[EvaluationService, Depends(get_evaluation_service)],
) -> EvaluationOut:
    yacht = db.get(Yacht, yacht_id)
    if yacht is None:
        raise HTTPException(status_code=404, detail="Yacht not found")

    profile = db.get(UseCaseProfile, profile_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found")

    checklist_responses = _get_checklist_responses(yacht_id, db)
    collection_ids = _get_collection_ids(yacht_id, db)

    result = service.evaluate(
        yacht_name=yacht.name,
        collection_ids=collection_ids,
        criteria=profile.criteria,
        checklist_responses=checklist_responses,
    )

    evaluation = Evaluation(
        yacht_id=yacht_id,
        profile_id=profile_id,
        score=result["overall_score"],
        summary=result["summary"],
        detail={"criteria_scores": result["criteria_scores"]},
        sources=result["sources"],
    )
    db.add(evaluation)
    db.commit()
    db.refresh(evaluation)

    return EvaluationOut(
        id=evaluation.id,
        yacht_id=yacht_id,
        profile_id=profile_id,
        overall_score=result["overall_score"],
        summary=result["summary"],
        criteria_scores=[CriterionScore(**cs) for cs in result["criteria_scores"]],
        sources=result["sources"],
        created_at=evaluation.created_at.isoformat(),
    )


@router.get("/compare", response_model=list[CompareEntry])
def compare_yachts(
    profile_id: Annotated[int, Query()],
    db: Annotated[Session, Depends(get_db)],
) -> list[CompareEntry]:
    profile = db.get(UseCaseProfile, profile_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found")

    # Latest evaluation per yacht for this profile
    evals = (
        db.query(Evaluation)
        .filter(Evaluation.profile_id == profile_id)
        .order_by(Evaluation.score.desc())
        .all()
    )

    seen: set[int] = set()
    entries: list[CompareEntry] = []
    for ev in evals:
        if ev.yacht_id in seen:
            continue
        seen.add(ev.yacht_id)
        yacht = db.get(Yacht, ev.yacht_id)
        criteria_scores = (ev.detail or {}).get("criteria_scores", []) if ev.detail else []
        entries.append(
            CompareEntry(
                yacht_id=ev.yacht_id,
                yacht_name=yacht.name if yacht else f"Yacht {ev.yacht_id}",
                score=ev.score or 0.0,
                summary=ev.summary,
                criteria_scores=criteria_scores,
                evaluated_at=ev.created_at.isoformat(),
            )
        )
    return entries
