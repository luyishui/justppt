from __future__ import annotations

import zipfile

from _justppt_common import (
    SHAPE_ROLES,
    TEXT_ROLES,
    load_json,
    load_manifest,
    load_state,
    project_arg_parser,
    update_state,
    write_json,
)


REQUIRED_ONE_OF = [("content_report.md", "user_plan_normalized.json")]
REQUIRED = [
    "project_state.json",
    "design_spec.md",
    "slide_blueprint.md",
    "template_profile.json",
    "layer_manifest.json",
]


def add_check(checks: list[dict], name: str, passed: bool, detail: str = "") -> None:
    checks.append({"name": name, "passed": passed, "detail": detail})


def is_v15_project(state: dict, project) -> bool:
    return state.get("version") == "v1.5" or (project / "asset_registry.json").exists()


def count_pptx_media_and_pictures(path) -> tuple[int, int]:
    with zipfile.ZipFile(path) as deck:
        media_count = len([name for name in deck.namelist() if name.startswith("ppt/media/")])
        picture_count = sum(
            deck.read(name).decode("utf-8", errors="ignore").count("<p:pic")
            for name in deck.namelist()
            if name.startswith("ppt/slides/slide") and name.endswith(".xml")
        )
    return media_count, picture_count


def count_bitmap_layers(manifest: dict) -> int:
    return sum(
        1
        for slide in manifest.get("slides", [])
        for layer in slide.get("layers", [])
        if str(layer.get("renderer", "")).startswith("bitmap")
    )


def main() -> None:
    parser = project_arg_parser(
        "Run V1/V1.5 QA checks.",
        inputs="project_state.json, required planning artifacts, layer_manifest.json, optional asset_registry.json, and assembled PPTX.",
        outputs="output/qa_report.json and qa_report.json.",
    )
    args = parser.parse_args()
    project = args.project
    state = load_state(project)
    checks: list[dict] = []
    warnings: list[str] = []
    failures: list[str] = []
    v15 = is_v15_project(state, project)

    for rel in REQUIRED:
        exists = (project / rel).exists()
        add_check(checks, f"required:{rel}", exists)
        if not exists:
            failures.append(f"Missing required artifact: {rel}")
    one_of_ok = any((project / rel).exists() for rel in REQUIRED_ONE_OF[0])
    add_check(checks, "required:content_report_or_user_plan", one_of_ok)
    if not one_of_ok:
        failures.append("Missing content_report.md or user_plan_normalized.json")

    try:
        manifest = load_manifest(project)
        canvas = manifest["canvas"]
        canvas_ok = all(key in canvas for key in ["width_px", "height_px", "ppt_width_in", "ppt_height_in"])
        add_check(checks, "manifest:canvas_fields", canvas_ok)
        if not canvas_ok:
            failures.append("Manifest canvas is missing required fields")
        for slide in manifest.get("slides", []):
            slide_ok = all(key in slide for key in ["slide_id", "layers"])
            add_check(checks, f"manifest:slide_fields:{slide.get('slide_id', 'unknown')}", slide_ok)
            if not slide_ok:
                failures.append(f"Manifest slide is missing required fields: {slide}")
                continue
            for layer in slide.get("layers", []):
                layer_ok = all(key in layer for key in ["layer_id", "role", "renderer", "bbox", "z_index"])
                add_check(checks, f"manifest:layer_fields:{slide['slide_id']}:{layer.get('layer_id', 'unknown')}", layer_ok)
                if not layer_ok:
                    failures.append(f"Manifest layer is missing required fields: {slide['slide_id']}:{layer}")
                    continue
                bbox = layer.get("bbox", [])
                bbox_ok = (
                    len(bbox) == 4
                    and bbox[0] >= 0
                    and bbox[1] >= 0
                    and bbox[2] > 0
                    and bbox[3] > 0
                    and bbox[0] + bbox[2] <= canvas["width_px"]
                    and bbox[1] + bbox[3] <= canvas["height_px"]
                )
                add_check(checks, f"bbox:{slide['slide_id']}:{layer['layer_id']}", bbox_ok)
                if not bbox_ok:
                    failures.append(f"Layer bbox out of canvas: {slide['slide_id']}:{layer['layer_id']}")
                if layer.get("role") in TEXT_ROLES and layer.get("renderer") != "native_text":
                    failures.append(f"Text layer is not native_text: {slide['slide_id']}:{layer['layer_id']}")
                if layer.get("role") in SHAPE_ROLES and layer.get("renderer") != "native_shape":
                    failures.append(f"Shape layer is not native_shape: {slide['slide_id']}:{layer['layer_id']}")
                if layer.get("renderer") == "native_text":
                    text = str(layer.get("text", ""))
                    font_size = float(layer.get("font_size", 18))
                    line_count = max(1, len(text.splitlines()))
                    estimated_height = line_count * font_size * 1.6
                    estimated_chars_per_line = max(8, int(layer["bbox"][2] / max(font_size * 0.72, 1)))
                    longest_line = max((len(line) for line in text.splitlines()), default=0)
                    text_fits = estimated_height <= layer["bbox"][3] and longest_line <= estimated_chars_per_line * 1.35
                    add_check(checks, f"text_fit:{slide['slide_id']}:{layer['layer_id']}", text_fits)
                    if not text_fits:
                        warnings.append(f"Possible text overflow: {slide['slide_id']}:{layer['layer_id']}")
                if v15 and str(layer.get("renderer", "")).startswith("bitmap"):
                    has_ref = bool(layer.get("asset_ref", {}).get("asset_id") or layer.get("asset_ref", {}).get("task_id"))
                    add_check(checks, f"asset_ref:{slide['slide_id']}:{layer['layer_id']}", has_ref)
                    if not has_ref:
                        failures.append(f"Bitmap layer missing asset_ref: {slide['slide_id']}:{layer['layer_id']}")
        add_check(checks, "manifest:has_slides", bool(manifest.get("slides")))
        if not manifest.get("slides"):
            failures.append("Manifest has no slides")
    except SystemExit:
        raise
    except Exception as exc:
        failures.append(f"Manifest QA failed: {exc}")

    confirmed = state.get("confirmed", {})
    for key in ["content_plan", "design_direction", "slide_blueprint"]:
        passed = bool(confirmed.get(key))
        add_check(checks, f"confirmation:{key}", passed)
        if not passed:
            warnings.append(f"Confirmation not recorded: {key}")

    if v15:
        registry_path = project / "asset_registry.json"
        report_path = project / "image_generation_report.json"
        render_report_path = project / "render_report.json"
        prompt_path = project / "prompts" / "image_prompt_manifest.json"
        for rel_path, label in [
            (registry_path, "asset_registry"),
            (report_path, "image_generation_report"),
            (render_report_path, "render_report"),
            (prompt_path, "image_prompt_manifest"),
        ]:
            exists = rel_path.exists()
            add_check(checks, f"v1_5:{label}:exists", exists)
            if not exists:
                failures.append(f"Missing V1.5 artifact: {rel_path.relative_to(project).as_posix()}")
        if registry_path.exists():
            registry = load_json(registry_path)
            asset_keys = {(asset.get("slide_id"), asset.get("layer_id")) for asset in registry.get("assets", [])}
            for asset in registry.get("assets", []):
                path = project / asset.get("path", "")
                exists = path.exists()
                dimensions_ok = int(asset.get("width_px") or 0) > 0 and int(asset.get("height_px") or 0) > 0
                ready = asset.get("status") == "ready"
                add_check(checks, f"asset_exists:{asset.get('asset_id')}", exists)
                add_check(checks, f"asset_dimensions:{asset.get('asset_id')}", dimensions_ok)
                add_check(checks, f"asset_ready:{asset.get('asset_id')}", ready)
                if not exists:
                    failures.append(f"Missing image asset: {asset.get('path')}")
                if not dimensions_ok:
                    failures.append(f"Invalid image dimensions: {asset.get('asset_id')}")
                if not ready:
                    failures.append(f"Image asset is not ready: {asset.get('asset_id')}")
            try:
                manifest_for_assets = load_manifest(project)
                for slide in manifest_for_assets.get("slides", []):
                    for layer in slide.get("layers", []):
                        if str(layer.get("renderer", "")).startswith("bitmap"):
                            matched = (slide["slide_id"], layer["layer_id"]) in asset_keys
                            add_check(checks, f"asset_registry_match:{slide['slide_id']}:{layer['layer_id']}", matched)
                            if not matched:
                                failures.append(f"No asset registry entry for bitmap layer: {slide['slide_id']}:{layer['layer_id']}")
            except Exception as exc:
                failures.append(f"Asset registry cross-check failed: {exc}")
        if report_path.exists():
            image_report = load_json(report_path)
            fallback_used = bool(image_report.get("fallback_used"))
            add_check(checks, "image_generation:no_fallback", not fallback_used)
            if fallback_used:
                failures.append("Image generation report indicates fallback_used=true")
        if render_report_path.exists():
            render_report = load_json(render_report_path)
            pages = render_report.get("rendered_pages", [])
            add_check(checks, "rendered_pages:has_items", bool(pages))
            if not pages:
                failures.append("render_report.json has no rendered pages")
            for page in pages:
                image_path = project / page.get("image_path", "")
                exists = image_path.exists()
                add_check(checks, f"rendered_page:{page.get('slide_id')}", exists)
                if not exists:
                    failures.append(f"Missing rendered page: {page.get('image_path')}")

    pptx_name = "deck_v1_5.pptx" if v15 else "deck_v1.pptx"
    pptx_path = project / "output" / pptx_name
    pptx_exists = pptx_path.exists()
    add_check(checks, "pptx:exists", pptx_exists)
    if state.get("status") in {"assembled", "qa_complete", "review_ready", "retouch_planned"} and not pptx_exists:
        failures.append(f"Project is assembled or later but output/{pptx_name} is missing")
    if v15 and pptx_exists:
        try:
            manifest_for_pptx = load_manifest(project)
            expected_bitmap_layers = count_bitmap_layers(manifest_for_pptx)
            media_count, picture_count = count_pptx_media_and_pictures(pptx_path)
            media_ok = media_count > 0
            picture_ok = picture_count >= expected_bitmap_layers
            add_check(checks, "pptx:embedded_media", media_ok, f"media_count={media_count}")
            add_check(
                checks,
                "pptx:picture_objects",
                picture_ok,
                f"picture_count={picture_count}, expected_bitmap_layers={expected_bitmap_layers}",
            )
            if not media_ok:
                failures.append("V1.5 PPTX has no embedded image media under ppt/media/")
            if not picture_ok:
                failures.append(
                    f"V1.5 PPTX has {picture_count} picture objects for {expected_bitmap_layers} bitmap layers"
                )
        except Exception as exc:
            failures.append(f"Could not inspect PPTX embedded images: {exc}")

    status = "failed" if failures else ("passed_with_warnings" if warnings else "passed")
    report = {
        "schema_version": "justppt-qa-report-v1.5" if v15 else "justppt-qa-report-v1",
        "version": "1.5" if v15 else "1",
        "status": status,
        "checks": checks,
        "warnings": warnings,
        "failures": failures,
    }
    path = project / "output" / "qa_report.json"
    write_json(
        path,
        report,
    )
    write_json(project / "qa_report.json", report)
    update_state(
        project,
        status="qa_complete",
        stage="qa_complete",
        artifact_key="qa_report",
        artifact_path=path,
        next_step="Build review.html.",
    )
    print(path)
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
