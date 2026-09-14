# Quick Start Guide

## First Time Setup

1. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Test your setup:**
   ```bash
   python tests/test_setup.py
   ```

3. **Run the game:**
   ```bash
   python main.py
   ```

## Using the Menu System

The game starts with an arcade-style menu:

1. **Select Number of Hands** (left sidebar):
   - Single Hand, Triple Play, Five Play, or Ten Play

2. **Select Game Variant** (center):
   - Click on a game tile (Deuces Wild or Double Double Bonus)

3. **Select Denomination** (bottom):
   - 1¢, 5¢, 25¢, $1, or $5 per credit

4. **Click START GAME** to begin!

## Quick Reference

### Keyboard Controls
- **1-5**: Hold cards
- **B**: Bet one credit
- **M**: Max bet (auto-deals)
- **D**: Deal/Draw
- **C**: Cashout
- **ESC**: Return to menu (from IDLE) / Quit (from menu)
- **Click MENU button** (top right): Return to menu

### Mouse Controls
- **Click cards**: Toggle hold
- **Click menu items**: Select options
- **Click MENU button**: Return to game selection

### How to Play
1. Press **B** to bet (or **M** for max bet)
2. Press **D** to deal
3. Click cards or press **1-5** to hold
4. Press **Enter** to draw
5. Collect winnings!

### Customization
- Edit `config.py` to change settings
- Add sound files to `assets/sounds/`
- See README.md for full customization guide

## Deployment to Raspberry Pi

1. Copy entire project folder to Raspberry Pi
2. Install dependencies:
   ```bash
   sudo apt-get install python3-pygame python3-numpy python3-venv
   python3 -m venv .venv
   . .venv/bin/activate
   pip install -r requirements.txt
   ```
3. Edit `config.py`:
   - Set `FULLSCREEN = True`
   - Keep `SIMULATION_MODE = True` for USB game-controller encoders
4. Test with: `python3 main.py`
5. For a one-card RetroPie cabinet, follow [BEGINNER_PI_SETUP_GUIDE.md](BEGINNER_PI_SETUP_GUIDE.md) and run `bash pi/install_retropie_port.sh`
6. Use [RASPBERRY_PI_DEPLOYMENT.md](RASPBERRY_PI_DEPLOYMENT.md) only for a Raspberry Pi OS kiosk-only installation

## Need Help?

- Read the full README.md
- Check code comments (heavily documented)
- All TODOs are marked for future features
