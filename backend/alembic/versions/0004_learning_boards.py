"""Add four learning boards and board-scoped material catalog.

Revision ID: 0004_learning_boards
Revises: 0003_materials
"""
from alembic import op
import sqlalchemy as sa

revision = "0004_learning_boards"
down_revision = "0003_materials"
branch_labels = None
depends_on = None

BOARDS = [
    ("ground_staff", "地勤组", "LCR200J3 动车组、25G 型普速客车学习资料及地勤专业题库", 1),
    ("train_crew", "乘务组", "动集、普客作业指导书及乘务专业题库", 2),
    ("safety_management", "安全管理", "安全资料、红线管理办法", 3),
    ("fault_levels", "故障等级", "按故障现象、关键词和等级查找故障等级", 4),
]


def upgrade() -> None:
    op.create_table(
        "learning_boards",
        sa.Column("code", sa.String(length=40), primary_key=True),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="active"),
    )
    board_table = sa.table(
        "learning_boards",
        sa.column("code", sa.String),
        sa.column("name", sa.String),
        sa.column("description", sa.Text),
        sa.column("sort_order", sa.Integer),
        sa.column("status", sa.String),
    )
    op.bulk_insert(board_table, [
        {"code": code, "name": name, "description": description, "sort_order": order, "status": "active"}
        for code, name, description, order in BOARDS
    ])
    op.add_column("materials", sa.Column("board_code", sa.String(length=40), nullable=True))
    op.execute("UPDATE materials SET board_code = 'ground_staff' WHERE board_code IS NULL")
    with op.batch_alter_table("materials") as batch_op:
        batch_op.alter_column("module_code", existing_type=sa.String(length=40), nullable=True)
        batch_op.alter_column("board_code", existing_type=sa.String(length=40), nullable=False)
        batch_op.create_foreign_key("fk_materials_board_code_learning_boards", "learning_boards", ["board_code"], ["code"], ondelete="RESTRICT")
        batch_op.create_index("ix_materials_board_code", ["board_code"])


def downgrade() -> None:
    with op.batch_alter_table("materials") as batch_op:
        batch_op.drop_index("ix_materials_board_code")
        batch_op.drop_constraint("fk_materials_board_code_learning_boards", type_="foreignkey")
        batch_op.drop_column("board_code")
        batch_op.alter_column("module_code", existing_type=sa.String(length=40), nullable=False)
    op.drop_table("learning_boards")
