"""Unit tests for question segmenter."""
import pytest

from app.engines.extractor.base import ExtractedBlock, ExtractionResult
from app.engines.segmenter.question_segmenter import segment


def _make_result(text: str) -> ExtractionResult:
    blocks = [
        ExtractedBlock(text=line.strip(), kind="paragraph", page=1)
        for line in text.splitlines()
        if line.strip()
    ]
    return ExtractionResult(blocks=blocks, page_count=1)


def test_regex_segmentation():
    text = """Q1. What is your name?
A. John
B. Jane

Q2. How old are you?
A. Under 18
B. 18-30
C. Over 30"""
    result = _make_result(text)
    chunks = segment(result)
    assert len(chunks) >= 2
    assert "Q1" in chunks[0].anchor_hint or "Q1" in chunks[0].text


def test_short_doc_returns_single_chunk():
    text = "Short doc with one question only."
    result = _make_result(text)
    chunks = segment(result)
    assert len(chunks) == 1
    assert chunks[0].anchor_hint == "full_doc"


def test_empty_doc_returns_no_chunks():
    result = ExtractionResult(blocks=[], page_count=0)
    chunks = segment(result)
    assert chunks == []
