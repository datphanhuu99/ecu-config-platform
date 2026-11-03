import io
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Form, HTTPException, Query, UploadFile, File
from fastapi.responses import StreamingResponse
from uuid import UUID
from sqlmodel import Session

from app.core.config import get_settings
from app.db.session import get_session
from app.schemas.sync import ImportPreviewResponse, ImportResponse
from app.services.sync.sync_service import SyncService

router = APIRouter()

# Module-level so tests can monkey-patch without clearing the Settings cache.
MAX_UPLOAD_BYTES = get_settings().max_upload_bytes
ALLOWED_UPLOAD_CONTENT_TYPES = {
    "application/zip",
    "application/x-zip-compressed",
}
_UPLOAD_CHUNK = 64 * 1024


def _read_upload(file: UploadFile) -> io.BytesIO:
    """Shared guard + buffering for both the conflict-check and the actual import."""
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
    return buffer


@router.get("/export")
def export_commands(
    tx_ids: list[UUID] = Query(default_factory=list),
    rx_ids: list[UUID] = Query(default_factory=list),
    db: Session = Depends(get_session)
):
    """Export the requested TX and RX commands as a ZIP package; requires at least one ID."""
    zip_buffer = SyncService.create_export_zip(db, tx_ids, rx_ids)
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d_%H-%M-%S")
    return StreamingResponse(
        zip_buffer,
        media_type="application/zip",
        headers={"Content-Disposition": f"attachment; filename=commands_export_{timestamp}.zip"}
    )

@router.post("/import/check", response_model=ImportPreviewResponse)
def check_import_commands(file: UploadFile = File(...), db: Session = Depends(get_session)):
    """
    Validate a ZIP package and report, per command, whether its id is new or
    conflicts with one already in the DB. Writes nothing; the frontend calls
    this right after a file is picked so the user can see conflicts and
    choose which ones to overwrite before calling /import.
    """
    buffer = _read_upload(file)
    entries = SyncService.preview_import_zip(db, buffer)
    return ImportPreviewResponse(entries=entries)


@router.post("/import", response_model=ImportResponse)
def import_commands(
    file: UploadFile = File(...),
    skip_ids: list[UUID] = Form(default_factory=list),
    db: Session = Depends(get_session),
):
    """
    Import TX and RX commands from a ZIP package.
    A command id already in the DB has its data replaced in place, unless its
    id is listed in `skip_ids` (a conflict the user declined to overwrite in
    the pre-import check), in which case it is left untouched.
    The response lists every command written, so the frontend can save it as a log file.
    """
    buffer = _read_upload(file)
    entries = SyncService.process_import_zip(db, buffer, skip_ids=set(skip_ids))

    return ImportResponse(
        success=True,
        message="Import successful.",
        imported_at=datetime.now(timezone.utc),
        entries=entries,
    )
