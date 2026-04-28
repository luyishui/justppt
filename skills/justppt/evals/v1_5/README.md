# JustPPT V1.5 Eval

V1.5 evaluates one bridge question: can real or mock-generated image assets enter the V1 manifest-driven PPTX pipeline while key content remains editable?

## Run Mock Eval

```bash
python skills/justppt/scripts/run_v1_5_demo.py --project skills/justppt/examples/demo_project_v1_5 --provider mock --clean
```

Mock mode is suitable for CI and offline testing. It creates deterministic image files with `source=mock_generated`.

## Run Real Eval

```bash
python skills/justppt/scripts/run_v1_5_demo.py --project skills/justppt/examples/demo_project_v1_5 --provider real --clean
```

Real mode requires `JUSTPPT_IMAGE_API_KEY`. If the key is missing, the script must fail fast and must not fall back to mock.

## Pass Criteria

- `output/deck_v1_5.pptx` exists.
- `asset_registry.json` and `image_generation_report.json` exist.
- Every bitmap layer has a registered image asset.
- Title, body, footer, and page number layers use `native_text`.
- Rendered pages exist under `renders/deck_v1_5_pages/`.
- `output/review.html`, `output/qa_report.json`, and `output/retouch_plan.json` exist.
- QA has no hard failures.

## Hard Fail

- Missing PPTX, asset registry, image generation report, rendered page, or review output.
- Any required image asset file is missing.
- Any title/body layer is routed to image instead of native text.
- Any bbox is outside canvas.
- Real mode uses fallback or silently produces mock assets.

## V2 Handoff

V2 owns matte/alpha processing, multi-provider routing, local retouch execution, strict template inheritance, native chart generation, and complex review interactions.
