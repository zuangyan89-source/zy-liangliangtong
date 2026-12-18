"""Create source-traceable fault-level lookup records.

Revision ID: 0005_fault_levels
Revises: 0004_learning_boards
"""
from alembic import op
import sqlalchemy as sa

revision = "0005_fault_levels"
down_revision = "0004_learning_boards"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "fault_level_entries",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("board_code", sa.String(length=40), sa.ForeignKey("learning_boards.code", ondelete="RESTRICT"), nullable=False, server_default="fault_levels"),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("symptoms", sa.Text(), nullable=False),
        sa.Column("keywords", sa.Text(), nullable=False, server_default=""),
        sa.Column("vehicle_scope", sa.String(length=160), nullable=True),
        sa.Column("system_scope", sa.String(length=160), nullable=True),
        sa.Column("fault_level", sa.String(length=80), nullable=False),
        sa.Column("criteria", sa.Text(), nullable=False),
        sa.Column("source_version_id", sa.String(length=36), sa.ForeignKey("material_versions.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("source_page", sa.String(length=80), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="draft"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_fault_level_entries_board_code", "fault_level_entries", ["board_code"])
    op.create_index("ix_fault_level_entries_title", "fault_level_entries", ["title"])
    op.create_index("ix_fault_level_entries_status", "fault_level_entries", ["status"])


def downgrade() -> None:
    op.drop_index("ix_fault_level_entries_status", table_name="fault_level_entries")
    op.drop_index("ix_fault_level_entries_title", table_name="fault_level_entries")
    op.drop_index("ix_fault_level_entries_board_code", table_name="fault_level_entries")
    op.drop_table("fault_level_entries")
