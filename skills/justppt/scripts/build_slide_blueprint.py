from __future__ import annotations

import json

from _justppt_common import brief_text, infer_title, load_json, load_state, project_arg_parser, update_state, write_text


def slide_type(index: int, total: int) -> str:
    if index == 1:
        return "cover"
    if index == total:
        return "summary"
    if index == 2 and total > 3:
        return "toc"
    return "body"


def main() -> None:
    parser = project_arg_parser(
        "Build a V1 slide_blueprint.md.",
        inputs="project_state.json, inputs/brief.md, and optional user_plan_normalized.json.",
        outputs="slide_blueprint.md.",
    )
    parser.add_argument("--slides", type=int, default=3)
    args = parser.parse_args()

    project = args.project
    state = load_state(project)
    text = brief_text(project, state)
    title = infer_title(text)

    normalized_path = project / "user_plan_normalized.json"
    if normalized_path.exists():
        normalized = load_json(normalized_path)
        source_slides = normalized.get("slides", [])[: args.slides]
        slides = []
        for index, source in enumerate(source_slides, start=1):
            slides.append(
                {
                    "slide_id": f"S{index:02d}",
                    "slide_type": source.get("slide_type", slide_type(index, len(source_slides))),
                    "title": source.get("title") or f"{title} {index}",
                    "message_goal": source.get("message_goal") or source.get("title", ""),
                    "content_blocks": {
                        "title": source.get("title") or f"{title} {index}",
                        "key_points": source.get("content_blocks", [])[:3] or [source.get("message_goal", "")],
                        "footer": "justppt V1",
                    },
                    "visual_intent": "Use placeholder visual layers; keep body text editable.",
                    "layout_hint": "Native text over simple native containers.",
                    "editable_priority": {
                        "title": "high",
                        "body": "high",
                        "hero_visual": "medium",
                        "background": "low",
                    },
                    "risk_notes": source.get("missing_evidence", []),
                }
            )
    else:
        total = max(1, args.slides)
        defaults = [
            (title, "Set the topic and expectation."),
            ("Why This Matters", "Clarify the opportunity and urgency."),
            ("Proposed Direction", "Show the practical path forward."),
            ("Execution Plan", "Explain how the work can move."),
            ("Next Steps", "Close with a clear action."),
        ]
        slides = []
        for index in range(1, total + 1):
            label, goal = defaults[min(index - 1, len(defaults) - 1)]
            slides.append(
                {
                    "slide_id": f"S{index:02d}",
                    "slide_type": slide_type(index, total),
                    "title": label,
                    "message_goal": goal,
                    "content_blocks": {
                        "title": label,
                        "key_points": [
                            goal,
                            "Keep this page editable in PPT.",
                            "Use image placeholders only for visual atmosphere.",
                        ],
                        "footer": "justppt V1",
                    },
                    "visual_intent": "Simple hybrid slide with placeholder visual and native text.",
                    "layout_hint": "Title and body on the left, hero or supporting visual on the right.",
                    "editable_priority": {
                        "title": "high",
                        "body": "high",
                        "hero_visual": "medium",
                        "background": "low",
                    },
                    "risk_notes": [],
                }
            )

    payload = {"schema_version": "justppt-slide-blueprint-v1", "slides": slides}
    md = "# Slide Blueprint\n\n```json\n" + json.dumps(payload, ensure_ascii=False, indent=2) + "\n```\n"
    path = project / "slide_blueprint.md"
    write_text(path, md)
    update_state(
        project,
        status="slide_blueprint_ready",
        stage="slide_blueprint_ready",
        artifact_key="slide_blueprint",
        artifact_path=path,
        next_step="Ask the user to confirm slide_blueprint, then build layer_manifest.json.",
    )
    print(path)


if __name__ == "__main__":
    main()
