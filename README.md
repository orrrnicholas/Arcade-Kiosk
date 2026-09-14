# Video Poker Arcade Kiosk

[![CI](https://github.com/orrrnicholas/Arcade-Kiosk/actions/workflows/ci.yml/badge.svg)](https://github.com/orrrnicholas/Arcade-Kiosk/actions/workflows/ci.yml)
[![Release](https://github.com/orrrnicholas/Arcade-Kiosk/actions/workflows/release.yml/badge.svg)](https://github.com/orrrnicholas/Arcade-Kiosk/actions/workflows/release.yml)

A modular Python video poker arcade kiosk for Raspberry Pi touchscreen and arcade-button cabinets, with full PC simulation support for development and testing.

## Repository

- **GitHub:** https://github.com/orrrnicholas/Arcade-Kiosk
- **CI:** Runs `pytest` on pushes and pull requests
- **Release Packaging:** Builds a zip artifact on version tags and manual dispatch

## Features

### 🎮 Game Variants
- **Jacks or Better** - Classic high-pair qualifying game
- **Full-Pay Deuces Wild** - 2s are wild cards with full-pay schedule
- **NSUD Deuces Wild** - Not So Ugly Ducks payout schedule
- **Double Bonus** - Bonus payouts for key four-of-a-kind groups
- **Double Double Bonus** - Enhanced payouts for four-of-a-kind with kicker bonuses
- **Joker Poker** - Single Joker wild-card variant (Kings or Better pay qualifier)

### 🃏 Multihand Gameplay
- **Single Hand** - Traditional 1-hand play
- **Triple Play** - 3 hands per deal
- **Five Play** - 5 hands per deal
- **Ten Play** - 10 hands per deal
- **Authentic Multi-Hand Draw Logic** - One shared initial hand, then each hand draws from its own independent 47-card remainder deck

### 🕹️ Hardware Support
- **10 Physical Arcade Buttons** via USB game-controller encoder:
  - Hold 1-5 (select cards to keep)
  - Bet 1 Credit
  - Max Bet (5 credits)
   - Action / Deal/Draw
  - Cashout
   - Back / Service
- **15.6" Touchscreen** with built-in speakers
- **PC Simulation Mode** for testing without hardware

### 🎨 Display
- Adaptive layout for different hand counts
- Card highlighting for held cards
- Real-time credit/bet/payout display
- Interactive paytable viewer (summary/detail/odds/strategy)
- In-game tutorial system
- Payout celebration animation overlay
- Placeholder card graphics (easy to replace with custom artwork)

### 🔊 Audio
- Button click sound effects
- Win celebration sounds
- Tiered payout audio by win size
- Pygame mixer integration

### 📈 Player Progression
- Session statistics and career statistics tracking
- Achievement unlock system
- Session history viewer in advanced stats overlay

## Project Structure

```
Arcade-Kiosk/
├── main.py                     # Main entry point
├── config.py                   # Configuration settings
├── requirements.txt            # Python dependencies
├── README.md                   # This file
│
├── game/                       # Game logic module
│   ├── __init__.py
│   ├── deck.py                 # Card and Deck classes
│   ├── hand.py                 # Hand evaluation logic
│   ├── paytables.py            # Game variant paytables
│   └── poker_game.py           # Main game engine
│
├── hardware/                   # Hardware input module
│   ├── __init__.py
│   └── input_manager.py        # Input abstraction layer
│
├── display/                    # Display rendering module
│   ├── __init__.py
│   └── renderer.py             # Pygame renderer
│
├── audio/                      # Audio module
│   ├── __init__.py
│   └── sound_manager.py        # Sound effects manager
│
└── assets/                     # Asset files (created on first run)
    └── sounds/                 # Sound effects directory
        └── README.txt          # Instructions for adding sounds
```

## Installation

### PC Testing (Windows/Mac/Linux)

1. **Install Python 3.8 or higher**
   ```bash
   python --version
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the game**
   ```bash
   python main.py
   ```

### Raspberry Pi and RetroPie Deployment

For the recommended combined cabinet, use one SD card and flash the pre-made
RetroPie image. EmulationStation starts at boot and Arcade Kiosk appears under
**PORTS**:

```bash
cd ~/Arcade-Kiosk
bash pi/install_retropie_port.sh
```

Follow [docs/BEGINNER_PI_SETUP_GUIDE.md](docs/BEGINNER_PI_SETUP_GUIDE.md) from
the SD-card flashing step through cabinet acceptance testing. Do not download
or install RetroPie from GitHub for this setup.

For a kiosk-only Raspberry Pi OS installation:

1. **Install Python and dependencies**
   ```bash
   sudo apt-get update
   sudo apt-get install python3-pygame python3-numpy python3-venv
   python3 -m venv .venv
   . .venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Configure for kiosk mode**
   Edit `config.py`:
   ```python
   FULLSCREEN = True
   SIMULATION_MODE = True  # Required for USB keyboard/game-controller encoders
   ```

3. **Set up USB encoder**
   - Connect the buttons and joystick to the USB encoder
   - Run `python tools/controller_probe.py` on the Pi
   - Match its button numbers to `USB_CONTROLLER_BUTTON_MAPPINGS`
   - Buttons `0-9` are the current panel: button `7` is Deal/Draw and button `8` is Select/Start
   - Optional button `10` is reserved for the future Cashout/RetroPie Hotkey utility button
   - Keep `SIMULATION_MODE = True`; Pygame reads the encoder as a controller

4. **Install Raspberry Pi OS kiosk autostart**
   - Use [docs/RASPBERRY_PI_DEPLOYMENT.md](docs/RASPBERRY_PI_DEPLOYMENT.md)
   - Use [pi/launch_kiosk.sh](pi/launch_kiosk.sh) as the dedicated launcher
   - Run `sudo ./pi/install_kiosk.sh <desktop-user>` for labwc/Wayland autostart

5. **Optional direct GPIO wiring**
   - GPIO wiring is still an advanced path
   - See [docs/GPIO_IMPLEMENTATION.md](docs/GPIO_IMPLEMENTATION.md) before changing `SIMULATION_MODE`

## Controls

### Keyboard Controls (Simulation Mode)

| Key | Action |
|-----|--------|
| 1-5 | Hold cards 1-5 |
| B | Bet One Credit |
| M | Max Bet (5 credits) |
| Enter / Space | Select / Deal/Draw |
| D | Navigate right (WASD navigation) |
| C | Cashout |
| V | Change Variant |
| H | Change Number of Hands |
| P | Open Paytable Overlay |
| H | Open/close Tutorial Overlay |
| S | Open Advanced Stats (Career/Achievements/History) |
| ESC | Back / service control |

### Mouse/Touchscreen
- Click on cards to toggle hold (during holding phase)

### Physical Buttons (Hardware Mode)
- Hold 1-5: Select cards to keep
- Bet 1 Credit: Add 1 credit per hand to bet (max 5)
- Max Bet: Automatically bet 5 credits and deal
- Deal/Draw: Deal initial cards or draw replacements
- Cashout: Return remaining credits to the kiosk balance
- Optional Cashout + Back: Hold for 3 seconds to shut down the Pi safely after button 10 is installed

## Configuration

Edit `config.py` to customize:

### Display Settings
```python
SCREEN_WIDTH = 1920
SCREEN_HEIGHT = 1080
FULLSCREEN = False  # Set True for kiosk mode
```

### Game Settings
```python
INITIAL_CREDITS = 100
MIN_BET = 1
MAX_BET = 5
DEFAULT_VARIANT = 'Deuces Wild'
DEFAULT_HANDS = 1
```

### Hardware Settings
```python
SIMULATION_MODE = True  # False for Raspberry Pi hardware
```

## Customization

### Adding Custom Card Graphics

1. Create card images (100x140px recommended)
2. Name format: `rank_suit.png` (e.g., `A_hearts.png`)
3. Place in `assets/cards/` directory
4. Update `renderer.py` in `_draw_card()` method:

```python
# Replace placeholder drawing code with:
card_image = pygame.image.load(f'assets/cards/{card.rank}_{card.suit}.png')
card_image = pygame.transform.scale(card_image, (width, height))
self.screen.blit(card_image, (x, y))
```

### Adding Sound Effects

1. Obtain or create WAV files:
   - `button_click.wav` - Short click (0.1-0.2s)
   - `win.wav` - Win celebration (1-2s)
   - `big_win.wav` - Big win (2-3s)
   - `deal.wav` - Card dealing (0.5s)
   - `card_flip.wav` - Card flip (0.2s)

2. Place files in `assets/sounds/` directory
3. Files will be automatically loaded on startup

**Recommended sound sources:**
- freesound.org (CC licensed)
- zapsplat.com (free for games)
- Create your own with Audacity

### Adding New Game Variants

1. Create a new paytable class in `game/paytables.py`:
```python
class JacksOrBetterPayTable(PayTable):
    def __init__(self):
        super().__init__("Jacks or Better")
        self.payouts = {
            'Royal Flush': [250, 500, 750, 1000, 4000],
            # ... add more hands
        }
```

2. Add to variant list in `config.py`:
```python
GAME_VARIANTS = ['Deuces Wild', 'Double Double Bonus', 'Jacks or Better']
```

3. Update paytable factory in `paytables.py`:
```python
paytables = {
    'Jacks or Better': JacksOrBetterPayTable,
    # ... existing variants
}
```

## Future Enhancements

These features are marked with TODO comments in the code:

### Hardware Integration
- [ ] Player card reader for tracking credits
- [ ] LED backlight control for arcade buttons
- [ ] Bill acceptor integration

### Display Features
- [x] Paytable overlay
- [x] Win animations and effects
- [x] Card dealing animations
- [ ] Progressive jackpot display

### Game Features
- [x] Player statistics tracking
- [ ] High score leaderboard
- [ ] Bonus rounds
- [ ] Tournament mode

### Audio
- [ ] Background music
- [ ] Voice announcements
- [ ] Themed sound packs

## Additional Documentation

- [docs/PLAYER_GUIDE.md](docs/PLAYER_GUIDE.md) - Gameplay walkthrough and strategy tips
- [docs/TECHNICAL_DOCS.md](docs/TECHNICAL_DOCS.md) - Architecture and extension points
- [docs/CUSTOMIZATION.md](docs/CUSTOMIZATION.md) - Theming, audio, and gameplay customization
- [docs/QUICKSTART.md](docs/QUICKSTART.md) - Fast local setup and launch path
- [docs/RASPBERRY_PI_DEPLOYMENT.md](docs/RASPBERRY_PI_DEPLOYMENT.md) - Raspberry Pi deployment and kiosk setup

## Game Rules

### Deuces Wild
- All 2s are wild cards
- Minimum paying hand: Three of a Kind
- Special hands:
  - Four Deuces: 200:1
  - Wild Royal Flush: 25:1
  - Five of a Kind: 15:1
  - Natural Royal Flush: 800:1 (max bet bonus)

### Double Double Bonus
- No wild cards
- Minimum paying hand: Jacks or Better (pair of J, Q, K, or A)
- Special bonuses for four of a kind:
  - Four Aces with 2-4 kicker: 400:1
  - Four 2-4s with A-4 kicker: 160:1
  - Four Aces: 160:1
  - Four 2-4s: 80:1
  - Four 5-K: 50:1

### Multihand Play
1. Place bet (multiplied by number of hands)
2. Initial 5 cards dealt (same for all hands)
3. Select cards to hold (applies to all hands)
4. Draw replacement cards (each hand gets different cards)
5. Each hand evaluated independently
6. Total payout is sum of all winning hands

## Troubleshooting

### "pygame not found"
```bash
pip install pygame
```

### "numpy not found" (for placeholder sounds)
```bash
pip install numpy
```

### No sound playing
- Check `config.py`: ensure `SOUND_ENABLED = True`
- Volume may be muted in system settings
- Add actual sound files to `assets/sounds/` directory

### Cards not displaying properly
- Check screen resolution in `config.py`
- Verify pygame initialized correctly
- Check console for error messages

### Buttons not responding (Raspberry Pi)
- Verify USB encoder is connected
- Check GPIO pin mappings in `config.py`
- Test with `simulation_mode = True` first

## Performance

### Recommended Specifications

**PC Testing:**
- Python 3.8+
- Any modern CPU
- 2GB RAM
- Windows/Mac/Linux

**Raspberry Pi:**
- Raspberry Pi 4 (4GB recommended)
- Raspberry Pi OS (32-bit or 64-bit)
- Python 3.7+
- USB encoder for arcade buttons
- 15.6" touchscreen (1920x1080)

## License

This project is provided as a framework for personal/educational use. 

**Note:** Ensure compliance with local gambling laws if deploying as an actual gaming device. This software is intended for entertainment and educational purposes.

## Credits

Created for the Video Poker Arcade Kiosk project.

Built with:
- Python 3
- Pygame (graphics and sound)
- NumPy (audio generation)

## Support

For issues or questions:
1. Check this README
2. Review code comments (heavily documented)
3. Check `assets/sounds/README.txt` for audio help

## Version History

**v1.0.0** - Initial Release
- Two game variants (Deuces Wild, Double Double Bonus)
- Multihand support (1, 3, 5, 10 hands)
- PC simulation mode
- Modular architecture
- Placeholder graphics and sounds
- Full documentation

---

**Happy Gaming! 🎰**
