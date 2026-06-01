"""
Exact wide-CSV row model matching the uploadcsv API schema.
Column order here is authoritative — the flattener uses CSV_COLUMNS directly.

Special column names with parentheses (e.g. option_is_correct(0,1)_a) are
valid Pydantic field names aliased to their real CSV header strings.
"""
from __future__ import annotations

from pydantic import BaseModel, Field


# Authoritative column order — do not reorder without changing upstream consumer
CSV_COLUMNS: list[str] = [
    "S.No",
    "form_name",
    "question_uuid",
    "question_name",
    "question_description",
    "question_placeholder_text",
    "question_logic_mapping",
    "nudge_name",
    "nudge_image_link",
    "nudge_text",
    "question_order",
    "question_optional",
    "question_type",
    "survey/reporting",
    "use_case_name",
    "dashboard_component_name",
    "question_segmentation_low_value",
    "question_segmentation_medium_value",
    "question_segmentation_high_value",
    "question_segmentation_low_display_name",
    "question_segmentation_medium_display_name",
    "question_segmentation_high_display_name",
    "option_name_a",
    "option_score_a",
    "option_is_correct(0,1)_a",
    "option_evaluation_logic_mapping_a",
    "option_follow_up_question_id_a",
    "option_name_b",
    "option_score_b",
    "option_is_correct(0,1)_b",
    "option_evaluation_logic_mapping_b",
    "option_follow_up_question_id_b",
    "option_name_c",
    "option_score_c",
    "option_is_correct(0,1)_c",
    "option_evaluation_logic_mapping_c",
    "option_follow_up_question_id_c",
    "option_name_d",
    "option_score_d",
    "option_is_correct(0,1)_d",
    "option_evaluation_logic_mapping_d",
    "option_follow_up_question_id_d",
    "option_name_e",
    "option_score_e",
    "option_is_correct(0,1)_e",
    "option_evaluation_logic_mapping_e",
    "option_follow_up_question_id_e",
]

_OPTION_LABELS = ("a", "b", "c", "d", "e")


class CsvRow(BaseModel):
    """
    One row in the output CSV.
    Uses aliases to map Python-safe field names to actual CSV column headers.
    All fields optional — blank in CSV if None.
    """

    model_config = {"populate_by_name": True}

    # --- identity ---
    s_no: int | None = Field(None, alias="S.No")
    form_name: str | None = Field(None, alias="form_name")
    question_uuid: str | None = Field(None, alias="question_uuid")
    question_name: str | None = Field(None, alias="question_name")
    question_description: str | None = Field(None, alias="question_description")
    question_placeholder_text: str | None = Field(None, alias="question_placeholder_text")
    question_logic_mapping: str | None = Field(None, alias="question_logic_mapping")

    # --- nudge ---
    nudge_name: str | None = Field(None, alias="nudge_name")
    nudge_image_link: str | None = Field(None, alias="nudge_image_link")
    nudge_text: str | None = Field(None, alias="nudge_text")

    # --- meta ---
    question_order: int | None = Field(None, alias="question_order")
    question_optional: int | None = Field(None, alias="question_optional")  # 0 or 1
    question_type: str | None = Field(None, alias="question_type")
    survey_or_reporting: str | None = Field(None, alias="survey/reporting")
    use_case_name: str | None = Field(None, alias="use_case_name")
    dashboard_component_name: str | None = Field(None, alias="dashboard_component_name")

    # --- segmentation ---
    question_segmentation_low_value: float | None = Field(None, alias="question_segmentation_low_value")
    question_segmentation_medium_value: float | None = Field(None, alias="question_segmentation_medium_value")
    question_segmentation_high_value: float | None = Field(None, alias="question_segmentation_high_value")
    question_segmentation_low_display_name: str | None = Field(None, alias="question_segmentation_low_display_name")
    question_segmentation_medium_display_name: str | None = Field(None, alias="question_segmentation_medium_display_name")
    question_segmentation_high_display_name: str | None = Field(None, alias="question_segmentation_high_display_name")

    # --- options a ---
    option_name_a: str | None = Field(None, alias="option_name_a")
    option_score_a: float | None = Field(None, alias="option_score_a")
    option_is_correct_a: int | None = Field(None, alias="option_is_correct(0,1)_a")
    option_evaluation_logic_mapping_a: str | None = Field(None, alias="option_evaluation_logic_mapping_a")
    option_follow_up_question_id_a: str | None = Field(None, alias="option_follow_up_question_id_a")

    # --- options b ---
    option_name_b: str | None = Field(None, alias="option_name_b")
    option_score_b: float | None = Field(None, alias="option_score_b")
    option_is_correct_b: int | None = Field(None, alias="option_is_correct(0,1)_b")
    option_evaluation_logic_mapping_b: str | None = Field(None, alias="option_evaluation_logic_mapping_b")
    option_follow_up_question_id_b: str | None = Field(None, alias="option_follow_up_question_id_b")

    # --- options c ---
    option_name_c: str | None = Field(None, alias="option_name_c")
    option_score_c: float | None = Field(None, alias="option_score_c")
    option_is_correct_c: int | None = Field(None, alias="option_is_correct(0,1)_c")
    option_evaluation_logic_mapping_c: str | None = Field(None, alias="option_evaluation_logic_mapping_c")
    option_follow_up_question_id_c: str | None = Field(None, alias="option_follow_up_question_id_c")

    # --- options d ---
    option_name_d: str | None = Field(None, alias="option_name_d")
    option_score_d: float | None = Field(None, alias="option_score_d")
    option_is_correct_d: int | None = Field(None, alias="option_is_correct(0,1)_d")
    option_evaluation_logic_mapping_d: str | None = Field(None, alias="option_evaluation_logic_mapping_d")
    option_follow_up_question_id_d: str | None = Field(None, alias="option_follow_up_question_id_d")

    # --- options e ---
    option_name_e: str | None = Field(None, alias="option_name_e")
    option_score_e: float | None = Field(None, alias="option_score_e")
    option_is_correct_e: int | None = Field(None, alias="option_is_correct(0,1)_e")
    option_evaluation_logic_mapping_e: str | None = Field(None, alias="option_evaluation_logic_mapping_e")
    option_follow_up_question_id_e: str | None = Field(None, alias="option_follow_up_question_id_e")

    def to_csv_dict(self) -> dict:
        """Emit a dict keyed by the exact CSV column header strings."""
        return self.model_dump(by_alias=True)
