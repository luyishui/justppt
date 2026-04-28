from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from typing import Any


SKILL_DIR = Path(__file__).resolve().parents[1]
TEMPLATE_DIR = SKILL_DIR / "templates"
ASSET_DIR = SKILL_DIR / "assets"

TEXT_ROLES = {"title_text", "body_text", "caption_label", "footer_text", "page_number"}
SHAPE_ROLES = {"container_system", "divider", "flow_box"}


def fail(message: str, code: int = 1) -> None:
    print(message, file=sys.stderr)
    raise SystemExit(code)


def load_json(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        fail(f"Missing required file: {path}")
    except json.JSONDecodeError as exc:
        fail(f"Invalid JSON in {path}: {exc}")


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip() + "\n", encoding="utf-8")


def rel(project: Path, path: Path) -> str:
    return path.relative_to(project).as_posix()


def load_state(project: Path) -> dict[str, Any]:
    return load_json(project / "project_state.json")


def save_state(project: Path, state: dict[str, Any]) -> None:
    state["updated_at"] = datetime.now(timezone.utc).isoformat()
    write_json(project / "project_state.json", state)


def update_state(
    project: Path,
    *,
    status: str,
    stage: str,
    artifact_key: str | None = None,
    artifact_path: Path | None = None,
    next_step: str | None = None,
) -> None:
    state = load_state(project)
    state["status"] = status
    state["current_stage"] = stage
    if artifact_key and artifact_path:
        state.setdefault("artifacts", {})[artifact_key] = rel(project, artifact_path)
    if next_step:
        state["next_step"] = next_step
    save_state(project, state)


def ensure_project_dirs(project: Path) -> None:
    for name in ["inputs", "prompts", "output", "renders", "manifests", "assets"]:
        (project / name).mkdir(parents=True, exist_ok=True)


def project_arg_parser(description: str, *, inputs: str = "", outputs: str = "") -> argparse.ArgumentParser:
    details = []
    if inputs:
        details.append(f"Inputs: {inputs}")
    if outputs:
        details.append(f"Outputs: {outputs}")
    details.append("Errors: exits non-zero with a readable message when required inputs are missing or invalid.")
    parser = argparse.ArgumentParser(
        description=description,
        epilog="\n".join(details),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--project", required=True, type=Path, help="Deck project directory.")
    return parser


def copy_input(source: Path, destination: Path) -> str:
    destination.parent.mkdir(parents=True, exist_ok=True)
    if source.resolve() != destination.resolve():
        shutil.copy2(source, destination)
    return destination.as_posix()


def brief_text(project: Path, state: dict[str, Any] | None = None) -> str:
    state = state or load_state(project)
    brief = state.get("inputs", {}).get("brief")
    if not brief:
        return ""
    return read_text(project / brief)


def infer_title(text: str) -> str:
    for line in text.splitlines():
        clean = line.strip().lstrip("#").strip()
        if clean:
            return clean[:80]
    return "Untitled Deck"


def extract_json_block(markdown: str) -> dict[str, Any]:
    match = re.search(r"```json\s*(\{.*?\})\s*```", markdown, flags=re.DOTALL)
    if not match:
        fail("Could not find a fenced JSON block.")
    try:
        return json.loads(match.group(1))
    except json.JSONDecodeError as exc:
        fail(f"Invalid JSON block: {exc}")


def load_blueprint(project: Path) -> dict[str, Any]:
    return extract_json_block(read_text(project / "slide_blueprint.md"))


def load_manifest(project: Path) -> dict[str, Any]:
    return load_json(project / "layer_manifest.json")


def px_to_inches(bbox: list[float], canvas: dict[str, Any]) -> tuple[float, float, float, float]:
    x, y, w, h = bbox
    return (
        x / canvas["width_px"] * canvas["ppt_width_in"],
        y / canvas["height_px"] * canvas["ppt_height_in"],
        w / canvas["width_px"] * canvas["ppt_width_in"],
        h / canvas["height_px"] * canvas["ppt_height_in"],
    )


def safe_html(text: Any) -> str:
    return escape(str(text), quote=True)
