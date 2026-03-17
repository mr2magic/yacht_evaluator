"""Checklist groups, responses, and export endpoints."""

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.checklist import ChecklistGroup, ChecklistItem
from app.models.checklist_response import ChecklistResponse
from app.models.yacht import Yacht

router = APIRouter(tags=["checklist"])

ResponseValue = Literal["pass", "fail", "na", "note"]


# ── Schemas ───────────────────────────────────────────────────────────────────


class ItemOut(BaseModel):
    id: int
    item_number: int
    item_text: str
    active: bool


class GroupOut(BaseModel):
    id: int
    name: str
    sort_order: int
    description: str | None
    items: list[ItemOut]


class ResponseIn(BaseModel):
    response: ResponseValue
    notes: str | None = None


class ResponseOut(BaseModel):
    id: int
    yacht_id: int
    item_id: int
    response: str
    notes: str | None
    updated_at: str

    @classmethod
    def from_orm(cls, r: ChecklistResponse) -> "ResponseOut":
        return cls(
            id=r.id,
            yacht_id=r.yacht_id,
            item_id=r.item_id,
            response=r.response,
            notes=r.notes,
            updated_at=r.updated_at.isoformat(),
        )


# ── Groups & Items ────────────────────────────────────────────────────────────


@router.get("/checklist/groups", response_model=list[GroupOut])
def get_groups(db: Annotated[Session, Depends(get_db)]) -> list[GroupOut]:
    groups = db.query(ChecklistGroup).order_by(ChecklistGroup.sort_order).all()
    result = []
    for g in groups:
        items = (
            db.query(ChecklistItem)
            .filter(ChecklistItem.group_id == g.id, ChecklistItem.active.is_(True))
            .order_by(ChecklistItem.item_number)
            .all()
        )
        result.append(
            GroupOut(
                id=g.id,
                name=g.name,
                sort_order=g.sort_order,
                description=g.description,
                items=[
                    ItemOut(
                        id=i.id, item_number=i.item_number, item_text=i.item_text, active=i.active
                    )
                    for i in items
                ],
            )
        )
    return result


# ── Responses ─────────────────────────────────────────────────────────────────


@router.get("/checklists/{yacht_id}", response_model=list[ResponseOut])
def get_responses(yacht_id: int, db: Annotated[Session, Depends(get_db)]) -> list[ResponseOut]:
    if db.get(Yacht, yacht_id) is None:
        raise HTTPException(status_code=404, detail="Yacht not found")
    responses = db.query(ChecklistResponse).filter(ChecklistResponse.yacht_id == yacht_id).all()
    return [ResponseOut.from_orm(r) for r in responses]


@router.put("/checklists/{yacht_id}/items/{item_id}", response_model=ResponseOut)
def put_response(
    yacht_id: int,
    item_id: int,
    body: ResponseIn,
    db: Annotated[Session, Depends(get_db)],
) -> ResponseOut:
    if db.get(Yacht, yacht_id) is None:
        raise HTTPException(status_code=404, detail="Yacht not found")
    if db.get(ChecklistItem, item_id) is None:
        raise HTTPException(status_code=404, detail="Checklist item not found")

    existing = (
        db.query(ChecklistResponse)
        .filter(ChecklistResponse.yacht_id == yacht_id, ChecklistResponse.item_id == item_id)
        .first()
    )
    if existing:
        existing.response = body.response
        existing.notes = body.notes
        db.commit()
        db.refresh(existing)
        return ResponseOut.from_orm(existing)

    new_resp = ChecklistResponse(
        yacht_id=yacht_id, item_id=item_id, response=body.response, notes=body.notes
    )
    db.add(new_resp)
    db.commit()
    db.refresh(new_resp)
    return ResponseOut.from_orm(new_resp)


# ── Export ────────────────────────────────────────────────────────────────────


@router.get("/checklists/{yacht_id}/export")
def export_checklist(
    yacht_id: int,
    db: Annotated[Session, Depends(get_db)],
    format: Annotated[str, Query()] = "json",  # noqa: A002
) -> dict[str, Any]:
    yacht = db.get(Yacht, yacht_id)
    if yacht is None:
        raise HTTPException(status_code=404, detail="Yacht not found")

    groups = db.query(ChecklistGroup).order_by(ChecklistGroup.sort_order).all()
    responses_map: dict[int, ChecklistResponse] = {
        r.item_id: r
        for r in db.query(ChecklistResponse).filter(ChecklistResponse.yacht_id == yacht_id).all()
    }

    total_items = 0
    responded_items = 0
    export_groups = []

    for g in groups:
        items = (
            db.query(ChecklistItem)
            .filter(ChecklistItem.group_id == g.id, ChecklistItem.active.is_(True))
            .order_by(ChecklistItem.item_number)
            .all()
        )
        group_items = []
        for item in items:
            total_items += 1
            resp = responses_map.get(item.id)
            if resp:
                responded_items += 1
            group_items.append(
                {
                    "id": item.id,
                    "item_number": item.item_number,
                    "item_text": item.item_text,
                    "response": resp.response if resp else None,
                    "notes": resp.notes if resp else None,
                }
            )
        export_groups.append({"id": g.id, "name": g.name, "items": group_items})

    return {
        "yacht_id": yacht_id,
        "yacht_name": yacht.name,
        "total_items": total_items,
        "responded_items": responded_items,
        "groups": export_groups,
    }
