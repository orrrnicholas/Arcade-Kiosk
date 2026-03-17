# Customization Guide

## Configuration First
Most behavior is controlled in `config.py`:
- display resolution and fullscreen
- simulation vs hardware mode
- initial credits and available variants
- ticket printer behavior

## Visual Customization
### Colors and UI
- Primary arcade colors are centralized in `display/arcade_renderer.py` (`ArcadeColors`).
- Keep contrast high for readability at distance.

### Card Art
- Card-back art is loaded automatically from `back.png` in the project root (preferred), or fallback paths `assets/cards/back.png` and `assets/cards/card_back.png`.
- Face art is loaded automatically from `assets/cards/` using names like `ace_hearts.png`, `2_spades.png`, `10_diamonds.png`, or `jack_clubs.png`.
- Variant-specific faces are supported in `assets/cards/variants/<variant_name>/` where `<variant_name>` is lowercase with underscores (example: `full_pay_deuces_wild`).
- For Deuces Wild only, rank-2 banner overrides are supported with names like `2_hearts_dw.png`, `2_hearts_deuces_wild.png`, `2_hearts_banner.png`, or `2_hearts_deuces_banner.png` (also works inside variant folder).
- If an image is missing, rendering falls back to built-in card drawing so partial art packs are safe.

## Audio Customization
- Place sound files in `assets/sounds/`.
- Filenames should map to expected effect names used by `SoundManager`.
- Validate levels so payout sounds do not clip.

## Gameplay Customization
### Variants
- Add variant paytables in `game/paytables.py`.
- Register in config and factory map.

### Hand counts and pacing
- Update multihand options in config.
- Tune animation speeds carefully for 50/100 hand modes.

## Achievement Customization
- Edit definitions in `game/achievements.py`.
- Add or adjust unlock conditions in `evaluate_session`.

## Advanced Stats View
- Add new tabs/modes in `display/advanced_features.py`.
- Add key bindings in `main.py` event loop.

## Safe Customization Workflow
1. Make one logical change at a time.
2. Run targeted tests for touched subsystem.
3. Run full suite before deployment.
4. Perform quick manual smoke test in app window.
