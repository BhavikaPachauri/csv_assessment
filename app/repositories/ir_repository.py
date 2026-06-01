from __future__ import annotations

import json

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.assessment_ir import AssessmentIR
from app.db.models.export import Export
from app.domain.ir import Assessment


class IRRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def save_ir(self, job_id: int, assessment: Assessment) -> AssessmentIR:
        ir_json = assessment.model_dump_json()
        record = AssessmentIR(
            job_id=job_id,
            ir_json=ir_json,
            question_count=len(assessment.questions),
            extraction_confidence=assessment.extraction_confidence,
        )
        self.db.add(record)
        await self.db.flush()
        return record

    async def load_ir(self, job_id: int) -> Assessment | None:
        result = await self.db.execute(
            select(AssessmentIR).where(AssessmentIR.job_id == job_id)
        )
        record = result.scalar_one_or_none()
        if record is None:
            return None
        return Assessment.model_validate_json(record.ir_json)

    async def save_export(
        self,
        *,
        public_id: str,
        job_id: int,
        csv_path: str,
        row_count: int,
        validation_report: dict,
        has_errors: bool,
    ) -> Export:
        export = Export(
            public_id=public_id,
            job_id=job_id,
            csv_path=csv_path,
            row_count=row_count,
            validation_report_json=json.dumps(validation_report),
            has_errors=has_errors,
        )
        self.db.add(export)
        await self.db.flush()
        return export

    async def get_export(self, job_id: int) -> Export | None:
        result = await self.db.execute(
            select(Export).where(Export.job_id == job_id)
        )
        return result.scalar_one_or_none()
