"""Use-case profile CRUD endpoints."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.profile import UseCaseProfile

router = APIRouter(prefix="/profiles", tags=["profiles"])


# ── Schemas ───────────────────────────────────────────────────────────────────


class CriterionIn(BaseModel):
    name: str
    description: str | None = None
    weight: float = 1.0


class ProfileIn(BaseModel):
    name: str
    description: str | None = None
    criteria: list[CriterionIn] = []


class ProfileOut(BaseModel):
    id: int
    name: str
    description: str | None
    criteria: list[dict[str, Any]]
    created_at: str

    @classmethod
    def from_orm(cls, p: UseCaseProfile) -> "ProfileOut":
        return cls(
            id=p.id,
            name=p.name,
            description=p.description,
            criteria=p.criteria,
            created_at=p.created_at.isoformat(),
        )


# ── Profile CRUD ──────────────────────────────────────────────────────────────


@router.get("", response_model=list[ProfileOut])
def list_profiles(db: Annotated[Session, Depends(get_db)]) -> list[ProfileOut]:
    profiles = db.query(UseCaseProfile).order_by(UseCaseProfile.created_at.desc()).all()
    return [ProfileOut.from_orm(p) for p in profiles]


@router.post("", response_model=ProfileOut, status_code=201)
def create_profile(body: ProfileIn, db: Annotated[Session, Depends(get_db)]) -> ProfileOut:
    profile = UseCaseProfile(
        name=body.name,
        description=body.description,
        criteria=[c.model_dump() for c in body.criteria],
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return ProfileOut.from_orm(profile)


@router.get("/{profile_id}", response_model=ProfileOut)
def get_profile(profile_id: int, db: Annotated[Session, Depends(get_db)]) -> ProfileOut:
    profile = db.get(UseCaseProfile, profile_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found")
    return ProfileOut.from_orm(profile)


@router.put("/{profile_id}", response_model=ProfileOut)
def update_profile(
    profile_id: int, body: ProfileIn, db: Annotated[Session, Depends(get_db)]
) -> ProfileOut:
    profile = db.get(UseCaseProfile, profile_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found")
    profile.name = body.name
    profile.description = body.description
    profile.criteria = [c.model_dump() for c in body.criteria]
    db.commit()
    db.refresh(profile)
    return ProfileOut.from_orm(profile)


@router.delete("/{profile_id}", status_code=204)
def delete_profile(profile_id: int, db: Annotated[Session, Depends(get_db)]) -> None:
    profile = db.get(UseCaseProfile, profile_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found")
    db.delete(profile)
    db.commit()
