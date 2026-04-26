from __future__ import annotations

from fastapi.testclient import TestClient

from app.api.routes import attachments
from app.config import settings
from app.main import create_app


class FakeTicketVisionService:
    async def parse_ticket_image(self, image_bytes: bytes, *, filename: str, content_type: str) -> dict:
        return {
            "summary": "识别到北京到拉萨的火车票。",
            "origin": "北京",
            "destination": "拉萨",
            "departure_time": "2026-05-01 08:00",
            "transport": "train",
            "confidence": 0.88,
            "raw_text": "北京 拉萨 2026-05-01 08:00",
        }


def test_parse_ticket_requires_api_key(monkeypatch) -> None:
    monkeypatch.setattr(settings, "app_api_key", "test-secret")
    client = TestClient(create_app())

    response = client.post(
        "/api/v1/attachments/parse-ticket",
        files={"file": ("ticket.png", b"fake image", "image/png")},
    )

    assert response.status_code == 401


def test_parse_ticket_returns_structured_ticket_context(monkeypatch) -> None:
    monkeypatch.setattr(settings, "app_api_key", "test-secret")
    monkeypatch.setattr(attachments, "TicketVisionService", lambda: FakeTicketVisionService())
    client = TestClient(create_app())

    response = client.post(
        "/api/v1/attachments/parse-ticket",
        headers={"X-API-Key": "test-secret"},
        files={"file": ("ticket.png", b"fake image", "image/png")},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["destination"] == "拉萨"
    assert body["transport"] == "train"
    assert "北京到拉萨" in body["summary"]
