"""LED button backlight manager for arcade cabinet.

Controls the LED backlight inside each physical arcade button.
Provides a single stateless ``update()`` call that computes the desired LED
state from the current kiosk context and writes it to the hardware.

Hardware support
----------------
- Raspberry Pi GPIO output pins (via RPi.GPIO)
- Simulation / desktop: no-op (GPIO calls skipped, no console spam)

Wiring notes
------------
Each backlit arcade button contains a switch *and* an LED.  The switch is
wired as an input (pull-up to 3.3 V, active LOW via GPIO_MAPPINGS).  The LED
is driven separately:

  GPIO output pin ──[330 Ω resistor]──> LED+ (inside button)
  LED− ──────────────────────────────> GND

For 12 V LED buttons (common in larger Sanwa / HAPP buttons), use a small
NPN transistor or MOSFET to switch the 12 V supply; drive the gate/base from
the GPIO output pin through a 1 kΩ resistor.
"""

from __future__ import annotations

from enum import Enum
from typing import Dict, List, Optional


class ButtonLed(Enum):
    """Identifiers for each LED-equipped physical button (9-button layout)."""
    HOLD_1  = "hold_1"
    HOLD_2  = "hold_2"
    HOLD_3  = "hold_3"
    HOLD_4  = "hold_4"
    HOLD_5  = "hold_5"
    BET_ONE = "bet_one"
    MAX_BET = "max_bet"
    ACTION  = "action"   # Combined SELECT / DEAL-DRAW button
    BACK    = "back"     # Combined BACK / service-menu button


class LedManager:
    """Controls button LEDs based on the current game state.

    Call ``update(kiosk)`` once per frame (or after every game-state
    transition) to automatically apply the correct LED pattern.

    Example::

        led_manager = LedManager(
            enabled=config.ENABLE_LED_BACKLIGHT,
            simulation_mode=config.SIMULATION_MODE,
            gpio_mappings=config.LED_GPIO_MAPPINGS,
        )
        # once per frame (in the game loop):
        led_manager.update(kiosk)
        # on shutdown:
        led_manager.cleanup()
    """

    def __init__(
        self,
        enabled: bool,
        simulation_mode: bool,
        gpio_mappings: Optional[Dict[str, int]] = None,
    ) -> None:
        self.enabled = enabled
        self.simulation_mode = simulation_mode
        self.gpio_mappings: Dict[ButtonLed, int] = {}
        self._gpio = None
        # Cache last-written state to avoid redundant GPIO writes.
        self._last_states: Dict[ButtonLed, bool] = {b: False for b in ButtonLed}

        if not enabled:
            return

        if gpio_mappings:
            name_to_led = {led.value: led for led in ButtonLed}
            for name, pin in gpio_mappings.items():
                led = name_to_led.get(name)
                if led is not None:
                    self.gpio_mappings[led] = pin

        if not simulation_mode:
            self._init_gpio()

    # ------------------------------------------------------------------
    # Hardware initialisation
    # ------------------------------------------------------------------

    def _init_gpio(self) -> None:
        """Set up RPi.GPIO output pins for each mapped LED."""
        try:
            import RPi.GPIO as GPIO  # type: ignore[import]
            GPIO.setmode(GPIO.BCM)
            for led, pin in self.gpio_mappings.items():
                GPIO.setup(pin, GPIO.OUT, initial=GPIO.LOW)
            self._gpio = GPIO
            print("[LED] GPIO initialised — button backlights active.")
        except ImportError:
            print("[LED] RPi.GPIO not available — LED backlight disabled.")
            self.enabled = False
        except Exception as exc:
            print(f"[LED] GPIO init failed ({exc}) — backlight disabled.")
            self.enabled = False

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def set_led(self, button: ButtonLed, state: bool) -> None:
        """Turn a single button LED on (True) or off (False)."""
        if not self.enabled:
            return
        if self._last_states.get(button) == state:
            return  # No change — skip write
        self._last_states[button] = state
        if not self.simulation_mode and self._gpio:
            pin = self.gpio_mappings.get(button)
            if pin is not None:
                self._gpio.output(pin, self._gpio.HIGH if state else self._gpio.LOW)

    def set_all(self, state: bool) -> None:
        """Turn all button LEDs on or off."""
        for button in ButtonLed:
            self.set_led(button, state)

    def update(self, kiosk) -> None:
        """Compute and apply LED states for the current kiosk context."""
        if not self.enabled:
            return
        desired = self._compute_states(kiosk)
        for button, state in desired.items():
            self.set_led(button, state)

    def cleanup(self) -> None:
        """Turn off all LEDs and release GPIO resources."""
        if not self.enabled:
            return
        self.set_all(False)
        if self._gpio:
            try:
                self._gpio.cleanup()
            except Exception:
                pass

    # ------------------------------------------------------------------
    # State computation (pure logic, no I/O)
    # ------------------------------------------------------------------

    def _compute_states(self, kiosk) -> Dict[ButtonLed, bool]:
        """Return the desired on/off state for every button LED."""
        # Confirmation dialog overlays everything else.
        if kiosk.pending_confirmation:
            return {
                ButtonLed.HOLD_1:  False,
                ButtonLed.HOLD_2:  False,
                ButtonLed.HOLD_3:  False,
                ButtonLed.HOLD_4:  False,
                ButtonLed.HOLD_5:  False,
                ButtonLed.BET_ONE: False,
                ButtonLed.MAX_BET: False,
                ButtonLed.ACTION:  True,   # YES
                ButtonLed.BACK:    True,   # NO
            }

        # Menu / attract mode — light everything to attract the player.
        if kiosk.in_menu or not kiosk.game:
            return {b: True for b in ButtonLed}

        return self._compute_game_states(kiosk)

    def _compute_game_states(self, kiosk) -> Dict[ButtonLed, bool]:
        """Compute LED states when an in-game context is active."""
        from game.poker_game import GameState

        game = kiosk.game
        off_all: Dict[ButtonLed, bool] = {b: False for b in ButtonLed}

        # Guard: slot machines and other non-poker games use a different state
        # type.  Fall back to a sensible "ready to play" LED pattern.
        state = getattr(game, "state", None)
        if not isinstance(state, GameState):
            return {
                ButtonLed.HOLD_1:  False,
                ButtonLed.HOLD_2:  False,
                ButtonLed.HOLD_3:  False,
                ButtonLed.HOLD_4:  False,
                ButtonLed.HOLD_5:  False,
                ButtonLed.BET_ONE: True,
                ButtonLed.MAX_BET: True,
                ButtonLed.ACTION:  True,
                ButtonLed.BACK:    True,
            }

        # Animation phases — no player input processed, dim all buttons.
        if state in {
            GameState.INITIAL_DEAL,
            GameState.DRAWING,
            GameState.EVALUATING,
            GameState.COUNTING_UP,
        }:
            return off_all

        if state == GameState.IDLE:
            # No bet yet — highlight bet buttons.
            return {
                ButtonLed.HOLD_1:  False,
                ButtonLed.HOLD_2:  False,
                ButtonLed.HOLD_3:  False,
                ButtonLed.HOLD_4:  False,
                ButtonLed.HOLD_5:  False,
                ButtonLed.BET_ONE: True,
                ButtonLed.MAX_BET: True,
                ButtonLed.ACTION:  False,  # Can't deal without a bet
                ButtonLed.BACK:    True,
            }

        if state == GameState.BETTING:
            # Bet placed — ACTION (Deal) lights up.
            return {
                ButtonLed.HOLD_1:  False,
                ButtonLed.HOLD_2:  False,
                ButtonLed.HOLD_3:  False,
                ButtonLed.HOLD_4:  False,
                ButtonLed.HOLD_5:  False,
                ButtonLed.BET_ONE: True,
                ButtonLed.MAX_BET: True,
                ButtonLed.ACTION:  True,   # Ready to deal!
                ButtonLed.BACK:    True,
            }

        if state == GameState.HOLDING:
            # Hold phase: each Hold LED mirrors whether that card is held.
            # Pressing a Hold button toggles its LED on/off as feedback.
            held = self._get_hold_states(game)
            return {
                ButtonLed.HOLD_1:  held[0],
                ButtonLed.HOLD_2:  held[1],
                ButtonLed.HOLD_3:  held[2],
                ButtonLed.HOLD_4:  held[3],
                ButtonLed.HOLD_5:  held[4],
                ButtonLed.BET_ONE: False,
                ButtonLed.MAX_BET: False,
                ButtonLed.ACTION:  True,   # Draw / confirm holds
                ButtonLed.BACK:    False,
            }

        if state in {GameState.SHOWING_RESULTS, GameState.MENU}:
            # Round over — ready for the next bet.
            return {
                ButtonLed.HOLD_1:  False,
                ButtonLed.HOLD_2:  False,
                ButtonLed.HOLD_3:  False,
                ButtonLed.HOLD_4:  False,
                ButtonLed.HOLD_5:  False,
                ButtonLed.BET_ONE: True,
                ButtonLed.MAX_BET: True,
                ButtonLed.ACTION:  False,
                ButtonLed.BACK:    True,
            }

        if state == GameState.GAME_OVER:
            # Out of credits — only BACK (return to menu) is active.
            return {
                ButtonLed.HOLD_1:  False,
                ButtonLed.HOLD_2:  False,
                ButtonLed.HOLD_3:  False,
                ButtonLed.HOLD_4:  False,
                ButtonLed.HOLD_5:  False,
                ButtonLed.BET_ONE: False,
                ButtonLed.MAX_BET: False,
                ButtonLed.ACTION:  False,
                ButtonLed.BACK:    True,
            }

        # Unknown state fallback — all on.
        return {b: True for b in ButtonLed}

    @staticmethod
    def _get_hold_states(game) -> List[bool]:
        """Return a 5-element list of which cards are currently held."""
        try:
            return [bool(h) for h in game.hands[0].held]
        except (AttributeError, IndexError):
            return [False] * 5
