# AGENTS

Guidance for agents working inside `skills/justppt`:

- Keep `SKILL.md` short and procedural; move detailed contracts into `references/`.
- Preserve the V1 contract: editable text uses native PPT text, simple structure uses native shapes, and visual atmosphere uses bitmap layers.
- Do not bypass confirmation gates in `project_state.json` unless the user explicitly approved that checkpoint.
- Prefer adding compatibility wrappers over renaming implemented scripts when existing tests or users may rely on old entry points.
- Run the Python pipeline test and the demo runner after script or template changes.
- For V1.5, use `--provider mock` for offline validation and require real provider configuration to fail fast.
