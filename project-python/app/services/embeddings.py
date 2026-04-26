from __future__ import annotations

from openai import AsyncOpenAI

from app.config import settings


class EmbeddingService:
    def __init__(self, model: str | None = None, dimensions: int | None = None) -> None:
        self._client = AsyncOpenAI(
            api_key=settings.openai_api_key or "dummy",
            base_url=settings.openai_base_url,
        )
        self._model = model or settings.embedding_model
        self._dimensions = dimensions if dimensions is not None else settings.embedding_dimensions

    async def embed_text(self, text: str) -> list[float]:
        kwargs = {"model": self._model, "input": text[:8000]}
        if self._dimensions:
            kwargs["dimensions"] = self._dimensions
        resp = await self._client.embeddings.create(**kwargs)
        return list(resp.data[0].embedding)

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        kwargs = {"model": self._model, "input": [text[:8000] for text in texts]}
        if self._dimensions:
            kwargs["dimensions"] = self._dimensions
        resp = await self._client.embeddings.create(**kwargs)
        return [list(item.embedding) for item in resp.data]
