from typing import Protocol, runtime_checkable

from app.engines.extractor.base import ExtractionResult


@runtime_checkable
class OCRBackend(Protocol):
    async def ocr_pdf(self, file_bytes: bytes, filename: str) -> ExtractionResult:
        """Run OCR on a PDF and return extracted blocks."""
        ...

    def is_available(self) -> bool:
        """Return False if the backend binaries are not installed."""
        ...
