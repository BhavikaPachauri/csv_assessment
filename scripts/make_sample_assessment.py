"""
Generates tests/fixtures/sample_full_assessment.docx

Run once:  python scripts/make_sample_assessment.py
"""
from pathlib import Path
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH


def add_heading(doc, text, level=1):
    p = doc.add_heading(text, level=level)
    return p


def add_question(doc, q_num, question_text, options, note=None, branching=None, scores=None):
    """Add a numbered question with options."""
    # Question
    p = doc.add_paragraph()
    run = p.add_run(f"Q{q_num}. {question_text}")
    run.bold = True
    run.font.size = Pt(11)

    # Options (a, b, c, ...)
    letters = ["a", "b", "c", "d", "e"]
    for i, opt in enumerate(options):
        score_note = f"  [score: {scores[i]}]" if scores and i < len(scores) else ""
        p = doc.add_paragraph(f"  ({letters[i]}) {opt}{score_note}", style="List Bullet")

    # Branching logic note
    if branching:
        p = doc.add_paragraph()
        run = p.add_run(f"  >> {branching}")
        run.italic = True
        run.font.color.rgb = RGBColor(0x60, 0x60, 0x60)

    # Optional note / nudge hint
    if note:
        p = doc.add_paragraph()
        run = p.add_run(f"  Note: {note}")
        run.font.color.rgb = RGBColor(0x40, 0x80, 0x40)
        run.font.size = Pt(9)


def build():
    doc = Document()

    # Title
    t = doc.add_heading("Employee Engagement & Growth Assessment", 0)
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_paragraph(
        "This assessment helps identify engagement levels, growth opportunities, "
        "and areas needing support. Responses feed into your personal dashboard."
    )
    doc.add_paragraph()

    # ── Section 1: Work Engagement ──────────────────────────────────────────
    add_heading(doc, "Section 1: Work Engagement", 1)

    add_question(
        doc, 1,
        "How motivated do you feel about your work on most days?",
        [
            "Highly motivated — I look forward to work every day",
            "Mostly motivated — good days outweigh bad ones",
            "Neutral — it's a job, nothing more",
            "Rarely motivated — I struggle to find meaning",
            "Not motivated at all — I'm actively disengaged",
        ],
        scores=[10, 7, 5, 2, 0],
        note="Segmentation: 8-10 = High, 4-7 = Medium, 0-3 = Low",
    )

    add_question(
        doc, 2,
        "How clearly do you understand how your work contributes to company goals?",
        [
            "Very clearly — I can explain the link directly",
            "Mostly clear — I have a general sense",
            "Somewhat unclear — I only see parts of the picture",
            "Very unclear — nobody has explained it to me",
        ],
        scores=[10, 7, 3, 0],
        branching="If (c) or (d) — go to Q3 for follow-up",
    )

    add_question(
        doc, 3,
        "What is the main reason your role's impact on company goals is unclear? "
        "(Follow-up for Q2 options c/d)",
        [
            "My manager has never explained it",
            "Company goals change too frequently",
            "My tasks feel too routine to be strategic",
            "I haven't had time to think about it",
        ],
        note="This question only appears if Q2 answer is (c) or (d)",
    )

    doc.add_paragraph()

    # ── Section 2: Manager Relationship ──────────────────────────────────────
    add_heading(doc, "Section 2: Manager Relationship", 1)

    add_question(
        doc, 4,
        "How often does your manager give you actionable feedback?",
        [
            "Weekly or more",
            "Once or twice a month",
            "Occasionally (every few months)",
            "Rarely or never",
        ],
        scores=[10, 7, 3, 0],
        note="Nudge (score 0-3): 'Schedule a 1-on-1 with your manager this week'",
    )

    add_question(
        doc, 5,
        "Do you feel psychologically safe raising concerns with your manager?",
        [
            "Yes, always — my manager welcomes honest input",
            "Mostly yes — minor hesitation on sensitive topics",
            "Sometimes — depends on my manager's mood",
            "No — I fear negative consequences",
        ],
        scores=[10, 7, 4, 0],
        branching="If (c) or (d) — go to Q6",
    )

    add_question(
        doc, 6,
        "What makes it difficult to speak up with your manager? "
        "(Follow-up for Q5 options c/d)",
        [
            "Past experiences of being dismissed or ignored",
            "Worry about career consequences",
            "Cultural / team norms discourage pushback",
            "I don't know my manager well enough yet",
        ],
        note="Follow-up to Q5. Used for manager coaching insights.",
    )

    doc.add_paragraph()

    # ── Section 3: Growth & Learning ─────────────────────────────────────────
    add_heading(doc, "Section 3: Growth & Learning", 1)

    add_question(
        doc, 7,
        "How satisfied are you with the learning and development opportunities available?",
        [
            "Very satisfied — I have everything I need to grow",
            "Satisfied — good options, minor gaps",
            "Neutral — some options but nothing tailored to me",
            "Dissatisfied — very few opportunities",
            "Very dissatisfied — no support for my growth",
        ],
        scores=[10, 8, 5, 2, 0],
        note=(
            "Segmentation: High 8-10 = 'Growth Champion', "
            "Medium 4-7 = 'Developing', Low 0-3 = 'Needs Support'"
        ),
    )

    add_question(
        doc, 8,
        "In the past 6 months, have you had a formal career development conversation?",
        [
            "Yes, more than once",
            "Yes, once",
            "No, but I expect one soon",
            "No, and none is planned",
        ],
        scores=[10, 7, 4, 0],
        branching="If (c) or (d) — go to Q9",
    )

    add_question(
        doc, 9,
        "Why hasn't a career development conversation happened? "
        "(Follow-up for Q8 options c/d)",
        [
            "My manager is too busy",
            "I didn't know it was an option",
            "I'm new and it feels too early",
            "I'm not interested in changing my role right now",
        ],
        note="Used to surface manager workload and awareness gaps.",
    )

    doc.add_paragraph()

    # ── Section 4: Wellbeing ──────────────────────────────────────────────────
    add_heading(doc, "Section 4: Wellbeing & Burnout Risk", 1)

    add_question(
        doc, 10,
        "How often do you feel emotionally exhausted at the end of the work day?",
        [
            "Rarely or never",
            "Once or twice a week",
            "Most days",
            "Every day",
        ],
        scores=[10, 6, 2, 0],
        note=(
            "Nudge (score 0-3): 'Your burnout risk is high. "
            "Consider speaking to HR or taking a recovery day.'"
        ),
    )

    add_question(
        doc, 11,
        "How well does your workload match your capacity on a typical week?",
        [
            "Well matched — I finish tasks without feeling overloaded",
            "Slightly overloaded — manageable with effort",
            "Significantly overloaded — I regularly miss deadlines or work late",
            "Severely overloaded — it is unsustainable",
        ],
        scores=[10, 7, 2, 0],
        branching="If (c) or (d) — go to Q12",
    )

    add_question(
        doc, 12,
        "What best describes the main driver of your overload? "
        "(Follow-up for Q11 options c/d)",
        [
            "Too many tasks assigned simultaneously",
            "Unclear priorities — I don't know what to drop",
            "Meetings consume productive time",
            "I take on too much myself",
        ],
        note="Informs workload redistribution and prioritisation coaching.",
    )

    doc.add_paragraph()

    # ── Section 5: Inclusion ──────────────────────────────────────────────────
    add_heading(doc, "Section 5: Inclusion & Belonging", 1)

    add_question(
        doc, 13,
        "How strongly do you feel a sense of belonging at this organisation?",
        [
            "Very strong — I feel valued and included",
            "Moderate — I fit in but something is missing",
            "Weak — I often feel like an outsider",
            "None — I feel excluded or unseen",
        ],
        scores=[10, 6, 2, 0],
        note="Segmentation used for D&I dashboard component.",
    )

    add_question(
        doc, 14,
        "Overall, how likely are you to recommend this organisation as a great place to work "
        "(0 = not at all likely, 10 = extremely likely)?",
        [
            "9-10 — Promoter",
            "7-8  — Passive",
            "5-6  — Neutral",
            "0-4  — Detractor",
        ],
        scores=[10, 7, 4, 0],
        note="eNPS proxy question. High = 8-10, Medium = 5-7, Low = 0-4.",
    )

    doc.add_paragraph()
    doc.add_paragraph(
        "-- End of Assessment --  "
        "Thank you for completing this survey. Your answers are confidential."
    )

    out = Path("tests/fixtures/sample_full_assessment.docx")
    out.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out))
    print(f"Saved: {out.resolve()}")
    print(f"  Questions : 14 (including 4 conditional follow-ups)")
    print(f"  Sections  : 5")
    print(f"  Branching : Q2->Q3, Q5->Q6, Q8->Q9, Q11->Q12")


if __name__ == "__main__":
    build()
