# Card Art Starter Template

This folder is ready for your custom card pack.

## Required / Supported Locations
- Preferred global card back: place `back.png` in project root.
- Optional fallback card back: `assets/cards/back.png`.
- Global face art: `assets/cards/<filename>.png`.
- Variant face art overrides: `assets/cards/variants/<variant_name>/<filename>.png`.

## Variant Folder Names
- `jacks_or_better`
- `double_bonus`
- `double_double_bonus`
- `full_pay_deuces_wild`
- `nsud_deuces_wild`
- `joker_poker`

## Filename Conventions
- Face cards use words: `ace`, `king`, `queen`, `jack`
- Number cards use numerals: `10`, `9`, ..., `2`
- Suits are lowercase words: `hearts`, `diamonds`, `clubs`, `spades`
- Format: `<rank>_<suit>.png` (example: `ace_hearts.png`, `10_spades.png`)

See `EXPECTED_FILENAMES.txt` for the full list.
