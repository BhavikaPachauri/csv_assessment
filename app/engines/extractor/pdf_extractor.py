"""
PDF extractor: pdfplumber (primary) → pypdf (fallback).
Returns structured blocks preserving page numbers.
OCR decision is made *outside* this extractor — see engines/ocr/decision.py.
"""
from __future__ import annotations

import io
from typing import TYPE_CHECKING

from app.core.logging import get_logger
from app.engines.extractor.base import BlockKind, ExtractedBlock, ExtractionResult

log = get_logger(__name__)


class PDFExtractor:
    def can_handle(self, mime_type: str, extension: str) -> bool:
        return mime_type == "application/pdf" or extension.lower() == ".pdf"

    async def extract(self, file_bytes: bytes, filename: str) -> ExtractionResult:
        try:
            return self._extract_pdfplumber(file_bytes)
        except Exception as exc:
            log.warning("pdf.pdfplumber_failed", error=str(exc), file=filename)
            try:
                return self._extract_pypdf(file_bytes)
            except Exception as exc2:
                log.error("pdf.pypdf_failed", error=str(exc2), file=filename)
                return ExtractionResult(warnings=[f"PDF extraction failed: {exc2}"])

    def _extract_pdfplumber(self, data: bytes) -> ExtractionResult:
        import pdfplumber

        blocks: list[ExtractedBlock] = []
        warnings: list[str] = []

        with pdfplumber.open(io.BytesIO(data)) as pdf:
            page_count = len(pdf.pages)
            for page_num, page in enumerate(pdf.pages, start=1):
                # Extract text blocks with layout
                text = page.extract_text(layout=True) or ""
                if text.strip():
                    for line in text.splitlines():
                        if line.strip():
                            blocks.append(ExtractedBlock(
                                text=line.strip(),
                                kind="paragraph",
                                page=page_num,
                            ))

                # Extract tables — most assessment options live in tables
                for table in page.extract_tables():
                    for row_idx, row in enumerate(table):
                        for col_idx, cell in enumerate(row):
                            if cell and cell.strip():
                                blocks.append(ExtractedBlock(
                                    text=cell.strip(),
                                    kind="table_cell",
                                    page=page_num,
                                    row=row_idx,
                                    col=col_idx,
                                ))

                if not text.strip() and not page.extract_tables():
                    warnings.append(f"Page {page_num} has no selectable text — may need OCR")

        return ExtractionResult(
            blocks=blocks,
            page_count=page_count,
            warnings=warnings,
        )

    def _extract_pypdf(self, data: bytes) -> ExtractionResult:
        from pypdf import PdfReader

        blocks: list[ExtractedBlock] = []
        reader = PdfReader(io.BytesIO(data))
        for page_num, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            for line in text.splitlines():
                if line.strip():
                    blocks.append(ExtractedBlock(text=line.strip(), kind="paragraph", page=page_num))

        return ExtractionResult(blocks=blocks, page_count=len(reader.pages))
