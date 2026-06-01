"""
Maps Assessment IR → list[CsvRow].

Key rules:
1. One CsvRow per (question × dashboard_component).
   If a question has 3 dashboard_components, it emits 3 rows — all identical
   except for dashboard_component_name. This is intentional per the schema contract.
2. If a question has no dashboard_components, it emits one row with None dashboard.
3. Options a–e are populated in order; unused slots stay None.
4. S.No is assigned post-sort, 1-indexed.
"""
from __future__ import annotations

from app.core.logging import get_logger
from app.domain.csv_schema import CsvRow
from app.domain.ir import Assessment, Question

log = get_logger(__name__)

_OPTION_FIELD_PAIRS = [
    ("option_name_a", "option_score_a", "option_is_correct_a",
     "option_evaluation_logic_mapping_a", "option_follow_up_question_id_a"),
    ("option_name_b", "option_score_b", "option_is_correct_b",
     "option_evaluation_logic_mapping_b", "option_follow_up_question_id_b"),
    ("option_name_c", "option_score_c", "option_is_correct_c",
     "option_evaluation_logic_mapping_c", "option_follow_up_question_id_c"),
    ("option_name_d", "option_score_d", "option_is_correct_d",
     "option_evaluation_logic_mapping_d", "option_follow_up_question_id_d"),
    ("option_name_e", "option_score_e", "option_is_correct_e",
     "option_evaluation_logic_mapping_e", "option_follow_up_question_id_e"),
]


def map_assessment_to_rows(assessment: Assessment) -> list[CsvRow]:
    rows: list[CsvRow] = []

    for question in sorted(assessment.questions, key=lambda q: q.order):
        dashboard_targets = question.dashboard_components or [None]

        for dashboard in dashboard_targets:
            row = _build_row(assessment.form_name, question, dashboard)
            rows.append(row)

    # Assign sequential S.No
    for i, row in enumerate(rows, start=1):
        row.s_no = i

    log.info("mapper.complete", question_count=len(assessment.questions), row_count=len(rows))
    return rows


def _build_row(form_name: str, q: Question, dashboard: str | None) -> CsvRow:
    row_data: dict = {
        "form_name": form_name,
        "question_uuid": str(q.uuid),
        "question_name": q.name,
        "question_description": q.description,
        "question_placeholder_text": q.placeholder_text,
        "question_logic_mapping": q.logic_mapping,
        "question_order": q.order,
        "question_optional": 1 if q.is_optional else 0,
        "question_type": q.question_type.value,
        "survey/reporting": q.survey_or_reporting.value if hasattr(q.survey_or_reporting, "value") else q.survey_or_reporting,
        "use_case_name": q.use_case_name,
        "dashboard_component_name": dashboard,
    }

    # Nudge
    if q.nudge:
        row_data["nudge_name"] = q.nudge.name
        row_data["nudge_image_link"] = q.nudge.image_link
        row_data["nudge_text"] = q.nudge.text

    # Segmentation
    if q.segmentation:
        row_data["question_segmentation_low_value"] = q.segmentation.low_value
        row_data["question_segmentation_medium_value"] = q.segmentation.medium_value
        row_data["question_segmentation_high_value"] = q.segmentation.high_value
        row_data["question_segmentation_low_display_name"] = q.segmentation.low_display_name
        row_data["question_segmentation_medium_display_name"] = q.segmentation.medium_display_name
        row_data["question_segmentation_high_display_name"] = q.segmentation.high_display_name

    # Options a–e
    for i, opt in enumerate(q.options[:5]):
        name_f, score_f, correct_f, eval_f, followup_f = _OPTION_FIELD_PAIRS[i]
        row_data[name_f] = opt.label
        row_data[score_f] = opt.score
        row_data[correct_f] = (1 if opt.is_correct else 0) if opt.is_correct is not None else None
        row_data[eval_f] = opt.evaluation_logic
        row_data[followup_f] = opt.follow_up_question_uuid

    return CsvRow.model_validate(row_data)
