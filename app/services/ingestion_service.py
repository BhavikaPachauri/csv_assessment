"""
Ingestion pipeline service — drives the document through all stages.

Stage execution order:
  1. EXTRACTING  — file bytes → ExtractedBlocks (+ OCR if needed)
  2. PARSING     — blocks → segmented chunks → AI → AIExtractionResult → IR (Assessment)
  3. MAPPING     — Assessment IR → list[CsvRow]
  4. VALIDATING  — schema + semantic checks → ValidationReport
  5. EXPORTING   — CsvRow[] → CSV file on disk → Export DB record

Each stage is isolated. Failures update the job status to FAILED with stage + message.
The IR is persisted after stage 2, enabling replay from stage 3 onward without LLM cost.
"""
from __future__ import annotations

import uuid
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.ids import new_uuid_str
from app.core.logging import get_logger
from app.domain.enums import JobStatus
from app.domain.ir import Assessment
from app.engines.extractor import registry as extractor_registry
from app.engines.extractor.base import ExtractionResult
from app.engines.ocr.decision import extract_with_ocr_fallback
from app.engines.segmenter.question_segmenter import segment
from app.engines.ai.parser import parse_chunks
from app.engines.heuristics.uuid_resolver import ai_result_to_assessment
from app.engines.heuristics.option_repair import repair as repair_options
from app.engines.heuristics.branching_resolver import resolve_branching_from_text
from app.engines.mapper.ir_to_csv_rows import map_assessment_to_rows
from app.engines.validator.schema_validator import validate_schema
from app.engines.validator.semantic_validator import validate_semantic
from app.engines.validator.report import ValidationReport
from app.engines.flattener.csv_writer import write_csv
from app.repositories.job_repository import JobRepository
from app.repositories.ir_repository import IRRepository
from app.repositories.upload_repository import UploadRepository
from app.storage.local import storage

log = get_logger(__name__)


class IngestionService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.job_repo = JobRepository(db)
        self.ir_repo = IRRepository(db)
        self.upload_repo = UploadRepository(db)

    async def run(self, job_public_id: str) -> None:
        job = await self.job_repo.get_by_public_id(job_public_id)
        if job is None:
            log.error("ingestion.job_not_found", job_id=job_public_id)
            return

        # Fetch upload via job.upload_id
        from app.db.models.upload import Upload
        from sqlalchemy import select
        result = await self.db.execute(select(Upload).where(Upload.id == job.upload_id))
        upload = result.scalar_one_or_none()

        if upload is None:
            await self.job_repo.set_error(job, "init", "Upload record not found")
            return

        try:
            file_bytes = await storage.read(upload.storage_path)
        except Exception as exc:
            await self.job_repo.set_error(job, "init", f"Could not read uploaded file: {exc}")
            return

        # --- Stage 1: Extract ---
        await self.job_repo.set_status(job, JobStatus.EXTRACTING, stage="extracting")
        await self.db.commit()
        try:
            extraction = await extractor_registry.extract(
                file_bytes, upload.mime_type, upload.original_filename
            )
            if upload.mime_type == "application/pdf" or upload.original_filename.endswith(".pdf"):
                extraction = await extract_with_ocr_fallback(
                    file_bytes, upload.original_filename, extraction
                )
            await self.job_repo.mark_stage_done(job, "extracting")
            await self.db.commit()
        except Exception as exc:
            log.exception("ingestion.extract_failed", job_id=job_public_id)
            await self.job_repo.set_error(job, "extracting", str(exc))
            await self.db.commit()
            return

        # --- Stage 2: AI Parse ---
        await self.job_repo.set_status(job, JobStatus.PARSING, stage="parsing")
        await self.db.commit()
        try:
            chunks = segment(extraction)
            log.info("ingestion.segmented", job_id=job_public_id, chunks=len(chunks))

            form_name_hint = Path(upload.original_filename).stem.replace("_", " ").title()
            ai_result = await parse_chunks(chunks, form_name_hint=form_name_hint)

            source_doc_id = uuid.UUID(upload.public_id)
            assessment = ai_result_to_assessment(ai_result, source_doc_id)
            assessment = repair_options(assessment)

            # Build chunk text map for branching heuristic
            chunk_texts = {c.anchor_hint: c.text for c in chunks}
            resolve_branching_from_text(assessment, chunk_texts)

            # Persist IR — allows replay without LLM
            await self.ir_repo.save_ir(job.id, assessment)
            await self.job_repo.mark_stage_done(job, "parsing")
            await self.db.commit()

        except Exception as exc:
            log.exception("ingestion.parse_failed", job_id=job_public_id)
            await self.job_repo.set_error(job, "parsing", str(exc))
            await self.db.commit()
            return

        await self._map_validate_export(job, assessment, job_public_id)

    async def replay_from_ir(self, job_public_id: str) -> None:
        """Re-run stages 3–5 from persisted IR (no LLM cost)."""
        job = await self.job_repo.get_by_public_id(job_public_id)
        if not job:
            return
        assessment = await self.ir_repo.load_ir(job.id)
        if not assessment:
            log.error("ingestion.replay_no_ir", job_id=job_public_id)
            return
        await self._map_validate_export(job, assessment, job_public_id)

    async def _map_validate_export(self, job, assessment: Assessment, job_public_id: str) -> None:
        # --- Stage 3: Map ---
        await self.job_repo.set_status(job, JobStatus.MAPPING, stage="mapping")
        await self.db.commit()
        try:
            csv_rows = map_assessment_to_rows(assessment)
            await self.job_repo.mark_stage_done(job, "mapping")
            await self.db.commit()
        except Exception as exc:
            log.exception("ingestion.map_failed", job_id=job_public_id)
            await self.job_repo.set_error(job, "mapping", str(exc))
            await self.db.commit()
            return

        # --- Stage 4: Validate ---
        await self.job_repo.set_status(job, JobStatus.VALIDATING, stage="validating")
        await self.db.commit()
        schema_report = validate_schema(csv_rows)
        semantic_report = validate_semantic(csv_rows)
        combined_issues = schema_report.issues + semantic_report.issues
        final_report = ValidationReport(issues=combined_issues)
        await self.job_repo.mark_stage_done(job, "validating")
        await self.db.commit()

        if final_report.has_errors:
            log.warning(
                "ingestion.validation_errors",
                job_id=job_public_id,
                errors=len(final_report.errors),
            )

        # --- Stage 5: Write CSV ---
        output_path = (
            Path(settings.storage_root) / "outputs" / job_public_id / "output.csv"
        )
        try:
            row_count = write_csv(csv_rows, output_path)
        except Exception as exc:
            log.exception("ingestion.csv_write_failed", job_id=job_public_id)
            await self.job_repo.set_error(job, "exporting", str(exc))
            await self.db.commit()
            return

        # Persist export record
        export_id = new_uuid_str()
        await self.ir_repo.save_export(
            public_id=export_id,
            job_id=job.id,
            csv_path=str(output_path),
            row_count=row_count,
            validation_report=final_report.to_dict(),
            has_errors=final_report.has_errors,
        )

        await self.job_repo.set_status(job, JobStatus.COMPLETED)
        await self.db.commit()
        log.info(
            "ingestion.completed",
            job_id=job_public_id,
            rows=row_count,
            warnings=len(final_report.warnings),
            errors=len(final_report.errors),
        )
