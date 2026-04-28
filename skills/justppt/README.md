# justppt

`justppt` is a Codex skill for creating visually rich, partially editable PowerPoint decks.

The working skill lives at `skills/justppt`. It uses a conversation-first workflow: normalize the user's brief, confirm the plan, profile any template, create design and slide artifacts, build a layer manifest, assemble the PPTX, run QA, and route review feedback.

Core contract:

- Regular presentation text stays editable as native PPT text.
- Backgrounds and hero visuals may be bitmap layers.
- Simple layout elements stay editable as native PPT shapes.
- Full assembly is blocked until content, design, and slide blueprint confirmations are recorded.

Run the pipeline scripts from the repository root, for example:

```bash
python skills/justppt/scripts/init_project.py --project path/to/project --brief path/to/brief.md
python skills/justppt/scripts/normalize_user_plan.py --project path/to/project --input-mode topic
python skills/justppt/scripts/profile_template.py --project path/to/project
python skills/justppt/scripts/build_slide_blueprint.py --project path/to/project --slides 8
python skills/justppt/scripts/build_layer_manifest.py --project path/to/project
python skills/justppt/scripts/build_prompt_manifest.py --project path/to/project
python skills/justppt/scripts/assemble_pptx.py --project path/to/project
python skills/justppt/scripts/render_pptx_preview.py --project path/to/project
python skills/justppt/scripts/run_qa.py --project path/to/project
python skills/justppt/scripts/build_review_html.py --project path/to/project
python skills/justppt/scripts/route_retouch.py --project path/to/project
```

Demo:

```bash
python skills/justppt/examples/demo_project/run_demo.py
```

V1.5 image-enabled demo:

```bash
python skills/justppt/scripts/run_v1_5_demo.py --project skills/justppt/examples/demo_project_v1_5 --provider mock --clean
```
