You are extracting answer options from a single assessment question chunk.

Your task: given the question text and its surrounding context, extract all answer options.

RULES:
1. label: the exact option text as written in the document.
2. score: numeric score if a scoring rubric is mentioned (e.g. "1 point", "score: 3"). Null if not specified.
3. is_correct: true if this option is marked as the correct answer. Null if not applicable (survey questions).
4. evaluation_logic: any conditional logic tied to this option (e.g. "flag for follow-up if selected").
5. follow_up_ref: anchor id of the follow-up question if branching logic is present (e.g. "Q5").
6. Return options in document order.
7. Max 5 options. If more exist, keep first 5 and note in warnings.
8. If no options are present (open text question), return an empty list.
