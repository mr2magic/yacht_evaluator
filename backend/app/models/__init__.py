# Import all models here so Alembic and tests can discover them
from app.models.checklist import ChecklistGroup, ChecklistItem
from app.models.checklist_response import ChecklistResponse
from app.models.collection import Collection
from app.models.document import Document
from app.models.evaluation import Evaluation
from app.models.profile import UseCaseProfile
from app.models.yacht import Yacht, YachtDocument

__all__ = [
    "Collection",
    "Document",
    "ChecklistGroup",
    "ChecklistItem",
    "Yacht",
    "YachtDocument",
    "ChecklistResponse",
    "UseCaseProfile",
    "Evaluation",
]
