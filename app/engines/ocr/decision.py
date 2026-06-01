"""
Decides whether a PDF needs OCR.

Heuristic: if the average selectable text per page falls below
OCR_MIN_CHARS_PER_PAGE, we treat it as an image-only PDF and run Tesseract.

This is called *after* the PDF extractor, so we can inspect the result.
"""
from __future__ import annotations

from app.core.config import settings
from app.core.logging import get_logger
from app.engines.extractor.base import ExtractionResult
from app.engines.ocr.tesseract import TesseractOCRBackend

log = get_logger(__name__)

_ocr_backend = TesseractOCRBackend()


def needs_ocr(result: ExtractionResult) -> bool:
    if result.page_count == 0:
        return False
    total_chars = sum(len(b.text) for b in result.blocks)
    avg_per_page = total_chars / result.page_count
    return avg_per_page < settings.ocr_min_chars_per_page


async def extract_with_ocr_fallback(
    file_bytes: bytes,
    filename: str,
    initial_result: ExtractionResult,
) -> ExtractionResult:
    """
    If the initial extraction is thin, attempt OCR and merge results.
    If OCR is unavailable, return initial result with a warning.
    """
    if not needs_ocr(initial_result):
        return initial_result

    log.info("ocr.triggering", filename=filename, page_count=initial_result.page_count)

    if not _ocr_backend.is_available():
        initial_result.warnings.append(
            "OCR needed but Tesseract not installed. "
            "Install Tesseract and set TESSERACT_CMD in .env"
        )
        return initial_result

    ocr_result = await _ocr_backend.ocr_pdf(file_bytes, filename)

    if ocr_result.warnings:
        initial_result.warnings.extend(ocr_result.warnings)

    if ocr_result.blocks:
        log.info("ocr.success", blocks=len(ocr_result.blocks))
        return ocr_result

    initial_result.warnings.append("OCR produced no output — PDF may be unreadable")
    return initial_result
