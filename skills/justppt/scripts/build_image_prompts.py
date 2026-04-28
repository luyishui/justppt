from __future__ import annotations

import struct
import zlib
from pathlib import Path

from _justppt_common import brief_text, load_manifest, load_state, project_arg_parser, read_text, update_state, write_json, write_text


def placeholder_svg(title: str, subtitle: str) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1792" height="1024" viewBox="0 0 1792 1024">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#E8EEF8"/>
      <stop offset="1" stop-color="#F7F8FA"/>
    </linearGradient>
  </defs>
  <rect width="1792" height="1024" fill="url(#g)"/>
  <rect x="96" y="96" width="1600" height="832" rx="42" fill="#FFFFFF" opacity="0.58"/>
  <text x="140" y="180" font-family="Arial" font-size="44" fill="#172033">{title}</text>
  <text x="140" y="244" font-family="Arial" font-size="26" fill="#667085">{subtitle}</text>
</svg>"""


def png_chunk(kind: bytes, data: bytes) -> bytes:
    payload = kind + data
    return struct.pack(">I", len(data)) + payload + struct.pack(">I", zlib.crc32(payload) & 0xFFFFFFFF)


def write_placeholder_png(path: Path, *, rgb: tuple[int, int, int]) -> None:
    width, height = 64, 36
    raw_row = b"\x00" + bytes(rgb) * width
    raw = raw_row * height
    data = (
        b"\x89PNG\r\n\x1a\n"
        + png_chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + png_chunk(b"IDAT", zlib.compress(raw, level=9))
        + png_chunk(b"IEND", b"")
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def main() -> None:
    parser = project_arg_parser(
        "Build placeholder image prompt manifest and raster placeholder assets.",
        inputs="project_state.json and layer_manifest.json.",
        outputs="prompts/image_prompt_manifest.json, placeholder PNG assets, and updated layer_manifest.json asset paths.",
    )
    parser.add_argument("--version", choices=["v1", "v1.5"], help="Prompt manifest contract version.")
    args = parser.parse_args()
    project = args.project
    state = load_state(project)
    version = args.version or state.get("version", "v1")
    manifest = load_manifest(project)
    brief = brief_text(project, state).strip().replace("\n", " ")
    design_spec = read_text(project / "design_spec.md").strip().replace("\n", " ")
    brief_context = brief[:600]
    design_context = design_spec[:500]
    prompt_items = []

    for slide in manifest["slides"]:
        for layer in slide["layers"]:
            if not str(layer["renderer"]).startswith("bitmap"):
                continue
            task_id = f"IMG_{slide['slide_id']}_{layer['layer_id']}".upper()
            prompt = layer.get("prompt", f"Presentation visual for {slide['title']}")
            prompt = prompt.replace("Placeholder background for", "High-quality presentation background visual for")
            prompt = prompt.replace("Placeholder hero visual for", "High-quality presentation hero visual for")
            negative_prompt = "readable text, watermark, logo, distorted typography"
            if version == "v1.5":
                layer["asset_ref"] = {"task_id": task_id, "required": True}
                layer["image_policy"] = {
                    "allow_baked_text": False,
                    "usage": "background" if layer["role"] == "background_atmosphere" else "hero",
                    "fit": "cover",
                }
                prompt_items.append(
                    {
                        "task_id": task_id,
                        "slide_id": slide["slide_id"],
                        "layer_id": layer["layer_id"],
                        "image_task_type": (
                            "fullpage_background_generation"
                            if layer["role"] == "background_atmosphere"
                            else "hero_visual_generation"
                        ),
                        "prompt": (
                            f"{prompt}. Slide topic: {slide['title']}. "
                            f"Deck context: {brief_context}. "
                            f"Design direction: {design_context}. "
                            "Create a polished, topic-specific visual asset. "
                            "Do not include readable text, logos, watermarks, charts, page numbers, or typography."
                        ),
                        "negative_prompt": negative_prompt,
                        "target_size_px": [int(layer["bbox"][2]), int(layer["bbox"][3])],
                        "bbox": layer["bbox"],
                        "expected_usage": "background" if layer["role"] == "background_atmosphere" else "hero_visual",
                        "text_policy": "no_baked_text",
                    }
                )
                continue
            asset = project / "assets" / f"{slide['slide_id']}_{layer['layer_id']}.png"
            color = (232, 238, 248) if layer["role"] == "background_atmosphere" else (214, 226, 246)
            write_placeholder_png(asset, rgb=color)
            svg_asset = project / "assets" / f"{slide['slide_id']}_{layer['layer_id']}.svg"
            write_text(svg_asset, placeholder_svg(slide["title"], f"{layer['role']} placeholder"))
            layer["asset"] = asset.relative_to(project).as_posix()
            prompt_items.append(
                {
                    "slide_id": slide["slide_id"],
                    "layer_id": layer["layer_id"],
                    "role": layer["role"],
                    "renderer": layer["renderer"],
                    "prompt": layer.get("prompt", f"Placeholder visual for {slide['title']}"),
                    "asset": layer["asset"],
                    "preview_asset": svg_asset.relative_to(project).as_posix(),
                    "provider_status": "placeholder_only",
                }
            )

    write_json(project / "layer_manifest.json", manifest)
    path = project / "prompts" / "image_prompt_manifest.json"
    if version == "v1.5":
        payload = {
            "version": "1.5",
            "project_id": state.get("project_id", project.name),
            "canvas": manifest["canvas"],
            "provider": "configured_at_generation",
            "tasks": prompt_items,
        }
    else:
        payload = {
            "schema_version": "justppt-image-prompts-v1",
            "provider": "placeholder",
            "adapter": "local_placeholder_png",
            "items": prompt_items,
        }
    write_json(path, payload)
    update_state(
        project,
        status="image_prompts_ready",
        stage="image_prompts_ready",
        artifact_key="image_prompt_manifest",
        artifact_path=path,
        next_step="After confirmations, run assemble_pptx.py.",
    )
    print(path)


if __name__ == "__main__":
    main()
