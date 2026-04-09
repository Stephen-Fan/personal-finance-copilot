from __future__ import annotations

import os
from pathlib import Path
from datetime import date, datetime, timezone

import pytest
from fastapi.testclient import TestClient


TEST_DB_PATH = Path(__file__).resolve().parent / "test_finance_assistant.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH}"
os.environ["AUTO_INIT_DB"] = "true"
os.environ["OPENAI_API_KEY"] = "test-key"

from app.db.base import Base
from app.db.models import FinancialAccount, Subscription, Transaction, User, UserPreference
from app.db.session import SessionLocal, engine
from app.main import app


@pytest.fixture(autouse=True)
def reset_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    try:
        user = User(
            user_code="U0001",
            full_name="Alex Chen",
            email="alex.chen@example.com",
            phone="3125551001",
            address="Chicago, IL",
        )
        session.add(user)
        session.flush()

        account_one = FinancialAccount(
            user_id=user.id,
            account_code="A1001",
            account_type="checking",
            institution_name="Chase",
            account_last4="1024",
            currency="USD",
            status="active",
        )
        account_two = FinancialAccount(
            user_id=user.id,
            account_code="A1002",
            account_type="credit_card",
            institution_name="Chase Sapphire",
            account_last4="4408",
            currency="USD",
            status="active",
        )
        session.add_all([account_one, account_two])
        session.flush()

        session.add(
            UserPreference(
                user_id=user.id,
                preferred_name="Alex",
                response_style="plain_english",
                response_length="short",
                preferred_language="en",
                focus_topics="subscriptions, dining",
                additional_preferences="Prefer concise summaries",
            )
        )

        session.add_all(
            [
                Transaction(
                    user_id=user.id,
                    account_id=account_one.id,
                    transaction_code="T1",
                    transaction_date=datetime(2026, 3, 1, 12, 0, tzinfo=timezone.utc),
                    merchant_name="Acme Payroll",
                    category="salary",
                    amount=4200.00,
                    direction="income",
                    payment_method="ach",
                    description="Payroll",
                ),
                Transaction(
                    user_id=user.id,
                    account_id=account_two.id,
                    transaction_code="T2",
                    transaction_date=datetime(2026, 3, 5, 12, 0, tzinfo=timezone.utc),
                    merchant_name="Netflix",
                    category="subscriptions",
                    amount=15.49,
                    direction="expense",
                    payment_method="credit_card",
                    description="Streaming",
                ),
                Transaction(
                    user_id=user.id,
                    account_id=account_two.id,
                    transaction_code="T3",
                    transaction_date=datetime(2026, 3, 8, 12, 0, tzinfo=timezone.utc),
                    merchant_name="Sushi K",
                    category="dining",
                    amount=86.40,
                    direction="expense",
                    payment_method="credit_card",
                    description="Dinner",
                ),
                Transaction(
                    user_id=user.id,
                    account_id=account_two.id,
                    transaction_code="T4",
                    transaction_date=datetime(2026, 3, 18, 12, 0, tzinfo=timezone.utc),
                    merchant_name="Maple House",
                    category="dining",
                    amount=142.80,
                    direction="expense",
                    payment_method="credit_card",
                    description="Team dinner",
                ),
                Transaction(
                    user_id=user.id,
                    account_id=account_two.id,
                    transaction_code="T5",
                    transaction_date=datetime(2026, 4, 5, 12, 0, tzinfo=timezone.utc),
                    merchant_name="Netflix",
                    category="subscriptions",
                    amount=15.49,
                    direction="expense",
                    payment_method="credit_card",
                    description="Streaming",
                ),
            ]
        )

        session.add_all(
            [
                Subscription(
                    user_id=user.id,
                    merchant_name="Netflix",
                    amount=15.49,
                    billing_cycle="monthly",
                    next_due_date=date(2026, 4, 15),
                    status="active",
                ),
                Subscription(
                    user_id=user.id,
                    merchant_name="Spotify",
                    amount=10.99,
                    billing_cycle="monthly",
                    next_due_date=date(2026, 4, 10),
                    status="active",
                ),
            ]
        )
        session.commit()
        yield
    finally:
        session.close()


@pytest.fixture()
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def db_session():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
