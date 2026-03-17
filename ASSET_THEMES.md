# Asset Theme System Guide

## Overview

The Arcade Kiosk now supports multiple asset themes for playing cards and slot machine symbols. This makes it easy to switch between different visual styles - perfect for building custom cabinets with personalized artwork or standard cabinets with classic designs.

## Quick Start

### Switching Themes

Open [config.py](config.py) and change the `ASSET_THEME` setting:

```python
# Use basic/classic assets
ASSET_THEME = "basic"

# Use custom Mocha theme
ASSET_THEME = "mocha"

# Use default assets only (no theme override)
ASSET_THEME = None
```

### Theme Structure

```
themes/
├── README.md
├── basic/                    # Classic casino styling
│   ├── cards/
│   │   ├── ace_hearts.png
│   │   ├── king_spades.png
│   │   ├── ...
│   │   └── variants/        # Game-specific overrides
│   │       ├── deuces_wild/
│   │       └── jacks_or_better/
│   └── slots/
│       ├── cherry.png
│       ├── bar.png
│       └── ...
└── mocha/                    # Custom theme (e.g., featuring Mocha the dog)
    ├── cards/
    │   └── ... (same structure as basic)
    └── slots/
        └── ... (same structure as basic)
```

## How It Works

### Priority Order

When loading an asset, the system checks locations in this order:

**For Playing Cards:**
1. `themes/<ASSET_THEME>/cards/variants/<game_variant>/` (if playing Deuces Wild, Jacks or Better, etc.)
2. `themes/<ASSET_THEME>/cards/`
3. `assets/cards/variants/<game_variant>/` (fallback)
4. `assets/cards/` (fallback)
5. Text-based rendering (if no images found)

**For Slot Symbols:**
1. `themes/<ASSET_THEME>/slots/`
2. `assets/slots/` (fallback)
3. `artwork/` (legacy fallback)
4. Text-based rendering (if no images found)

### Partial Themes

You don't need to provide every single asset in your theme! The system automatically falls back to default assets for any missing files.

**Example: Face Cards Only Theme**
```
themes/mocha/cards/
├── ace_hearts.png         ✓ Custom Mocha artwork
├── king_hearts.png        ✓ Custom Mocha artwork
├── queen_hearts.png       ✓ Custom Mocha artwork
└── jack_hearts.png        ✓ Custom Mocha artwork
# Other cards use defaults from assets/cards/
```

**Example: Jackpot Symbol Only**
```
themes/mocha/slots/
└── stallion.png           ✓ Mocha's face as the jackpot!
# Other symbols use defaults from assets/slots/
```

## Creating Your Own Theme

### Step 1: Create Theme Directories

```powershell
# Windows PowerShell
mkdir themes\my_theme\cards
mkdir themes\my_theme\slots
```

```bash
# Linux/Mac/WSL
mkdir -p themes/my_theme/cards
mkdir -p themes/my_theme/slots
```

### Step 2: Add Your Custom Assets

**Playing Cards** (see [assets/cards/EXPECTED_FILENAMES.txt](assets/cards/EXPECTED_FILENAMES.txt)):
- Required naming: `<rank>_<suit>.png`
- Example: `ace_hearts.png`, `10_spades.png`, `queen_diamonds.png`
- Suits: hearts, diamonds, clubs, spades
- Ranks: ace, 2-10, jack, queen, king

**Slot Symbols** (see [assets/slots/EXPECTED_FILENAMES.txt](assets/slots/EXPECTED_FILENAMES.txt)):
- Core symbols: `bar.png`, `cherry.png`, `red_7.png`, `double_diamond.png`, etc.
- Black Stallion: `lemon.png`, `orange.png`, `plum.png`, `wild.png`, `stallion.png`

### Step 3: Configure Theme in config.py

```python
ASSET_THEME = "my_theme"
```

### Step 4: Test Your Theme

Run the kiosk and verify your custom assets appear correctly:

```bash
python main.py
```

## Special Features

### Game Variant Overrides

Different poker games can use different card designs:

```
themes/mocha/cards/variants/
├── deuces_wild/
│   ├── 2_hearts.png        # Special "Wild" banner for 2s
│   ├── 2_diamonds.png
│   ├── 2_clubs.png
│   └── 2_spades.png
└── jacks_or_better/
    ├── jack_hearts.png     # Emphasized face cards
    └── ...
```

### Deuces Wild Banner Art

For Deuces Wild specifically, you can use special banner filenames:
- `2_hearts_dw.png` or `2_hearts_deuces_wild.png`
- `2_hearts_banner.png` or `2_hearts_deuces_banner.png`

These override the standard 2 cards to show dramatic "WILD" artwork.

### Card Back Design

Customize the card back shown during dealing animations:

```
themes/mocha/cards/
└── back.png               # Custom card back design
```

## Use Cases

### Use Case 1: Personal Cabinet with Custom Art

You've designed a cabinet featuring your dog Mocha:

```python
# config.py
ASSET_THEME = "mocha"
```

- Face cards feature Mocha in various poses
- Slot symbols include Mocha's favorite toys and treats
- Personal, unique, one-of-a-kind cabinet

### Use Case 2: Commercial Cabinet with Classic Style

Building cabinets to sell to others:

```python
# config.py
ASSET_THEME = "basic"
```

- Professional, timeless casino styling
- Standard playing cards everyone recognizes
- Classic slot machine symbols (cherries, bars, 7s)

### Use Case 3: Mix and Match

Theme has some custom assets, falls back to defaults:

```python
# config.py
ASSET_THEME = "mocha"
```

```
themes/mocha/
├── cards/
│   └── (empty - uses default cards)
└── slots/
    ├── stallion.png       # Only custom jackpot symbol
    └── wild.png           # Only custom wild symbol
```

Result: Standard playing cards, mostly standard slots, but Mocha appears as the big jackpot!

## Asset Specifications

### Recommended Image Formats

- **Format:** PNG with transparency (alpha channel)
- **Card dimensions:** 500x700 pixels minimum (maintains 5:7 aspect ratio)
- **Slot symbol dimensions:** Square format recommended (500x500 pixels)
- **Color depth:** 32-bit RGBA

### Performance Tips

- Compress images to reduce file size (use tools like TinyPNG)
- Avoid extremely large images (>2000px) - they'll be scaled down anyway
- On Raspberry Pi, keep total asset size reasonable (<50MB per theme)

## Troubleshooting

### Theme Assets Not Loading

**Problem:** Set `ASSET_THEME = "mocha"` but still seeing default cards.

**Solution:**
1. Verify theme directory exists: `themes/mocha/`
2. Check file names exactly match expected format (lowercase, underscores)
3. Ensure files are PNG format
4. Check file permissions (should be readable)

### Partial Loading

**Problem:** Some custom assets show, others don't.

**Solution:** This is normal! The system falls back to defaults for missing files. To verify which assets are loading:
- Check console/terminal for any file loading errors
- Verify file names match expected format exactly

### Performance Issues

**Problem:** Game runs slowly with custom high-resolution assets.

**Solution:**
1. Reduce image file sizes (compress or resize)
2. On Raspberry Pi, consider using lower-resolution assets
3. Check [config.py](config.py) performance settings:
   ```python
   CARD_IMAGE_USE_FAST_SCALE = True
   CACHE_CARD_FACES = True
   ```

## Examples

### Example 1: Minimalist Theme

Only customize the most visible elements:

```
themes/simple/
├── cards/
│   ├── back.png           # Custom card back only
│   └── variants/
│       └── deuces_wild/
│           ├── 2_hearts_banner.png
│           ├── 2_diamonds_banner.png
│           ├── 2_clubs_banner.png
│           └── 2_spades_banner.png
└── slots/
    ├── stallion.png       # Big jackpot symbol
    └── pinball.png        # Bonus trigger symbol
```

### Example 2: Complete Custom Theme

Full customization for a branded cabinet:

```
themes/branded/
├── cards/
│   ├── All 52 cards with custom artwork
│   ├── back.png
│   └── variants/
│       ├── deuces_wild/  # Custom for each game
│       ├── jacks_or_better/
│       └── double_double_bonus/
└── slots/
    └── All slot symbols with custom artwork
```

## Migration Guide

### Moving Existing Custom Assets to Themes

If you already have custom assets in `assets/cards/` or `assets/slots/`:

1. **Create your theme directory:**
   ```bash
   mkdir -p themes/my_custom/cards
   mkdir -p themes/my_custom/slots
   ```

2. **Copy your custom assets:**
   ```bash
   # Copy custom cards
   cp assets/cards/ace_hearts.png themes/my_custom/cards/
   # ... copy other custom files ...
   
   # Copy custom slot symbols
   cp assets/slots/stallion.png themes/my_custom/slots/
   # ... copy other custom files ...
   ```

3. **Keep defaults in assets/:**
   Leave the original default assets in `assets/cards/` and `assets/slots/` as fallbacks.

4. **Update config:**
   ```python
   ASSET_THEME = "my_custom"
   ```

## See Also

- [assets/cards/EXPECTED_FILENAMES.txt](assets/cards/EXPECTED_FILENAMES.txt) - Complete list of card filenames
- [assets/slots/EXPECTED_FILENAMES.txt](assets/slots/EXPECTED_FILENAMES.txt) - Complete list of slot symbol filenames
- [assets/cards/variants/README.md](assets/cards/variants/README.md) - Game variant overrides
- [config.py](config.py) - Configuration file
- [CUSTOMIZATION.md](docs/CUSTOMIZATION.md) - General customization guide
