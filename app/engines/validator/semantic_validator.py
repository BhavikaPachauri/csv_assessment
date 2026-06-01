"""
Semantic validation: cross-row consistency, branching ref integrity, option gaps.
"""
from __future__ import annotations

from app.domain.csv_schema import CsvRow
from app.domain.enums import ValidationSeverity
from app.engines.validator.report import ValidationReport

_OPTION_NAMES = ["option_name_a", "option_name_b", "option_name_c", "option_name_d", "option_name_e"]
_OPTION_SCORES = ["option_score_a", "option_score_b", "option_score_c", "option_score_d", "option_score_e"]
_OPTION_CORRECT = [
    "option_is_correct(0,1)_a", "option_is_correct(0,1)_b",
    "option_is_correct(0,1)_c", "option_is_correct(0,1)_d", "option_is_correct(0,1)_e",
]
_OPTION_FOLLOWUP = [
    "option_follow_up_question_id_a", "option_follow_up_question_id_b",
    "option_follow_up_question_id_c", "option_follow_up_question_id_d",
    "option_follow_up_question_id_e",
]


def validate_semantic(rows: list[CsvRow]) -> ValidationReport:
    report = ValidationReport()

    all_uuids = {row.to_csv_dict().get("question_uuid") for row in rows if row.question_uuid}

    uuid_rows: dict[str, list[tuple[int, dict]]] = {}
    for row_idx, row in enumerate(rows, start=1):
        d = row.to_csv_dict()
        uid = d.get("question_uuid")
        if uid:
            uuid_rows.setdefault(uid, []).append((row_idx, d))

    for row_idx, row in enumerate(rows, start=1):
        d = row.to_csv_dict()
        uid = d.get("question_uuid")

        # --- Option gap rule ---
        # "No option_name_c filled while option_name_b is empty"
        filled = [bool(d.get(n)) for n in _OPTION_NAMES]
        gap_found = False
        for i in range(1, len(filled)):
            if filled[i] and not filled[i - 1]:
                report.add(
                    ValidationSeverity.ERROR,
                    "OPTION_GAP",
                    f"Option {_OPTION_NAMES[i]} is filled but {_OPTION_NAMES[i-1]} is empty — options must be contiguous",
                    row=row_idx,
                    question_uuid=uid,
                )
                gap_found = True
                break

        # --- Follow-up ref integrity ---
        for followup_col in _OPTION_FOLLOWUP:
            ref_uuid = d.get(followup_col)
            if ref_uuid and ref_uuid not in all_uuids:
                report.add(
                    ValidationSeverity.WARNING,
                    "BROKEN_FOLLOWUP_REF",
                    f"{followup_col} references uuid '{ref_uuid}' which does not exist in this export",
                    row=row_idx,
                    column=followup_col,
                    question_uuid=uid,
                )

        # --- is_correct count ---
        correct_count = sum(
            1 for c in _OPTION_CORRECT if d.get(c) == 1
        )
        option_count = sum(1 for n in _OPTION_NAMES if d.get(n))
        if correct_count > option_count:
            report.add(
                ValidationSeverity.ERROR,
                "TOO_MANY_CORRECT",
                f"correct option count ({correct_count}) exceeds total option count ({option_count})",
                row=row_idx,
                question_uuid=uid,
            )

    # --- Dashboard fan-out consistency ---
    # For same question_uuid, all rows must be identical except dashboard_component_name
    for uid, uid_rows in uuid_rows.items():
        if len(uid_rows) < 2:
            continue
        _, base_d = uid_rows[0]
        for row_idx, d in uid_rows[1:]:
            for col in d:
                if col in {"S.No", "dashboard_component_name"}:
                    continue
                if d[col] != base_d[col]:
                    report.add(
                        ValidationSeverity.WARNING,
                        "DASHBOARD_ROW_MISMATCH",
                        f"Same uuid '{uid}': column '{col}' differs across dashboard rows",
                        row=row_idx,
                        column=col,
                        question_uuid=uid,
                    )

    return report
