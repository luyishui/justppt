from __future__ import annotations

from datetime import datetime, timezone

from _justppt_common import load_json, load_manifest, load_state, project_arg_parser, update_state, write_json


def main() -> None:
    parser = project_arg_parser(
        "Build V1.5 asset_registry.json and attach asset refs to layer_manifest.json.",
        inputs="project_state.json, layer_manifest.json, prompts/image_prompt_manifest.json, and image_generation_report.json.",
        outputs="asset_registry.json and updated layer_manifest.json.",
    )
    args = parser.parse_args()
    project = args.project
    state = load_state(project)
    manifest = load_manifest(project)
    prompt_manifest = load_json(project / "prompts" / "image_prompt_manifest.json")
    report = load_json(project / "image_generation_report.json")
    task_map = {task["task_id"]: task for task in prompt_manifest.get("tasks", [])}
    result_map = {result["task_id"]: result for result in report.get("results", [])}
    assets = []

    for slide in manifest.get("slides", []):
        for layer in slide.get("layers", []):
            if not str(layer.get("renderer", "")).startswith("bitmap"):
                continue
            task_id = layer.get("asset_ref", {}).get("task_id") or f"IMG_{slide['slide_id']}_{layer['layer_id']}".upper()
            task = task_map.get(task_id)
            result = result_map.get(task_id)
            if not task or not result:
                continue
            asset_id = f"asset_{slide['slide_id'].lower()}_{layer['layer_id'].lower()}_v001"
            layer["asset"] = result["path"]
            layer["asset_ref"] = {"asset_id": asset_id, "task_id": task_id, "required": True}
            assets.append(
                {
                    "asset_id": asset_id,
                    "task_id": task_id,
                    "slide_id": slide["slide_id"],
                    "layer_id": layer["layer_id"],
                    "type": "image",
                    "source": result.get("source"),
                    "provider": result.get("provider"),
                    "path": result.get("path"),
                    "width_px": result.get("width_px"),
                    "height_px": result.get("height_px"),
                    "status": result.get("status"),
                    "expected_usage": task.get("expected_usage"),
                    "created_at": datetime.now(timezone.utc).isoformat(),
                }
            )

    registry = {
        "version": "1.5",
        "project_id": state.get("project_id", project.name),
        "assets": assets,
    }
    path = project / "asset_registry.json"
    write_json(path, registry)
    write_json(project / "layer_manifest.json", manifest)
    update_state(
        project,
        status="asset_registry_ready",
        stage="asset_registry_ready",
        artifact_key="asset_registry",
        artifact_path=path,
        next_step="Run assemble_pptx.py --output output/deck_v1_5.pptx.",
    )
    print(path)


if __name__ == "__main__":
    main()
