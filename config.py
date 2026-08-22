"""
Configuration file for Video Poker Arcade Kiosk
Contains game settings, hardware mappings, and display parameters
"""

import platform

# ============================================================================
# PLATFORM DETECTION
# ============================================================================
# Auto-detect Raspberry Pi and apply aggressive performance settings
def _is_raspberry_pi():
    """Detect if running on Raspberry Pi hardware."""
    try:
        processor = platform.processor().lower()
        if 'arm' in processor or 'aarch64' in processor:
            # Additional check for Raspberry Pi specifically
            with open('/proc/cpuinfo', 'r') as f:
                return 'bcm' in f.read().lower()  # Broadcom CPU = Raspberry Pi
    except (FileNotFoundError, Exception):
        pass
    return False

IS_RASPBERRY_PI = _is_raspberry_pi()

# ============================================================================
# PERFORMANCE SETTINGS (Raspberry Pi Optimization)
# ============================================================================
# Rendering optimization - reduce smooth scaling (more CPU intensive)
CARD_IMAGE_USE_FAST_SCALE = True  # Use faster scale instead of smoothscale
CACHE_CARD_FACES = True            # Cache scaled card images for reuse
MAX_CARD_CACHE_SIZE = 200          # Maximum card images to keep in memory
LIMIT_MULTIHAND_RENDERING = True   # Disable high hand counts on slow hardware
MAX_HANDS_FOR_PI = 10              # Max hands to render on Raspberry Pi

# ============================================================================
# FEATURE TOGGLES (Disable resource-heavy features on Raspberry Pi)
# ============================================================================
ENABLE_CAREER_STATS = not IS_RASPBERRY_PI  # Career statistics tracking
ENABLE_TUTORIALS = not IS_RASPBERRY_PI     # Tutorial overlays
ENABLE_ADVANCED_FEATURES = not IS_RASPBERRY_PI  # Stats viewer and history
ENABLE_BACKGROUND_MUSIC = not IS_RASPBERRY_PI  # Background music (keep SFX)

# ============================================================================
# DISPLAY SETTINGS
# ============================================================================
# Resolution and performance settings - optimized for Raspberry Pi
# Note: In fullscreen mode, the native screen resolution is automatically detected.
# These settings are used for windowed mode only.
if IS_RASPBERRY_PI:
    # Pi hardware: aggressive settings for smooth performance
    SCREEN_WIDTH = 640
    SCREEN_HEIGHT = 360
    FPS = 20
else:
    # Desktop/other hardware: higher quality
    SCREEN_WIDTH = 800
    SCREEN_HEIGHT = 480
    FPS = 30

# Set to True while testing to keep the mouse visible without changing display mode.
TEST_MODE = True

FULLSCREEN = True  # Run in fullscreen for dedicated kiosk cabinet builds
HIDE_MOUSE_CURSOR = not TEST_MODE  # Hide the cursor unless test mode is enabled

# Raspberry Pi Performance Settings
ENABLE_VSYNC = True           # Enable V-Sync to prevent tearing and reduce CPU usage
ENABLE_LOW_POWER_MODE = True  # Reduce animation smoothness for better performance
USE_DOUBLEBUFFER = True       # Use double-buffering instead of HWSURFACE for Pi compatibility

# Color scheme
BG_COLOR = (0, 100, 0)  # Green felt background
CARD_COLOR = (255, 255, 255)
CARD_HELD_COLOR = (255, 255, 0)  # Yellow highlight for held cards
TEXT_COLOR = (255, 255, 255)
BUTTON_COLOR = (100, 100, 200)
BUTTON_HOVER_COLOR = (150, 150, 255)

# ============================================================================
# HARDWARE SETTINGS
# ============================================================================
# Keep this True when using a USB keyboard encoder or keyboard for cabinet
# controls. Set it to False only for direct GPIO wiring once the GPIO backend
# is fully implemented for your cabinet.
SIMULATION_MODE = True

# Keyboard mappings for simulation mode and USB keyboard encoders
KEY_MAPPINGS = {
    'HOLD_1': '1',
    'HOLD_2': '2',
    'HOLD_3': '3',
    'HOLD_4': '4',
    'HOLD_5': '5',
    'BET_ONE': 'b',
    'MAX_BET': 'm',
    'DEAL_DRAW': 'd',
    'CASHOUT': 'c'
}

# USB arcade encoder button numbers as reported by pygame (zero-based).
USB_CONTROLLER_BUTTON_MAPPINGS = {
    0: 'HOLD_1',
    1: 'HOLD_2',
    2: 'HOLD_3',
    3: 'HOLD_4',
    4: 'HOLD_5',
    5: 'BET_ONE',
    6: 'MAX_BET',
    7: 'SELECT',
    8: 'CASHOUT',
    9: 'BACK',
}

# GPIO pin mappings for Raspberry Pi (when not in simulation mode)
# These pins correspond to the physical buttons on your arcade cabinet
# 
# IMPORTANT: These are example mappings. Adjust GPIO pin numbers based on:
# 1. Your specific Raspberry Pi model and GPIO layout
# 2. Your USB encoder key mapping (most common approach)
# 3. Your button wiring if using direct GPIO connections
#
# Common setup: Use a USB arcade button encoder (recommended)
# - Connect USB encoder to Raspberry Pi
# - Configure encoder software to map buttons to keyboard keys
# - No GPIO mapping needed; encoder acts as a keyboard
#
# For direct GPIO wiring:
# - Connect button pin 1 to GPIO pin (e.g., GPIO17)
# - Connect button pin 2 to GND
# - Use the mappings below and set SIMULATION_MODE = False
#
# Available GPIO pins (typical):
# GPIO 2, 3 (I2C) - avoid
# GPIO 14, 15 (UART) - avoid
# Safe pins: 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27
#
GPIO_MAPPINGS = {
    # Navigation buttons (directional pad or arrow buttons)
    'nav_up': 17,       # GPIO 17
    'nav_down': 27,     # GPIO 27
    'nav_left': 22,     # GPIO 22
    'nav_right': 23,    # GPIO 23
    
    # Game play buttons (hold buttons for cards)
    'hold_1': 24,       # GPIO 24
    'hold_2': 25,       # GPIO 25
    'hold_3': 12,       # GPIO 12
    'hold_4': 16,       # GPIO 16
    'hold_5': 20,       # GPIO 20
    
    # Game control buttons
    'bet_one': 21,      # GPIO 21
    'max_bet': 26,      # GPIO 26
    
    # UI control buttons
    'select': 13,       # GPIO 13 (SELECT/CONFIRM)
    'back': 5,          # GPIO 5  (BACK/CANCEL/ESC)
    'cashout': 6,       # GPIO 6  (CASHOUT)
}

# LED output pin mappings for backlit arcade buttons (Raspberry Pi GPIO BCM numbering)
# These are OUTPUT pins — separate from the input switch pins in GPIO_MAPPINGS above.
# Each backlit button has two electrical connections: one for the switch (input) and
# one for the LED (output).  Wire the LED pin through a 330 Ω current-limiting
# resistor to the button's LED+ terminal; connect LED− to GND.
#
# Pins chosen here do not overlap with the switch input pins above and avoid
# reserved I2C / UART pins.  GPIO 18 and 19 are PWM-capable (useful for
# breathing/dimming effects if added later).
# Note: GPIO 6 was the standalone "cashout" input in the legacy 11-button layout.
# In the compact 9-button build that pin is free and reused as the BACK LED output.
LED_GPIO_MAPPINGS = {
    'hold_1':  4,   # GPIO 4
    'hold_2':  7,   # GPIO 7
    'hold_3':  8,   # GPIO 8
    'hold_4':  9,   # GPIO 9
    'hold_5':  10,  # GPIO 10
    'bet_one': 11,  # GPIO 11
    'max_bet': 18,  # GPIO 18 (PWM-capable)
    'action':  19,  # GPIO 19 (PWM-capable)
    'back':    6,   # GPIO 6  (freed from cashout in 9-btn compact build)
}

# Joystick/Gamepad settings
JOYSTICK_DEADZONE = 0.5  # Deadzone for analog sticks (0.0 to 1.0)
                         # Higher values = less sensitive to stick drift

# Debounce time for GPIO button presses (milliseconds)
GPIO_DEBOUNCE_TIME = 300  # Standard debounce: 300ms
                          # Increase if buttons trigger multiple times
                          # Decrease if buttons feel sluggish

# ============================================================================
# GAME SETTINGS
# ============================================================================
INITIAL_DOLLARS = 100  # Starting dollar amount (credits calculated based on denomination)
ATM_STARTING_BALANCE_DOLLARS = 0
ATM_AMOUNT_OPTIONS_DOLLARS = (5, 10, 20, 50, 100)
MIN_BET = 1
MAX_BET = 5

# Available game variants
GAME_VARIANTS = [
    'Jacks or Better',
    'Full-Pay Deuces Wild',
    'Double Double Bonus',
]
DEFAULT_VARIANT = 'Jacks or Better'

# Multihand options
MULTIHAND_OPTIONS = [1, 3, 5, 10]  # Single, Triple, Five, Ten Play (removed 25/50/100 for Pi performance)
DEFAULT_HANDS = 1

# Strategy Advisor Settings (Warn on Strategy Errors)
STRATEGY_ADVISOR_ENABLED = False  # Enable/disable strategy advice display
STRATEGY_ADVISOR_WARN_MODE = True   # True = show only on errors, False = always show advice

# ============================================================================
# ANIMATION & GAME SPEED SETTINGS
# ============================================================================
# Speed levels: 1.0x = Slow, 1.5x = Normal, 2.0x = Fast, 3.0x = Very Fast
SPEED_LEVELS = [1.0, 1.5, 2.0, 3.0]
DEFAULT_SPEED_LEVEL = 1.5

# ============================================================================
# AUDIO SETTINGS
# ============================================================================
SOUND_ENABLED = True
if IS_RASPBERRY_PI:
    MUSIC_VOLUME = 0.0  # Disable background music on Pi, keep SFX
else:
    MUSIC_VOLUME = 0.3
SFX_VOLUME = 0.5

# Raspberry Pi audio optimization
AUDIO_MIXER_FREQUENCY = 22050  # Reduced from 44100 for lower CPU usage
AUDIO_MIXER_CHANNELS = 4       # Reduced from 8 for fewer concurrent sounds
AUDIO_MIXER_BUFFER = 512       # Standard buffer size for Pygame

# ============================================================================
# HARDWARE INTEGRATION (Future expansion)
# ============================================================================
ENABLE_TICKET_PRINTER = True   # Set to True when printer is connected (currently simulation mode)
ENABLE_CARD_READER = False     # Set to True when card reader is connected
ENABLE_LED_BACKLIGHT = True    # Enable button LED backlight control

# Ticket printer settings
TICKET_PRINTER_SIMULATION = True  # Set to False for real hardware
TICKET_DIR = "./tickets"           # Directory for ticket storage (simulation mode)

# ============================================================================
# STATISTICS & CAREER TRACKING (Disabled on Raspberry Pi)
# ============================================================================
# Career statistics require JSON I/O on every session end
# This is expensive on slower hardware with limited storage
if IS_RASPBERRY_PI:
    ENABLE_CAREER_STATS = False

# ============================================================================
# ASSET THEME SETTINGS
# ============================================================================
# Choose which asset theme to use for cards and slot symbols
# Options: "basic" (default playing cards and classic slots) or "mocha" (custom theme)
# 
# To use custom assets:
# 1. Set ASSET_THEME = "mocha" (or your custom theme name)
# 2. Place your assets in:
#    - themes/mocha/cards/  (playing card images)
#    - themes/mocha/slots/  (slot symbol images)
# 3. The system will fall back to basic assets if theme files are missing
#
# To use basic assets only:
# - Set ASSET_THEME = "basic" (or None)
ASSET_THEME = "mocha"  # Options: "basic", "mocha", or None

# ============================================================================
# CARD DISPLAY SETTINGS
# ============================================================================
CARD_WIDTH = 100
CARD_HEIGHT = 140
CARD_SPACING = 10
CARD_CORNER_RADIUS = 10

# Font sizes
FONT_SIZE_LARGE = 48
FONT_SIZE_MEDIUM = 32
FONT_SIZE_SMALL = 24
FONT_SIZE_CARD = 20

# ============================================================================
# ANIMATION SETTINGS (Placeholder for future enhancements)
# ============================================================================
ENABLE_ANIMATIONS = True
CARD_DEAL_SPEED = 0.1  # Seconds per card
WIN_FLASH_DURATION = 2.0  # Seconds to display win animation
