"""increment3_crm_meetings_lost_future

Revision ID: i5c6d7e8f9a0
Revises: h4b5c6d7e8f9
Create Date: 2026-12-02 13:47:00.000000
"""
from alembic import op
import sqlalchemy as sa

revision = "i5c6d7e8f9a0"
down_revision = "h4b5c6d7e8f9"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "lead_meetings",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("lead_id", sa.String(length=36), sa.ForeignKey("leads.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("meeting_mode", sa.String(length=40), nullable=False, server_default="Video"),
        sa.Column("meeting_date", sa.DateTime(), nullable=False),
        sa.Column("location", sa.String(length=255), nullable=True),
        sa.Column("online_link", sa.String(length=255), nullable=True),
        sa.Column("agenda", sa.Text(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("outcome", sa.String(length=100), nullable=True),
        sa.Column("next_action", sa.String(length=255), nullable=True),
        sa.Column("status", sa.String(length=40), nullable=False, server_default="Scheduled"),
        sa.Column("calendar_event_id", sa.String(length=36), sa.ForeignKey("calendar_events.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_by", sa.String(length=36), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )

    for col_name, col_type in [
        ("lost_reason", sa.String(length=150)),
        ("lost_date", sa.DateTime()),
        ("lost_competitor", sa.String(length=150)),
        ("lost_deal_value", sa.Numeric(12, 2)),
        ("can_reapproach", sa.Boolean()),
        ("reapproach_date", sa.DateTime()),
        ("future_category", sa.String(length=150)),
        ("future_notes", sa.Text()),
    ]:
        op.add_column("leads", sa.Column(col_name, col_type, nullable=True))


def downgrade() -> None:
    for col_name in [
        "future_notes", "future_category", "reapproach_date", "can_reapproach",
        "lost_deal_value", "lost_competitor", "lost_date", "lost_reason",
    ]:
        op.drop_column("leads", col_name)
    op.drop_table("lead_meetings")
