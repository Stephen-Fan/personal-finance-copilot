from __future__ import annotations

from alembic import op
import sqlalchemy as sa

try:
    from pgvector.sqlalchemy import Vector
except ImportError:  # pragma: no cover
    Vector = None


revision = "20260405_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_code", sa.String(length=64), nullable=False),
        sa.Column("full_name", sa.String(length=128), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("phone", sa.String(length=32), nullable=True),
        sa.Column("address", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("user_code"),
        sa.UniqueConstraint("email"),
    )
    op.create_index("ix_users_id", "users", ["id"])
    op.create_index("ix_users_user_code", "users", ["user_code"])
    op.create_index("ix_users_email", "users", ["email"])
    op.create_index("ix_users_phone", "users", ["phone"])

    op.create_table(
        "financial_accounts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("account_code", sa.String(length=64), nullable=False),
        sa.Column("account_type", sa.String(length=32), nullable=False),
        sa.Column("institution_name", sa.String(length=128), nullable=False),
        sa.Column("account_last4", sa.String(length=8), nullable=True),
        sa.Column("currency", sa.String(length=16), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("account_code"),
    )
    op.create_index("ix_financial_accounts_id", "financial_accounts", ["id"])
    op.create_index("ix_financial_accounts_user_id", "financial_accounts", ["user_id"])
    op.create_index("ix_financial_accounts_account_code", "financial_accounts", ["account_code"])
    op.create_index("ix_financial_accounts_account_type", "financial_accounts", ["account_type"])
    op.create_index("ix_financial_accounts_account_last4", "financial_accounts", ["account_last4"])

    op.create_table(
        "transactions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("account_id", sa.Integer(), sa.ForeignKey("financial_accounts.id"), nullable=False),
        sa.Column("transaction_code", sa.String(length=64), nullable=False),
        sa.Column("transaction_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("merchant_name", sa.String(length=255), nullable=True),
        sa.Column("category", sa.String(length=64), nullable=True),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("direction", sa.String(length=16), nullable=False),
        sa.Column("payment_method", sa.String(length=64), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("transaction_code"),
    )
    op.create_index("ix_transactions_id", "transactions", ["id"])
    op.create_index("ix_transactions_user_id", "transactions", ["user_id"])
    op.create_index("ix_transactions_account_id", "transactions", ["account_id"])
    op.create_index("ix_transactions_transaction_code", "transactions", ["transaction_code"])
    op.create_index("ix_transactions_transaction_date", "transactions", ["transaction_date"])
    op.create_index("ix_transactions_merchant_name", "transactions", ["merchant_name"])
    op.create_index("ix_transactions_category", "transactions", ["category"])
    op.create_index("ix_transactions_direction", "transactions", ["direction"])

    op.create_table(
        "subscriptions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("merchant_name", sa.String(length=255), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("billing_cycle", sa.String(length=32), nullable=False),
        sa.Column("next_due_date", sa.Date(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_subscriptions_id", "subscriptions", ["id"])
    op.create_index("ix_subscriptions_user_id", "subscriptions", ["user_id"])
    op.create_index("ix_subscriptions_merchant_name", "subscriptions", ["merchant_name"])
    op.create_index("ix_subscriptions_next_due_date", "subscriptions", ["next_due_date"])

    op.create_table(
        "user_preferences",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("preferred_name", sa.String(length=128), nullable=True),
        sa.Column("response_style", sa.String(length=64), nullable=True),
        sa.Column("response_length", sa.String(length=32), nullable=True),
        sa.Column("preferred_language", sa.String(length=32), nullable=True),
        sa.Column("focus_topics", sa.Text(), nullable=True),
        sa.Column("additional_preferences", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("user_id"),
    )
    op.create_index("ix_user_preferences_id", "user_preferences", ["id"])
    op.create_index("ix_user_preferences_user_id", "user_preferences", ["user_id"])

    op.create_table(
        "user_profiles",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("profile_summary", sa.Text(), nullable=True),
        sa.Column("communication_style", sa.String(length=128), nullable=True),
        sa.Column("preferred_topics", sa.Text(), nullable=True),
        sa.Column("stable_preferences", sa.Text(), nullable=True),
        sa.Column("source_summary", sa.Text(), nullable=True),
        sa.Column("refreshed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("user_id"),
    )
    op.create_index("ix_user_profiles_id", "user_profiles", ["id"])
    op.create_index("ix_user_profiles_user_id", "user_profiles", ["user_id"])

    embedding_column = (
        sa.Column("embedding", Vector(1536), nullable=True)
        if Vector is not None and bind.dialect.name == "postgresql"
        else sa.Column("embedding", sa.JSON(), nullable=True)
    )
    op.create_table(
        "financial_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("event_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("source_type", sa.String(length=64), nullable=False),
        sa.Column("source_id", sa.String(length=64), nullable=True),
        embedding_column,
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_financial_events_id", "financial_events", ["id"])
    op.create_index("ix_financial_events_user_id", "financial_events", ["user_id"])
    op.create_index("ix_financial_events_event_type", "financial_events", ["event_type"])
    op.create_index("ix_financial_events_event_time", "financial_events", ["event_time"])
    op.create_index("ix_financial_events_source_type", "financial_events", ["source_type"])

    op.create_table(
        "conversation_memories",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("session_id", sa.String(length=128), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("multimodal_payload", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_conversation_memories_id", "conversation_memories", ["id"])
    op.create_index("ix_conversation_memories_user_id", "conversation_memories", ["user_id"])
    op.create_index("ix_conversation_memories_session_id", "conversation_memories", ["session_id"])


def downgrade() -> None:
    op.drop_index("ix_conversation_memories_session_id", table_name="conversation_memories")
    op.drop_index("ix_conversation_memories_user_id", table_name="conversation_memories")
    op.drop_index("ix_conversation_memories_id", table_name="conversation_memories")
    op.drop_table("conversation_memories")

    op.drop_index("ix_financial_events_source_type", table_name="financial_events")
    op.drop_index("ix_financial_events_event_time", table_name="financial_events")
    op.drop_index("ix_financial_events_event_type", table_name="financial_events")
    op.drop_index("ix_financial_events_user_id", table_name="financial_events")
    op.drop_index("ix_financial_events_id", table_name="financial_events")
    op.drop_table("financial_events")

    op.drop_index("ix_user_profiles_user_id", table_name="user_profiles")
    op.drop_index("ix_user_profiles_id", table_name="user_profiles")
    op.drop_table("user_profiles")

    op.drop_index("ix_user_preferences_user_id", table_name="user_preferences")
    op.drop_index("ix_user_preferences_id", table_name="user_preferences")
    op.drop_table("user_preferences")

    op.drop_index("ix_subscriptions_next_due_date", table_name="subscriptions")
    op.drop_index("ix_subscriptions_merchant_name", table_name="subscriptions")
    op.drop_index("ix_subscriptions_user_id", table_name="subscriptions")
    op.drop_index("ix_subscriptions_id", table_name="subscriptions")
    op.drop_table("subscriptions")

    op.drop_index("ix_transactions_direction", table_name="transactions")
    op.drop_index("ix_transactions_category", table_name="transactions")
    op.drop_index("ix_transactions_merchant_name", table_name="transactions")
    op.drop_index("ix_transactions_transaction_date", table_name="transactions")
    op.drop_index("ix_transactions_transaction_code", table_name="transactions")
    op.drop_index("ix_transactions_account_id", table_name="transactions")
    op.drop_index("ix_transactions_user_id", table_name="transactions")
    op.drop_index("ix_transactions_id", table_name="transactions")
    op.drop_table("transactions")

    op.drop_index("ix_financial_accounts_account_last4", table_name="financial_accounts")
    op.drop_index("ix_financial_accounts_account_type", table_name="financial_accounts")
    op.drop_index("ix_financial_accounts_account_code", table_name="financial_accounts")
    op.drop_index("ix_financial_accounts_user_id", table_name="financial_accounts")
    op.drop_index("ix_financial_accounts_id", table_name="financial_accounts")
    op.drop_table("financial_accounts")

    op.drop_index("ix_users_phone", table_name="users")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_index("ix_users_user_code", table_name="users")
    op.drop_index("ix_users_id", table_name="users")
    op.drop_table("users")
