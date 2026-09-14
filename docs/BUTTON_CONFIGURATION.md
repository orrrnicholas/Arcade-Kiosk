# Arcade Cabinet Button Configuration Guide

This document describes how to configure your arcade cabinet for full button-based navigation using physical buttons connected to a Raspberry Pi.

## Overview

Your arcade cabinet now supports complete button navigation for:
- **Game Selection**: Menu navigation and game selection
- **Game Play**: Hold cards, bet, max bet, deal/draw, cashout
- **Dialogs**: YES/NO selection for confirmation dialogs
- **Viewers**: Paytable, tutorial, and statistics navigation
- **Input Methods**: Physical buttons, joystick/directional pad, or touch screen

## Button Layout

### Recommended Physical Button Configuration

```
Player standing at the bottom of the panel:

[JOYSTICK]    [H1] [H2] [H3] [H4] [H5]    [BET/X] [MAX/Y] [SELECT/START]
                                                   [BACK/B] [DRAW/A]

Future utility button, mounted slightly apart: [CASHOUT / HOTKEY]
```

### Button Functions

#### Navigation Buttons (Menu & Viewer Navigation)
- **NAV UP** (↑): Move up in menus
- **NAV DOWN** (↓): Move down in menus
- **NAV LEFT** (←): Move left in menus / Select left option in dialogs
- **NAV RIGHT** (→): Move right in menus / Select right option in dialogs

**Alternative**: Single Joystick/Directional Pad can replace these 4 buttons

#### Game Play Buttons (During Game)
- **HOLD 1-5** (H1-H5): Hold/discard cards 1-5
- **BET ONE** (BET1): Increase bet by 1 credit
- **MAX BET** (MAXBET): Set bet to maximum and deal
- **DEAL/DRAW**: Deal initial hand or draw replacement cards

#### UI Control Buttons
- **SELECT** (Enter/Confirm): Select menu items, start game, confirm dialogs
- **BACK** (Esc): Close menus, cancel operations, return to previous screen
- **CASHOUT** (C): Cash out credits and return to menu

### Dual-Purpose RetroPie Labels

The right cluster uses the same physical buttons differently in each program:

| Controller number | Physical label | Arcade Kiosk | RetroPie |
|---|---|---|---|
| `5` | BET / X | Bet One | X |
| `6` | MAX / Y | Max Bet | Y |
| `7` | DRAW / A | Deal/Draw directly | A |
| `8` | SELECT / START | Select focused control | Start |
| `9` | BACK / B | Back / Service | B |
| `10` optional | CASHOUT / HOTKEY | Cashout | Select and Hotkey Enable |

Before button `10` is installed, map HOLD 5 (`4`) to both Select and Hotkey
Enable in EmulationStation. After installation, move those two RetroPie
assignments to the new button. No Arcade Kiosk configuration change is needed.

## Keyboard Simulation (PC Testing)

For testing without physical buttons, use your keyboard:

### Navigation
- Arrow Keys: Menu navigation
- WASD: Alternative menu navigation (W=up, S=down, A=left, D=right)

### Game Play
- 1-5: Hold cards
- B: Bet One
- M: Max Bet
- C: Cashout

### UI Control
- Enter/Space: Select
- Esc: Back/Cancel

## Joystick Support

If you're using a joystick or gamepad instead of individual buttons:

### Joystick Mapping
- **D-Pad**: Menu navigation (up/down/left/right)
- **Left Analog Stick**: Menu navigation
- **A / DRAW**: Deal/Draw directly
- **B / BACK**: Back / Cancel
- **X / BET**: Bet One
- **Y / MAX**: Max Bet
- **START / SELECT**: Select focused kiosk controls; Start in RetroPie
- **Optional CASHOUT / HOTKEY**: Cashout in the kiosk; Select/Hotkey in RetroPie

**Note**: Analog stick uses deadzone of 0.5 to avoid accidental input

In menus and video poker, the focused control is outlined. Move the D-pad or
stick to reach enabled on-screen controls and press Select to activate one.
Disabled controls are skipped. In PAYS and HELP, Up/Down scrolls while
Left/Right changes the focused view button; Back always returns or cancels.

## Raspberry Pi GPIO Configuration

### Hardware Requirements

1. **Raspberry Pi** (4GB+ recommended for smooth operation)
2. **USB Arcade Button Encoder** (Alternative to GPIO):
   - Easier setup, no soldering required
   - USB connection to Raspberry Pi
   - Acts as HID keyboard, no driver needed
   - Recommended: Xin-Mo encoder, J-PAC, I-PAC, or similar

3. **Physical Buttons** (if using GPIO):
   - Arcade-grade pushbuttons (Sanwa, Happ, IL, etc.)
   - Debounced switches recommended (or use bouncetime in code)
   - Common connections: NO (Normally Open) switches
   - Estimated cost: $2-5 per button

4. **Joystick** (Optional):
   - USB joystick (plug-and-play)
   - GPIO joystick with 4 directional switches

### Wiring (GPIO Method)

#### Basic GPIO Button Wiring:
```
Button Pin 1 → Raspberry Pi GPIO Pin (e.g., GPIO17)
Button Pin 2 → Raspberry Pi GND Pin
(repeat for each button)

Pull-up resistors are configured in software
```

#### GPIO Pin Mapping Example:

```python
# In config.py, define GPIO_MAPPINGS:
GPIO_MAPPINGS = {
    # Navigation
    'nav_up': 17,      # GPIO 17
    'nav_down': 27,    # GPIO 27
    'nav_left': 22,    # GPIO 22
    'nav_right': 23,   # GPIO 23
    
    # Game play
    'hold_1': 24,      # GPIO 24
    'hold_2': 25,      # GPIO 25
    'hold_3': 12,      # GPIO 12
    'hold_4': 16,      # GPIO 16
    'hold_5': 20,      # GPIO 20
    
    # Controls
    'bet_one': 21,     # GPIO 21
    'max_bet': 26,     # GPIO 26
    'select': 13,      # GPIO 13
    'back': 5,         # GPIO 5
    'cashout': 6,      # GPIO 6
}
```

### Installation Steps

#### Option 1: USB Arcade Button Encoder (Recommended)

1. **Connect the USB encoder** to Raspberry Pi
2. **Configure the encoder** using its software (usually on Windows, then move Pi)
3. **Run the kiosk** - should work immediately as HID keyboard
4. **No code changes needed** - the encoder appears as a keyboard

#### Option 2: GPIO Buttons (Advanced)

1. **Install RPi.GPIO or pigpio library**:
   ```bash
   sudo apt-get install python3-rpi.gpio
   # OR
   pip install pigpio
   ```

2. **Update config.py with GPIO_MAPPINGS** (see example above)

3. **Wire buttons** to Raspberry Pi GPIO pins with GND

4. **Enable GPIO input in input_manager.py**:
   ```python
   # In hardware/input_manager.py, update _init_hardware():
   import RPi.GPIO as GPIO
   
   GPIO.setmode(GPIO.BCM)
   for action_name, pin in config.GPIO_MAPPINGS.items():
       GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)
       action = InputAction[action_name.upper()]
       GPIO.add_event_detect(
           pin, 
           GPIO.FALLING,  # Button press pulls pin to ground
           callback=self._gpio_callback,
           bouncetime=300  # Debouncing: 300ms
       )
   ```

5. **Set simulation_mode to False in config.py**:
   ```python
   SIMULATION_MODE = False
   ```

### GPIO Testing

Before deploying with real buttons:

1. **Test GPIO pins individually**:
   ```bash
   python3 -c "import RPi.GPIO as GPIO; GPIO.setmode(GPIO.BCM); GPIO.setup(17, GPIO.IN); print(GPIO.input(17))"
   ```

2. **Test with keyboard simulation first** - set `SIMULATION_MODE = True`

3. **Gradually replace buttons** - test each button as you connect it

## Configuration in Code

### config.py Settings

```python
# Enable/disable input simulation mode
SIMULATION_MODE = True  # Set to False when using real hardware

# GPIO pin mappings (only used if not SIMULATION_MODE)
GPIO_MAPPINGS = {
    'nav_up': 17,
    'nav_down': 27,
    # ... etc
}

# Joystick deadzone (0.0 to 1.0)
JOYSTICK_DEADZONE = 0.5  # Prevents accidental analog stick input
```

### input_manager.py Configuration

The InputManager automatically:
1. Detects joysticks/gamepads if connected
2. Prioritizes hardware GPIO (if enabled)
3. Falls back to keyboard simulation
4. Supports all three input methods simultaneously

## Testing Your Setup

### 1. Keyboard Testing (PC or Pi)
```bash
# Run with SIMULATION_MODE = True
python main.py

# Use keyboard keys to navigate and select
# Arrow keys for navigation
# Enter/Space for select  
# Esc for back
```

### 2. Joystick Testing
```bash
# Connect USB joystick, run kiosk
python main.py

# D-Pad and buttons should work immediately
```

### 3. GPIO Button Testing (Pi with real buttons)
```bash
# Set SIMULATION_MODE = False
# Configure GPIO_MAPPINGS in config.py
python main.py

# Physical buttons should trigger actions
```

### 4. Verify in Console Output
```
Joystick detected: [your controller name]
```

OR for GPIO (after implementation):
```
GPIO handlers registered for configured buttons
```

## Troubleshooting

### Buttons Not Responding

1. **Check SIMULATION_MODE**:
   - PC Testing: Set to `True`
   - Raspberry Pi with USB encoder: Set to `True`
   - Raspberry Pi with GPIO: Set to `False`

2. **Verify USB Encoder Configuration**:
   - Ensure encoder is properly configured to map buttons to keyboard keys
   - Test that pressing a button registers as a keyboard key on Pi
   - Use `xev` to see keyboard events: `xev | grep KeyPress`

3. **GPIO Issues**:
   - Verify GPIO pins are correct with `gpio readall`
   - Check wiring and continuity
   - Test debouncing value (increase if buttons trigger multiple times)
   - Ensure GND connections are solid

### Inconsistent Input

- Increase debouncing time in GPIO config (300-500ms typical)
- Check for loose connections
- Try different button contacts (some buttons have 2-4 positions)

### Joystick Not Detected

1. Check USB connection
2. Verify joystick in system:
   ```bash
   ls /dev/input/js*
   ```
3. Install joystick test utility:
   ```bash
   sudo apt-get install joystick
   jstest /dev/input/js0
   ```

## Menu Navigation Examples

### Starting a Game (Button Sequence)
```
1. [NAV RIGHT] → Move from sidebar to center (game selection)
2. [NAV DOWN]  → Navigate to desired game
3. [SELECT]    → Select the game
4. [NAV RIGHT] → Move to denomination selection (optional)
5. [NAV DOWN]  → Select desired coin value
6. [SELECT]    → Start game
```

### Viewing Paytable During Game
```
1. [P Key]           → Open paytable (keyboard only, no button mapping yet)
2. [NAV LEFT/RIGHT]  → Navigate paytable pages
3. [BACK]            → Close paytable
```

### Cashout with Confirmation
```
1. [CASHOUT]         → Request cashout
2. [SELECT]          → Confirm YES (or [BACK] for NO)
3. Return to menu
```

## Performance Optimization

On Raspberry Pi 4:
- GPIO interrupts have minimal CPU impact
- USB encoders use standard HID protocol (very efficient)
- Joystick polling: ~100 polls/second from Pygame (negligible)

If experiencing lag:
- Reduce video resolution
- Disable advanced features: `ENABLE_ADVANCED_FEATURES = False`
- Disable tutorials: `ENABLE_TUTORIALS = False`
- Increase debouncing slightly if buttons are noisy

## Next Steps

1. **Choose your input method**: USB encoder, GPIO, or joystick
2. **Test on PC first**: Use keyboard to verify button functions
3. **Connect physical buttons**: Wire to GPIO or USB encoder
4. **Deploy to Raspberry Pi**: Copy code and config to Pi
5. **Calibrate**: Adjust debouncing and deadzone if needed
6. **Test in cabinet**: Verify all buttons work in mounted position

## Support & Resources

- Raspberry Pi GPIO: https://www.raspberrypi.org/documentation/usage/gpio/
- RPi.GPIO Library: https://pypi.org/project/RPi.GPIO/
- Common Encoders:
  - Xin-Mo: Cheap USB encoder
  - J-PAC: Expensive but reliable
  - I-PAC: Professional arcade grade

For configuration questions, refer to `docs/TECHNICAL_DOCS.md`
