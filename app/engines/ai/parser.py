"""
AI Parser: orchestrates LLM calls to convert question chunks → AIExtractionResult.

Design:
- One LLM call per chunk (not per question type) to keep prompts focused.
- Per-chunk results are merged into a single AIExtractionResult.
- Runs chunks concurrently under a semaphore to control LLM concurrency.
- System prompt is sent with cache_control=ephemeral on every call,
  so the prompt prefix is cached after the first call (saves ~90% input tokens).
"""
from __future__ import annotations

import asyncio
from pathlib import Path

from app.core.config import settings
from app.core.logging import get_logger
from app.engines.ai.client import get_llm_client
from app.engines.ai.schemas import AIExtractionResult, AIQuestion
from app.engines.segmenter.question_segmenter import QuestionChunk

log = get_logger(__name__)

_PROMPT_DIR = Path(__file__).parent / "prompts"
_SYSTEM_PROMPT = (_PROMPT_DIR / "extract_question.md").read_text(encoding="utf-8")


async def parse_chunks(
    chunks: list[QuestionChunk],
    form_name_hint: str = "Untitled Assessment",
) -> AIExtractionResult:
    """
    Dispatch all chunks to the LLM concurrently and merge results.
    """
    if not chunks:
        return AIExtractionResult(form_name=form_name_hint, questions=[])

    semaphore = asyncio.Semaphore(settings.pipeline_max_concurrent_questions)
    client = get_llm_client()

    async def parse_one(chunk: QuestionChunk) -> AIExtractionResult | None:
        async with semaphore:
            user_prompt = (
                f"Document chunk (anchor hint: {chunk.anchor_hint}):\n\n"
                f"```\n{chunk.text}\n```\n\n"
                f"Form name hint: {form_name_hint}"
            )
            try:
                result = await client.structured(
                    system=_SYSTEM_PROMPT,
                    user=user_prompt,
                    schema=AIExtractionResult,
                )
                log.info(
                    "ai.chunk_parsed",
                    chunk=chunk.anchor_hint,
                    questions=len(result.questions),
                    confidence=result.confidence,
                )
                return result
            except Exception as exc:
                log.error("ai.chunk_failed", chunk=chunk.anchor_hint, error=str(exc))
                return None

    results = await asyncio.gather(*[parse_one(c) for c in chunks])

    # Merge all chunk results into one
    merged_questions: list[AIQuestion] = []
    all_warnings: list[str] = []
    confidences: list[float] = []
    detected_form_name = form_name_hint

    for r in results:
        if r is None:
            all_warnings.append("One chunk failed to parse — output may be incomplete")
            continue
        if r.form_name and r.form_name != "Untitled Assessment":
            detected_form_name = r.form_name
        merged_questions.extend(r.questions)
        all_warnings.extend(r.warnings)
        confidences.append(r.confidence)

    # De-duplicate by anchor_id (same question may appear in overlapping chunks)
    seen_anchors: set[str] = set()
    deduped: list[AIQuestion] = []
    for q in merged_questions:
        if q.anchor_id not in seen_anchors:
            seen_anchors.add(q.anchor_id)
            deduped.append(q)

    # Re-sort by order
    deduped.sort(key=lambda q: q.order)
    # Re-assign order to ensure 1-indexed sequential
    for i, q in enumerate(deduped, start=1):
        q.order = i

    avg_confidence = sum(confidences) / len(confidences) if confidences else 0.5

    return AIExtractionResult(
        form_name=detected_form_name,
        questions=deduped,
        warnings=all_warnings,
        confidence=avg_confidence,
    )
