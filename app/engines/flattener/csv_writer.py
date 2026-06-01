"""
Flattener: list[CsvRow] → CSV file on disk.

Uses pandas to write the exact 45-column schema in the canonical column order.
Column order is driven by CSV_COLUMNS in csv_schema.py — single source of truth.
Special column names (e.g. "option_is_correct(0,1)_a") are emitted via aliases.
"""
from __future__ import annotations

import csv
import io
from pathlib import Path

import pandas as pd

from app.core.logging import get_logger
from app.domain.csv_schema import CSV_COLUMNS, CsvRow

log = get_logger(__name__)


def write_csv(rows: list[CsvRow], output_path: Path) -> int:
    """
    Write rows to output_path as UTF-8 CSV.
    Returns the number of data rows written (excluding header).
    """
    if not rows:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(",".join(CSV_COLUMNS) + "\n", encoding="utf-8")
        return 0

    records = [row.to_csv_dict() for row in rows]

    df = pd.DataFrame(records, columns=CSV_COLUMNS)

    # Pandas will write NaN for None — replace with empty string
    df = df.where(pd.notna(df), other="")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(
        output_path,
        index=False,
        encoding="utf-8",
        quoting=csv.QUOTE_MINIMAL,
    )

    log.info("flattener.csv_written", path=str(output_path), rows=len(rows))
    return len(rows)


def rows_to_csv_bytes(rows: list[CsvRow]) -> bytes:
    """In-memory CSV generation — useful for streaming responses."""
    buf = io.StringIO()
    records = [row.to_csv_dict() for row in rows]
    df = pd.DataFrame(records, columns=CSV_COLUMNS)
    df = df.where(pd.notna(df), other="")
    df.to_csv(buf, index=False, encoding="utf-8", quoting=csv.QUOTE_MINIMAL)
    return buf.getvalue().encode("utf-8")
