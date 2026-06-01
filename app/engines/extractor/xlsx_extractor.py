"""
XLSX extractor via openpyxl + pandas.
Handles merged cells — a common source of NaN rows in assessment sheets.
"""
from __future__ import annotations

import io

import pandas as pd

from app.core.logging import get_logger
from app.engines.extractor.base import ExtractedBlock, ExtractionResult
from app.engines.extractor.csv_extractor import TabularExtractionResult, _ASSESSMENT_COLS

log = get_logger(__name__)


class XlsxExtractor:
    def can_handle(self, mime_type: str, extension: str) -> bool:
        return (
            mime_type in {
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                "application/vnd.ms-excel",
            }
            or extension.lower() in {".xlsx", ".xls"}
        )

    async def extract(self, file_bytes: bytes, filename: str) -> ExtractionResult:
        import openpyxl

        blocks: list[ExtractedBlock] = []
        all_dfs: list[pd.DataFrame] = []
        warnings: list[str] = []

        try:
            wb = openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=True)
        except Exception as exc:
            return ExtractionResult(warnings=[f"XLSX parse error: {exc}"])

        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]

            # Resolve merged cells — fill with top-left cell value
            for merge_range in list(ws.merged_cells.ranges):
                top_left = ws.cell(merge_range.min_row, merge_range.min_col).value
                ws.unmerge_cells(str(merge_range))
                for row in ws.iter_rows(
                    min_row=merge_range.min_row, max_row=merge_range.max_row,
                    min_col=merge_range.min_col, max_col=merge_range.max_col,
                ):
                    for cell in row:
                        cell.value = top_left

            data = [[cell.value for cell in row] for row in ws.iter_rows()]
            if not data:
                continue

            df = pd.DataFrame(data[1:], columns=data[0])
            df = df.dropna(how="all")
            all_dfs.append(df)

            # Build blocks
            blocks.append(ExtractedBlock(text=f"[Sheet: {sheet_name}]", kind="heading", page=0))
            for idx, row in df.iterrows():
                row_text = " | ".join(str(v) for v in row.values if pd.notna(v) and str(v).strip())
                if row_text:
                    blocks.append(ExtractedBlock(text=row_text, kind="table_row", page=0, row=int(idx)))

        if not blocks:
            warnings.append("XLSX has no extractable content")

        combined_df = pd.concat(all_dfs, ignore_index=True) if all_dfs else None
        col_set = {str(c).lower().strip() for c in (combined_df.columns if combined_df is not None else [])}
        is_assessment = bool(col_set & _ASSESSMENT_COLS)

        return TabularExtractionResult(
            blocks=blocks,
            page_count=len(wb.sheetnames),
            warnings=warnings,
            dataframe=combined_df,
            is_assessment_table=is_assessment,
        )
