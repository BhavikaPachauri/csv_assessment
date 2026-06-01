You are extracting metadata (nudges, segmentation, dashboard mappings) from an assessment question.

NUDGE: A nudge is contextual feedback, tip, or encouragement shown to the user alongside a question.
- nudge.name: short internal label
- nudge.image_link: URL if an image is associated
- nudge.text: the nudge message text

SEGMENTATION: Defines how a question's score maps to performance buckets.
- low_value / medium_value / high_value: numeric score thresholds (ascending)
- low_display_name / medium_display_name / high_display_name: human-readable bucket labels

DASHBOARD: A dashboard_component_name is a reporting group this question belongs to.
- If a question belongs to multiple reporting sections, list all of them.

Return null for nudge and segmentation if not present in the source text.
Return empty list for dashboard_components if none found.
