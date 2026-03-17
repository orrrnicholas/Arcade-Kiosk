# Pinball Bonus Artwork Guide (Phase 1)

This guide defines exactly what to draw for `assets/pinball_bonus/` and the recommended PNG sizes.

The renderer already supports missing files with fallback drawing, so you can deliver assets in stages.

## Canvas + Placement Reference

The pinball bonus board renders into this rectangle:

- Board size on screen: **840 x 600 px**
- Board top-left: dynamic, but always centered horizontally
- All bonus artwork should be authored to align with this 840x600 coordinate space

Normalized pocket centers used by code (x, y in 0..1 across 840x600):

- `C15`: (0.40, 0.20)
- `C25`: (0.62, 0.21)
- `C40`: (0.31, 0.36)
- `C80`: (0.53, 0.36)
- `C60`: (0.70, 0.36)
- `C100`: (0.36, 0.52)
- `C5`: (0.54, 0.52)
- `C10`: (0.70, 0.52)
- `B25`: (0.38, 0.73)
- `B50`: (0.45, 0.78)
- `B100`: (0.55, 0.79)
- `B500`: (0.66, 0.77)
- `B1000`: (0.74, 0.71)

Plunger area anchor:

- Base anchor: approx (0.92, 0.90) in board space

## Required Files (High Impact)

Create these first for the biggest visual upgrade.

1. `playfield_base.png`
- Recommended size: **840x600**
- Type: RGBA PNG
- Contains: full painted board art, lanes, inserts, metal rails, playfield plastics, background gradients
- Should NOT include: moving ball, dynamic highlights, blinking effects

2. `pocket_off.png`
- Recommended size: **78x44**
- Type: RGBA PNG with transparent background
- Contains: unlit pocket cup style (metal rim + dark interior)
- Center of sprite should align to pocket center

3. `pocket_lit.png`
- Recommended size: **78x44**
- Type: RGBA PNG
- Contains: lit/hot state for active pocket (warm amber/red glow)

4. `ball.png`
- Recommended size: **24x24**
- Type: RGBA PNG
- Contains: chrome pinball with subtle reflections and gradient shading

5. `spring.png`
- Recommended size: **40x68**
- Type: RGBA PNG
- Contains: plunger spring housing and/or coiled spring look

## Optional Files (Polish)

1. `playfield_overlay.png`
- Recommended size: **840x600**
- Type: RGBA PNG
- Contains: glass glare streaks, subtle smudges, top-layer reflections
- Keep opacity low so gameplay remains readable

2. `ui_panel_metal.png`
- Recommended size: **300x266**
- Type: RGBA PNG
- Contains: metallic panel for shots/bonus text area on left

3. `plunger_handle.png`
- Recommended size: **36x18**
- Type: RGBA PNG
- Contains: handle cap/knob for plunger top

4. `ball_specular.png`
- Recommended size: **10x10**
- Type: RGBA PNG
- Contains: tiny white highlight/glint to layer on top of `ball.png`

## Pocket-Specific Overrides (Optional)

If you want each pocket to be unique, create these pairs. If missing, renderer uses generic `pocket_off.png` / `pocket_lit.png`.

- `pocket_C5_off.png`, `pocket_C5_lit.png`
- `pocket_C10_off.png`, `pocket_C10_lit.png`
- `pocket_C15_off.png`, `pocket_C15_lit.png`
- `pocket_C25_off.png`, `pocket_C25_lit.png`
- `pocket_C40_off.png`, `pocket_C40_lit.png`
- `pocket_C60_off.png`, `pocket_C60_lit.png`
- `pocket_C80_off.png`, `pocket_C80_lit.png`
- `pocket_C100_off.png`, `pocket_C100_lit.png`
- `pocket_B25_off.png`, `pocket_B25_lit.png`
- `pocket_B50_off.png`, `pocket_B50_lit.png`
- `pocket_B100_off.png`, `pocket_B100_lit.png`
- `pocket_B500_off.png`, `pocket_B500_lit.png`
- `pocket_B1000_off.png`, `pocket_B1000_lit.png`

Recommended size for all pocket-specific files: **78x44**.

## Art Style Specifications (for realism)

- Theme: classic casino pinball insert style (chrome, enamel, warm incandescent glow)
- Lighting direction: choose one consistent direction (example: top-left)
- Materials:
  - Metal: soft brushed highlights, not mirror-like chrome everywhere
  - Plastic inserts: slight translucency with saturated cores
  - Painted board: mild grain/noise so it feels physical
- Contrast: readable at kiosk distance (2-6 feet)
- Avoid tiny text baked into playfield unless necessary

## Safe-Area Rules

Keep these areas clean so UI text remains legible:

- Left status panel zone inside board: roughly x=14..314, y=44..310 (board-local px)
- Avoid bright busy details directly behind the status text lines
- Keep pocket center interiors darker than labels so rendered value numbers remain visible

## Export Rules

- Format: PNG RGBA
- Color space: sRGB
- Compression: standard lossless PNG
- Background: transparent for object sprites; opaque for `playfield_base.png`
- File names: exact spelling/case from this guide

## Suggested Production Workflow

1. Deliver `playfield_base.png` first
2. Deliver generic pockets (`pocket_off/lit`) second
3. Deliver `ball.png` + `spring.png`
4. Deliver `playfield_overlay.png` and `ui_panel_metal.png`
5. Optionally replace generic pockets with per-pocket variants

## Quick QA Checklist

- No unwanted opaque box edges around transparent sprites
- Pockets visually centered when rendered
- Ball still readable over bright and dark regions
- Overlay does not reduce text readability
- All filenames exactly match expected names
