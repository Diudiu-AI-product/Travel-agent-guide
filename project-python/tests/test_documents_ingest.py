from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from app.api.routes import documents
from app.domain.schemas import DocumentIngestRequest, DocumentIngestResponse


class FakeMilvus:
    connected = True
    collection_name = "travel_knowledge"

    def __init__(self) -> None:
        self.inserted: list[dict] = []

    def insert_vector(self, **kwargs: object) -> None:
        self.inserted.append(kwargs)


class FakeEmbedder:
    async def embed_text(self, text: str) -> list[float]:
        return [float(len(text)), 0.0, 1.0]


@pytest.mark.asyncio
async def test_ingest_document_splits_content_into_chunks(monkeypatch: pytest.MonkeyPatch) -> None:
    milvus = FakeMilvus()
    request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(milvus=milvus)))
    monkeypatch.setattr(documents, "EmbeddingService", lambda: FakeEmbedder())

    async def fake_ingest(**kwargs: object) -> DocumentIngestResponse:
        milvus.insert_vector(doc_id="doc-1-1", title="Travel policy", doc_type="policy", content="chunk one", vector=[1.0])
        milvus.insert_vector(doc_id="doc-1-2", title="Travel policy", doc_type="policy", content="chunk two", vector=[2.0])
        return DocumentIngestResponse(
            doc_id="doc-1",
            collection="travel_knowledge",
            inserted_at=datetime.now(timezone.utc),
            vector_dim=3,
            chunk_count=2,
            chunk_ids=["doc-1-1", "doc-1-2"],
        )

    monkeypatch.setattr(documents, "ingest_text_document", fake_ingest)

    response = await documents.ingest_document(
        DocumentIngestRequest(
            title="Travel policy",
            content="long policy",
            doc_type="policy",
        ),
        request,  # type: ignore[arg-type]
    )

    assert response.chunk_count == 2
    assert len(response.chunk_ids) == 2
    assert [item["content"] for item in milvus.inserted] == ["chunk one", "chunk two"]
    assert all(item["title"] == "Travel policy" for item in milvus.inserted)
