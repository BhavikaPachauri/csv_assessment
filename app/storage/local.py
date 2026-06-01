import asyncio
from pathlib import Path

import aiofiles

from app.core.config import settings
from app.core.logging import get_logger

log = get_logger(__name__)


class LocalFilesystemStorage:
    """
    Local filesystem storage.
    All paths are relative to settings.storage_root.
    Swap this with an S3StorageBackend later by implementing the same interface.
    """

    def __init__(self, root: Path | None = None) -> None:
        self.root = root or settings.storage_path
        self.root.mkdir(parents=True, exist_ok=True)

    def _abs(self, relative_path: str) -> Path:
        return self.root / relative_path

    async def save(self, data: bytes, relative_path: str) -> str:
        dest = self._abs(relative_path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        async with aiofiles.open(dest, "wb") as f:
            await f.write(data)
        log.debug("storage.saved", path=str(dest), bytes=len(data))
        return str(dest)

    async def read(self, path: str) -> bytes:
        async with aiofiles.open(path, "rb") as f:
            return await f.read()

    async def exists(self, path: str) -> bool:
        return Path(path).exists()

    async def delete(self, path: str) -> None:
        p = Path(path)
        if p.exists():
            p.unlink()
            log.debug("storage.deleted", path=path)


storage = LocalFilesystemStorage()
