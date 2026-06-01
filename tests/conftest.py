import asyncio
import uuid

import pytest
import pytest_asyncio

from app.core.config import settings
from app.domain.enums import QuestionType, SurveyOrReporting
from app.domain.ir import Assessment, Option, Question, Nudge, Segmentation


@pytest.fixture(scope="session")
def event_loop_policy():
    return asyncio.DefaultEventLoopPolicy()


@pytest.fixture
def sample_assessment() -> Assessment:
    """Minimal valid Assessment IR for unit tests."""
    doc_id = uuid.uuid4()
    return Assessment(
        form_name="Test Assessment",
        source_doc_id=doc_id,
        questions=[
            Question(
                anchor_id="Q1",
                uuid=uuid.uuid5(uuid.UUID("a1b2c3d4-e5f6-7890-abcd-ef1234567890"), f"{doc_id}::q1::how are you feeling"),
                name="How are you feeling today?",
                question_type=QuestionType.SINGLE_CHOICE,
                order=1,
                is_optional=False,
                survey_or_reporting=SurveyOrReporting.SURVEY,
                dashboard_components=["Wellbeing"],
                options=[
                    Option(label="Great", score=5.0, is_correct=None),
                    Option(label="Good", score=4.0),
                    Option(label="Okay", score=3.0),
                    Option(label="Not great", score=2.0),
                    Option(label="Bad", score=1.0),
                ],
            ),
            Question(
                anchor_id="Q2",
                uuid=uuid.uuid5(uuid.UUID("a1b2c3d4-e5f6-7890-abcd-ef1234567890"), f"{doc_id}::q2::what is your name"),
                name="What is your name?",
                question_type=QuestionType.TEXT,
                order=2,
                is_optional=True,
                survey_or_reporting=SurveyOrReporting.SURVEY,
                dashboard_components=["Profile"],
            ),
        ],
    )


@pytest.fixture
def sample_docx_bytes() -> bytes:
    """Generate a minimal DOCX in-memory for extractor tests."""
    from docx import Document
    import io
    doc = Document()
    doc.add_heading("Employee Wellness Survey", level=1)
    doc.add_paragraph("Q1. How are you feeling today?")
    doc.add_paragraph("A. Great")
    doc.add_paragraph("B. Good")
    doc.add_paragraph("C. Okay")
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
