from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path

from _justppt_common import TEMPLATE_DIR, copy_input, ensure_project_dirs, load_json, save_state


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Initialize a justppt V1 deck project.",
        epilog=(
            "Inputs: optional brief markdown, PPTX template, and material files.\n"
            "Outputs: project_state.json plus inputs/, prompts/, output/, renders/, manifests/, and assets/ directories.\n"
            "Errors: exits non-zero if an input path cannot be copied."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--project", required=True, type=Path)
    parser.add_argument("--brief", type=Path)
    parser.add_argument("--template", type=Path)
    parser.add_argument("--material", action="append", default=[], type=Path)
    parser.add_argument("--project-id", default="deck_001")
    args = parser.parse_args()

    project = args.project
    project.mkdir(parents=True, exist_ok=True)
    ensure_project_dirs(project)

    state = load_json(TEMPLATE_DIR / "project_state_template.json")
    state["project_id"] = args.project_id
    state["created_at"] = datetime.now(timezone.utc).isoformat()

    if args.brief:
        state["inputs"]["brief"] = "inputs/brief.md"
        copy_input(args.brief, project / "inputs" / "brief.md")
    if args.template:
        suffix = args.template.suffix or ".pptx"
        state["inputs"]["template"] = f"inputs/template{suffix}"
        copy_input(args.template, project / "inputs" / f"template{suffix}")
    for index, material in enumerate(args.material, start=1):
        suffix = material.suffix or ".txt"
        destination = project / "inputs" / f"material_{index:02d}{suffix}"
        copy_input(material, destination)
        state["inputs"]["materials"].append(destination.relative_to(project).as_posix())

    save_state(project, state)
    print(project / "project_state.json")


if __name__ == "__main__":
    main()
