# Renderer Policy

Route by edit intent.

- `background_atmosphere`: `bitmap_fullpage`, not editable.
- `hero_visual`: `bitmap_region`, replaceable.
- `title_text`: `native_text`, editable.
- `body_text`: `native_text`, editable.
- `caption_label`: `native_text`, editable.
- `footer_text`: `native_text`, editable.
- `page_number`: `native_text`, editable.
- `container_system`: `native_shape`, editable.
- `divider`: `native_shape`, editable.
- `flow_box`: `native_shape`, editable.
- `logo_footer_page_number`: `template_element` or `native_text`.

Never route normal body content to a bitmap renderer in V1.
