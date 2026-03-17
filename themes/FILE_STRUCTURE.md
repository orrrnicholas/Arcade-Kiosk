# Asset Theme File Structure Template

## Complete Theme Structure

```
themes/
├── README.md                                    # Theme system documentation
├── QUICK_START.md                               # Quick reference guide
│
├── basic/                                       # Standard/Classic theme
│   ├── cards/
│   │   ├── README.md
│   │   ├── back.png                            # Card back (optional)
│   │   ├── ace_hearts.png                      # Playing cards
│   │   ├── 2_hearts.png
│   │   ├── 3_hearts.png
│   │   ├── ... (all 52 cards)
│   │   └── variants/                           # Game-specific overrides
│   │       ├── deuces_wild/
│   │       │   ├── 2_hearts_banner.png
│   │       │   ├── 2_diamonds_banner.png
│   │       │   ├── 2_clubs_banner.png
│   │       │   └── 2_spades_banner.png
│   │       ├── jacks_or_better/
│   │       │   └── (optional game-specific cards)
│   │       └── double_double_bonus/
│   │           └── (optional game-specific cards)
│   └── slots/
│       ├── README.md
│       ├── bar.png                             # Core slot symbols
│       ├── double_bar.png
│       ├── triple_bar.png
│       ├── cherry.png
│       ├── red_7.png
│       ├── double_diamond.png
│       ├── pinball.png
│       ├── lemon.png                           # Black Stallion symbols
│       ├── orange.png
│       ├── plum.png
│       ├── wild.png
│       └── stallion.png
│
└── mocha/                                       # Custom theme (your dog!)
    ├── cards/
    │   ├── README.md
    │   ├── back.png                            # (Optional) Custom card back
    │   ├── ace_hearts.png                      # (Optional) Custom cards
    │   ├── king_hearts.png
    │   ├── queen_hearts.png
    │   ├── jack_hearts.png
    │   └── ... (add as many or as few as you want!)
    │   └── variants/                           # (Optional) Game variants
    │       └── deuces_wild/
    │           └── 2_hearts_banner.png         # Mocha as a wild card!
    └── slots/
        ├── README.md
        ├── stallion.png                        # Mocha's face as jackpot!
        ├── cherry.png                          # Mocha's favorite treat
        └── ... (add as many or as few as you want!)
```

## What You MUST Do

1. **Create theme folders** (already done if you followed the setup):
   - `themes/basic/cards/`
   - `themes/basic/slots/`
   - `themes/mocha/cards/`
   - `themes/mocha/slots/`

2. **Add your images** to the appropriate folders:
   - Basic theme: Standard casino-style graphics
   - Mocha theme: Your custom Mocha artwork

3. **Set ASSET_THEME in config.py**:
   ```python
   ASSET_THEME = "basic"   # for standard cabinets
   # or
   ASSET_THEME = "mocha"   # for your personal cabinet
   ```

## What You DON'T Have to Do

- **You don't need all 52 cards** - missing cards fall back to defaults
- **You don't need all slot symbols** - missing symbols fall back to defaults
- **You don't need variant folders** - they're optional enhancements
- **You don't need card backs** - there's a default if none provided

## Minimal Themes

### Minimal "mocha" Theme (Just the Jackpot!)

```
themes/mocha/
├── cards/                    # Empty - uses defaults
└── slots/
    └── stallion.png         # Only this one custom image!
```

Result: Everything is standard except Mocha appears as the big jackpot symbol!

### Face Cards Only Theme

```
themes/mocha/
├── cards/
│   ├── ace_hearts.png
│   ├── ace_diamonds.png
│   ├── ace_clubs.png
│   ├── ace_spades.png
│   ├── king_hearts.png
│   ├── king_diamonds.png
│   ├── king_clubs.png
│   ├── king_spades.png
│   ├── queen_hearts.png
│   ├── queen_diamonds.png
│   ├── queen_clubs.png
│   ├── queen_spades.png
│   ├── jack_hearts.png
│   ├── jack_diamonds.png
│   ├── jack_clubs.png
│   └── jack_spades.png
└── slots/                   # Empty - uses defaults
```

Result: Only face cards are custom, number cards use standard graphics!

## Next Steps

1. Copy or create your image files in the theme folders
2. Test by setting `ASSET_THEME` in config.py
3. Run the game: `python main.py`
4. Switch between themes by changing the config setting

## Need Help?

- **File naming:** See `assets/cards/EXPECTED_FILENAMES.txt` and `assets/slots/EXPECTED_FILENAMES.txt`
- **Full documentation:** See `ASSET_THEMES.md`
- **Quick reference:** See `themes/QUICK_START.md`
