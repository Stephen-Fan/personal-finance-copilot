from __future__ import annotations

from app.services import memory_service, transaction_service, user_service


def test_memory_search_hybrid(db_session):
    user = user_service.get_user_by_code(db_session, "U0001")
    assert user is not None
    memory_service.refresh_business_memory(db_session, user)

    results = memory_service.search_financial_events(
        db_session,
        user_id=user.id,
        query="Have I had any Netflix charges recently?",
        top_n=5,
    )

    assert results
    assert any("Netflix" in item["event"].title or "Netflix" in (item["event"].summary or "") for item in results)


def test_vector_fallback_without_financial_events(db_session):
    results = memory_service.search_financial_events(
        db_session,
        user_id=1,
        query="salary deposit",
        top_n=3,
    )
    assert results == []
