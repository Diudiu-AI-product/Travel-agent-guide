from __future__ import annotations

from collections.abc import Awaitable, Callable

from app.domain.schemas import DocumentIngestResponse
from app.services.document_chunking import chunk_text
from app.services.milvus_store import new_doc_id, utc_now


async def ingest_text_document(
    *,
    milvus: object,
    embed_text: Callable[[str], Awaitable[list[float]]],
    embed_texts: Callable[[list[str]], Awaitable[list[list[float]]]] | None = None,
    title: str,
    doc_type: str,
    content: str,
    source_name: str | None = None,
) -> DocumentIngestResponse:
    doc_id = new_doc_id()
    chunks = chunk_text(content, chunk_size=900, overlap=120)
    chunk_ids = [f"{doc_id}-{index}" for index in range(1, len(chunks) + 1)]

    vector_dim: int | None = None
    rows: list[dict[str, object]] = []
    batch_size = 16
    for start in range(0, len(chunks), batch_size):
        batch_chunks = chunks[start : start + batch_size]
        if embed_texts is not None:
            vectors = await embed_texts(batch_chunks)
        else:
            vectors = [await embed_text(chunk) for chunk in batch_chunks]
        if vectors:
            vector_dim = len(vectors[0])
        for offset, (chunk, vector) in enumerate(zip(batch_chunks, vectors, strict=False), start=start):
            rows.append(
                {
                    "doc_id": chunk_ids[offset],
                    "title": title,
                    "doc_type": doc_type,
                    "content": chunk,
                    "vector": vector,
                }
            )

    milvus.insert_vectors(rows)

    return DocumentIngestResponse(
        doc_id=doc_id,
        collection=getattr(milvus, "collection_name", "travel_knowledge"),
        inserted_at=utc_now(),
        vector_dim=vector_dim,
        chunk_count=len(chunk_ids),
        chunk_ids=chunk_ids,
        source_name=source_name,
    )
