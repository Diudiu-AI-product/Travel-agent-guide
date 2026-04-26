from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile

from app.core.security import require_api_key
from app.domain.schemas import DocumentIngestRequest, DocumentIngestResponse
from app.services.document_ingestion import ingest_text_document
from app.services.document_parsing import extract_text_from_upload
from app.services.embeddings import EmbeddingService

router = APIRouter(tags=["documents"], dependencies=[Depends(require_api_key)])


@router.post("/documents/ingest", response_model=DocumentIngestResponse)
async def ingest_document(body: DocumentIngestRequest, request: Request) -> DocumentIngestResponse:
    milvus = getattr(request.app.state, "milvus", None)
    if milvus is None or not milvus.connected:
        raise HTTPException(status_code=503, detail="Milvus 未连接，无法写入知识库")

    embedder = EmbeddingService()
    try:
        return await ingest_text_document(
            milvus=milvus,
            embed_text=embedder.embed_text,
            embed_texts=getattr(embedder, "embed_texts", None),
            title=body.title,
            doc_type=body.doc_type,
            content=body.content,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"向量库写入失败: {exc}") from exc


@router.post("/documents/ingest-file", response_model=DocumentIngestResponse)
async def ingest_document_file(
    request: Request,
    file: UploadFile = File(...),
    title: str | None = Form(None),
    doc_type: str = Form("policy"),
) -> DocumentIngestResponse:
    milvus = getattr(request.app.state, "milvus", None)
    if milvus is None or not milvus.connected:
        raise HTTPException(status_code=503, detail="Milvus 未连接，无法写入知识库")

    filename = file.filename or "document"
    suffix = Path(filename).suffix.lower()
    if suffix not in {".pdf", ".txt", ".md"}:
        raise HTTPException(status_code=400, detail="仅支持 PDF、TXT、MD 文件入库")

    payload = await file.read()
    if not payload:
        raise HTTPException(status_code=400, detail="上传文件为空")

    try:
        content = extract_text_from_upload(filename, payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"文件解析失败: {exc}") from exc

    if not content.strip():
        raise HTTPException(status_code=400, detail="未能从文件中提取到可入库文本")

    resolved_title = (title or Path(filename).stem).strip() or Path(filename).stem or "Untitled Document"
    embedder = EmbeddingService()
    try:
        return await ingest_text_document(
            milvus=milvus,
            embed_text=embedder.embed_text,
            embed_texts=getattr(embedder, "embed_texts", None),
            title=resolved_title,
            doc_type=doc_type,
            content=content,
            source_name=filename,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"向量库写入失败: {exc}") from exc


@router.get("/documents/search")
async def search_documents(
    request: Request,
    q: str = Query(..., min_length=1, description="查询文本"),
    top_k: int = Query(5, ge=1, le=20),
) -> dict:
    milvus = getattr(request.app.state, "milvus", None)
    if milvus is None or not milvus.connected:
        raise HTTPException(status_code=503, detail="Milvus 未连接，无法检索")

    embedder = EmbeddingService()
    vector = await embedder.embed_text(q)
    try:
        hits = milvus.search(vector, top_k=top_k)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"检索失败: {exc}") from exc

    return {"query": q, "results": hits}
