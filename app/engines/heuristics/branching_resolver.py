"""
Post-LLM branching resolver.

Catches "If [option], go to Q5" patterns that the LLM may have missed
by running a regex pass over each question's original text chunk.

This is a best-effort repair — it does not replace the LLM extraction
but catches the most common natural-language branching expressions.
"""
from __future__ import annotations

import re

from app.core.logging import get_logger
from app.domain.ir import Assessment

log = get_logger(__name__)

_BRANCH_PATTERNS = [
    re.compile(r"if\s+(?:yes|no|true|false|correct),?\s+(?:go|skip|proceed)\s+to\s+(Q?\d+)", re.I),
    re.compile(r"(?:go|skip|proceed)\s+to\s+(Q?\d+)\s+if", re.I),
    re.compile(r"→\s*(Q\d+)", re.I),
    re.compile(r"see\s+(Q\d+)\s+below", re.I),
    re.compile(r"next\s+question[:\s]+(Q?\d+)", re.I),
]


def resolve_branching_from_text(assessment: Assessment, chunk_texts: dict[str, str]) -> None:
    """
    chunk_texts: {anchor_id → raw chunk text} for regex scanning.
    Fills follow_up_question_uuid on options that are still missing it.
    """
    anchor_to_uuid = {q.anchor_id.strip().lower(): str(q.uuid) for q in assessment.questions}

    for q in assessment.questions:
        chunk = chunk_texts.get(q.anchor_id, "")
        if not chunk:
            continue

        for pattern in _BRANCH_PATTERNS:
            for match in pattern.finditer(chunk):
                ref = match.group(1).upper()
                if not ref.startswith("Q"):
                    ref = "Q" + ref
                resolved_uuid = anchor_to_uuid.get(ref.lower())
                if resolved_uuid:
                    # Apply to first option that doesn't already have a follow-up
                    for opt in q.options:
                        if opt.follow_up_question_uuid is None:
                            opt.follow_up_question_uuid = resolved_uuid
                            log.info(
                                "heuristics.branching_resolved",
                                question=q.anchor_id,
                                ref=ref,
                            )
                            break
