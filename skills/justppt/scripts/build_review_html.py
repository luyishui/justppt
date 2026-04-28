from __future__ import annotations

from _justppt_common import load_json, load_manifest, load_state, project_arg_parser, read_text, safe_html, update_state, write_text


def render_layer(layer: dict) -> str:
    bbox = ", ".join(str(value) for value in layer.get("bbox", []))
    return (
        "<li>"
        f"<code>{safe_html(layer['layer_id'])}</code> "
        f"{safe_html(layer['role'])} / {safe_html(layer['renderer'])} "
        f"bbox=[{safe_html(bbox)}] editable={safe_html(layer.get('editable'))}"
        "</li>"
    )


def preview_for_slide(project, slide_id: str, *, v15: bool) -> str:
    preview_path = (
        project / "renders" / "deck_v1_5_pages" / f"{slide_id}.svg"
        if v15
        else project / "output" / "previews" / f"{slide_id}.svg"
    )
    if preview_path.exists():
        return f'<figure class="screenshot">{read_text(preview_path)}</figure>'
    return (
        '<figure class="screenshot missing">'
        '<div>No preview rendered yet. Run render_pptx_preview.py to create rendered pages.</div>'
        "</figure>"
    )


def qa_summary(qa: dict) -> str:
    failures = qa.get("failures", [])
    warnings = qa.get("warnings", [])
    failure_items = "".join(f"<li>{safe_html(item)}</li>" for item in failures) or "<li>None</li>"
    warning_items = "".join(f"<li>{safe_html(item)}</li>" for item in warnings) or "<li>None</li>"
    return (
        '<section class="qa"><h2>QA Summary</h2>'
        f"<p>Status: <strong>{safe_html(qa.get('status'))}</strong></p>"
        f"<h3>Failures</h3><ul>{failure_items}</ul>"
        f"<h3>Warnings</h3><ul>{warning_items}</ul></section>"
    )


def asset_summary(assets: dict[tuple[str, str], dict], slide_id: str) -> str:
    items = [
        asset
        for (asset_slide_id, _), asset in assets.items()
        if asset_slide_id == slide_id
    ]
    if not items:
        return "<p>No image assets registered for this slide.</p>"
    rows = "".join(
        "<li>"
        f"<code>{safe_html(asset.get('layer_id'))}</code> "
        f"{safe_html(asset.get('source'))}/{safe_html(asset.get('provider'))} "
        f"<code>{safe_html(asset.get('path'))}</code>"
        "</li>"
        for asset in items
    )
    return f"<ul>{rows}</ul>"


def main() -> None:
    parser = project_arg_parser(
        "Build a static V1/V1.5 review.html.",
        inputs="project_state.json, layer_manifest.json, optional rendered pages, optional asset_registry.json, and optional qa_report.json.",
        outputs="output/review.html and review.html.",
    )
    args = parser.parse_args()
    project = args.project
    state = load_state(project)
    v15 = state.get("version") == "v1.5" or (project / "asset_registry.json").exists()
    manifest = load_manifest(project)
    qa_path = project / "output" / "qa_report.json"
    if not qa_path.exists():
        qa_path = project / "qa_report.json"
    qa = load_json(qa_path) if qa_path.exists() else {"status": "not_run", "warnings": [], "failures": []}
    registry_path = project / "asset_registry.json"
    registry = load_json(registry_path) if registry_path.exists() else {"assets": []}
    assets = {(asset["slide_id"], asset["layer_id"]): asset for asset in registry.get("assets", [])}

    slides_html = []
    for slide in manifest["slides"]:
        layers = "\n".join(render_layer(layer) for layer in slide["layers"])
        preview_layers = "\n".join(
            f"<div><strong>{safe_html(layer['role'])}</strong>: {safe_html(layer.get('text', layer.get('prompt', 'placeholder')))}</div>"
            for layer in slide["layers"]
            if layer["renderer"] in {"native_text", "bitmap_region"}
        )
        slides_html.append(
            f"""<section class="slide">
  <div class="slide-preview">
    <h2>{safe_html(slide['slide_id'])} · {safe_html(slide['title'])}</h2>
    {preview_for_slide(project, slide['slide_id'], v15=v15)}
    {preview_layers}
  </div>
  <div class="layers">
    <h3>Editability</h3>
    <p>Native text and native shapes are editable in PowerPoint. Bitmap layers are replaceable or regeneratable image assets.</p>
    <h3>Image Assets</h3>
    {asset_summary(assets, slide['slide_id'])}
    <h3>Layer Manifest</h3>
    <ul>{layers}</ul>
    <label>Feedback JSON seed</label>
    <pre>{{"page_id":"{safe_html(slide['slide_id'])}","requested_action":"edit-text","page_comment":""}}</pre>
  </div>
</section>"""
        )

    css = (project / "missing.css").read_text(encoding="utf-8") if False else ""
    shell_css = (
        "body{margin:0;font-family:'Segoe UI',Arial,sans-serif;color:#172033;background:#f7f8fa}"
        ".shell{max-width:1180px;margin:32px auto;padding:0 20px}"
        ".slide{border:1px solid #d9e1ef;border-radius:8px;background:#fff;margin:18px 0;overflow:hidden}"
        ".slide-preview{aspect-ratio:16/9;background:linear-gradient(135deg,#eef3fb,#f8fafc);padding:32px}"
        ".screenshot{margin:14px 0;border:1px solid #d9e1ef;background:#fff}.screenshot svg{display:block;width:100%;height:auto}"
        ".missing{min-height:180px;display:grid;place-items:center;color:#667085}"
        ".qa{border:1px solid #d9e1ef;border-radius:8px;background:#fff;padding:18px 22px}"
        ".layers{padding:18px 22px}code{background:#eef3fb;padding:2px 5px;border-radius:4px}"
        "pre{white-space:pre-wrap;background:#f8fafc;border:1px solid #d9e1ef;border-radius:8px;padding:12px}"
    )
    html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>justppt {"V1.5" if v15 else "V1"} Review</title>
  <style>{shell_css}{css}</style>
</head>
<body>
  <main class="shell">
    <h1>justppt {"V1.5" if v15 else "V1"} Review</h1>
    <p>This V1 page is static; copy feedback JSON into <code>review_report.json</code> and run <code>route_retouch.py</code>.</p>
    {qa_summary(qa)}
    {''.join(slides_html)}
  </main>
</body>
</html>"""
    path = project / "output" / "review.html"
    write_text(path, html)
    write_text(project / "review.html", html)
    update_state(
        project,
        status="review_ready",
        stage="review_ready",
        artifact_key="review_html",
        artifact_path=path,
        next_step="Collect review feedback and run route_retouch.py.",
    )
    print(path)


if __name__ == "__main__":
    main()
