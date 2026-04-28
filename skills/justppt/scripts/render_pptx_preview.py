from __future__ import annotations

from pathlib import Path

from image_provider import write_mock_png
from _justppt_common import load_json, load_manifest, load_state, project_arg_parser, safe_html, update_state, write_json, write_text


def preview_svg(slide: dict, assets: dict[tuple[str, str], dict] | None = None) -> str:
    assets = assets or {}
    title_layer = next((layer for layer in slide["layers"] if layer["layer_id"] == "main_title"), {})
    body_layer = next((layer for layer in slide["layers"] if layer["layer_id"] == "body_points"), {})
    hero_asset = assets.get((slide["slide_id"], "hero_visual"), {}).get("path", "generated visual asset")
    bg_asset = assets.get((slide["slide_id"], "background"), {}).get("path", "generated background asset")
    title = safe_html(title_layer.get("text", slide["title"]))
    body = safe_html(body_layer.get("text", "")).replace("\n", "<tspan x=\"130\" dy=\"34\">")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1792" height="1024" viewBox="0 0 1792 1024">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#E8EEF8"/>
      <stop offset="1" stop-color="#F8FAFC"/>
    </linearGradient>
  </defs>
  <rect width="1792" height="1024" fill="url(#bg)"/>
  <rect x="84" y="235" width="820" height="560" rx="28" fill="#FFFFFF" stroke="#D9E1EF"/>
  <rect x="1030" y="170" width="610" height="520" rx="36" fill="#D6E2F6" stroke="#C8D5EA"/>
  <text x="1060" y="250" font-family="Arial, sans-serif" font-size="20" fill="#667085">{safe_html(hero_asset)}</text>
  <text x="96" y="160" font-family="Arial, sans-serif" font-size="44" fill="#172033">{title}</text>
  <text x="130" y="330" font-family="Arial, sans-serif" font-size="26" fill="#344054">{body}</text>
  <text x="1060" y="430" font-family="Arial, sans-serif" font-size="32" fill="#667085">image-enabled preview</text>
  <text x="96" y="990" font-family="Arial, sans-serif" font-size="18" fill="#667085">{safe_html(bg_asset)}</text>
</svg>"""


def main() -> None:
    parser = project_arg_parser(
        "Render V1/V1.5 placeholder PPTX previews as SVG/PNG files.",
        inputs="project_state.json, layer_manifest.json, and an assembled PPTX.",
        outputs="output/previews/*.svg for V1, or renders/deck_v1_5_pages/* plus render_report.json for V1.5.",
    )
    parser.add_argument("--deck", type=Path, help="PPTX path to preview. Defaults by project version.")
    args = parser.parse_args()
    project = args.project
    state = load_state(project)
    if args.deck:
        pptx = args.deck if args.deck.is_absolute() else project / args.deck
    elif state.get("version") == "v1.5":
        pptx = project / "output" / "deck_v1_5.pptx"
    else:
        pptx = project / "output" / "deck_v1.pptx"
    if not pptx.exists():
        raise SystemExit(f"Missing PPTX for preview rendering: {pptx}")

    manifest = load_manifest(project)
    is_v15 = state.get("version") == "v1.5" or pptx.name == "deck_v1_5.pptx"
    preview_dir = project / "renders" / "deck_v1_5_pages" if is_v15 else project / "output" / "previews"
    registry_path = project / "asset_registry.json"
    registry = load_json(registry_path) if registry_path.exists() else {"assets": []}
    assets = {(asset["slide_id"], asset["layer_id"]): asset for asset in registry.get("assets", [])}
    items = []
    for slide in manifest["slides"]:
        path = preview_dir / f"{slide['slide_id']}.svg"
        write_text(path, preview_svg(slide, assets))
        png_path = preview_dir / f"{slide['slide_id']}.png"
        write_mock_png(png_path, 1792, 1024, sum(ord(ch) for ch in slide["slide_id"]))
        items.append(
            {
                "slide_id": slide["slide_id"],
                "title": slide["title"],
                "preview": path.relative_to(project).as_posix(),
                "image_path": png_path.relative_to(project).as_posix(),
                "status": "ok",
            }
        )

    manifest_path = project / "output" / "preview_manifest.json"
    write_json(
        manifest_path,
        {
            "schema_version": "justppt-preview-manifest-v1.5" if is_v15 else "justppt-preview-manifest-v1",
            "source_pptx": pptx.relative_to(project).as_posix(),
            "items": items,
        },
    )
    if is_v15:
        render_report = project / "render_report.json"
        write_json(
            render_report,
            {
                "version": "1.5",
                "deck": pptx.relative_to(project).as_posix(),
                "rendered_pages": items,
            },
        )
    update_state(
        project,
        status="preview_rendered",
        stage="preview_rendered",
        artifact_key="preview_manifest",
        artifact_path=manifest_path,
        next_step="Run QA and build review.html.",
    )
    print(manifest_path)


if __name__ == "__main__":
    main()
