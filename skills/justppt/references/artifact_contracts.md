# Artifact Contracts

All project artifacts live in one deck project folder.

- `project_state.json`: state source of truth, inputs, confirmations, artifact paths, version.
- `content_report.md`: content basis for topic or rough outline inputs.
- `user_plan_normalized.json`: normalized user-provided outline or page plan.
- `design_spec.md`: confirmed deck design direction and constraints.
- `slide_blueprint.md`: page-by-page message, content, visual intent, and editability plan.
- `template_profile.json`: basic template profile and inheritance level.
- `layer_manifest.json`: executable layer contract for every slide.
- `qa_report.json`: checks, warnings, failures, and status.
- `review.html`: static review surface.
- `retouch_plan.json`: structured retouch routing.

Scripts should update `project_state.json` after writing their primary artifact.
