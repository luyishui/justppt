# Layer Manifest Spec

The V1 manifest uses a single `layer_manifest.json` file with a `slides` array.

Required top-level fields:

- `schema_version`
- `canvas`
- `slides`

Required slide fields:

- `slide_id`
- `slide_type`
- `title`
- `layers`

Required layer fields:

- `layer_id`
- `role`
- `renderer`
- `bbox`
- `editable`
- `z_index`

Allowed renderers:

- `bitmap_fullpage`
- `bitmap_region`
- `native_text`
- `native_shape`
- `template_element`

Text roles `title_text`, `body_text`, `caption_label`, `footer_text`, and `page_number` must use `native_text`.

`bbox` uses `[x, y, w, h]` in the `1792 x 1024 px` planning canvas.
