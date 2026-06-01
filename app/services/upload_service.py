from __future__ import annotations

from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import FileTooLargeError, UnsupportedFileTypeError
from app.core.ids import file_sha256, new_uuid_str
from app.core.logging import get_logger
from app.core.config import settings
from app.engines.extractor.registry import SUPPORTED_EXTENSIONS, SUPPORTED_MIMES
from app.repositories.upload_repository import UploadRepository
from app.repositories.job_repository import JobRepository
from app.storage.local import storage

log = get_logger(__name__)


class UploadService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.upload_repo = UploadRepository(db)
        self.job_repo = JobRepository(db)

    async def handle_upload(
        self,
        *,
        file_bytes: bytes,
        filename: str,
        mime_type: str,
    ) -> tuple[str, str]:
        """
        Persist uploaded file and create a job record.
        Returns (upload_public_id, job_public_id).
        """
        # Validate size
        if len(file_bytes) > settings.max_upload_bytes:
            raise FileTooLargeError(
                f"File exceeds {settings.max_upload_mb}MB limit",
                detail=f"File size: {len(file_bytes)} bytes",
            )

        # Validate type
        ext = Path(filename).suffix.lower()
        if ext not in SUPPORTED_EXTENSIONS and mime_type not in SUPPORTED_MIMES:
            raise UnsupportedFileTypeError(
                f"File type not supported: {ext}",
                detail=f"Supported: {', '.join(sorted(SUPPORTED_EXTENSIONS))}",
            )

        sha = file_sha256(file_bytes)
        upload_id = new_uuid_str()
        job_id = new_uuid_str()

        # Store file
        relative_path = f"uploads/{upload_id}/{filename}"
        storage_path = await storage.save(file_bytes, relative_path)

        # Persist upload record
        upload = await self.upload_repo.create(
            public_id=upload_id,
            original_filename=filename,
            mime_type=mime_type,
            file_sha256=sha,
            file_size_bytes=len(file_bytes),
            storage_path=storage_path,
        )

        # Create job
        await self.job_repo.create(public_id=job_id, upload_id=upload.id)

        log.info("upload.created", upload_id=upload_id, job_id=job_id, filename=filename, size=len(file_bytes))
        return upload_id, job_id
