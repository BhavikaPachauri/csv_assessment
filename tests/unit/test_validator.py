"""Unit tests for schema and semantic validators."""
import uuid

import pytest

from app.domain.csv_schema import CsvRow
from app.domain.enums import ValidationSeverity
from app.engines.validator.schema_validator import validate_schema
from app.engines.validator.semantic_validator import validate_semantic


def _make_row(**kwargs) -> CsvRow:
    defaults = {
        "form_name": "Test Form",
        "question_uuid": str(uuid.uuid4()),
        "question_name": "Sample Question",
        "question_type": "single_choice",
        "question_order": 1,
        "question_optional": 0,
        "survey/reporting": "survey",
        "option_name_a": "Yes",
        "option_name_b": "No",
    }
    defaults.update(kwargs)
    return CsvRow.model_validate(defaults)


def test_valid_row_produces_no_errors():
    row = _make_row()
    report = validate_schema([row])
    assert not report.has_errors


def test_missing_required_field():
    row = _make_row(question_name=None)
    report = validate_schema([row])
    errors = [i for i in report.errors if i.code == "MISSING_REQUIRED_FIELD"]
    assert errors


def test_option_gap_detected():
    """option_c filled but option_b is empty — gap rule violation."""
    row = _make_row(option_name_b=None, option_name_c="Maybe")
    report = validate_semantic([row])
    gap_errors = [i for i in report.issues if i.code == "OPTION_GAP"]
    assert gap_errors


def test_broken_followup_ref():
    row = _make_row(**{"option_follow_up_question_id_a": "nonexistent-uuid-1234"})
    report = validate_semantic([row])
    broken = [i for i in report.issues if i.code == "BROKEN_FOLLOWUP_REF"]
    assert broken


def test_segmentation_not_ascending():
    row = _make_row(**{
        "question_segmentation_low_value": 10,
        "question_segmentation_medium_value": 5,  # inverted
        "question_segmentation_high_value": 20,
    })
    report = validate_schema([row])
    errors = [i for i in report.errors if i.code == "SEGMENTATION_NOT_ASCENDING"]
    assert errors


def test_empty_rows_produces_error():
    report = validate_schema([])
    assert report.has_errors
    assert report.errors[0].code == "EMPTY_OUTPUT"
