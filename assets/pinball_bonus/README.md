# Pinball Bonus Art (Phase 1)

This folder contains optional art assets used by `display/slot_renderer.py` for the slot pinball bonus view.

If a file is missing, the game automatically falls back to the existing procedural drawing path, so you can add assets incrementally.

## Recommended art targets

- `playfield_base.png`: 840x600 authored with all static board detail.
- `playfield_overlay.png`: 840x600 transparent PNG for glass highlights/reflections.
- `ui_panel_metal.png`: around 300x266 metal texture panel for the left status area.
- `pocket_*`: around 78x44 each with transparent background.
- `spring.png`: around 40x68.
- `plunger_handle.png`: around 36x18.
- `ball.png`: around 24x24.
- `ball_specular.png`: around 10x10.

## Notes

- Keep all images as PNG with alpha.
- The renderer scales assets at runtime to the configured target size.
- Use `EXPECTED_FILENAMES.txt` as the authoritative naming list.
