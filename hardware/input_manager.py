"""
Input manager that abstracts hardware inputs.

Maps keyboard encoders, joysticks, touch events, and future GPIO buttons to
game actions.
"""
from typing import Callable, Dict, Optional, List, Set
from enum import Enum
import pygame


class InputAction(Enum):
    """Enumeration of all possible input actions"""
    # Game play buttons
    HOLD_1 = "hold_1"
    HOLD_2 = "hold_2"
    HOLD_3 = "hold_3"
    HOLD_4 = "hold_4"
    HOLD_5 = "hold_5"
    BET_ONE = "bet_one"
    MAX_BET = "max_bet"
    DEAL_DRAW = "deal_draw"
    BONUS_FOUR_KIND = "bonus_four_kind"
    CASHOUT = "cashout"
    
    # Navigation buttons (joystick or arrow buttons)
    NAV_UP = "nav_up"
    NAV_DOWN = "nav_down"
    NAV_LEFT = "nav_left"
    NAV_RIGHT = "nav_right"
    
    # UI interaction buttons
    SELECT = "select"           # Confirm selection
    BACK = "back"              # Go back/cancel
    
    # Additional actions (legacy, for compatibility)
    CHANGE_VARIANT = "change_variant"
    CHANGE_HANDS = "change_hands"
    QUIT = "quit"


class InputManager:
    """
    Manages all input sources and maps them to game actions
    
    Supports:
    - Keyboard simulation (for PC testing)
    - Mouse/touchscreen
    - Physical arcade buttons (via USB encoder or GPIO)
    """
    
    def __init__(
        self,
        simulation_mode: bool = True,
        joystick_button_mappings: Optional[Dict[int, str]] = None,
    ):
        """
        Initialize input manager
        
        Args:
            simulation_mode: If True, use keyboard/mouse. If False, use hardware inputs.
        """
        self.simulation_mode = simulation_mode
        
        # Action callbacks - map actions to handler functions
        self.action_handlers: Dict[InputAction, Callable] = {}
        
        # Track button states to detect button press (not hold)
        self.button_states: Dict[InputAction, bool] = {action: False for action in InputAction}
        self.axis_active_actions: Set[InputAction] = set()
        self.pressed_joystick_buttons: Set[int] = set()
        
        # Keyboard mapping for simulation
        self.key_to_action = {
            # Game play buttons
            pygame.K_1: InputAction.HOLD_1,
            pygame.K_2: InputAction.HOLD_2,
            pygame.K_3: InputAction.HOLD_3,
            pygame.K_4: InputAction.HOLD_4,
            pygame.K_5: InputAction.HOLD_5,
            pygame.K_b: InputAction.BET_ONE,
            pygame.K_m: InputAction.MAX_BET,
            pygame.K_f: InputAction.BONUS_FOUR_KIND,
            pygame.K_c: InputAction.CASHOUT,
            
            # Navigation (arrow keys and WASD alternatives)
            pygame.K_UP: InputAction.NAV_UP,
            pygame.K_DOWN: InputAction.NAV_DOWN,
            pygame.K_LEFT: InputAction.NAV_LEFT,
            pygame.K_RIGHT: InputAction.NAV_RIGHT,
            pygame.K_w: InputAction.NAV_UP,
            pygame.K_s: InputAction.NAV_DOWN,
            pygame.K_a: InputAction.NAV_LEFT,
            pygame.K_d: InputAction.NAV_RIGHT,
            
            # UI interaction
            pygame.K_RETURN: InputAction.SELECT,
            pygame.K_SPACE: InputAction.SELECT,
            pygame.K_ESCAPE: InputAction.BACK,
            
            # Legacy actions
            pygame.K_v: InputAction.CHANGE_VARIANT,
            pygame.K_h: InputAction.CHANGE_HANDS,
            pygame.K_q: InputAction.QUIT,
        }
        
        # Joystick support
        pygame.joystick.init()
        self.joystick = None
        self.joystick_deadzone = 0.5  # Deadzone for analog stick
        self.last_hat_state = (0, 0)  # Track previous hat/dpad state
        default_button_mappings = {
            0: 'HOLD_1',
            1: 'HOLD_2',
            2: 'HOLD_3',
            3: 'HOLD_4',
            4: 'HOLD_5',
            5: 'BET_ONE',
            6: 'MAX_BET',
            7: 'DEAL_DRAW',
            8: 'SELECT',
            9: 'BACK',
            10: 'CASHOUT',
        }
        configured_mappings = joystick_button_mappings or default_button_mappings
        self.joystick_button_actions = {
            button: InputAction[action_name]
            for button, action_name in configured_mappings.items()
        }
        
        if pygame.joystick.get_count() > 0:
            self.joystick = pygame.joystick.Joystick(0)
            self.joystick.init()
            print(f"Joystick detected: {self.joystick.get_name()}")
        
        # Initialize hardware if not in simulation mode
        if not simulation_mode:
            self._init_hardware()
    
    def _init_hardware(self):
        """
        Initialize hardware inputs (GPIO pins for Raspberry Pi)
        
        This is a placeholder for actual hardware integration.
        When deploying to Raspberry Pi:
        1. Install RPi.GPIO or pigpio library
        2. Configure GPIO pins according to GPIO_MAPPINGS in config
        3. Set up interrupt handlers for button presses
        """
        # TODO: Implement actual hardware initialization
        # Example (uncomment when on Raspberry Pi):
        # import RPi.GPIO as GPIO
        # GPIO.setmode(GPIO.BCM)
        # for action, pin in config.GPIO_MAPPINGS.items():
        #     GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)
        #     GPIO.add_event_detect(pin, GPIO.FALLING, callback=self._gpio_callback, bouncetime=300)
        pass
    
    def register_handler(self, action: InputAction, handler: Callable):
        """
        Register a callback function for an input action
        
        Args:
            action: The input action to handle
            handler: Callback function to call when action is triggered
        """
        self.action_handlers[action] = handler
    
    def process_event(self, event: pygame.event.Event) -> Optional[InputAction]:
        """
        Process a pygame event and trigger appropriate action
        
        Args:
            event: Pygame event to process
            
        Returns:
            InputAction if action was triggered, None otherwise
        """
        action = None
        
        if event.type == pygame.KEYDOWN:
            # Keyboard input, including USB keyboard encoders on cabinets.
            if event.key in self.key_to_action:
                action = self.key_to_action[event.key]
                self._trigger_action(action)

        elif event.type == pygame.KEYUP:
            if event.key in self.key_to_action:
                self._release_action(self.key_to_action[event.key])
        
        elif event.type == pygame.JOYHATMOTION:
            # D-pad or hat input (directional pad on joystick)
            action = self._handle_dpad(event)
        
        elif event.type == pygame.JOYAXISMOTION:
            # Analog stick input
            action = self._handle_analog_stick(event)
        
        elif event.type == pygame.JOYBUTTONDOWN:
            # Joystick button input
            action = self._handle_joystick_button(event)

        elif event.type == pygame.JOYBUTTONUP:
            self._release_joystick_button(event.button)
        
        elif event.type == pygame.MOUSEBUTTONDOWN:
            # Mouse click (can be used for touchscreen or simulation)
            # The display renderer will need to determine what was clicked
            # and call trigger_action directly
            pass
        
        return action
    
    def _trigger_action(self, action: InputAction):
        """
        Trigger an action (call its handler)
        
        Args:
            action: Action to trigger
        """
        # Check if this is a new press (not a held button)
        if not self.button_states[action]:
            self.button_states[action] = True
            
            # Call handler if registered
            if action in self.action_handlers:
                self.action_handlers[action]()

    def _release_action(self, action: InputAction):
        """Mark an action as released so it can be triggered again."""
        self.button_states[action] = False

    def _release_actions(self, actions: List[InputAction]):
        """Release multiple actions at once."""
        for action in actions:
            self._release_action(action)
    
    def _handle_dpad(self, event: pygame.event.Event) -> Optional[InputAction]:
        """Handle D-pad / hat input from joystick."""
        hat_x, hat_y = event.value

        self._release_actions([
            InputAction.NAV_UP,
            InputAction.NAV_DOWN,
            InputAction.NAV_LEFT,
            InputAction.NAV_RIGHT,
        ])
        
        # Only trigger if state changed
        if event.value == self.last_hat_state:
            return None
        
        self.last_hat_state = event.value
        action = None
        
        if hat_y > 0:  # Up
            action = InputAction.NAV_UP
        elif hat_y < 0:  # Down
            action = InputAction.NAV_DOWN
        
        if hat_x < 0:  # Left
            action = InputAction.NAV_LEFT
        elif hat_x > 0:  # Right
            action = InputAction.NAV_RIGHT

        if action:
            self._trigger_action(action)
        return action
    
    def _handle_analog_stick(self, event: pygame.event.Event) -> Optional[InputAction]:
        """Handle analog stick input from joystick."""
        # Axis 0 = left stick X, Axis 1 = left stick Y
        # Axis 2 = right stick X, Axis 3 = right stick Y
        axis_actions: List[InputAction] = []
        action = None
        
        if event.axis in [0, 2]:  # X axis (left or right stick)
            axis_actions = [InputAction.NAV_LEFT, InputAction.NAV_RIGHT]
            if event.value < -self.joystick_deadzone:
                action = InputAction.NAV_LEFT
                self._trigger_action(action)
                self.axis_active_actions.add(InputAction.NAV_LEFT)
                self.axis_active_actions.discard(InputAction.NAV_RIGHT)
            elif event.value > self.joystick_deadzone:
                action = InputAction.NAV_RIGHT
                self._trigger_action(action)
                self.axis_active_actions.add(InputAction.NAV_RIGHT)
                self.axis_active_actions.discard(InputAction.NAV_LEFT)
            else:
                self.axis_active_actions.discard(InputAction.NAV_LEFT)
                self.axis_active_actions.discard(InputAction.NAV_RIGHT)
        
        elif event.axis in [1, 3]:  # Y axis (left or right stick)
            axis_actions = [InputAction.NAV_UP, InputAction.NAV_DOWN]
            if event.value < -self.joystick_deadzone:
                action = InputAction.NAV_UP
                self._trigger_action(action)
                self.axis_active_actions.add(InputAction.NAV_UP)
                self.axis_active_actions.discard(InputAction.NAV_DOWN)
            elif event.value > self.joystick_deadzone:
                action = InputAction.NAV_DOWN
                self._trigger_action(action)
                self.axis_active_actions.add(InputAction.NAV_DOWN)
                self.axis_active_actions.discard(InputAction.NAV_UP)
            else:
                self.axis_active_actions.discard(InputAction.NAV_UP)
                self.axis_active_actions.discard(InputAction.NAV_DOWN)

        if axis_actions and abs(event.value) <= self.joystick_deadzone:
            self._release_actions(axis_actions)

        return action
    
    def _handle_joystick_button(self, event: pygame.event.Event) -> Optional[InputAction]:
        """Handle joystick button input."""
        # Map common joystick buttons
        # Button mapping varies by controller, but typically:
        # 0 = A (bottom), 1 = B (right), 2 = X (left), 3 = Y (top)
        # 4/5 = LB/RB (shoulders), 6/7 = Back/Start, 8/9 = Left/Right stick press
        
        action = self.joystick_button_actions.get(event.button)
        if action:
            self.pressed_joystick_buttons.add(event.button)
            self._trigger_action(action)
        return action

    def _release_joystick_button(self, button: int):
        """Release a mapped joystick button action."""
        action = self.joystick_button_actions.get(button)
        if action:
            self.pressed_joystick_buttons.discard(button)
            same_action_is_pressed = any(
                pressed_button != button and pressed_action == action
                for pressed_button, pressed_action in self.joystick_button_actions.items()
                if pressed_button in self.pressed_joystick_buttons
            )
            if not same_action_is_pressed:
                self._release_action(action)
    
    def update(self):
        """
        Update input state (call each frame)
        
        Checks for released buttons to reset button states
        """
        # Keyboard encoders still arrive as KEYDOWN/KEYUP events on cabinets,
        # so always refresh keyboard-backed actions regardless of mode.
        keys = pygame.key.get_pressed()

        for key, action in self.key_to_action.items():
            if not keys[key]:
                self.button_states[action] = False

        if self.joystick:
            button_count = self.joystick.get_numbuttons()
            for button in self.joystick_button_actions:
                if button < button_count and self.joystick.get_button(button):
                    self.pressed_joystick_buttons.add(button)
                else:
                    self.pressed_joystick_buttons.discard(button)

            for action in set(self.joystick_button_actions.values()):
                action_is_pressed = any(
                    pressed_action == action and button in self.pressed_joystick_buttons
                    for button, pressed_action in self.joystick_button_actions.items()
                )
                if action_is_pressed:
                    self.button_states[action] = True
                else:
                    self.button_states[action] = False

            hat_x, hat_y = self.joystick.get_hat(0) if self.joystick.get_numhats() > 0 else (0, 0)
            if hat_x == 0:
                self._release_actions([InputAction.NAV_LEFT, InputAction.NAV_RIGHT])
            if hat_y == 0:
                self._release_actions([InputAction.NAV_UP, InputAction.NAV_DOWN])

            if self.joystick.get_numaxes() > 0:
                x_axis = self.joystick.get_axis(0)
                if abs(x_axis) <= self.joystick_deadzone:
                    self._release_actions([InputAction.NAV_LEFT, InputAction.NAV_RIGHT])

            if self.joystick.get_numaxes() > 1:
                y_axis = self.joystick.get_axis(1)
                if abs(y_axis) <= self.joystick_deadzone:
                    self._release_actions([InputAction.NAV_UP, InputAction.NAV_DOWN])
    
    def trigger_action_by_name(self, action_name: str):
        """
        Manually trigger an action by name (useful for touch interface)
        
        Args:
            action_name: String name of the action
        """
        try:
            action = InputAction[action_name.upper()]
            self._trigger_action(action)
        except KeyError:
            print(f"Unknown action: {action_name}")
    
    def get_hold_actions(self) -> List[InputAction]:
        """Get list of hold button actions"""
        return [
            InputAction.HOLD_1,
            InputAction.HOLD_2,
            InputAction.HOLD_3,
            InputAction.HOLD_4,
            InputAction.HOLD_5,
        ]

    def are_actions_pressed(self, *actions: InputAction) -> bool:
        """Return whether every requested action is currently held."""
        return all(self.button_states[action] for action in actions)
    
    def cleanup(self):
        """Clean up hardware resources"""
        if not self.simulation_mode:
            # TODO: Cleanup GPIO when implemented
            # GPIO.cleanup()
            pass


# Helper function to display current key mappings
def get_key_mapping_help() -> str:
    """
    Get help text showing keyboard mappings for simulation mode
    
    Returns:
        String with key mapping information
    """
    help_text = """
    KEYBOARD CONTROLS (Simulation Mode)
    ====================================
    
    GAME PLAY:
      1-5         : Hold cards 1-5
      B           : Bet One Credit
      M           : Max Bet
            F           : Force Bonus Four of a Kind (debug/demo)
      C           : Cashout
    
    NAVIGATION (Menu & Viewers):
      Arrow Keys  : Navigate menus
      W/A/S/D     : Navigate menus (alternative)
    
    UI INTERACTION:
      Enter/Space : Select item / Confirm
      Esc         : Back / Cancel / Return to menu
    
    MOUSE/TOUCH:
      Click on items to select them directly
    
    JOYSTICK SUPPORT:
      D-Pad       : Navigate menus
      Left Stick  : Navigate menus
      A Button    : Select item
      B Button    : Back / Cancel
      Y Button    : Bet One
      LB Button   : Max Bet
      Right Stick Press : Cashout
    """
    return help_text.strip()
