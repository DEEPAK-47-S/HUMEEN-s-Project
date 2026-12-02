"""increment2_crm_lead_utm

Revision ID: h4b5c6d7e8f9
Revises: g3a4b5c6d7e8
Create Date: 2026-12-02 12:48:00.000000
"""
from alembic import op
import sqlalchemy as sa

revision = "h4b5c6d7e8f9"
down_revision = "g3a4b5c6d7e8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for col_name, col_type in [
        ("original_source", sa.String(length=100)),
        ("utm_source", sa.String(length=100)),
        ("utm_medium", sa.String(length=100)),
        ("utm_campaign", sa.String(length=150)),
        ("utm_term", sa.String(length=100)),
        ("utm_content", sa.String(length=100)),
        ("instagram_url", sa.String(length=255)),
        ("facebook_url", sa.String(length=255)),
        ("linkedin_url", sa.String(length=255)),
        ("youtube_url", sa.String(length=255)),
        ("website_url", sa.String(length=255)),
    ]:
        op.add_column("leads", sa.Column(col_name, col_type, nullable=True))


def downgrade() -> None:
    for col_name in [
        "website_url", "youtube_url", "linkedin_url", "facebook_url", "instagram_url",
        "utm_content", "utm_term", "utm_campaign", "utm_medium", "utm_source", "original_source",
    ]:
        op.drop_column("leads", col_name)
