# Asset Themes

This directory contains different asset themes for cards and slot symbols.

## How It Works

The kiosk can use different visual themes for playing cards and slot machine symbols. Configure which theme to use in `config.py`:

```python
ASSET_THEME = "basic"  # or "mocha" or None
```

## Theme Structure

Each theme should have two subdirectories:

- `themes/<theme_name>/cards/` - Playing card images
  - Files should match the naming convention in `assets/cards/EXPECTED_FILENAMES.txt`
  - Example: `ace_hearts.png`, `king_spades.png`, etc.
  
- `themes/<theme_name>/slots/` - Slot symbol images
  - Files should match the naming convention in `assets/slots/EXPECTED_FILENAMES.txt`
  - Example: `cherry.png`, `bar.png`, `red_7.png`, etc.

## Available Themes

### basic
Classic playing cards and traditional slot machine symbols. Use this theme for standard arcade cabinets.

### mocha
Custom theme with personalized artwork (e.g., featuring Mocha the dog). Use this for personal/custom cabinets.

## Creating Your Own Theme

1. Create a new directory: `themes/your_theme_name/`
2. Add subdirectories: `cards/` and `slots/`
3. Add your custom images following the expected filenames
4. Update `config.py` to use your theme: `ASSET_THEME = "your_theme_name"`

## Fallback Behavior

The system uses a smart fallback system:
1. First checks: `themes/<ASSET_THEME>/cards/` or `themes/<ASSET_THEME>/slots/`
2. Then checks: `assets/cards/` or `assets/slots/` (original location)
3. If no image found: Uses text-based rendering

This means you don't need to provide every single image in your custom theme - missing images will automatically fall back to the default assets.

## Game Variant Overrides

Card themes also support game-specific variants (for Deuces Wild, Jacks or Better, etc.):
- `themes/<theme_name>/cards/variants/deuces_wild/`
- `themes/<theme_name>/cards/variants/jacks_or_better/`

These work the same as in `assets/cards/variants/`.
