from __future__ import annotations

from _justppt_common import load_json, load_manifest, project_arg_parser, update_state, write_json


def route_for(action: str, comment: str, *, v15: bool = False) -> str:
    text = f"{action} {comment}".lower()
    if any(token in text for token in ["background", "背景", "底图", "太花", "太暗", "太亮"]):
        return "regenerate_background_image" if v15 else "regenerate_placeholder_image"
    if any(token in text for token in ["hero", "visual", "image", "主视觉", "图片", "图像", "商务"]):
        return "regenerate_hero_image" if v15 else "regenerate_placeholder_image"
    if any(token in text for token in ["text", "文字", "正文", "标题", "bullet"]):
        return "edit_native_text"
    if any(token in text for token in ["layout", "shape", "布局", "结构", "卡片", "流程", "遮挡", "看不清"]):
        return "adjust_layout_bbox" if v15 else "adjust_native_shape"
    if any(token in text for token in ["style", "风格系统", "整体风格"]):
        return "revise_design_spec" if v15 else "revise_blueprint"
    if any(token in text for token in ["blueprint", "内容逻辑", "叙事", "页面结构"]):
        return "revise_slide_blueprint" if v15 else "revise_blueprint"
    return "regenerate_placeholder_image"


def target_layer_for(route: str, slide: dict) -> str:
    preferred = {
        "edit_native_text": ["body_points", "main_title"],
        "adjust_native_shape": ["body_container"],
        "regenerate_placeholder_image": ["hero_visual", "background"],
        "regenerate_background_image": ["background"],
        "regenerate_hero_image": ["hero_visual"],
        "adjust_layout_bbox": ["body_container", "hero_visual"],
        "revise_design_spec": ["design_spec"],
        "revise_slide_blueprint": ["slide_blueprint"],
        "revise_blueprint": ["slide_blueprint"],
    }.get(route, ["hero_visual", "background"])
    layer_ids = {layer["layer_id"] for layer in slide.get("layers", [])}
    for layer_id in preferred:
        if layer_id in layer_ids:
            return layer_id
    return preferred[0]


def main() -> None:
    parser = project_arg_parser(
        "Route V1 review feedback into retouch_plan.json.",
        inputs="project_state.json, layer_manifest.json, and review_report.json unless --review-report is supplied.",
        outputs="output/retouch_plan.json and retouch_plan.json.",
    )
    parser.add_argument("--review-report", default="review_report.json")
    args = parser.parse_args()
    project = args.project
    manifest = load_manifest(project)
    v15 = (project / "asset_registry.json").exists()
    review_path = project / args.review_report
    review = load_json(review_path) if review_path.exists() else {"pages": []}
    slide_map = {slide["slide_id"]: slide for slide in manifest["slides"]}

    actions = []
    for item in review.get("pages", []):
        slide_id = item.get("page_id") or item.get("slide_id")
        if slide_id not in slide_map:
            continue
        route = route_for(item.get("requested_action", ""), item.get("page_comment", ""), v15=v15)
        actions.append(
            {
                "slide_id": slide_id,
                "target_layer": target_layer_for(route, slide_map[slide_id]),
                "route": route,
                "change_request": item.get("page_comment", ""),
                "reuse": ["bbox", "style_anchor"] if route.startswith("regenerate_") else [],
                "status": "planned_only_v1_5" if v15 else "planned_only_v1",
            }
        )

    payload = {
        "schema_version": "justppt-retouch-plan-v1.5" if v15 else "justppt-retouch-plan-v1",
        "version": "1.5" if v15 else "1",
        "actions": actions,
    }
    path = project / "output" / "retouch_plan.json"
    write_json(path, payload)
    write_json(project / "retouch_plan.json", payload)
    update_state(
        project,
        status="retouch_planned",
        stage="retouch_planned",
        artifact_key="retouch_plan",
        artifact_path=path,
        next_step="V1 stops after retouch planning; execute manually or in a later version.",
    )
    print(path)


if __name__ == "__main__":
    main()
