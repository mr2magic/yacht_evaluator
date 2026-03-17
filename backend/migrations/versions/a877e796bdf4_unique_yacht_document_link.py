"""unique_yacht_document_link

Revision ID: a877e796bdf4
Revises: feb77121d315
Create Date: 2026-03-17 16:26:17.407208

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a877e796bdf4"
down_revision: str | Sequence[str] | None = "feb77121d315"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Remove any duplicate rows before adding the constraint
    op.execute(
        """
        DELETE FROM yacht_documents a
        USING yacht_documents b
        WHERE a.id > b.id
          AND a.yacht_id = b.yacht_id
          AND a.document_id = b.document_id
        """
    )
    op.create_unique_constraint("uq_yacht_document", "yacht_documents", ["yacht_id", "document_id"])


def downgrade() -> None:
    op.drop_constraint("uq_yacht_document", "yacht_documents", type_="unique")
