"""
Unit tests for IR → CSV row mapper.
These tests run entirely in-memory — no DB, no LLM, no filesystem.
"""
import pytest

from app.domain.csv_schema import CSV_COLUMNS
from app.engines.mapper.ir_to_csv_rows import map_assessment_to_rows


def test_row_count_matches_dashboard_fan_out(sample_assessment):
    """Q1 has 1 dashboard → 1 row. Q2 has 1 dashboard → 1 row. Total 2."""
    rows = map_assessment_to_rows(sample_assessment)
    assert len(rows) == 2


def test_multi_dashboard_fan_out(sample_assessment):
    """Adding a second dashboard to Q1 should produce 2 rows for Q1."""
    sample_assessment.questions[0].dashboard_components = ["Wellbeing", "Mental Health"]
    rows = map_assessment_to_rows(sample_assessment)
    assert len(rows) == 3  # Q1×2 + Q2×1


def test_sequential_s_no(sample_assessment):
    rows = map_assessment_to_rows(sample_assessment)
    s_nos = [r.s_no for r in rows]
    assert s_nos == list(range(1, len(rows) + 1))


def test_question_uuid_populated(sample_assessment):
    rows = map_assessment_to_rows(sample_assessment)
    for row in rows:
        assert row.question_uuid is not None


def test_options_a_through_e(sample_assessment):
    """Q1 has 5 options — they should fill slots a–e."""
    rows = map_assessment_to_rows(sample_assessment)
    q1_row = rows[0]
    assert q1_row.option_name_a == "Great"
    assert q1_row.option_name_e == "Bad"
    assert q1_row.option_score_a == 5.0


def test_text_question_has_no_options(sample_assessment):
    """Q2 is text type — no option slots should be filled."""
    rows = map_assessment_to_rows(sample_assessment)
    q2_row = rows[1]
    assert q2_row.option_name_a is None
    assert q2_row.option_name_b is None


def test_csv_dict_has_all_columns(sample_assessment):
    """to_csv_dict() must include all 45 canonical column names."""
    rows = map_assessment_to_rows(sample_assessment)
    for row in rows:
        d = row.to_csv_dict()
        for col in CSV_COLUMNS:
            assert col in d, f"Missing column: {col}"
