from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path


SKILL_DIR = Path(__file__).resolve().parents[1]
ROOT = SKILL_DIR.parents[1]
SCRIPTS = SKILL_DIR / "scripts"
DEFAULT_PROJECT = SKILL_DIR / "examples" / "demo_project_v1_5"


def run(script: str, *args: str) -> None:
    command = [sys.executable, str(SCRIPTS / script), *args]
    result = subprocess.run(command, cwd=ROOT, text=True)
    if result.returncode != 0:
        raise SystemExit(result.returncode)


def clean_project(project: Path) -> None:
    for name in [
        "assets",
        "output",
        "renders",
        "manifests",
        "prompts",
        "project_state.json",
        "user_plan_normalized.json",
        "content_report.md",
        "design_spec.md",
        "slide_blueprint.md",
        "template_profile.json",
        "layer_manifest.json",
        "asset_registry.json",
        "image_generation_report.json",
        "render_report.json",
        "qa_report.json",
        "review.html",
        "review_report.json",
        "retouch_plan.json",
    ]:
        target = project / name
        if not target.exists():
            continue
        resolved = target.resolve()
        if project.resolve() not in resolved.parents and resolved != project.resolve():
            raise SystemExit(f"Refusing to clean outside project: {resolved}")
        if target.is_dir():
            shutil.rmtree(target)
        else:
            target.unlink()


def mark_v1_5_and_confirm(project: Path) -> None:
    state_path = project / "project_state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    state["version"] = "v1.5"
    state.setdefault("confirmed", {})
    state["confirmed"]["content_plan"] = True
    state["confirmed"]["design_direction"] = True
    state["confirmed"]["slide_blueprint"] = True
    state.setdefault("artifacts", {})
    state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the JustPPT V1.5 image-enabled demo pipeline.",
        epilog=(
            "Inputs: project/inputs/brief.md and project/inputs/demo_feedback.md.\n"
            "Outputs: output/deck_v1_5.pptx, rendered pages, QA report, review HTML, asset_registry.json, and retouch_plan.json.\n"
            "Errors: --provider real requires JUSTPPT_IMAGE_API_KEY and does not fall back to mock."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--project", type=Path, default=DEFAULT_PROJECT)
    parser.add_argument("--provider", choices=["mock", "real"], default="mock")
    parser.add_argument("--clean", action="store_true", help="Remove generated artifacts but keep inputs.")
    args = parser.parse_args()

    project = args.project.resolve()
    brief = project / "inputs" / "brief.md"
    feedback = project / "inputs" / "demo_feedback.md"
    if not brief.exists():
        raise SystemExit(f"Missing demo brief: {brief}")
    if not feedback.exists():
        raise SystemExit(f"Missing demo feedback: {feedback}")
    if args.clean:
        clean_project(project)

    run("init_project.py", "--project", str(project), "--brief", str(brief), "--project-id", "demo_project_v1_5")
    mark_v1_5_and_confirm(project)
    run("normalize_user_plan.py", "--project", str(project), "--input-mode", "page-plan")
    run("profile_template.py", "--project", str(project))
    run("build_design_spec.py", "--project", str(project), "--style", "premium image-enabled business deck")
    run("build_slide_blueprint.py", "--project", str(project), "--slides", "5")
    run("build_layer_manifest.py", "--project", str(project))
    run("build_prompt_manifest.py", "--project", str(project), "--version", "v1.5")
    run("generate_images.py", "--project", str(project), "--provider", args.provider)
    run("build_asset_registry.py", "--project", str(project))
    run("assemble_pptx.py", "--project", str(project), "--output", "output/deck_v1_5.pptx")
    run("render_pptx_preview.py", "--project", str(project), "--deck", "output/deck_v1_5.pptx")
    run("run_qa.py", "--project", str(project))
    run("build_review_html.py", "--project", str(project))
    shutil.copy2(feedback, project / "review_report.json")
    run("route_retouch.py", "--project", str(project))

    print(project)
    print(project / "output" / "deck_v1_5.pptx")
    print(project / "output" / "review.html")
    print(project / "output" / "qa_report.json")
    print(project / "output" / "retouch_plan.json")


if __name__ == "__main__":
    main()
