from __future__ import annotations

from datetime import datetime, UTC

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.job import Job
from app.domain.enums import JobStatus


class JobRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(self, *, public_id: str, upload_id: int) -> Job:
        job = Job(public_id=public_id, upload_id=upload_id, status=JobStatus.PENDING.value)
        self.db.add(job)
        await self.db.flush()
        return job

    async def get_by_public_id(self, public_id: str) -> Job | None:
        result = await self.db.execute(select(Job).where(Job.public_id == public_id))
        return result.scalar_one_or_none()

    async def get_by_upload_id(self, upload_id: int) -> Job | None:
        result = await self.db.execute(select(Job).where(Job.upload_id == upload_id))
        return result.scalar_one_or_none()

    async def set_status(self, job: Job, status: JobStatus, stage: str | None = None) -> None:
        job.status = status.value
        if stage:
            job.current_stage = stage
        if status == JobStatus.EXTRACTING and job.started_at is None:
            job.started_at = datetime.now(UTC)
        if status in {JobStatus.COMPLETED, JobStatus.FAILED}:
            job.finished_at = datetime.now(UTC)
        await self.db.flush()

    async def set_error(self, job: Job, stage: str, message: str) -> None:
        job.status = JobStatus.FAILED.value
        job.error_stage = stage
        job.error_message = message[:2000]  # prevent giant stack traces in DB
        job.finished_at = datetime.now(UTC)
        await self.db.flush()

    async def mark_stage_done(self, job: Job, stage: str) -> None:
        now = datetime.now(UTC)
        if stage == "extracting":
            job.extracted_at = now
        elif stage == "parsing":
            job.parsed_at = now
        elif stage == "mapping":
            job.mapped_at = now
        elif stage == "validating":
            job.validated_at = now
        await self.db.flush()
