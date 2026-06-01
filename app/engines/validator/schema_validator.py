"""
Schema-level validation: required fields, type correctness, value ranges.
"""
from __future__ import annotations

from app.domain.csv_schema import CsvRow
from app.domain.enums import ValidationSeverity
from app.engines.validator.report import ValidationReport

_REQUIRED_FIELDS = ["form_name", "question_uuid", "question_name", "question_type"]
_OPTION_GROUPS = [
    ("option_name_a", "option_name_b", "option_name_c", "option_name_d", "option_name_e"),
]


def validate_schema(rows: list[CsvRow]) -> ValidationReport:
    report = ValidationReport()

    if not rows:
        report.add(ValidationSeverity.ERROR, "EMPTY_OUTPUT", "No rows produced — extraction may have failed")
        return report

    for row_idx, row in enumerate(rows, start=1):
        d = row.to_csv_dict()

        # Required fields
        for field in _REQUIRED_FIELDS:
            if not d.get(field):
                report.add(
                    ValidationSeverity.ERROR,
                    "MISSING_REQUIRED_FIELD",
                    f"Required field '{field}' is empty",
                    row=row_idx,
                    column=field,
                    question_uuid=d.get("question_uuid"),
                )

        # question_order must be positive
        order = d.get("question_order")
        if order is not None and (not isinstance(order, (int, float)) or int(order) < 1):
            report.add(
                ValidationSeverity.ERROR,
                "INVALID_ORDER",
                f"question_order must be a positive integer, got: {order}",
                row=row_idx,
                question_uuid=d.get("question_uuid"),
            )

        # question_optional must be 0 or 1
        optional = d.get("question_optional")
        if optional is not None and optional not in {0, 1}:
            report.add(
                ValidationSeverity.WARNING,
                "INVALID_OPTIONAL_FLAG",
                f"question_optional must be 0 or 1, got: {optional}",
                row=row_idx,
                question_uuid=d.get("question_uuid"),
            )

        # survey/reporting must be "survey" or "reporting"
        sur = d.get("survey/reporting")
        if sur and sur not in {"survey", "reporting"}:
            report.add(
                ValidationSeverity.WARNING,
                "INVALID_SURVEY_REPORTING",
                f"survey/reporting must be 'survey' or 'reporting', got: {sur}",
                row=row_idx,
                question_uuid=d.get("question_uuid"),
            )

        # Segmentation values must be ascending
        low = d.get("question_segmentation_low_value")
        mid = d.get("question_segmentation_medium_value")
        high = d.get("question_segmentation_high_value")
        if all(v is not None for v in [low, mid, high]):
            if not (float(low) <= float(mid) <= float(high)):
                report.add(
                    ValidationSeverity.ERROR,
                    "SEGMENTATION_NOT_ASCENDING",
                    f"Segmentation values must be ascending: low({low}) <= mid({mid}) <= high({high})",
                    row=row_idx,
                    question_uuid=d.get("question_uuid"),
                )

    return report
