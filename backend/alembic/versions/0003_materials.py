"""Add material catalog and immutable file versions.

Revision ID: 0003_materials
Revises: 0002_users
"""
from alembic import op
import sqlalchemy as sa

revision = "0003_materials"
down_revision = "0002_users"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "materials",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("module_code", sa.String(length=40), sa.ForeignKey("vehicle_modules.code", ondelete="RESTRICT"), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("category", sa.String(length=60), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="draft"),
        sa.Column("created_by", sa.String(length=36), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_materials_module_code", "materials", ["module_code"])
    op.create_index("ix_materials_category", "materials", ["category"])
    op.create_index("ix_materials_status", "materials", ["status"])

    op.create_table(
        "material_versions",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("material_id", sa.String(length=36), sa.ForeignKey("materials.id", ondelete="CASCADE"), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("mime_type", sa.String(length=100), nullable=False),
        sa.Column("byte_size", sa.Integer(), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("storage_key", sa.String(length=500), nullable=False, unique=True),
        sa.Column("uploaded_by", sa.String(length=36), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("material_id", "version_number", name="uq_material_version_number"),
    )
    op.create_index("ix_material_versions_material_id", "material_versions", ["material_id"])


def downgrade() -> None:
    op.drop_index("ix_material_versions_material_id", table_name="material_versions")
    op.drop_table("material_versions")
    op.drop_index("ix_materials_status", table_name="materials")
    op.drop_index("ix_materials_category", table_name="materials")
    op.drop_index("ix_materials_module_code", table_name="materials")
    op.drop_table("materials")
