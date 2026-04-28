---
name: justppt
description: Create visually rich, partially editable PowerPoint decks using a conversation-first, image-native, manifest-driven workflow. Use when creating PPT, slides, decks, presentations, 路演 PPT, 汇报 PPT, or 答辩 PPT that need editable text, template profiling, QA, review, and retouch planning.
---

# justppt

Use this skill to create V1 or V1.5 PowerPoint decks that combine bitmap visual layers with editable PPT text and shapes.

## Rules

- Keep titles, body text, captions, footers, and page numbers as native PPT text.
- Use bitmap layers only for backgrounds, atmosphere, and hero visuals.
- Use native PPT shapes for simple cards, dividers, flow boxes, and containers.
- Profile any supplied template before design and assembly.
- Build `layer_manifest.json` before assembling a PPTX.
- Stop for user confirmation after content/plan, design direction, and slide blueprint.
- In V1, generate prompt manifests and placeholder assets only; do not call image providers.
- In V1.5, generate image assets through `mock` or configured `real` provider mode; keep regular text native.

## Workflow

1. Initialize: `python skills/justppt/scripts/init_project.py --project path/to/project --brief path/to/brief.md`
2. Normalize content or plan: `python skills/justppt/scripts/normalize_user_plan.py --project path/to/project --input-mode topic`
3. Profile template: `python skills/justppt/scripts/profile_template.py --project path/to/project`
4. Create `design_spec.md`; use `build_design_spec.py` if the helper is present.
5. Build blueprint: `python skills/justppt/scripts/build_slide_blueprint.py --project path/to/project --slides 8`
6. Build manifest: `python skills/justppt/scripts/build_layer_manifest.py --project path/to/project`
7. Build prompt manifest: `python skills/justppt/scripts/build_prompt_manifest.py --project path/to/project`
8. Assemble only after confirmations are true in `project_state.json`.
9. Render previews, run QA, build review HTML, then route feedback into `retouch_plan.json`.

For V1.5 image-enabled demos, run:

```bash
python skills/justppt/scripts/run_v1_5_demo.py --project skills/justppt/examples/demo_project_v1_5 --provider mock --clean
```

## Load As Needed

- `references/workflow.md`: stages and confirmation gates.
- `references/v1_5_workflow.md`: image-enabled V1.5 bridge to V2.
- `references/conversation_framework.md`: intake and confirmation behavior.
- `references/layer_manifest_spec.md`, `references/template_profile_spec.md`, `references/matte_policy.md`: manifest, template, and bitmap/native routing rules.
- `references/qa_rules.md`, `references/retouch_router.md`: readiness checks and feedback routing.
