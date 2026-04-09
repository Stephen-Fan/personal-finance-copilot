from __future__ import annotations

from app.core.settings import get_settings


class FakeOpenAIClient:
    def __init__(self) -> None:
        pass


class FakeFinanceAgent:
    def __init__(self, db, llm_client) -> None:
        self.db = db
        self.llm_client = llm_client

    def run(
        self,
        user_query,
        images=None,
        debug_planner=False,
        memory_context=None,
        verified_identity=None,
    ):
        return {
            "answer": "You have two active subscriptions: Netflix and Spotify.",
            "tool_outputs": [
                {
                    "tool_name": "detect_recurring_subscriptions",
                    "arguments": {"user_code": "U0001"},
                    "result": {
                        "found": True,
                        "count": 2,
                        "subscriptions": [
                            {"merchant_name": "Netflix"},
                            {"merchant_name": "Spotify"},
                        ],
                    },
                }
            ],
            "planner_debug": {"mocked": True} if debug_planner else None,
        }


def test_agent_query_success(client, monkeypatch):
    monkeypatch.setattr("app.api.routes.OpenAIClient", FakeOpenAIClient)
    monkeypatch.setattr("app.api.routes.FinanceAgent", FakeFinanceAgent)

    response = client.post(
        "/api/agent/query",
        json={"query": "I am U0001. Do I have recurring subscriptions?"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert "Netflix" in payload["answer"]
    assert payload["tool_outputs"][0]["tool_name"] == "detect_recurring_subscriptions"


def test_agent_query_missing_api_key_uses_mock_mode(client):
    settings = get_settings()
    original_key = settings.openai_api_key
    settings.openai_api_key = None
    try:
        response = client.post("/api/agent/query", json={"query": "I am U0001. Summarize my spending."})
        assert response.status_code == 200
        assert "spent" in response.json()["answer"].lower()
    finally:
        settings.openai_api_key = original_key


def test_verify_identity_and_use_token(client):
    verify_response = client.post(
        "/api/auth/verify-identity",
        json={"user_code": "U0001", "email": "alex.chen@example.com"},
    )

    assert verify_response.status_code == 200
    verification_payload = verify_response.json()
    assert verification_payload["verified"] is True
    assert verification_payload["verification_token"]

    response = client.post(
        "/api/agent/query",
        json={
            "query": "Do I have recurring subscriptions?",
            "verification_token": verification_payload["verification_token"],
        },
    )

    assert response.status_code == 200
    assert "subscriptions" in response.json()["answer"].lower()
