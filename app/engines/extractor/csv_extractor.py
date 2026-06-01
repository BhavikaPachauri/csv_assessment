"""
CSV extractor.

If the CSV already looks like an assessment table (has recognized column names),
the ExtractionResult carries a special `tabular_data` field so the AI parser
can take a fast-path and skip free-text chunking entirely.
"""
from __future__ import annotations

import io
from dataclasses import dataclass, field

import pandas as pd

from app.core.logging import get_logger
from app.engines.extractor.base import ExtractedBlock, ExtractionResult

log = get_logger(__name__)

_ASSESSMENT_COLS = {
    "question", "question_name", "question_text", "options", "answer",
    "option_a", "option_b", "option_c", "option_d", "correct_answer",
    "score", "type", "question_type",
}


@dataclass
class TabularExtractionResult(ExtractionResult):
    """Extends ExtractionResult with a DataFrame for structured CSV inputs."""
    dataframe: pd.DataFrame | None = field(default=None)
    is_assessment_table: bool = False


class CsvExtractor:
    def can_handle(self, mime_type: str, extension: str) -> bool:
        return mime_type in {"text/csv", "application/csv"} or extension.lower() == ".csv"

    async def extract(self, file_bytes: bytes, filename: str) -> ExtractionResult:
        text = file_bytes.decode("utf-8", errors="replace")
        try:
            df = pd.read_csv(io.StringIO(text))
        except Exception as exc:
            log.warning("csv.parse_failed", error=str(exc))
            # fall back to treating as plain text
            blocks = [
                ExtractedBlock(text=line.strip(), kind="paragraph", page=1)
                for line in text.splitlines() if line.strip()
            ]
            return ExtractionResult(blocks=blocks, raw_text=text, page_count=1)

        col_set = {c.lower().strip() for c in df.columns}
        is_assessment = bool(col_set & _ASSESSMENT_COLS)

        # Always emit blocks so the text path works too
        blocks = [
            ExtractedBlock(text=str(row.to_dict()), kind="table_row", page=1, row=idx)
            for idx, row in df.iterrows()
        ]
        blocks.insert(0, ExtractedBlock(text=",".join(df.columns), kind="heading", page=1))

        result = TabularExtractionResult(
            blocks=blocks,
            raw_text=text,
            page_count=1,
            dataframe=df,
            is_assessment_table=is_assessment,
        )
        if is_assessment:
            log.info("csv.detected_assessment_table", columns=list(df.columns))

        return result
