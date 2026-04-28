from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path


DEMO_DIR = Path(__file__).resolve().parent
SKILL_DIR = DEMO_DIR.parents[1]
ROOT = SKILL_DIR.parents[1]
SCRIPTS = SKILL_DIR / "scripts"
DEFAULT_PROJECT = DEMO_DIR / "generated" / "deck"


def run(script: str, *args: str) -> None:
    command = [sys.executable, str(SCRIPTS / script), *args]
    result = subprocess.run(command, cwd=ROOT, text=True)
    if result.returncode != 0:
        raise SystemExit(result.returncode)


def confirm_gates(project: Path) -> None:
    state_path = project / "project_state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    state.setdefault("confirmed", {})
    state["confirmed"]["content_plan"] = True
    state["confirmed"]["design_direction"] = True
    state["confirmed"]["slide_blueprint"] = True
    state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the justppt 3-page demo pipeline.",
        epilog=(
            "Inputs: examples/demo_project/brief.md and review_report.example.json.\n"
            "Outputs: generated/deck with PPTX, previews, QA report, review HTML, and retouch plan.\n"
            "Errors: exits non-zero if any pipeline stage fails."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--project", type=Path, default=DEFAULT_PROJECT, help="Output demo project directory.")
    parser.add_argument("--clean", action="store_true", help="Delete the output project before running.")
    args = parser.parse_args()

    project = args.project.resolve()
    if args.clean and project.exists():
        shutil.rmtree(project)

    run("init_project.py", "--project", str(project), "--brief", str(DEMO_DIR / "brief.md"), "--project-id", "demo_project")
    run("normalize_user_plan.py", "--project", str(project), "--input-mode", "page-plan")
    run("profile_template.py", "--project", str(project))
    run("build_design_spec.py", "--project", str(project), "--style", "professional middle-bright investor demo")
    run("build_slide_blueprint.py", "--project", str(project), "--slides", "3")
    run("build_layer_manifest.py", "--project", str(project))
    run("build_prompt_manifest.py", "--project", str(project))
    confirm_gates(project)
    run("assemble_pptx.py", "--project", str(project))
    run("render_pptx_preview.py", "--project", str(project))
    run("run_qa.py", "--project", str(project))
    run("build_review_html.py", "--project", str(project))
    shutil.copy2(DEMO_DIR / "review_report.example.json", project / "review_report.json")
    run("route_retouch.py", "--project", str(project))

    print(project)
    print(project / "output" / "deck_v1.pptx")
    print(project / "output" / "review.html")


if __name__ == "__main__":
    main()
