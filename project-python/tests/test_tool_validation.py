from __future__ import annotations

import pytest

from app.agent.orchestrator import TravelOrchestrator


class FakeLLM:
    model = "test-model"


class FakeEmbedder:
    async def embed_text(self, text: str) -> list[float]:
        return [0.1, 0.2, 0.3]


@pytest.mark.asyncio
async def test_tool_returns_error_for_invalid_json_arguments() -> None:
    orchestrator = TravelOrchestrator(
        llm=FakeLLM(),  # type: ignore[arg-type]
        embedder=FakeEmbedder(),
    )

    result = await orchestrator._execute_tool("plan_travel_itinerary", "{bad json")

    assert "invalid JSON" in result


@pytest.mark.asyncio
async def test_tool_returns_error_for_invalid_enum_arguments() -> None:
    orchestrator = TravelOrchestrator(
        llm=FakeLLM(),  # type: ignore[arg-type]
        embedder=FakeEmbedder(),
    )

    result = await orchestrator._execute_tool(
        "plan_travel_itinerary",
        """
        {
          "employee_id": "E001",
          "grade": "intern",
          "origin_city": "Beijing",
          "destination_city": "Shanghai",
          "departure_date": "2026-04-29",
          "purpose": "client_visit"
        }
        """,
    )

    assert "validation failed" in result
    assert "grade" in result


@pytest.mark.asyncio
async def test_tool_returns_error_for_missing_required_arguments() -> None:
    orchestrator = TravelOrchestrator(
        llm=FakeLLM(),  # type: ignore[arg-type]
        embedder=FakeEmbedder(),
    )

    result = await orchestrator._execute_tool(
        "check_travel_policy",
        """
        {
          "employee_id": "E001",
          "grade": "staff",
          "origin_city": "Beijing",
          "destination_city": "Shanghai",
          "departure_date": "2026-04-29"
        }
        """,
    )

    assert "validation failed" in result
    assert "estimated_total_cny" in result
