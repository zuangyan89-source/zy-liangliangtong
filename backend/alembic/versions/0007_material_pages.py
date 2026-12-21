"""Persist page-level text extracted from material versions.

Revision ID: 0007_material_pages
Revises: 0006_extracted_text
"""
from alembic import op
import sqlalchemy as sa

revision = "0007_material_pages"
down_revision = "0006_extracted_text"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "material_pages",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "version_id",
            sa.String(length=36),
            sa.ForeignKey("material_versions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("page_number", sa.Integer(), nullable=False),
        sa.Column("extracted_text", sa.Text(), nullable=False, server_default=""),
        sa.UniqueConstraint(
            "version_id", "page_number", name="uq_material_page_version_number"
        ),
    )
    op.create_index(
        "ix_material_pages_version_id", "material_pages", ["version_id"]
    )


def downgrade() -> None:
    op.drop_index("ix_material_pages_version_id", table_name="material_pages")
    op.drop_table("material_pages")
