"""Initial concierge schema."""

import sqlalchemy as sa
from alembic import op

revision = "20260628_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("email", sa.String(255), unique=True),
        sa.Column("name", sa.String(120)),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
    )
    op.create_table(
        "sessions",
        sa.Column("id", sa.String(100), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id")),
        sa.Column("language", sa.String(20), nullable=False, server_default="auto"),
        sa.Column("context", sa.JSON(), nullable=False),
        sa.Column("started_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_sessions_user_id", "sessions", ["user_id"])
    op.create_table(
        "conversations",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("session_id", sa.String(100), sa.ForeignKey("sessions.id"), nullable=False),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
    )
    op.create_index(
        "ix_conversations_session_created",
        "conversations",
        ["session_id", "created_at"],
    )
    op.create_table(
        "recipients",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id")),
        sa.Column("relationship_type", sa.String(60)),
        sa.Column("location", sa.String(120)),
        sa.Column("preferences", sa.JSON(), nullable=False),
    )
    op.create_table(
        "gift_history",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("recipient_id", sa.String(36), sa.ForeignKey("recipients.id"), nullable=False),
        sa.Column("product_id", sa.String(100), nullable=False),
        sa.Column("ordered_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
    )
    op.create_index(
        "ix_gift_history_recipient_order", "gift_history", ["recipient_id", "ordered_at"]
    )
    op.create_table(
        "recommendations",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("session_id", sa.String(100), sa.ForeignKey("sessions.id"), nullable=False),
        sa.Column("product_id", sa.String(100), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("accepted_at", sa.DateTime()),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_recommendations_session_id", "recommendations", ["session_id"])
    op.create_table(
        "delivery_quotes",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("session_id", sa.String(100), sa.ForeignKey("sessions.id"), nullable=False),
        sa.Column("district", sa.String(120), nullable=False),
        sa.Column("delivery_cost", sa.Float(), nullable=False),
        sa.Column("quote_payload", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
    )
    op.create_table(
        "agent_logs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("session_id", sa.String(100), nullable=False),
        sa.Column("correlation_id", sa.String(36), nullable=False),
        sa.Column("agent", sa.String(80), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("duration_ms", sa.Float(), nullable=False),
        sa.Column("detail", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_agent_logs_session_id", "agent_logs", ["session_id"])
    op.create_index("ix_agent_logs_correlation_id", "agent_logs", ["correlation_id"])


def downgrade() -> None:
    for table in (
        "agent_logs",
        "delivery_quotes",
        "recommendations",
        "gift_history",
        "recipients",
        "conversations",
        "sessions",
        "users",
    ):
        op.drop_table(table)

