# Raspberry Pi GPIO Implementation Guide

This guide provides ready-to-use code for implementing GPIO button support on Raspberry Pi.

## Quick Start

### Option 1: USB Arcade Button Encoder (RECOMMENDED)

This is the easiest and most reliable approach:

1. **Get a USB arcade button encoder**:
   - Xin-Mo Encoder (~$15-20, Aliexpress)
   - J-PAC (~$80, more expensive but reliable)
   - I-PAC 4 (~$100, professional grade)
   - Any USB HID keyboard encoder will work

2. **Connect to Raspberry Pi**:
   ```bash
   # Plug USB encoder into Raspberry Pi USB port
   # The encoder will appear as a keyboard
   ```

3. **Configure the encoder**:
   - Use encoder's Windows software to map physical buttons to keyboard keys
   - Set buttons to send: arrow keys, Enter, Esc, 1-5, B, M, C
   - Save configuration to encoder (flash memory)

4. **Run the kiosk**:
   ```bash
   python main.py
   # With SIMULATION_MODE = True (default)
   # Buttons will work immediately!
   ```

**Pros**: Easy setup, no soldering, no GPIO troubleshooting, works on any system
**Cons**: Slight cost ($15-100), single point of failure

---

## Option 2: Direct GPIO Button Wiring (Advanced)

For direct GPIO connections without a USB encoder.

### Hardware Requirements

- 10 Arcade pushbuttons (Sanwa, Happ, IL, etc.)
- 1 Joystick (optional, with 4 switch outputs)
- Wire (22AWG recommended)
- Soldering equipment (if using screw terminals)
- Optional: Debouncing capacitors (0.1µF, for noisy environments)

### Wiring Diagram

```
Arcade Button Example:
┌──────────────┐
│    Button    │
├──────────────┤
│  Pin 1 ──────┼──→ GPIO 17 (or any safe GPIO)
│  Pin 2 ──────┼──→ GND (any GND pin on Pi)
└──────────────┘

Pin 2 typically has a tab you can identify
```

### GPIO Pin Layout Reference

```
Raspberry Pi GPIO Header (40-pin connector):
    3V3 [01] [02] 5V
    SDA [03] [04] 5V
    SCL [05] [06] GND
  GPIO4 [07] [08] GPIO14 (UART TX)
    GND [09] [10] GPIO15 (UART RX)
 GPIO17 [11] [12] GPIO18 (PWM available)
 GPIO27 [13] [14] GND
 GPIO22 [15] [16] GPIO23
    3V3 [17] [18] GPIO24
 GPIO10 [19] [20] GND
  GPIO9 [21] [22] GPIO25
 GPIO11 [23] [24] GPIO8 (SPI)
    GND [25] [26] GPIO7 (SPI)
  GPIO0 [27] [28] GPIO1 (I2C)
  GPIO5 [29] [30] GND
  GPIO6 [31] [32] GPIO12
 GPIO13 [33] [34] GND
 GPIO19 [35] [36] GPIO16
 GPIO26 [37] [38] GPIO20
    GND [39] [40] GPIO21

Safe pins for buttons: 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27
Avoid: 0, 1 (I2C reserved), 2, 3 (I2C reserved), 14, 15 (UART reserved)
```

### Implementation Steps

#### Step 1: Install Required Libraries

```bash
# Option A: RPi.GPIO (simpler, recommended for beginners)
sudo apt-get update
sudo apt-get install python3-rpi.gpio

# Option B: pigpio (more advanced, lower latency)
sudo apt-get install pigpio
pip3 install pigpio
# Then start the daemon:
sudo systemctl start pigpiod
```

#### Step 2: Update input_manager.py

Replace the `_init_hardware()` placeholder with actual GPIO code:

```python
# In hardware/input_manager.py, replace _init_hardware() method:

def _init_hardware(self):
    """
    Initialize hardware inputs (GPIO pins for Raspberry Pi)
    """
    import RPi.GPIO as GPIO
    
    self.GPIO = GPIO
    GPIO.setmode(GPIO.BCM)  # Use Broadcom pin numbering
    GPIO.setwarnings(False)  # Suppress duplicate setup warnings
    
    # Set up each button
    button_pins = {}
    for action_name, pin in config.GPIO_MAPPINGS.items():
        try:
            GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)
            button_pins[action_name] = pin
            
            # Set up event detection for falling edge (button press)
            GPIO.add_event_detect(
                pin,
                GPIO.FALLING,  # Button press pulls pin to ground
                callback=lambda channel, action=action_name: self._gpio_button_pressed(action),
                bouncetime=config.GPIO_DEBOUNCE_TIME  # Debounce in milliseconds
            )
            print(f"GPIO {pin} configured for {action_name}")
        except RuntimeError as e:
            print(f"Warning: Failed to setup GPIO {pin}: {e}")
    
    self.button_pins = button_pins
    print(f"GPIO handler initialized for {len(button_pins)} buttons")

def _gpio_button_pressed(self, action_name: str):
    """Callback function when GPIO button is pressed."""
    try:
        action = InputAction[action_name.upper()]
        self._trigger_action(action)
    except (KeyError, ValueError) as e:
        print(f"Warning: Unknown action '{action_name}': {e}")

def cleanup(self):
    """Clean up GPIO resources."""
    if not self.simulation_mode and hasattr(self, 'GPIO'):
        if hasattr(self, 'button_pins'):
            # Remove event detections
            for pin in self.button_pins.values():
                self.GPIO.remove_event_detect(pin)
        # Clean up GPIO
        self.GPIO.cleanup()
        print("GPIO cleaned up")
```

#### Step 3: Configure config.py

Make sure SIMULATION_MODE is set to False:

```python
# In config.py
SIMULATION_MODE = False  # Enable GPIO mode

# Configure your GPIO pins
GPIO_MAPPINGS = {
    'nav_up': 17,
    'nav_down': 27,
    'nav_left': 22,
    'nav_right': 23,
    'hold_1': 24,
    'hold_2': 25,
    'hold_3': 12,
    'hold_4': 16,
    'hold_5': 20,
    'bet_one': 21,
    'max_bet': 26,
    'select': 13,
    'back': 5,
    'cashout': 6,
}

GPIO_DEBOUNCE_TIME = 300  # Adjust based on your buttons
```

#### Step 4: Test Individual Buttons

```bash
# Test GPIO setup
python3 -c "
import RPi.GPIO as GPIO
GPIO.setmode(GPIO.BCM)
GPIO.setup(17, GPIO.IN, pull_up_down=GPIO.PUD_UP)
while True:
    state = GPIO.input(17)
    print(f'GPIO 17: {state}')  # Should show 1 at rest, 0 when pressed
    import time
    time.sleep(0.1)
"
```

#### Step 5: Run the Kiosk

```bash
# Should start without errors and log GPIO configuration
python main.py
```

---

## Alternative: Joystick Configuration

If you're connecting a USB joystick instead of individual buttons:

```python
# In hardware/input_manager.py,  joystick is already supported!
# Just connect a USB joystick and it will be detected automatically:

# Run kiosk:
python main.py

# Check console output:
# "Joystick detected: [Your Controller Name]"
```

### Joystick Button Mapping (Standard)

- D-Pad or Left Analog: Navigation
- A Button: Select
- B Button: Back
- Y Button: Bet One
- LB: Max Bet
- Right Stick Click: Cashout

---

## Troubleshooting

### Button Not Responding

1. **Verify GPIO connection**:
   ```bash
   # Test if GPIO pin is working
   python3 -c "
   import RPi.GPIO as GPIO
   GPIO.setmode(GPIO.BCM)
   GPIO.setup(17, GPIO.IN, pull_up_down=GPIO.PUD_UP)
   print('GPIO 17 status:', GPIO.input(17))  # Should be 1 at rest
   GPIO.cleanup()
   "
   ```

2. **Check wiring**:
   - Verify button pin 1 is connected to correct GPIO pin
   - Verify button pin 2 is connected to GND
   - Check for loose connections
   - Test continuity with multimeter

3. **Check configuration**:
   ```bash
   # Verify SIMULATION_MODE is False in config.py
   grep -n "SIMULATION_MODE" config.py
   ```

4. **Check debouncing**:
   ```python
   # Try increasing debounce time if button triggers multiple times:
   GPIO_DEBOUNCE_TIME = 500  # Increase from 300ms
   ```

5. **Check permissions**:
   ```bash
   # GPIO requires root or special group membership
   sudo python main.py  # Run as root
   # OR
   sudo usermod -a -G gpio $USER  # Add user to gpio group
   ```

### GPIO Permission Errors

```bash
# Solution 1: Run as root
sudo python main.py

# Solution 2: Add user to gpio group (requires logout/login)
sudo usermod -a -G gpio $USER
sudo usermod -a -G spi $USER
# Log out and log back in
```

### Multiple Button Presses registering

```python
# Increase debounce time in config.py:
GPIO_DEBOUNCE_TIME = 500  # Up from 300ms
```

### GPIO Conflicts

If you see "GPIO X already in use" errors:

```python
# In your _init_hardware(), add:
GPIO.setwarnings(False)  # Suppress warnings
# Or explicitly clean previous setup:
GPIO.cleanup()  # Clean all GPIO, then set up fresh ones
```

---

## Physical Installation Guide

### Mounting Buttons in Cabinet

1. **Drill holes** for button bodies (typically 28-30mm diameter for arcade buttons)
2. **Mount buttons** using provided screws/clips
3. **Wire buttons** underneath cabinet to GPIO pins or USB encoder
4. **Label each button** on the cabinet (helpful for operations)
5. **Test all buttons** before sealing up cabinet

### Cable Management

- Use ribbon cable connectors for easy disconnect
- Label wires with tape indicating action (NAV_UP, HOLD_1, etc.)
- Bundle cables with spiral wrap
- Ensure buttons don't interfere with screen or other components

### Performance Considerations

- GPIO interrupt latency: <1ms (very responsive)
- CPU impact: Negligible (interrupts handled in hardware)
- Layout: Test final button layout before permanent installation
- Debouncing: Adjust GPIO_DEBOUNCE_TIME based on button quality

---

## Default Button Assignments (15 buttons minimum)

### Recommended Layout:
```
Row 1 (Navigation):    NAV_UP
Row 2 (Navigation):    NAV_LEFT  NAV_DOWN  NAV_RIGHT
Row 3 (Game):          HOLD_1  HOLD_2  HOLD_3  HOLD_4  HOLD_5
Row 4 (Controls):      BET_ONE  MAX_BET  CASHOUT
Row 5 (UI):           SELECT  BACK
```

Total: 14 physical buttons
Optional: 1 optional Joystick (replaces 4 navigation buttons)

---

## Advanced: Button Monitoring

To monitor button presses in real-time:

```python
# Create test_buttons.py:
import RPi.GPIO as GPIO
import config

GPIO.setmode(GPIO.BCM)
GPIO.setwarnings(False)

for action, pin in config.GPIO_MAPPINGS.items():
    GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)

def button_pressed(channel):
    # Find which action this pin corresponds to
    for action, pin in config.GPIO_MAPPINGS.items():
        if pin == channel:
            print(f"Button pressed: {action} (GPIO {pin})")

for action, pin in config.GPIO_MAPPINGS.items():
    GPIO.add_event_detect(pin, GPIO.FALLING, callback=button_pressed, bouncetime=300)

print("Button monitor running. Press buttons...")
import time
while True:
    time.sleep(1)
```

Run with: `sudo python test_buttons.py`

---

## Next Steps

1. Choose your input method (USB encoder recommended)
2. Wire buttons (if using GPIO) or install encoder
3. Update config.py with your GPIO pins
4. Test buttons before arcade installation
5. Deploy to Raspberry Pi in cabinet

See also: [BUTTON_CONFIGURATION.md](BUTTON_CONFIGURATION.md) for user-facing documentation
