from __future__ import annotations

import re

from _justppt_common import brief_text, infer_title, load_state, project_arg_parser, update_state, write_json, write_text


def split_points(text: str) -> list[str]:
    points: list[str] = []
    for line in text.splitlines():
        clean = re.sub(r"^[#*\-\d.\s]+", "", line).strip()
        if clean and len(clean) > 2:
            points.append(clean[:120])
    return points[:8]


def main() -> None:
    parser = project_arg_parser(
        "Normalize user content or planning into V1 artifacts.",
        inputs="project_state.json and inputs/brief.md when present.",
        outputs="content_report.md for topic/material input, or user_plan_normalized.json for outline/page-plan input.",
    )
    parser.add_argument("--input-mode", choices=["topic", "outline", "page-plan", "materials"], default="topic")
    args = parser.parse_args()

    project = args.project
    state = load_state(project)
    text = brief_text(project, state)
    title = infer_title(text)
    points = split_points(text) or ["Clarify the opportunity", "Show the proposed solution", "Close with next steps"]

    if args.input_mode in {"outline", "page-plan"}:
        slides = []
        for index, point in enumerate(points[:6], start=1):
            slides.append(
                {
                    "slide_id": f"S{index:02d}",
                    "slide_type": "cover" if index == 1 else "body",
                    "title": title if index == 1 else point,
                    "message_goal": point,
                    "content_blocks": [point],
                    "density": "medium",
                    "missing_evidence": [],
                    "rendering_notes": {
                        "image_suitable": index == 1,
                        "chart_suitable": False,
                        "native_text_required": True,
                    },
                }
            )
        path = project / "user_plan_normalized.json"
        write_json(
            path,
            {
                "schema_version": "justppt-user-plan-normalized-v1",
                "input_mode": args.input_mode,
                "summary": f"Normalized user plan for {title}",
                "slides": slides,
                "risk_notes": ["User plan preserved; confirm density and missing evidence before generation."],
            },
        )
        update_state(
            project,
            status="content_planned",
            stage="content_planned",
            artifact_key="user_plan_normalized",
            artifact_path=path,
            next_step="Ask the user to confirm the normalized plan.",
        )
        print(path)
        return

    report = f"""# Content Report

## Deck Goal

Create a V1 presentation about **{title}**.

## Audience

To be confirmed from the brief; default audience is business stakeholders.

## Narrative Spine

Start with the core topic, explain why it matters, show the proposed direction, and close with a concrete next step.

## Recommended Sections

1. Opening and framing
2. Context and opportunity
3. Proposed solution
4. Execution and next steps

## Candidate Slides

- S01 Cover: {title}
- S02 Context: {points[0]}
- S03 Solution: {points[1] if len(points) > 1 else points[0]}

## Visual Candidates

- Background atmosphere and hero visual may use image placeholders in V1.
- Titles, body text, page numbers, and footers must remain native PPT text.
- Simple containers and dividers should use native PPT shapes.

## Risk Notes

- Any precise data, sources, or claims need user confirmation.
- This content report must be confirmed before full PPTX assembly.
"""
    path = project / "content_report.md"
    write_text(path, report)
    update_state(
        project,
        status="content_planned",
        stage="content_planned",
        artifact_key="content_report",
        artifact_path=path,
        next_step="Ask the user to confirm content_plan before design work.",
    )
    print(path)


if __name__ == "__main__":
    main()
