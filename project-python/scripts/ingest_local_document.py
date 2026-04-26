from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from app.services.document_ingestion import ingest_text_document
from app.services.document_parsing import extract_text_from_pdf
from app.services.embeddings import EmbeddingService
from app.services.milvus_store import get_milvus_store


async def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest a local knowledge document into Milvus.")
    parser.add_argument("path", help="Path to a local PDF file")
    parser.add_argument("--title", help="Optional document title")
    parser.add_argument("--doc-type", default="policy", choices=["policy", "sop", "city_guide", "other"])
    args = parser.parse_args()

    path = Path(args.path)
    if not path.exists():
        raise SystemExit(f"File not found: {path}")
    if path.suffix.lower() != ".pdf":
        raise SystemExit("Currently only PDF is supported by this script.")

    text = extract_text_from_pdf(path)
    if not text:
        raise SystemExit("No extractable text found in the PDF.")

    milvus = get_milvus_store()
    if not milvus.connect():
        raise SystemExit("Milvus is unavailable. Start docker dependencies first.")
    milvus.delete_by_title(args.title or path.stem)

    embedder = EmbeddingService()
    result = await ingest_text_document(
        milvus=milvus,
        embed_text=embedder.embed_text,
        embed_texts=embedder.embed_texts,
        title=args.title or path.stem,
        doc_type=args.doc_type,
        content=text,
        source_name=path.name,
    )

    print(
        {
            "doc_id": result.doc_id,
            "collection": result.collection,
            "chunk_count": result.chunk_count,
            "chunk_ids": result.chunk_ids[:5],
            "source_name": result.source_name,
        }
    )


if __name__ == "__main__":
    asyncio.run(main())
