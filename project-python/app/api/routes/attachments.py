from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.core.security import require_api_key
from app.domain.schemas import TicketParseResponse
from app.services.ticket_vision import TicketVisionService

router = APIRouter(tags=["attachments"], dependencies=[Depends(require_api_key)])


@router.post("/attachments/parse-ticket", response_model=TicketParseResponse)
async def parse_ticket(file: UploadFile = File(...)) -> TicketParseResponse:
    if not (file.content_type or "").startswith("image/"):
        raise HTTPException(status_code=400, detail="Only image uploads are supported")

    image_bytes = await file.read()
    if not image_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    service = TicketVisionService()
    try:
        result = await service.parse_ticket_image(
            image_bytes,
            filename=file.filename or "ticket-image",
            content_type=file.content_type or "image/png",
        )
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Ticket parsing failed: {exc}",
        ) from exc

    return TicketParseResponse(**result)
