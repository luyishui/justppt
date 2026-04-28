# V1.5 Workflow

V1.5 is a real image-enabled V1. It validates whether generated image assets can enter the manifest-driven PPTX assembly path while titles, body text, footers, and page numbers remain native PPT text.

## What V1.5 Adds

- `image_prompt_manifest.json` with structured image tasks.
- `generate_images.py` with `mock` and `real` provider modes.
- `asset_registry.json` linking bitmap layers to image assets.
- `image_generation_report.json` with provider, source, and fallback status.
- `output/deck_v1_5.pptx`.
- `renders/deck_v1_5_pages/*` and `render_report.json`.
- QA checks for image assets, asset refs, rendered pages, and no fallback in real mode.

## Provider Modes

- `mock`: deterministic generated images for offline eval and CI; source is `mock_generated`.
- `real`: reserved for a configured image backend; fail fast when `JUSTPPT_IMAGE_API_KEY` is missing and never silently falls back to mock.

## V1.5 Boundaries

Do not implement V2 capabilities in V1.5:

- complex transparent PNG or alpha matte pipeline;
- multi-provider routing and cost optimization;
- full template master inheritance;
- local retouch execution;
- complex interactive review UI;
- native chart generation.

## Acceptance

V1.5 passes when the mock demo runs end to end, image assets are registered, `deck_v1_5.pptx` is generated, key text roles are native text, QA has no hard failures, review shows rendered pages and assets, and retouch routes distinguish text edits from image regeneration.
