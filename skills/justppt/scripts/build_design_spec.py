from __future__ import annotations

from _justppt_common import load_json, project_arg_parser, update_state, write_text


def main() -> None:
    parser = project_arg_parser(
        "Build a V1 design_spec.md.",
        inputs="project_state.json and template_profile.json.",
        outputs="design_spec.md.",
    )
    parser.add_argument("--style", default="professional middle-bright")
    args = parser.parse_args()

    project = args.project
    template = load_json(project / "template_profile.json")
    inheritance = template.get("inheritance_level", "loose")
    colors = template.get("theme_colors", ["#F7F8FA", "#172033", "#2F6FED"])
    fonts = template.get("fonts", ["Aptos", "Microsoft YaHei"])

    text = f"""# Design Spec

## Direction

{args.style}

## Canvas

- Planning canvas: 1792 x 1024 px
- PPT canvas: {template["canvas"]["ppt_width_in"]} x {template["canvas"]["ppt_height_in"]} in
- Ratio: {template["canvas"]["ratio"]}

## Color System

- Background: {colors[0]}
- Text: {colors[1] if len(colors) > 1 else "#172033"}
- Accent: {colors[2] if len(colors) > 2 else "#2F6FED"}

## Typography

- Title font: {fonts[0]}
- Body font: {fonts[1] if len(fonts) > 1 else fonts[0]}

## Container Grammar

Use native PPT rounded rectangles, simple dividers, and flow boxes. Keep visual structure restrained and readable.

## Image/Text Ratio

Backgrounds and hero visuals may be image placeholder layers. Titles, body text, page numbers, captions, and footers must be native PPT text.

## Template Inheritance

{inheritance}

## Prohibited

- Do not burn body text into images.
- Do not use complex transparent PNG cutouts in V1.
- Do not promise full master-slide inheritance.
"""
    path = project / "design_spec.md"
    write_text(path, text)
    update_state(
        project,
        status="design_spec_ready",
        stage="design_spec_ready",
        artifact_key="design_spec",
        artifact_path=path,
        next_step="Ask the user to confirm design_direction, then build slide_blueprint.md.",
    )
    print(path)


if __name__ == "__main__":
    main()
