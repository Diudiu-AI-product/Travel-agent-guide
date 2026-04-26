from __future__ import annotations

from datetime import datetime
from io import BytesIO
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest
from fastapi import HTTPException, UploadFile

from app.api.routes import documents
from app.domain.schemas import DocumentIngestResponse


class FakeMilvus:
    connected = True
    collection_name = "travel_knowledge"


class FakeEmbedder:
    async def embed_text(self, text: str) -> list[float]:
        return [float(len(text)), 0.0, 1.0]


@pytest.mark.asyncio
async def test_ingest_document_file_extracts_and_ingests(monkeypatch: pytest.MonkeyPatch) -> None:
    request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(milvus=FakeMilvus())))

    async def fake_ingest(**kwargs: object) -> DocumentIngestResponse:
        return DocumentIngestResponse(
            doc_id="doc-1",
            collection="travel_knowledge",
            inserted_at=datetime.now(tz=ZoneInfo("UTC")),
            vector_dim=3,
            chunk_count=2,
            chunk_ids=["doc-1-1", "doc-1-2"],
            source_name="policy.pdf",
        )

    monkeypatch.setattr(documents, "EmbeddingService", lambda: FakeEmbedder())
    monkeypatch.setattr(documents, "extract_text_from_upload", lambda filename, payload: "制度内容")
    monkeypatch.setattr(documents, "ingest_text_document", fake_ingest)

    upload = UploadFile(filename="policy.pdf", file=BytesIO(b"fake-pdf"))

    response = await documents.ingest_document_file(
        request=request,  # type: ignore[arg-type]
        file=upload,
        title="测试制度",
        doc_type="policy",
    )

    assert response.doc_id == "doc-1"
    assert response.chunk_count == 2
    assert response.source_name == "policy.pdf"


@pytest.mark.asyncio
async def test_ingest_document_file_rejects_unsupported_types() -> None:
    request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(milvus=FakeMilvus())))
    upload = UploadFile(filename="policy.docx", file=BytesIO(b"dummy"))

    with pytest.raises(HTTPException) as exc_info:
        await documents.ingest_document_file(
            request=request,  # type: ignore[arg-type]
            file=upload,
            title="测试制度",
            doc_type="policy",
        )

    assert exc_info.value.status_code == 400
