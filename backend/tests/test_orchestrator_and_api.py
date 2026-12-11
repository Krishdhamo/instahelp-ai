from fastapi.testclient import TestClient
import pytest

from agent import orchestrator
from api import main as api_main


class FakeExecutor:
    def __init__(self):
        self.calls = []

    def invoke(self, payload):
        self.calls.append(payload)
        history_len = len(payload.get("chat_history", []))
        return {"output": f"Echo: {payload['input']} (history={history_len})"}


def test_orchestrator_requires_valid_api_key(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="GROQ_API_KEY"):
        orchestrator.get_agent_executor()

    monkeypatch.setenv("GROQ_API_KEY", "your-groq-api-key-here")
    with pytest.raises(RuntimeError, match="GROQ_API_KEY"):
        orchestrator.get_agent_executor()


def test_health_and_root_endpoints():
    client = TestClient(api_main.app)
    r_root = client.get("/")
    assert r_root.status_code == 200
    assert "InstaHelp AI" in r_root.json()["message"]

    r_health = client.get("/health")
    assert r_health.status_code == 200
    assert r_health.json() == {"status": "ok"}


def test_chat_validation_rejects_blank_fields():
    client = TestClient(api_main.app)
    r1 = client.post("/chat", json={"session_id": "   ", "message": "Hello"})
    assert r1.status_code == 422

    r2 = client.post("/chat", json={"session_id": "s1", "message": "   "})
    assert r2.status_code == 422


def test_chat_session_isolation_history_trim_and_errors(monkeypatch):
    fake = FakeExecutor()
    api_main.sessions.clear()
    monkeypatch.setattr(api_main, "agent_executor", fake)

    client = TestClient(api_main.app)

    # 6 turns -> 12 messages, capped to 10 in session memory
    for i in range(6):
        res = client.post("/chat", json={"session_id": "s-alpha", "message": f"msg-{i}"})
        assert res.status_code == 200
        assert f"Echo: msg-{i}" in res.json()["response"]

    assert len(api_main.sessions["s-alpha"]) == 10

    # Different session starts with clean history=0
    res_beta = client.post("/chat", json={"session_id": "s-beta", "message": "hi"})
    assert res_beta.status_code == 200
    assert res_beta.json()["response"] == "Echo: hi (history=0)"

    # Configuration RuntimeError maps to 503
    def raise_runtime_error():
        raise RuntimeError("GROQ_API_KEY is not configured")

    monkeypatch.setattr(api_main, "get_or_create_executor", raise_runtime_error)
    res_err = client.post("/chat", json={"session_id": "s-err", "message": "hi"})
    assert res_err.status_code == 503
    assert "GROQ_API_KEY" in res_err.json()["detail"]
