from pathlib import Path
from typing import Protocol, runtime_checkable


@runtime_checkable
class StorageBackend(Protocol):
    async def save(self, data: bytes, relative_path: str) -> str:
        """Save bytes to storage; return the absolute path string."""
        ...

    async def read(self, path: str) -> bytes:
        """Read bytes from the given absolute path."""
        ...

    async def exists(self, path: str) -> bool:
        ...

    async def delete(self, path: str) -> None:
        ...
