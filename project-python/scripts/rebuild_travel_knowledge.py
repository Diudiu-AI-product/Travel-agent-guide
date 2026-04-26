from __future__ import annotations

import asyncio
from pathlib import Path

from app.services.document_ingestion import ingest_text_document
from app.services.document_parsing import extract_text_from_path, infer_document_title
from app.services.embeddings import EmbeddingService
from app.services.milvus_store import get_milvus_store


DEFAULT_SOURCES = [
    {
        "path": Path(r"D:\AI_Study\travel-agent-guide\docs\07-商旅业务知识\README.md"),
        "title": "商旅业务知识",
        "doc_type": "other",
    },
    {
        "path": Path(r"D:\AI_Study\travel-agent-guide\docs\08-企业知识库\GG2020720135754154.pdf"),
        "title": "公务出差管理制度",
        "doc_type": "policy",
    },
]


async def main() -> None:
    store = get_milvus_store()
    if not store.connect():
        raise SystemExit("Milvus is unavailable. Start docker dependencies first.")

    store.reset_collection()
    embedder = EmbeddingService()
    ingested: list[dict[str, object]] = []

    for source_config in DEFAULT_SOURCES:
        source = source_config["path"]
        if not source.exists():
            continue
        text = extract_text_from_path(source)
        if not text:
            continue
        title = source_config.get("title") or infer_document_title(source, text)
        doc_type = source_config["doc_type"]
        result = await ingest_text_document(
            milvus=store,
            embed_text=embedder.embed_text,
            embed_texts=embedder.embed_texts,
            title=title,
            doc_type=doc_type,
            content=text,
            source_name=source.name,
        )
        ingested.append(
            {
                "title": title,
                "source_name": result.source_name,
                "chunk_count": result.chunk_count,
                "doc_id": result.doc_id,
            }
        )

    print({"collection": store.collection_name, "documents": ingested})


if __name__ == "__main__":
    asyncio.run(main())
