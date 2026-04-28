# V1 / V1.5 Workflow

V1 is a minimal contract-driven deck pipeline.
V1.5 is the image-enabled bridge: it keeps the V1 pipeline and adds generated image assets, asset registry, and image QA. V2 is where complex matte, partial retouch execution, multi-provider routing, and strict template inheritance belong.

## Stages

1. `initialized`: create project folders and `project_state.json`.
2. `content_planned`: create `content_report.md` for a topic/rough outline, or `user_plan_normalized.json` for user-supplied planning.
3. `template_profiled`: create `template_profile.json`; use defaults when no template exists.
4. `design_spec_ready`: create `design_spec.md`.
5. `slide_blueprint_ready`: create `slide_blueprint.md`.
6. `manifest_ready`: create `layer_manifest.json`.
7. `image_prompts_ready`: create prompt manifest and local placeholder image assets.
8. `assembled`: create `output/deck_v1.pptx`.
9. `preview_rendered`: create `output/previews/*.svg` and `output/preview_manifest.json`.
10. `qa_complete`: create `qa_report.json`.
11. `review_ready`: create `review.html`.
12. `retouch_planned`: create `retouch_plan.json`.

## Confirmation Gates

Full assembly requires these flags in `project_state.json`:

- `confirmed.content_plan: true`
- `confirmed.design_direction: true`
- `confirmed.slide_blueprint: true`

Do not set these flags without user approval.

## V1 Defaults

- Planning canvas: `1792 x 1024 px`.
- PPT canvas: `13.333 x 7.5 in`.
- Template inheritance: `guided` unless a template is absent, then `loose`.
- Image generation: prompt manifest plus local placeholder PNG/SVG assets only.

## V1.5 Inserted Stages

V1.5 keeps stages 1-7, then inserts:

1. `images_generated`: run `generate_images.py` using `--provider mock` or configured `--provider real`.
2. `asset_registry_ready`: run `build_asset_registry.py` to write `asset_registry.json` and attach image assets to bitmap layers.
3. `assembled`: create `output/deck_v1_5.pptx`.
4. `preview_rendered`: create `renders/deck_v1_5_pages/*` and `render_report.json`.

V1.5 must not burn title, body, footer, or page number text into images.
