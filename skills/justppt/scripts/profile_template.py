from __future__ import annotations

import re
import zipfile
from pathlib import Path

from _justppt_common import TEMPLATE_DIR, load_json, load_state, project_arg_parser, update_state, write_json


EMU_PER_INCH = 914400


def profile_pptx(path: Path) -> dict:
    profile = load_json(TEMPLATE_DIR / "template_profile_template.json")
    profile["source"] = path.name
    profile["inheritance_level"] = "guided"
    profile["risk_notes"] = ["V1 extracted basic metadata only; complex master inheritance is not parsed."]
    try:
        with zipfile.ZipFile(path) as deck:
            presentation = deck.read("ppt/presentation.xml").decode("utf-8", errors="ignore")
            size = re.search(r"<p:sldSz[^>]*cx=\"(\d+)\"[^>]*cy=\"(\d+)\"", presentation)
            if size:
                width_in = int(size.group(1)) / EMU_PER_INCH
                height_in = int(size.group(2)) / EMU_PER_INCH
                profile["canvas"]["ppt_width_in"] = round(width_in, 3)
                profile["canvas"]["ppt_height_in"] = round(height_in, 3)
                profile["canvas"]["ratio"] = "16:9" if width_in / height_in > 1.7 else "4:3"
            text = "\n".join(
                deck.read(name).decode("utf-8", errors="ignore")
                for name in deck.namelist()
                if name.startswith("ppt/theme/") and name.endswith(".xml")
            )
            colors = sorted(set("#" + value.upper() for value in re.findall(r"srgbClr val=\"([0-9A-Fa-f]{6})\"", text)))
            fonts = sorted(set(re.findall(r'typeface="([^"]+)"', text)))
            if colors:
                profile["theme_colors"] = colors[:8]
            if fonts:
                profile["fonts"] = fonts[:8]
    except Exception as exc:
        profile["inheritance_level"] = "loose"
        profile["risk_notes"].append(f"Template parsing failed: {exc}")
    return profile


def main() -> None:
    parser = project_arg_parser(
        "Create a basic V1 template profile.",
        inputs="project_state.json and an optional PPTX template from --template or state.inputs.template.",
        outputs="template_profile.json.",
    )
    parser.add_argument("--template", type=Path)
    args = parser.parse_args()

    project = args.project
    state = load_state(project)
    template = args.template
    if template is None and state.get("inputs", {}).get("template"):
        template = project / state["inputs"]["template"]

    if template and template.exists():
        profile = profile_pptx(template)
    else:
        profile = load_json(TEMPLATE_DIR / "template_profile_template.json")

    path = project / "template_profile.json"
    write_json(path, profile)
    update_state(
        project,
        status="template_profiled",
        stage="template_profiled",
        artifact_key="template_profile",
        artifact_path=path,
        next_step="Build or confirm design_spec.md.",
    )
    print(path)


if __name__ == "__main__":
    main()
