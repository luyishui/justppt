from __future__ import annotations

from _justppt_common import load_blueprint, load_json, load_state, project_arg_parser, update_state, write_json


def layers_for_slide(slide: dict, index: int, total: int, *, footer_label: str) -> list[dict]:
    title = slide.get("title", f"Slide {index}")
    points = slide.get("content_blocks", {}).get("key_points", [])
    return [
        {
            "layer_id": "background",
            "role": "background_atmosphere",
            "renderer": "bitmap_fullpage",
            "bbox": [0, 0, 1792, 1024],
            "editable": False,
            "z_index": 0,
            "prompt": f"High-quality presentation background visual for {title}",
        },
        {
            "layer_id": "hero_visual",
            "role": "hero_visual",
            "renderer": "bitmap_region",
            "bbox": [1030, 170, 610, 520],
            "editable": "replaceable",
            "z_index": 10,
            "prompt": f"High-quality presentation hero visual for {title}",
        },
        {
            "layer_id": "body_container",
            "role": "container_system",
            "renderer": "native_shape",
            "bbox": [84, 235, 820, 560],
            "editable": True,
            "z_index": 20,
        },
        {
            "layer_id": "main_title",
            "role": "title_text",
            "renderer": "native_text",
            "bbox": [96, 88, 960, 128],
            "editable": True,
            "z_index": 100,
            "text": title,
            "font_size": 40 if index == 1 else 34,
        },
        {
            "layer_id": "body_points",
            "role": "body_text",
            "renderer": "native_text",
            "bbox": [120, 280, 760, 420],
            "editable": True,
            "z_index": 110,
            "text": "\n".join(f"- {point}" for point in points[:4]),
            "font_size": 22,
        },
        {
            "layer_id": "footer",
            "role": "footer_text",
            "renderer": "native_text",
            "bbox": [96, 940, 900, 40],
            "editable": True,
            "z_index": 120,
            "text": slide.get("content_blocks", {}).get("footer", footer_label),
            "font_size": 11,
        },
        {
            "layer_id": "page_number",
            "role": "page_number",
            "renderer": "native_text",
            "bbox": [1600, 940, 96, 40],
            "editable": True,
            "z_index": 121,
            "text": f"{index}/{total}",
            "font_size": 11,
        },
    ]


def main() -> None:
    parser = project_arg_parser(
        "Build a V1 layer_manifest.json.",
        inputs="project_state.json, slide_blueprint.md, and template_profile.json.",
        outputs="layer_manifest.json.",
    )
    args = parser.parse_args()
    project = args.project
    state = load_state(project)
    blueprint = load_blueprint(project)
    template = load_json(project / "template_profile.json")
    slides = blueprint.get("slides", [])
    total = len(slides)
    footer_label = "justppt V1.5" if state.get("version") == "v1.5" else "justppt V1"
    manifest = {
        "schema_version": "justppt-layer-manifest-v1",
        "canvas": template["canvas"],
        "template_constraints": template.get("safe_zones", {}),
        "slides": [
            {
                "slide_id": slide["slide_id"],
                "slide_type": slide.get("slide_type", "body"),
                "title": slide.get("title", slide["slide_id"]),
                "layers": layers_for_slide(slide, index, total, footer_label=footer_label),
                "qa_rules": {
                    "check_text_contrast": True,
                    "check_layer_overlap": True,
                    "check_template_safe_zone": True,
                    "check_text_not_burned_into_images": True,
                },
            }
            for index, slide in enumerate(slides, start=1)
        ],
    }
    path = project / "layer_manifest.json"
    write_json(path, manifest)
    update_state(
        project,
        status="manifest_ready",
        stage="manifest_ready",
        artifact_key="layer_manifest",
        artifact_path=path,
        next_step="Build image prompt placeholders.",
    )
    print(path)


if __name__ == "__main__":
    main()
