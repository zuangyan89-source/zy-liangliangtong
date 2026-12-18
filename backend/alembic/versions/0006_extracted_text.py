"""Add extracted text to material versions for document search.

Revision ID: 0006_extracted_text
Revises: 0005_fault_levels
"""
from alembic import op
import sqlalchemy as sa

revision = "0006_extracted_text"
down_revision = "0005_fault_levels"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("material_versions", sa.Column("extracted_text", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("material_versions", "extracted_text")
