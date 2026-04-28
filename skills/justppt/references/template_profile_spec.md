# Template Profile Spec

V1 template profiling is intentionally basic.

Required fields:

- `schema_version`
- `source`
- `canvas`
- `theme_colors`
- `fonts`
- `safe_zones`
- `fixed_elements`
- `inheritance_level`
- `risk_notes`

Inheritance levels:

- `strict`: use only when the template is clean and explicit.
- `guided`: default when a real template exists.
- `loose`: default when no template exists or the template is inconsistent.

If parsing fails, write a valid profile with risk notes instead of aborting the whole workflow.
