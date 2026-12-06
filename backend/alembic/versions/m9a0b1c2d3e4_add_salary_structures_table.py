"""add salary_structures table

Revision ID: m9a0b1c2d3e4
Revises: l8f9a0b1c2d3
Create Date: 2026-12-06 12:04:00.000000
"""
from alembic import op
import sqlalchemy as sa


revision = "m9a0b1c2d3e4"
down_revision = "l8f9a0b1c2d3"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    if sa.inspect(bind).has_table("salary_structures"):
        return
    op.create_table(
        "salary_structures",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("employee_id", sa.String(length=36), nullable=False),
        sa.Column("employee_code", sa.String(length=30), nullable=False),
        sa.Column("branch_id", sa.String(length=36), nullable=True),
        sa.Column("basic", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("hra", sa.Numeric(precision=12, scale=2), nullable=False, server_default="0"),
        sa.Column("allowance", sa.Numeric(precision=12, scale=2), nullable=False, server_default="0"),
        sa.Column("special_allowance", sa.Numeric(precision=12, scale=2), nullable=False, server_default="0"),
        sa.Column("variable_pay", sa.Numeric(precision=12, scale=2), nullable=False, server_default="0"),
        sa.Column("bonus", sa.Numeric(precision=12, scale=2), nullable=False, server_default="0"),
        sa.Column("deductions", sa.Numeric(precision=12, scale=2), nullable=False, server_default="0"),
        sa.Column("employer_contribution", sa.Numeric(precision=12, scale=2), nullable=False, server_default="0"),
        sa.Column("currency", sa.String(length=10), nullable=False, server_default="INR"),
        sa.Column("effective_from", sa.Date(), nullable=False),
        sa.Column("effective_to", sa.Date(), nullable=True),
        sa.Column("approval_status", sa.String(length=30), nullable=False, server_default="APPROVED"),
        sa.Column("created_by", sa.String(length=120), nullable=True),
        sa.Column("approved_by", sa.String(length=120), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["branch_id"], ["branches.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["employee_id"], ["employees.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_salary_structures_employee_id", "salary_structures", ["employee_id"], unique=False)
    op.create_index("ix_salary_structures_employee_code", "salary_structures", ["employee_code"], unique=False)
    op.create_index("ix_salary_structures_effective_from", "salary_structures", ["effective_from"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_salary_structures_effective_from", table_name="salary_structures")
    op.drop_index("ix_salary_structures_employee_code", table_name="salary_structures")
    op.drop_index("ix_salary_structures_employee_id", table_name="salary_structures")
    op.drop_table("salary_structures")
