import io

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from fastapi.responses import StreamingResponse
from uuid import UUID
from sqlmodel import Session

from app.core.config import get_settings
from app.db.session import get_session
from app.schemas.common import ActionResponse
from app.services.sync.sync_service import SyncService

router = APIRouter()

# Module-level so tests can monkey-patch without clearing the Settings cache.
MAX_UPLOAD_BYTES = get_settings().max_upload_bytes
ALLOWED_UPLOAD_CONTENT_TYPES = {
    "application/zip",
    "application/x-zip-compressed",
}
_UPLOAD_CHUNK = 64 * 1024

@router.get("/export")
def export_commands(
    tx_ids: list[UUID] = Query(default_factory=list),
    rx_ids: list[UUID] = Query(default_factory=list),
    db: Session = Depends(get_session)
):
    """Export TX and RX commands as a ZIP package; an empty id list exports all."""
    zip_buffer = SyncService.create_export_zip(db, tx_ids, rx_ids)
    return StreamingResponse(
        zip_buffer,
        media_type="application/zip",
        headers={"Content-Disposition": "attachment; filename=commands_export.zip"}
    )

@router.post("/import", response_model=ActionResponse)
def import_commands(file: UploadFile = File(...), db: Session = Depends(get_session)):
    """Import TX and RX commands from a ZIP package."""
    if not file.filename or not file.filename.lower().endswith(".zip"):
        raise HTTPException(status_code=400, detail="Only .zip files are allowed.")
    if file.content_type and file.content_type not in ALLOWED_UPLOAD_CONTENT_TYPES:
        raise HTTPException(status_code=400, detail="Invalid content type for ZIP upload.")

    buffer = io.BytesIO()
    total = 0
    while True:
        chunk = file.file.read(_UPLOAD_CHUNK)
        if not chunk:
            break
        total += len(chunk)
        if total > MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=413,
                detail=f"Upload exceeds maximum size of {MAX_UPLOAD_BYTES} bytes.",
            )
        buffer.write(chunk)
    buffer.seek(0)

    SyncService.process_import_zip(db, buffer)

    return {"success": True, "message": "Import successful."}
