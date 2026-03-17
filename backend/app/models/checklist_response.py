from datetime import UTC, datetime

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class ChecklistResponse(Base):
    __tablename__ = "checklist_responses"

    id: Mapped[int] = mapped_column(primary_key=True)
    yacht_id: Mapped[int] = mapped_column(ForeignKey("yachts.id"), nullable=False)
    item_id: Mapped[int] = mapped_column(ForeignKey("checklist_items.id"), nullable=False)
    response: Mapped[str] = mapped_column(String(10), nullable=False)  # pass | fail | na | note
    notes: Mapped[str | None] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )
