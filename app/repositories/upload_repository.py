from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.upload import Upload


class UploadRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(
        self,
        *,
        public_id: str,
        original_filename: str,
        mime_type: str,
        file_sha256: str,
        file_size_bytes: int,
        storage_path: str,
    ) -> Upload:
        upload = Upload(
            public_id=public_id,
            original_filename=original_filename,
            mime_type=mime_type,
            file_sha256=file_sha256,
            file_size_bytes=file_size_bytes,
            storage_path=storage_path,
        )
        self.db.add(upload)
        await self.db.flush()
        return upload

    async def get_by_public_id(self, public_id: str) -> Upload | None:
        result = await self.db.execute(
            select(Upload).where(Upload.public_id == public_id)
        )
        return result.scalar_one_or_none()

    async def get_by_sha256(self, sha256: str) -> Upload | None:
        result = await self.db.execute(
            select(Upload).where(Upload.file_sha256 == sha256)
        )
        return result.scalar_one_or_none()
