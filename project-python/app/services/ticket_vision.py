from __future__ import annotations

import base64
import json
from typing import Any

from openai import AsyncOpenAI

from app.config import settings
from app.domain.schemas import TicketParseResponse


def _extract_json_block(text: str) -> dict[str, Any]:
    text = text.strip()
    if text.startswith("```"):
        parts = text.split("```")
        if len(parts) >= 2:
            text = parts[1]
            if text.startswith("json"):
                text = text[4:]
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("No JSON object found in model response")
    return json.loads(text[start : end + 1])


class TicketVisionService:
    def __init__(self) -> None:
        self._client = AsyncOpenAI(
            api_key=settings.openai_api_key or "dummy",
            base_url=settings.openai_base_url,
        )
        self._model = settings.vision_model or settings.openai_model

    async def parse_ticket_image(
        self,
        image_bytes: bytes,
        *,
        filename: str,
        content_type: str,
    ) -> dict[str, Any]:
        data_url = (
            f"data:{content_type};base64,{base64.b64encode(image_bytes).decode('ascii')}"
        )
        prompt = (
            "You are a travel ticket OCR parser. "
            "Read the uploaded ticket image and return strict JSON with keys: "
            "summary, origin, destination, departure_time, arrival_time, transport, "
            "confidence, raw_text. Use empty string for unknown text fields and 0 for confidence."
        )
        response = await self._client.chat.completions.create(
            model=self._model,
            temperature=0,
            messages=[
                {"role": "system", "content": prompt},
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": (
                                "Extract travel ticket information from this image. "
                                f"Filename: {filename}"
                            ),
                        },
                        {"type": "image_url", "image_url": {"url": data_url}},
                    ],
                },
            ],
        )
        content = response.choices[0].message.content or "{}"
        parsed = _extract_json_block(content)
        return TicketParseResponse.model_validate(parsed).model_dump(mode="json")
