"""
Tesseract OCR backend.
Requires: tesseract binary + poppler (for pdf2image).
Caches OCR output by sha256(page_image) to avoid re-running on same page.
"""
from __future__ import annotations

import hashlib
import io
import shutil
from pathlib import Path

from app.core.config import settings
from app.core.logging import get_logger
from app.engines.extractor.base import ExtractedBlock, ExtractionResult

log = get_logger(__name__)

_CACHE_DIR = Path(settings.storage_root) / "ocr_cache"


class TesseractOCRBackend:
    def is_available(self) -> bool:
        return shutil.which(settings.tesseract_cmd) is not None

    async def ocr_pdf(self, file_bytes: bytes, filename: str) -> ExtractionResult:
        try:
            import pytesseract
            from pdf2image import convert_from_bytes
        except ImportError as exc:
            return ExtractionResult(warnings=[f"OCR deps not installed: {exc}"])

        if settings.tesseract_cmd and settings.tesseract_cmd != "tesseract":
            pytesseract.pytesseract.tesseract_cmd = settings.tesseract_cmd

        poppler_path = settings.poppler_path or None

        _CACHE_DIR.mkdir(parents=True, exist_ok=True)
        blocks: list[ExtractedBlock] = []
        warnings: list[str] = []

        try:
            images = convert_from_bytes(
                file_bytes,
                dpi=300,
                poppler_path=poppler_path,
            )
        except Exception as exc:
            return ExtractionResult(warnings=[f"pdf2image conversion failed: {exc}"])

        for page_num, img in enumerate(images, start=1):
            # Cache by image hash
            img_bytes = io.BytesIO()
            img.save(img_bytes, format="PNG")
            img_hash = hashlib.sha256(img_bytes.getvalue()).hexdigest()[:16]
            cache_file = _CACHE_DIR / f"{img_hash}.txt"

            if cache_file.exists():
                text = cache_file.read_text(encoding="utf-8")
                log.debug("ocr.cache_hit", page=page_num, hash=img_hash)
            else:
                try:
                    text = pytesseract.image_to_string(img, lang="eng")
                    cache_file.write_text(text, encoding="utf-8")
                    log.debug("ocr.page_complete", page=page_num, chars=len(text))
                except Exception as exc:
                    warnings.append(f"OCR failed on page {page_num}: {exc}")
                    continue

            for line in text.splitlines():
                if line.strip():
                    blocks.append(ExtractedBlock(
                        text=line.strip(),
                        kind="paragraph",
                        page=page_num,
                    ))

        return ExtractionResult(
            blocks=blocks,
            page_count=len(images),
            warnings=warnings,
            used_ocr=True,
        )
