from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from fastapi.responses import StreamingResponse
from typing import Optional
from sqlmodel import Session

from app.db.session import get_session
from app.services.sync_service import SyncService

router = APIRouter()

@router.get("/export")
def export_commands(
    tx_ids: Optional[str] = None,
    rx_ids: Optional[str] = None,
    db: Session = Depends(get_session)
):
    """Export TX and RX commands as a ZIP package."""
    zip_buffer = SyncService.create_export_zip(db, tx_ids, rx_ids)
    return StreamingResponse(
        zip_buffer,
        media_type="application/zip",
        headers={"Content-Disposition": "attachment; filename=commands_export.zip"}
    )

@router.post("/import")
def import_commands(file: UploadFile = File(...), db: Session = Depends(get_session)):
    """Import TX and RX commands from a ZIP package."""
    if not file.filename.endswith(".zip"):
        raise HTTPException(status_code=400, detail="Only .zip files are allowed.")
    
    content = file.file.read()
    SyncService.process_import_zip(db, content)

    return {"success": True, "message": "Import successful."}
