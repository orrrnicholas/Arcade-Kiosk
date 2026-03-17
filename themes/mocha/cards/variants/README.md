# Mocha Theme - Card Variants

This folder contains game-specific card overrides for your Mocha theme.

## Structure

```
variants/
├── deuces_wild/          # Cards specific to Deuces Wild
├── jacks_or_better/      # Cards specific to Jacks or Better  
└── double_double_bonus/  # Cards specific to Double Double Bonus
```

## How It Works

When you play a specific game variant (like Deuces Wild), the system checks here FIRST before falling back to:
1. `themes/mocha/cards/` (your base theme cards)
2. `assets/cards/variants/<game>/` (default variant cards)
3. `assets/cards/` (default base cards)

## Example: Custom Deuces Wild 2s

For Deuces Wild, you might want the 2s to look extra special (wild cards!):

```
variants/deuces_wild/
├── 2_hearts.png       # Mocha with "WILD" banner
├── 2_diamonds.png
├── 2_clubs.png
└── 2_spades.png
```

These will ONLY show up when playing Deuces Wild. Other games use your regular 2s.

## Example: Emphasized Face Cards for Jacks or Better

```
variants/jacks_or_better/
├── jack_hearts.png    # Extra glowing Mocha-themed Jacks
├── jack_diamonds.png
├── jack_clubs.png
└── jack_spades.png
```

These emphasized Jacks only appear in Jacks or Better games.

## Important Notes

- **These folders are OPTIONAL** - you don't need any files here
- **Empty = uses base theme** - missing files fall back to `themes/mocha/cards/`
- **Partial sets OK** - customize just the cards you want (e.g., only 2s for Deuces Wild)
- **Works with fallbacks** - missing theme variants fall back to `assets/cards/variants/`

## Quick Start

1. Create custom card artwork for a specific game
2. Place files in the appropriate variant folder (e.g., `deuces_wild/`)
3. Use the same filenames as in `assets/cards/EXPECTED_FILENAMES.txt`
4. Play that game variant and see your custom cards!

## Leave Empty If...

- You want the same Mocha cards in all game types
- You're happy with the default variant overrides
- You're just getting started and want to keep it simple
