from __future__ import annotations

from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import NotFoundError
from app.engines.flattener.csv_writer import rows_to_csv_bytes
from app.repositories.ir_repository import IRRepository
from app.repositories.job_repository import JobRepository


class ExportService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.job_repo = JobRepository(db)
        self.ir_repo = IRRepository(db)

    async def get_csv_bytes(self, job_public_id: str) -> tuple[bytes, str]:
        """
        Returns (csv_bytes, suggested_filename).
        Reads from disk if export exists; re-generates from stored IR if not.
        """
        job = await self.job_repo.get_by_public_id(job_public_id)
        if job is None:
            raise NotFoundError(f"Job {job_public_id} not found")

        export = await self.ir_repo.get_export(job.id)
        if export and Path(export.csv_path).exists():
            return Path(export.csv_path).read_bytes(), "output.csv"

        # Fallback: regenerate from IR
        assessment = await self.ir_repo.load_ir(job.id)
        if assessment is None:
            raise NotFoundError("No export or IR available for this job")

        from app.engines.mapper.ir_to_csv_rows import map_assessment_to_rows
        rows = map_assessment_to_rows(assessment)
        csv_bytes = rows_to_csv_bytes(rows)
        filename = f"{assessment.form_name.lower().replace(' ', '_')}.csv"
        return csv_bytes, filename

    async def get_validation_report(self, job_public_id: str) -> dict:
        job = await self.job_repo.get_by_public_id(job_public_id)
        if job is None:
            raise NotFoundError(f"Job {job_public_id} not found")
        export = await self.ir_repo.get_export(job.id)
        if export is None:
            raise NotFoundError("No export for this job yet")
        import json
        return json.loads(export.validation_report_json or "{}")
