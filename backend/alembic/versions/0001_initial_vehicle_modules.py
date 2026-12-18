"""Create vehicle module catalog.

Revision ID: 0001_initial
Revises:
"""
from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    modules = op.create_table(
        "vehicle_modules",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("code", sa.String(length=40), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="active"),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
    )
    op.create_index("ix_vehicle_modules_code", "vehicle_modules", ["code"], unique=True)
    op.bulk_insert(
        modules,
        [
            {"id": "f7b1a0e1-9b2e-4c4a-8e10-000000000001", "code": "LCR200J3", "name": "LCR200J3 型动力集中动车组", "description": "动力集中动车组专业知识学习模块", "status": "active", "sort_order": 10},
            {"id": "f7b1a0e1-9b2e-4c4a-8e10-000000000002", "code": "25G", "name": "25G 型普速客车", "description": "普速客车专业知识学习模块", "status": "active", "sort_order": 20},
        ],
    )


def downgrade() -> None:
    op.drop_index("ix_vehicle_modules_code", table_name="vehicle_modules")
    op.drop_table("vehicle_modules")
