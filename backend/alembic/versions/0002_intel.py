"""threat intelligence: intel_events, intel_identifiers

Revision ID: 0002
Revises: 0001
"""
import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "intel_events",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("source", sa.String(10), nullable=False),
        sa.Column("kind", sa.String(10), nullable=False),
        sa.Column("campaign_id", sa.String(12), nullable=True),
        sa.Column("signature", sa.JSON, nullable=True),
        sa.Column("skeleton", sa.String(200), nullable=False, server_default=""),
        sa.Column("category", sa.String(50), nullable=False, server_default=""),
        sa.Column("risk_score", sa.Integer, nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_intel_events_campaign_id", "intel_events", ["campaign_id"])
    op.create_index("ix_intel_events_created_at", "intel_events", ["created_at"])
    op.create_table(
        "intel_identifiers",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("event_id", sa.Integer, sa.ForeignKey("intel_events.id", ondelete="CASCADE"), nullable=False),
        sa.Column("type", sa.String(10), nullable=False),
        sa.Column("value_hash", sa.String(64), nullable=False),
        sa.Column("value_masked", sa.String(120), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_intel_identifiers_event_id", "intel_identifiers", ["event_id"])
    op.create_index("ix_intel_identifiers_value_hash", "intel_identifiers", ["value_hash"])


def downgrade() -> None:
    op.drop_table("intel_identifiers")
    op.drop_table("intel_events")
