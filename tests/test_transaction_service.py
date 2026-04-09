from __future__ import annotations

from app.services import subscription_service, transaction_service


def test_transaction_filtering(client):
    response = client.get(
        "/api/transactions",
        params={"user_id": 1, "category": "dining"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert len(payload) == 2
    assert all(item["category"] == "dining" for item in payload)


def test_monthly_spending_summary(db_session):
    summary = transaction_service.get_monthly_spending_summary(
        db_session,
        user_id=1,
        month="2026-03",
        category="dining",
    )
    assert summary["found"] is True
    assert round(summary["total_spent"], 2) == 229.20
    assert summary["largest_expense"]["merchant_name"] == "Maple House"


def test_detect_recurring_subscriptions(db_session):
    subscriptions = subscription_service.detect_recurring_subscriptions(db_session, user_id=1)
    merchant_names = {item["merchant_name"] for item in subscriptions}
    assert "Netflix" in merchant_names
    assert "Spotify" in merchant_names
