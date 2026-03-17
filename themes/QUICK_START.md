# Asset Theme Quick Reference

## How to Switch Between Basic and Custom (Mocha) Assets

### Option 1: Use Basic Assets (for cabinets you build for others)

1. Open `config.py`
2. Find the line with `ASSET_THEME`
3. Set it to:
   ```python
   ASSET_THEME = "basic"
   ```
4. Put standard playing card images in: `themes/basic/cards/`
5. Put standard slot symbols in: `themes/basic/slots/`

### Option 2: Use Mocha Assets (for your personal cabinet)

1. Open `config.py`
2. Find the line with `ASSET_THEME`
3. Set it to:
   ```python
   ASSET_THEME = "mocha"
   ```
4. Put your custom Mocha cards in: `themes/mocha/cards/`
5. Put your custom Mocha slot symbols in: `themes/mocha/slots/`

### Option 3: Use Default Assets Only

1. Open `config.py`
2. Set:
   ```python
   ASSET_THEME = None
   ```
3. This uses whatever is in `assets/cards/` and `assets/slots/`

## File Naming

### Playing Cards
- Format: `<rank>_<suit>.png`
- Examples: `ace_hearts.png`, `king_spades.png`, `10_diamonds.png`
- See complete list: `assets/cards/EXPECTED_FILENAMES.txt`

### Slot Symbols
- Examples: `cherry.png`, `bar.png`, `red_7.png`, `stallion.png`
- See complete list: `assets/slots/EXPECTED_FILENAMES.txt`

## Smart Fallback

**You don't need every file!** Missing files automatically use defaults from `assets/`.

Example: Put only your favorite custom symbols in `themes/mocha/slots/`, leave the rest empty. The system will use standard symbols for anything missing.

## Full Documentation

See [ASSET_THEMES.md](ASSET_THEMES.md) for complete details, examples, and troubleshooting.
