"""
Two-pass UUID resolver.

Pass 1 (assign): generate deterministic UUIDs for every question.
Pass 2 (resolve): replace follow_up_question_ref anchor strings with actual UUIDs.

The two-pass approach solves the chicken-and-egg problem: Q3 may reference Q5,
but Q5 hasn't been assigned a UUID yet when Q3 is being processed.
"""
from __future__ import annotations

import uuid

from app.core.ids import deterministic_question_uuid
from app.core.logging import get_logger
from app.domain.enums import QuestionType
from app.domain.ir import Assessment, Option, Question
from app.engines.ai.schemas import AIExtractionResult, AIOption, AIQuestion

log = get_logger(__name__)

_TYPE_MAP: dict[str, QuestionType] = {t.value: t for t in QuestionType}


def ai_result_to_assessment(
    ai_result: AIExtractionResult,
    source_doc_id: uuid.UUID,
) -> Assessment:
    """
    Convert AIExtractionResult → Assessment IR, assigning deterministic UUIDs
    and resolving cross-references in a second pass.
    """
    questions: list[Question] = []

    for aq in ai_result.questions:
        q_uuid = deterministic_question_uuid(source_doc_id, aq.anchor_id, aq.name)
        q_type = _TYPE_MAP.get(aq.question_type.lower(), QuestionType.SINGLE_CHOICE)

        options = [
            Option(
                label=opt.label,
                score=opt.score,
                is_correct=opt.is_correct,
                evaluation_logic=opt.evaluation_logic,
                follow_up_question_ref=opt.follow_up_ref,
            )
            for opt in aq.options
        ]

        from app.domain.ir import Nudge, Segmentation
        nudge = None
        if aq.nudge:
            nudge = Nudge(
                name=aq.nudge.name,
                image_link=aq.nudge.image_link,
                text=aq.nudge.text,
            )

        segmentation = None
        if aq.segmentation:
            try:
                segmentation = Segmentation(
                    low_value=aq.segmentation.low_value,
                    medium_value=aq.segmentation.medium_value,
                    high_value=aq.segmentation.high_value,
                    low_display_name=aq.segmentation.low_display_name,
                    medium_display_name=aq.segmentation.medium_display_name,
                    high_display_name=aq.segmentation.high_display_name,
                )
            except Exception as exc:
                log.warning("heuristics.segmentation_invalid", question=aq.anchor_id, error=str(exc))

        questions.append(Question(
            anchor_id=aq.anchor_id,
            uuid=q_uuid,
            name=aq.name,
            description=aq.description,
            placeholder_text=aq.placeholder_text,
            question_type=q_type,
            is_optional=aq.is_optional,
            order=aq.order,
            logic_mapping=aq.logic_mapping,
            options=options,
            nudge=nudge,
            segmentation=segmentation,
            survey_or_reporting=aq.survey_or_reporting,  # type: ignore[arg-type]
            use_case_name=aq.use_case_name,
            dashboard_components=aq.dashboard_components,
        ))

    assessment = Assessment(
        form_name=ai_result.form_name,
        source_doc_id=source_doc_id,
        questions=questions,
        extraction_confidence=ai_result.confidence,
        warnings=list(ai_result.warnings),
    )

    _resolve_follow_up_uuids(assessment)
    return assessment


def _resolve_follow_up_uuids(assessment: Assessment) -> None:
    """Replace follow_up_question_ref anchors with actual UUIDs in-place."""
    anchor_to_uuid: dict[str, str] = {
        q.anchor_id.strip().lower(): str(q.uuid)
        for q in assessment.questions
    }

    for q in assessment.questions:
        for opt in q.options:
            if opt.follow_up_question_ref:
                ref = opt.follow_up_question_ref.strip().lower()
                resolved = anchor_to_uuid.get(ref)
                if resolved:
                    opt.follow_up_question_uuid = resolved
                    opt.follow_up_question_ref = None
                else:
                    assessment.warnings.append(
                        f"Unresolved follow_up ref '{opt.follow_up_question_ref}' "
                        f"in question '{q.anchor_id}'"
                    )
                    opt.follow_up_question_uuid = None
