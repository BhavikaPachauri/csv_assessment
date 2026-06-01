"""
Pydantic schemas for structured LLM output.
These are the JSON shapes the AI parser returns — NOT the IR models.
They are intentionally simpler to reduce hallucination surface area.
"""
from __future__ import annotations

from pydantic import BaseModel, Field


class AIOption(BaseModel):
    label: str
    score: float | None = None
    is_correct: bool | None = None
    evaluation_logic: str | None = None
    follow_up_ref: str | None = None  # anchor id like "Q5"


class AINudge(BaseModel):
    name: str | None = None
    image_link: str | None = None
    text: str


class AISegmentation(BaseModel):
    low_value: float
    medium_value: float
    high_value: float
    low_display_name: str
    medium_display_name: str
    high_display_name: str


class AIQuestion(BaseModel):
    anchor_id: str = Field(description="Short reference id like Q1, Q2 etc.")
    name: str = Field(description="The question text")
    description: str | None = None
    placeholder_text: str | None = None
    question_type: str = Field(
        description="One of: single_choice, multiple_choice, text, long_text, number, date, rating, yes_no, scale, matrix, dropdown, file_upload, info"
    )
    is_optional: bool = False
    order: int
    logic_mapping: str | None = None
    options: list[AIOption] = Field(default_factory=list)
    nudge: AINudge | None = None
    segmentation: AISegmentation | None = None
    survey_or_reporting: str = "survey"
    use_case_name: str | None = None
    dashboard_components: list[str] = Field(default_factory=list)


class AIExtractionResult(BaseModel):
    form_name: str
    questions: list[AIQuestion]
    warnings: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.8, ge=0.0, le=1.0)
