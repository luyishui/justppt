from __future__ import annotations

from pathlib import Path

from _justppt_common import load_json, load_state, project_arg_parser, update_state, write_json
from image_provider import ImageTask, provider_for


def task_from_payload(item: dict) -> ImageTask:
    size = item.get("target_size_px") or [item.get("bbox", [0, 0, 896, 512])[2], item.get("bbox", [0, 0, 896, 512])[3]]
    return ImageTask(
        task_id=item["task_id"],
        slide_id=item["slide_id"],
        layer_id=item["layer_id"],
        image_task_type=item.get("image_task_type", "image_generation"),
        prompt=item.get("prompt", ""),
        negative_prompt=item.get("negative_prompt"),
        target_width_px=int(size[0]),
        target_height_px=int(size[1]),
        bbox=item.get("bbox", [0, 0, int(size[0]), int(size[1])]),
        expected_usage=item.get("expected_usage", "visual"),
        text_policy=item.get("text_policy", "no_baked_text"),
    )


def main() -> None:
    parser = project_arg_parser(
        "Generate V1.5 image assets from image_prompt_manifest.json.",
        inputs="project_state.json and prompts/image_prompt_manifest.json with V1.5 tasks.",
        outputs="assets/generated/*.png and image_generation_report.json.",
    )
    parser.add_argument("--provider", choices=["mock", "real"], default="mock")
    args = parser.parse_args()
    project = args.project
    state = load_state(project)
    manifest_path = project / "prompts" / "image_prompt_manifest.json"
    manifest = load_json(manifest_path)
    tasks = manifest.get("tasks")
    if not tasks:
        raise SystemExit("image_prompt_manifest.json has no V1.5 tasks. Run build_prompt_manifest.py --version v1.5 first.")

    provider = provider_for(args.provider)
    output_dir = project / "assets" / "generated"
    results = []
    failures = []
    for item in tasks:
        task = task_from_payload(item)
        try:
            result = provider.generate(task, output_dir)
        except SystemExit:
            raise
        except Exception as exc:
            result = None
            failures.append({"task_id": task.task_id, "error": str(exc)})
        if result:
            path = Path(result.path) if result.path else None
            results.append(
                {
                    "task_id": result.task_id,
                    "status": result.status,
                    "path": path.relative_to(project).as_posix() if path and path.is_absolute() else result.path,
                    "width_px": result.width_px,
                    "height_px": result.height_px,
                    "provider": result.provider,
                    "source": result.source,
                    "error": result.error,
                }
            )
            if result.status != "ready":
                failures.append({"task_id": result.task_id, "error": result.error or "not ready"})

    report = {
        "version": "1.5",
        "project_id": state.get("project_id", project.name),
        "provider_mode": args.provider,
        "total_tasks": len(tasks),
        "succeeded": len([item for item in results if item["status"] == "ready"]),
        "failed": len(failures),
        "fallback_used": False,
        "results": results,
        "failures": failures,
    }
    path = project / "image_generation_report.json"
    write_json(path, report)
    update_state(
        project,
        status="images_generated",
        stage="images_generated",
        artifact_key="image_generation_report",
        artifact_path=path,
        next_step="Run build_asset_registry.py.",
    )
    print(path)
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
