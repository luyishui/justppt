# JustPPT V1.5 Demo

Run from the repository root:

```bash
python skills/justppt/scripts/run_v1_5_demo.py --project skills/justppt/examples/demo_project_v1_5 --provider mock --clean
```

The mock provider creates deterministic generated image assets for offline eval. The real provider currently fails fast unless `JUSTPPT_IMAGE_API_KEY` is set; a concrete API backend is intentionally left for a provider integration step.

Expected outputs:

- `output/deck_v1_5.pptx`
- `output/review.html`
- `output/qa_report.json`
- `output/retouch_plan.json`
- `asset_registry.json`
- `image_generation_report.json`
- `renders/deck_v1_5_pages/*`
