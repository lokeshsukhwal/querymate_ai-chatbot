"""PDF attachment upload endpoint (JD 2.1 "PDF Attachment Support")."""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.api.deps import get_attachment_repo, get_pdf_service, get_runtime_context
from app.models.control_models import Attachment
from app.repositories.attachment_repository import AttachmentRepository
from app.schemas.attachment import AttachmentOut
from app.schemas.runtime import RuntimeContext
from app.services.pdf_service import PdfService

router = APIRouter(tags=["attachments"])

MAX_UPLOAD_BYTES = 15 * 1024 * 1024  # 15 MB


@router.post("/attachments", response_model=AttachmentOut)
async def upload_pdf(
    file: UploadFile = File(...),
    conversation_id: str | None = None,
    context: RuntimeContext = Depends(get_runtime_context),
    pdf_service: PdfService = Depends(get_pdf_service),
    repo: AttachmentRepository = Depends(get_attachment_repo),
) -> AttachmentOut:
    if file.content_type not in ("application/pdf", "application/x-pdf"):
        raise HTTPException(status_code=422, detail="Only PDF files are supported.")

    content = await file.read()
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="PDF exceeds the 15MB upload limit.")

    stored_path = pdf_service.save_upload(context.customer_id, file.filename, content)
    text, page_count = pdf_service.extract_text(stored_path)

    attachment = Attachment(
        conversation_id=conversation_id,
        customer_id=context.customer_id,
        filename=file.filename,
        storage_path=str(stored_path),
        extracted_text=text,
        page_count=page_count,
    )
    saved = repo.add(attachment)
    return AttachmentOut.model_validate(saved)
