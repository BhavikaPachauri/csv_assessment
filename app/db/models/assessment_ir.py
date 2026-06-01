from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class AssessmentIR(Base):
    """
    Persisted IR snapshot after the AI parsing stage.
    Allows replaying mapper/validator/flattener without re-calling the LLM.
    """

    __tablename__ = "assessment_ir"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_id: Mapped[int] = mapped_column(Integer, ForeignKey("jobs.id"), nullable=False, unique=True, index=True)
    ir_json: Mapped[str] = mapped_column(Text, nullable=False)
    ir_version: Mapped[str] = mapped_column(String(10), nullable=False, default="1")
    question_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    extraction_confidence: Mapped[float | None] = mapped_column(nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
