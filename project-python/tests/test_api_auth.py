from __future__ import annotations

from fastapi.testclient import TestClient

from app.config import settings
from app.main import create_app


def test_chat_requires_api_key(monkeypatch) -> None:
    monkeypatch.setattr(settings, "app_api_key", "test-secret")
    client = TestClient(create_app())

    response = client.post("/api/v1/chat", json={"messages": [{"role": "user", "content": "hi"}]})

    assert response.status_code == 401


def test_documents_search_rejects_wrong_api_key(monkeypatch) -> None:
    monkeypatch.setattr(settings, "app_api_key", "test-secret")
    client = TestClient(create_app())

    response = client.get(
        "/api/v1/documents/search?q=policy",
        headers={"X-API-Key": "wrong-secret"},
    )

    assert response.status_code == 401


def test_health_does_not_require_api_key(monkeypatch) -> None:
    monkeypatch.setattr(settings, "app_api_key", "test-secret")
    client = TestClient(create_app())

    response = client.get("/api/v1/health")

    assert response.status_code in {200, 503}
