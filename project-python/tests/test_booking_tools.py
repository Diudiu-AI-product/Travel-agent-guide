from __future__ import annotations

import pytest

from app.agent.orchestrator import TravelOrchestrator


class FakeLLM:
    model = "test-model"


class FakeEmbedder:
    async def embed_text(self, text: str) -> list[float]:
        return [0.1, 0.2, 0.3]


@pytest.mark.asyncio
async def test_search_ticket_options_returns_candidates() -> None:
    orchestrator = TravelOrchestrator(
        llm=FakeLLM(),  # type: ignore[arg-type]
        embedder=FakeEmbedder(),
    )

    result = await orchestrator._execute_tool(
        "search_ticket_options",
        """
        {
          "employee_id": "E001",
          "grade": "staff",
          "origin_city": "Beijing",
          "destination_city": "Lhasa",
          "departure_date": "2026-05-01",
          "preferred_class": "economy"
        }
        """,
    )

    assert "BOOK-" in result
    assert "Lhasa" in result
    assert "economy" in result.lower()


@pytest.mark.asyncio
async def test_reserve_ticket_draft_returns_hold_summary() -> None:
    orchestrator = TravelOrchestrator(
        llm=FakeLLM(),  # type: ignore[arg-type]
        embedder=FakeEmbedder(),
    )

    result = await orchestrator._execute_tool(
        "reserve_ticket_draft",
        """
        {
          "employee_id": "E001",
          "option_id": "BOOK-BEIJING-LHASA-2026-05-01-1",
          "traveler_name": "Alex Chen",
          "estimated_total_cny": 1880
        }
        """,
    )

    assert "HELD" in result
    assert "Alex Chen" in result
    assert "BOOK-BEIJING-LHASA-2026-05-01-1" in result
