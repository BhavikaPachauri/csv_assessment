from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import DBSession
from app.core.errors import AppError
from app.core.logging import get_logger
from app.services.upload_service import UploadService
from app.workers.ingestion_worker import run_ingestion_job

router = APIRouter(prefix="/uploads", tags=["uploads"])
log = get_logger(__name__)


@router.post("", status_code=202)
async def create_upload(
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    db: AsyncSession = DBSession,
) -> JSONResponse:
    """
    Upload a document for assessment extraction.

    Returns immediately with a job_id. Poll GET /jobs/{job_id} for status.
    When status=completed, download the CSV at GET /jobs/{job_id}/csv.
    """
    file_bytes = await file.read()
    mime_type = file.content_type or "application/octet-stream"

    try:
        upload_id, job_id = await UploadService(db).handle_upload(
            file_bytes=file_bytes,
            filename=file.filename or "upload",
            mime_type=mime_type,
        )
    except AppError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.to_dict())

    # Commit NOW so the worker can read the job record from a fresh session
    await db.commit()

    # Dispatch background job via FastAPI BackgroundTasks — runs in the same
    # event loop after the response is sent, avoids thread/loop mismatch.
    background_tasks.add_task(run_ingestion_job, job_id)

    return JSONResponse(
        status_code=202,
        content={
            "upload_id": upload_id,
            "job_id": job_id,
            "message": "Upload accepted. Poll /jobs/{job_id} for status.",
        },
    )
