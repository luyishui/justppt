# Retouch Router

Route review feedback by the user's edit intent.

## Routes

- Text changes: `edit_native_text`.
- Layout, card, divider, or flow changes: `adjust_native_shape`.
- Image, background, or atmosphere changes: `regenerate_placeholder_image`.
- Narrative, structure, or design-system changes: `revise_blueprint`.

## Inputs

`route_retouch.py` reads `review_report.json` by default. Each page item should include:

- `page_id` or `slide_id`
- `requested_action`
- `page_comment`

## Output

The script writes both `output/retouch_plan.json` and `retouch_plan.json`.

V1 stops at planning; retouch actions are not applied automatically.
