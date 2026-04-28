# QA Rules

V1 QA must check:

- Required artifacts exist.
- `layer_manifest.json` is valid JSON and has slides.
- Manifest canvas, slide, and layer fields are present.
- Every layer bbox stays inside the canvas.
- Native text boxes have a rough text-fit check.
- Text roles use `native_text`.
- Native shape roles use `native_shape`.
- Required confirmation gates were satisfied before assembly.
- `output/deck_v1.pptx` exists after assembly.
- `review.html` exists after review build when that stage has run.

Failures set `qa_report.json.status` to `failed`; warnings set it to `passed_with_warnings`.
