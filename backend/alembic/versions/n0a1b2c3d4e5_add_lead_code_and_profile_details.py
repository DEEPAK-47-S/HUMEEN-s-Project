"""add lead_code and profile_details to leads

Revision ID: n0a1b2c3d4e5
Revises: m9a0b1c2d3e4
Create Date: 2026-12-21 18:36:00.000000
"""
from alembic import op
import sqlalchemy as sa


revision = "n0a1b2c3d4e5"
down_revision = "m9a0b1c2d3e4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    cols = {c["name"] for c in sa.inspect(bind).get_columns("leads")}
    if "lead_code" not in cols:
        op.add_column("leads", sa.Column("lead_code", sa.String(length=30), nullable=True))
        op.create_index("ix_leads_lead_code", "leads", ["lead_code"], unique=True)
    if "profile_details" not in cols:
        op.add_column("leads", sa.Column("profile_details", sa.Text(), nullable=True))


def downgrade() -> None:
    bind = op.get_bind()
    cols = {c["name"] for c in sa.inspect(bind).get_columns("leads")}
    if "profile_details" in cols:
        op.drop_column("leads", "profile_details")
    if "lead_code" in cols:
        op.drop_index("ix_leads_lead_code", table_name="leads")
        op.drop_column("leads", "lead_code")
