from __future__ import annotations


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_list_accounts(client):
    response = client.get("/api/accounts", params={"user_id": 1})
    assert response.status_code == 200
    payload = response.json()
    assert len(payload) == 2
    assert {item["account_type"] for item in payload} == {"checking", "credit_card"}
