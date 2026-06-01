"""
Repairs common LLM omissions in option data:

1. Likert scale auto-scoring: if all scores are null but options look like
   a Likert scale (Strongly Agree → Strongly Disagree), assign 5→1.
2. Missing is_correct on MCQ: if there's exactly one option with score > others,
   infer is_correct=True for it.
3. Truncate labels that are too long (>500 chars) — typically OCR noise.
"""
from __future__ import annotations

import re

from app.core.logging import get_logger
from app.domain.ir import Assessment, Question

log = get_logger(__name__)

_LIKERT_PATTERNS = [
    ["strongly agree", "agree", "neutral", "disagree", "strongly disagree"],
    ["always", "often", "sometimes", "rarely", "never"],
    ["excellent", "good", "fair", "poor", "very poor"],
    ["very satisfied", "satisfied", "neutral", "dissatisfied", "very dissatisfied"],
    ["strongly agree", "agree", "disagree", "strongly disagree"],
    ["always", "usually", "sometimes", "never"],
]

_MAX_LABEL_LEN = 500


def repair(assessment: Assessment) -> Assessment:
    for q in assessment.questions:
        _repair_question(q, assessment)
    return assessment


def _repair_question(q: Question, assessment: Assessment) -> None:
    if not q.options:
        return

    # Truncate noisy labels
    for opt in q.options:
        if len(opt.label) > _MAX_LABEL_LEN:
            opt.label = opt.label[:_MAX_LABEL_LEN].rstrip() + "…"
            assessment.warnings.append(f"Truncated long option label in '{q.anchor_id}'")

    # Auto-score Likert scales
    if all(opt.score is None for opt in q.options):
        labels_lower = [opt.label.strip().lower() for opt in q.options]
        for pattern in _LIKERT_PATTERNS:
            if len(pattern) == len(labels_lower) and all(
                _fuzzy_match(a, b) for a, b in zip(labels_lower, pattern)
            ):
                n = len(q.options)
                for i, opt in enumerate(q.options):
                    opt.score = float(n - i)
                log.info("heuristics.likert_auto_scored", question=q.anchor_id)
                break

    # Infer is_correct from max score if all is_correct are null
    if all(opt.is_correct is None for opt in q.options):
        scores = [opt.score for opt in q.options if opt.score is not None]
        if scores:
            max_score = max(scores)
            correct_count = sum(1 for opt in q.options if opt.score == max_score)
            # Only infer if exactly one answer has max score (clear MCQ pattern)
            if correct_count == 1:
                for opt in q.options:
                    if opt.score == max_score:
                        opt.is_correct = True
                        break


def _fuzzy_match(a: str, b: str) -> bool:
    a_clean = re.sub(r"[^a-z\s]", "", a).strip()
    b_clean = re.sub(r"[^a-z\s]", "", b).strip()
    return a_clean == b_clean or a_clean in b_clean or b_clean in a_clean
