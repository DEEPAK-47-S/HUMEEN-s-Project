"""stage_k11_standardize_chennai_branch_code

Revision ID: e5f6a7b8c9d0
Revises: d4e5f6a7b8c9
Create Date: 2026-11-30 23:46:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = 'e5f6a7b8c9d0'
down_revision: Union[str, None] = 'd4e5f6a7b8c9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Standardize Chennai branch code from CHN to CH
    op.execute("UPDATE branches SET code = 'CH' WHERE code = 'CHN' OR name LIKE '%Chennai%';")
    op.execute("UPDATE employees SET employee_code = REPLACE(employee_code, 'CHN-', 'CH-') WHERE employee_code LIKE 'CHN-%';")


def downgrade() -> None:
    pass
