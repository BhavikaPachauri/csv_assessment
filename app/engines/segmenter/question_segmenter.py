"""
Splits raw extraction output into per-question candidate chunks.

Strategy (in order of confidence):
1. Regex anchors: Q1, Question 1, 1., 1)
2. Heading blocks from the extractor
3. Blank-line grouping fallback
4. If document is short enough (< FULL_DOC_THRESHOLD chars), send entire text as one chunk

Each chunk is sent to the AI parser independently — this prevents cross-question
confusion and enables per-chunk retry without re-processing the whole document.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.engines.extractor.base import ExtractionResult

_Q_ANCHOR = re.compile(
    r"""
    (?:^|\n)                         # start of line
    \s*
    (?:
        Q\.?\s*\d+                   # Q1, Q.1, Q 1
        | Question\s+\d+             # Question 1
        | \d{1,3}[.)\-]\s+          # 1. 1) 1-
    )
    """,
    re.VERBOSE | re.IGNORECASE,
)

FULL_DOC_THRESHOLD = 8_000   # chars; below this, send full doc as single chunk
MAX_CHUNK_CHARS = 2_000      # hard cap per chunk to avoid LLM token spill


@dataclass
class QuestionChunk:
    anchor_hint: str            # e.g. "Q3" or "3."
    text: str
    source_pages: list[int] = field(default_factory=list)
    chunk_index: int = 0


def segment(result: ExtractionResult) -> list[QuestionChunk]:
    full_text = result.full_text.strip()

    if not full_text:
        return []

    if len(full_text) < FULL_DOC_THRESHOLD:
        return [QuestionChunk(anchor_hint="full_doc", text=full_text, chunk_index=0)]

    # Try regex segmentation first
    chunks = _regex_segment(full_text)
    if len(chunks) >= 2:
        return chunks

    # Fall back to heading-based segmentation
    chunks = _heading_segment(result)
    if len(chunks) >= 2:
        return chunks

    # Last resort: blank-line grouping
    chunks = _blank_line_segment(full_text)
    if len(chunks) >= 2:
        return chunks

    # Give up and send as one chunk (LLM will enumerate)
    return [QuestionChunk(anchor_hint="full_doc", text=full_text[:MAX_CHUNK_CHARS * 4], chunk_index=0)]


def _regex_segment(text: str) -> list[QuestionChunk]:
    splits = list(_Q_ANCHOR.finditer(text))
    if not splits:
        return []

    chunks: list[QuestionChunk] = []
    for i, match in enumerate(splits):
        start = match.start()
        end = splits[i + 1].start() if i + 1 < len(splits) else len(text)
        chunk_text = text[start:end].strip()
        anchor = match.group(0).strip()
        if chunk_text:
            chunks.append(QuestionChunk(
                anchor_hint=anchor,
                text=chunk_text[:MAX_CHUNK_CHARS],
                chunk_index=i,
            ))
    return chunks


def _heading_segment(result: ExtractionResult) -> list[QuestionChunk]:
    heading_indices = [i for i, b in enumerate(result.blocks) if b.kind == "heading"]
    if not heading_indices:
        return []

    chunks: list[QuestionChunk] = []
    for ci, hi in enumerate(heading_indices):
        next_hi = heading_indices[ci + 1] if ci + 1 < len(heading_indices) else len(result.blocks)
        section_blocks = result.blocks[hi:next_hi]
        section_text = "\n".join(b.text for b in section_blocks if not b.is_empty())
        if section_text.strip():
            pages = list({b.page for b in section_blocks})
            chunks.append(QuestionChunk(
                anchor_hint=result.blocks[hi].text[:40],
                text=section_text[:MAX_CHUNK_CHARS],
                source_pages=pages,
                chunk_index=ci,
            ))
    return chunks


def _blank_line_segment(text: str) -> list[QuestionChunk]:
    paragraphs = re.split(r"\n{2,}", text)
    return [
        QuestionChunk(anchor_hint=f"para_{i}", text=p.strip()[:MAX_CHUNK_CHARS], chunk_index=i)
        for i, p in enumerate(paragraphs)
        if p.strip()
    ]
