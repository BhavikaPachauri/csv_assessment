"""
DOCX extractor: python-docx.
Walks paragraphs AND tables — options in tables are the most common client pattern.
"""
from __future__ import annotations

import io

from app.core.logging import get_logger
from app.engines.extractor.base import ExtractedBlock, ExtractionResult

log = get_logger(__name__)

_HEADING_STYLES = {"heading 1", "heading 2", "heading 3", "heading 4", "heading 5", "heading 6"}


class DocxExtractor:
    def can_handle(self, mime_type: str, extension: str) -> bool:
        return (
            mime_type in {
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                "application/msword",
            }
            or extension.lower() in {".docx", ".doc"}
        )

    async def extract(self, file_bytes: bytes, filename: str) -> ExtractionResult:
        from docx import Document

        blocks: list[ExtractedBlock] = []
        warnings: list[str] = []

        try:
            doc = Document(io.BytesIO(file_bytes))
        except Exception as exc:
            return ExtractionResult(warnings=[f"DOCX parse error: {exc}"])

        # Walk paragraphs
        for para in doc.paragraphs:
            text = para.text.strip()
            if not text:
                continue
            style_name = (para.style.name or "").lower()
            kind = "heading" if style_name in _HEADING_STYLES else "paragraph"
            level = None
            if kind == "heading":
                try:
                    level = int(style_name.split()[-1])
                except (ValueError, IndexError):
                    level = 1
            blocks.append(ExtractedBlock(text=text, kind=kind, page=0, level=level))

        # Walk tables — critical for option grids
        for table_idx, table in enumerate(doc.tables):
            for row_idx, row in enumerate(table.rows):
                row_texts = []
                for col_idx, cell in enumerate(row.cells):
                    cell_text = cell.text.strip()
                    if cell_text:
                        blocks.append(ExtractedBlock(
                            text=cell_text,
                            kind="table_cell",
                            page=0,
                            row=row_idx,
                            col=col_idx,
                        ))
                        row_texts.append(cell_text)

        if not blocks:
            warnings.append("DOCX appears to have no extractable text content")

        return ExtractionResult(blocks=blocks, page_count=1, warnings=warnings)
