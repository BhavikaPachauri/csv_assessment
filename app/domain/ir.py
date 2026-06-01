"""
Intermediate Representation (IR) — the normalized internal data model.

All engines operate on these Pydantic models.
The wide-CSV format is a *projection* of this data, not its native shape.
"""
from __future__ import annotations

import uuid
from typing import Any

from pydantic import BaseModel, Field, field_validator

from app.domain.enums import QuestionType, SurveyOrReporting


class Option(BaseModel):
    """One option within a question (a–e in the output CSV)."""

    label: str
    score: float | None = None
    is_correct: bool | None = None
    evaluation_logic: str | None = None
    # anchor ref during extraction (e.g. "Q5"); resolved to UUID later
    follow_up_question_ref: str | None = None
    # filled by uuid_resolver after all questions are parsed
    follow_up_question_uuid: str | None = None

    @field_validator("label")
    @classmethod
    def label_not_empty(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("option label cannot be empty")
        return v


class Nudge(BaseModel):
    name: str | None = None
    image_link: str | None = None
    text: str


class Segmentation(BaseModel):
    low_value: float
    medium_value: float
    high_value: float
    low_display_name: str
    medium_display_name: str
    high_display_name: str

    @field_validator("high_value")
    @classmethod
    def values_ascending(cls, v: float, info: Any) -> float:
        data = info.data
        low = data.get("low_value", 0)
        mid = data.get("medium_value", 0)
        if not (low <= mid <= v):
            raise ValueError(
                f"segmentation values must be ascending: low({low}) <= mid({mid}) <= high({v})"
            )
        return v


class Question(BaseModel):
    """
    Normalized question record.

    anchor_id:  LLM-friendly short handle ("Q1", "Q2"). Used to resolve
                cross-references before UUIDs are assigned.
    uuid:       Deterministic UUID v5; same anchor+name → same UUID across runs.
    dashboard_components: drives one CSV row per element during fan-out.
    """

    anchor_id: str
    uuid: uuid.UUID
    name: str
    description: str | None = None
    placeholder_text: str | None = None
    question_type: QuestionType = QuestionType.SINGLE_CHOICE
    is_optional: bool = False
    order: int
    logic_mapping: str | None = None
    options: list[Option] = Field(default_factory=list)
    nudge: Nudge | None = None
    segmentation: Segmentation | None = None
    survey_or_reporting: SurveyOrReporting = SurveyOrReporting.SURVEY
    use_case_name: str | None = None
    dashboard_components: list[str] = Field(default_factory=list)

    @field_validator("options")
    @classmethod
    def max_five_options(cls, v: list[Option]) -> list[Option]:
        if len(v) > 5:
            raise ValueError(f"max 5 options supported by CSV schema, got {len(v)}")
        return v

    @property
    def uuid_str(self) -> str:
        return str(self.uuid)


class Assessment(BaseModel):
    """
    Root IR document produced after full extraction + resolution.
    Persisted to DB after AI parsing so downstream stages can replay
    without re-paying LLM tokens.
    """

    form_name: str
    source_doc_id: uuid.UUID
    questions: list[Question] = Field(default_factory=list)
    extraction_confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    warnings: list[str] = Field(default_factory=list)

    def question_by_anchor(self, anchor_id: str) -> Question | None:
        for q in self.questions:
            if q.anchor_id.strip().lower() == anchor_id.strip().lower():
                return q
        return None

    def question_by_uuid(self, q_uuid: str) -> Question | None:
        for q in self.questions:
            if str(q.uuid) == q_uuid:
                return q
        return None
