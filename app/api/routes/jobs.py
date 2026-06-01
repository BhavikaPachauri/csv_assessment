from __future__ import annotations

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response, StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import DBSession
from app.core.errors import AppError
from app.core.logging import get_logger
from app.repositories.ir_repository import IRRepository
from app.repositories.job_repository import JobRepository
from app.services.export_service import ExportService
from app.services.ingestion_service import IngestionService
from app.workers.ingestion_worker import dispatch_threaded

router = APIRouter(prefix="/jobs", tags=["jobs"])
log = get_logger(__name__)


@router.get("/{job_id}")
async def get_job(job_id: str, db: AsyncSession = DBSession) -> dict:
    """Poll job status."""
    job = await JobRepository(db).get_by_public_id(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")

    return {
        "job_id": job.public_id,
        "status": job.status,
        "stage": job.current_stage,
        "error": job.error_message,
        "error_stage": job.error_stage,
        "started_at": job.started_at.isoformat() if job.started_at else None,
        "finished_at": job.finished_at.isoformat() if job.finished_at else None,
        "created_at": job.created_at.isoformat(),
    }


@router.get("/{job_id}/csv")
async def download_csv(job_id: str, db: AsyncSession = DBSession) -> Response:
    """Download the generated CSV once job status=completed."""
    try:
        csv_bytes, filename = await ExportService(db).get_csv_bytes(job_id)
    except AppError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.to_dict())

    return Response(
        content=csv_bytes,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/{job_id}/validation")
async def get_validation_report(job_id: str, db: AsyncSession = DBSession) -> dict:
    """Get the validation report for a completed job."""
    try:
        return await ExportService(db).get_validation_report(job_id)
    except AppError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.to_dict())


@router.post("/{job_id}/replay")
async def replay_job(job_id: str, db: AsyncSession = DBSession) -> dict:
    """
    Re-run mapping+validation+export from the stored IR without calling the LLM.
    Useful when you tweak mapping or validator logic.
    """
    job = await JobRepository(db).get_by_public_id(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")

    ir_check = await IRRepository(db).load_ir(job.id)
    if ir_check is None:
        raise HTTPException(status_code=409, detail="No IR found — run the full pipeline first")

    dispatch_threaded(job_id, replay=True)

    return {"job_id": job_id, "message": "Replay dispatched. Poll /jobs/{job_id} for status."}
