"""
Maps file extension / MIME type to the correct extractor.
Add new extractors here; no other file needs to change.
"""
from pathlib import Path

from app.core.errors import UnsupportedFileTypeError
from app.engines.extractor.base import DocumentExtractor, ExtractionResult
from app.engines.extractor.csv_extractor import CsvExtractor
from app.engines.extractor.docx_extractor import DocxExtractor
from app.engines.extractor.pdf_extractor import PDFExtractor
from app.engines.extractor.txt_extractor import TxtExtractor
from app.engines.extractor.xlsx_extractor import XlsxExtractor

_EXTRACTORS: list[DocumentExtractor] = [
    PDFExtractor(),
    DocxExtractor(),
    XlsxExtractor(),
    CsvExtractor(),
    TxtExtractor(),
]

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".doc", ".txt", ".csv", ".xlsx", ".xls"}
SUPPORTED_MIMES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/msword",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/vnd.ms-excel",
    "text/plain",
    "text/csv",
    "application/csv",
}


def get_extractor(mime_type: str, filename: str) -> DocumentExtractor:
    ext = Path(filename).suffix.lower()
    for extractor in _EXTRACTORS:
        if extractor.can_handle(mime_type, ext):
            return extractor
    raise UnsupportedFileTypeError(
        f"Unsupported file type: {ext} ({mime_type})",
        detail=f"Supported: {', '.join(sorted(SUPPORTED_EXTENSIONS))}",
    )


async def extract(file_bytes: bytes, mime_type: str, filename: str) -> ExtractionResult:
    extractor = get_extractor(mime_type, filename)
    return await extractor.extract(file_bytes, filename)
