from __future__ import annotations

import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

from _justppt_common import load_json, load_manifest, load_state, project_arg_parser, px_to_inches, update_state


def require_confirmations(state: dict) -> None:
    confirmed = state.get("confirmed", {})
    missing = [
        key
        for key in ["content_plan", "design_direction", "slide_blueprint"]
        if not confirmed.get(key)
    ]
    if missing:
        joined = ", ".join(missing)
        raise SystemExit(f"Missing confirmation gate(s): {joined}. Full assembly requires user confirmation.")


def asset_map(project: Path) -> dict[tuple[str, str], str]:
    registry_path = project / "asset_registry.json"
    if not registry_path.exists():
        return {}
    registry = load_json(registry_path)
    return {
        (asset["slide_id"], asset["layer_id"]): asset["path"]
        for asset in registry.get("assets", [])
        if asset.get("status") == "ready"
    }


def bitmap_layer_count(manifest: dict) -> int:
    return sum(
        1
        for slide in manifest.get("slides", [])
        for layer in slide.get("layers", [])
        if str(layer.get("renderer", "")).startswith("bitmap")
    )


def pptx_picture_count(path: Path) -> int:
    try:
        with zipfile.ZipFile(path) as deck:
            return sum(
                deck.read(name).decode("utf-8", errors="ignore").count("<p:pic")
                for name in deck.namelist()
                if name.startswith("ppt/slides/slide") and name.endswith(".xml")
            )
    except Exception as exc:
        raise SystemExit(f"Could not inspect assembled PPTX images: {exc}")


def pptx_media_count(path: Path) -> int:
    try:
        with zipfile.ZipFile(path) as deck:
            return len([name for name in deck.namelist() if name.startswith("ppt/media/")])
    except Exception as exc:
        raise SystemExit(f"Could not inspect assembled PPTX media: {exc}")


def require_v1_5_assets(project: Path, manifest: dict) -> None:
    assets = asset_map(project)
    missing: list[str] = []
    for slide in manifest.get("slides", []):
        for layer in slide.get("layers", []):
            if not str(layer.get("renderer", "")).startswith("bitmap"):
                continue
            asset_path = assets.get((slide["slide_id"], layer["layer_id"])) or layer.get("asset", "")
            if not asset_path or not (project / asset_path).exists():
                missing.append(f"{slide['slide_id']}:{layer['layer_id']} -> {asset_path or 'NO_ASSET'}")
    if missing:
        raise SystemExit("Missing required V1.5 image assets:\n" + "\n".join(missing))


def validate_v1_5_pptx_images(output: Path, manifest: dict) -> None:
    expected = bitmap_layer_count(manifest)
    media_count = pptx_media_count(output)
    picture_count = pptx_picture_count(output)
    if expected and media_count == 0:
        raise SystemExit(f"V1.5 assembly failed: PPTX contains no embedded media for {expected} bitmap layers.")
    if picture_count < expected:
        raise SystemExit(
            f"V1.5 assembly failed: PPTX contains {picture_count} picture objects for {expected} bitmap layers."
        )


def add_with_python_pptx(project: Path, manifest: dict, output: Path) -> bool:
    try:
        from pptx import Presentation
        from pptx.dml.color import RGBColor
        from pptx.enum.shapes import MSO_SHAPE
        from pptx.util import Inches, Pt
    except Exception:
        return False

    prs = Presentation()
    prs.slide_width = Inches(manifest["canvas"]["ppt_width_in"])
    prs.slide_height = Inches(manifest["canvas"]["ppt_height_in"])
    blank = prs.slide_layouts[6]
    assets = asset_map(project)

    for slide_spec in manifest["slides"]:
        slide = prs.slides.add_slide(blank)
        for layer in sorted(slide_spec["layers"], key=lambda item: item["z_index"]):
            x, y, w, h = px_to_inches(layer["bbox"], manifest["canvas"])
            renderer = layer["renderer"]
            role = layer["role"]
            if renderer.startswith("bitmap"):
                asset_path = assets.get((slide_spec["slide_id"], layer["layer_id"])) or layer.get("asset", "")
                asset = project / asset_path
                if asset.exists() and asset.suffix.lower() in {".png", ".jpg", ".jpeg"}:
                    picture = slide.shapes.add_picture(str(asset), Inches(x), Inches(y), Inches(w), Inches(h))
                    picture.name = layer["layer_id"]
                else:
                    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
                    shape.name = layer["layer_id"]
                    fill = shape.fill
                    fill.solid()
                    fill.fore_color.rgb = RGBColor(232, 238, 248) if role == "background_atmosphere" else RGBColor(214, 226, 246)
                    shape.line.color.rgb = RGBColor(214, 226, 246)
            elif renderer == "native_shape":
                shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
                shape.name = layer["layer_id"]
                shape.fill.solid()
                shape.fill.fore_color.rgb = RGBColor(255, 255, 255)
                shape.line.color.rgb = RGBColor(217, 225, 239)
            elif renderer == "native_text":
                box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
                box.name = layer["layer_id"]
                frame = box.text_frame
                frame.clear()
                text = layer.get("text", "")
                for i, line in enumerate(text.splitlines() or [""]):
                    para = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
                    para.text = line
                    para.font.size = Pt(layer.get("font_size", 18))
                    para.font.color.rgb = RGBColor(23, 32, 51)
        notes = slide.notes_slide.notes_text_frame
        notes.text = "justppt: regular text is native PPT text, not burned into images."

    output.parent.mkdir(parents=True, exist_ok=True)
    prs.save(output)
    return True


def minimal_slide_xml(slide: dict) -> str:
    shapes = []
    shape_id = 2
    for layer in sorted(slide["layers"], key=lambda item: item["z_index"]):
        x, y, w, h = [int(v * 12700) for v in layer["bbox"]]
        if layer["renderer"].startswith("bitmap") or layer["renderer"] == "native_shape":
            fill = "E8EEF8" if layer["role"] == "background_atmosphere" else "FFFFFF"
            line = "D9E1EF"
            shapes.append(
                f"""<p:sp><p:nvSpPr><p:cNvPr id="{shape_id}" name="{escape(layer['layer_id'])}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:solidFill><a:srgbClr val="{fill}"/></a:solidFill><a:ln><a:solidFill><a:srgbClr val="{line}"/></a:solidFill></a:ln></p:spPr></p:sp>"""
            )
            shape_id += 1
            continue
        if layer["renderer"] != "native_text":
            continue
        text = escape(layer.get("text", ""))
        size = int(layer.get("font_size", 18) * 100)
        shapes.append(
            f"""<p:sp><p:nvSpPr><p:cNvPr id="{shape_id}" name="{escape(layer['layer_id'])}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr><p:txBody><a:bodyPr wrap="square"/><a:lstStyle/><a:p><a:r><a:rPr lang="en-US" sz="{size}"/><a:t>{text}</a:t></a:r></a:p></p:txBody></p:sp>"""
        )
        shape_id += 1
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>{''.join(shapes)}</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>"""


def write_minimal_pptx(manifest: dict, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    slides = manifest["slides"]
    slide_ids = "".join(
        f'<p:sldId id="{256 + index}" r:id="rId{index}"/>' for index, _ in enumerate(slides, start=1)
    )
    rels = "".join(
        f'<Relationship Id="rId{index}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide{index}.xml"/>'
        for index, _ in enumerate(slides, start=1)
    )
    rels += f'<Relationship Id="rId{len(slides) + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="slideMasters/slideMaster1.xml"/>'
    overrides = "".join(
        f'<Override PartName="/ppt/slides/slide{index}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
        for index, _ in enumerate(slides, start=1)
    )
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as deck:
        deck.writestr(
            "[Content_Types].xml",
            f"""<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/><Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>{overrides}</Types>""",
        )
        deck.writestr("_rels/.rels", """<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/></Relationships>""")
        deck.writestr("ppt/_rels/presentation.xml.rels", f"""<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{rels}</Relationships>""")
        deck.writestr("ppt/presentation.xml", f"""<?xml version="1.0" encoding="UTF-8"?><p:presentation xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId{len(slides) + 1}"/></p:sldMasterIdLst><p:sldIdLst>{slide_ids}</p:sldIdLst><p:sldSz cx="12192000" cy="6858000" type="wide"/><p:notesSz cx="6858000" cy="9144000"/></p:presentation>""")
        deck.writestr("ppt/slideMasters/slideMaster1.xml", """<?xml version="1.0" encoding="UTF-8"?><p:sldMaster xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr></p:spTree></p:cSld><p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/></p:sldMaster>""")
        for index, slide in enumerate(slides, start=1):
            deck.writestr(f"ppt/slides/slide{index}.xml", minimal_slide_xml(slide))


def main() -> None:
    parser = project_arg_parser(
        "Assemble a V1/V1.5 PPTX with bitmap assets, native text, and native shapes.",
        inputs="project_state.json with confirmation gates set, layer_manifest.json, optional asset_registry.json, and bitmap assets.",
        outputs="output/deck_v1.pptx or the path supplied by --output.",
    )
    parser.add_argument("--output", type=Path, help="Output PPTX path. Defaults to deck_v1.pptx or deck_v1_5.pptx by state version.")
    args = parser.parse_args()
    project = args.project
    state = load_state(project)
    require_confirmations(state)
    manifest = load_manifest(project)
    is_v15 = state.get("version") == "v1.5" or (project / "asset_registry.json").exists()
    if args.output:
        output = args.output if args.output.is_absolute() else project / args.output
    elif state.get("version") == "v1.5":
        output = project / "output" / "deck_v1_5.pptx"
    else:
        output = project / "output" / "deck_v1.pptx"
    if is_v15:
        require_v1_5_assets(project, manifest)
    if not add_with_python_pptx(project, manifest, output):
        if is_v15:
            raise SystemExit("V1.5 assembly requires python-pptx image insertion; refusing placeholder-only fallback.")
        write_minimal_pptx(manifest, output)
    if is_v15:
        validate_v1_5_pptx_images(output, manifest)
    update_state(
        project,
        status="assembled",
        stage="assembled",
        artifact_key="pptx",
        artifact_path=output,
        next_step="Run QA before review.",
    )
    print(output)


if __name__ == "__main__":
    main()
