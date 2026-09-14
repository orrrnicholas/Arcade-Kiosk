import pygame
from collections import defaultdict
from unittest.mock import Mock, patch

import config
from app.runtime import _update_shutdown_chord
from hardware.input_manager import InputAction, InputManager


def test_current_buttons_and_optional_hotkey_button_are_assigned():
    manager = InputManager(
        joystick_button_mappings=config.USB_CONTROLLER_BUTTON_MAPPINGS,
    )

    assert manager.joystick_button_actions == {
        0: InputAction.HOLD_1,
        1: InputAction.HOLD_2,
        2: InputAction.HOLD_3,
        3: InputAction.HOLD_4,
        4: InputAction.HOLD_5,
        5: InputAction.BET_ONE,
        6: InputAction.MAX_BET,
        7: InputAction.DEAL_DRAW,
        8: InputAction.SELECT,
        9: InputAction.BACK,
        10: InputAction.CASHOUT,
    }


def test_action_button_is_dedicated_to_deal_draw():
    manager = InputManager(
        joystick_button_mappings=config.USB_CONTROLLER_BUTTON_MAPPINGS,
    )

    pressed = manager.process_event(
        pygame.event.Event(pygame.JOYBUTTONDOWN, button=7)
    )
    manager.process_event(pygame.event.Event(pygame.JOYBUTTONUP, button=7))

    assert pressed is InputAction.DEAL_DRAW
    assert manager.button_states[InputAction.DEAL_DRAW] is False


def test_action_button_invokes_registered_deal_draw_handler():
    manager = InputManager(
        joystick_button_mappings=config.USB_CONTROLLER_BUTTON_MAPPINGS,
    )
    deal_draw = Mock()
    manager.register_handler(InputAction.DEAL_DRAW, deal_draw)

    manager.process_event(pygame.event.Event(pygame.JOYBUTTONDOWN, button=7))

    deal_draw.assert_called_once_with()


def test_start_button_selects_and_optional_hotkey_button_cashouts():
    manager = InputManager(
        joystick_button_mappings=config.USB_CONTROLLER_BUTTON_MAPPINGS,
    )

    current_select = manager.process_event(
        pygame.event.Event(pygame.JOYBUTTONDOWN, button=8)
    )
    manager.process_event(pygame.event.Event(pygame.JOYBUTTONUP, button=8))
    optional_hotkey = manager.process_event(
        pygame.event.Event(pygame.JOYBUTTONDOWN, button=10)
    )

    assert current_select is InputAction.SELECT
    assert optional_hotkey is InputAction.CASHOUT


def test_absent_optional_button_does_not_affect_current_ten_button_controller():
    manager = InputManager(
        joystick_button_mappings=config.USB_CONTROLLER_BUTTON_MAPPINGS,
    )
    manager.joystick = Mock()
    manager.joystick.get_numbuttons.return_value = 10
    manager.joystick.get_button.side_effect = lambda button: button == 8
    manager.joystick.get_numhats.return_value = 0
    manager.joystick.get_numaxes.return_value = 0
    manager.button_states[InputAction.SELECT] = True

    with patch("hardware.input_manager.pygame.key.get_pressed", return_value=defaultdict(bool)):
        manager.update()

    assert manager.button_states[InputAction.SELECT] is True


def test_joystick_direction_returns_navigation_action():
    manager = InputManager(
        joystick_button_mappings=config.USB_CONTROLLER_BUTTON_MAPPINGS,
    )

    action = manager.process_event(
        pygame.event.Event(pygame.JOYAXISMOTION, axis=0, value=1.0)
    )

    assert action is InputAction.NAV_RIGHT


def test_shutdown_requires_both_buttons_for_full_hold():
    manager = InputManager(
        joystick_button_mappings=config.USB_CONTROLLER_BUTTON_MAPPINGS,
    )
    kiosk = type("KioskStub", (), {})()
    kiosk.input_manager = manager
    kiosk.shutdown_chord_started_at = None
    kiosk.pending_confirmation = {"action": "launch_retropie"}
    kiosk.next_application = None
    kiosk.running = True

    manager.button_states[InputAction.CASHOUT] = True
    _update_shutdown_chord(kiosk, now=10.0)
    assert kiosk.shutdown_chord_started_at is None

    manager.button_states[InputAction.BACK] = True
    _update_shutdown_chord(kiosk, now=11.0)
    _update_shutdown_chord(kiosk, now=11.0 + config.SHUTDOWN_HOLD_SECONDS - 0.01)
    assert kiosk.running is True
    assert kiosk.pending_confirmation is None

    _update_shutdown_chord(kiosk, now=11.0 + config.SHUTDOWN_HOLD_SECONDS)
    assert kiosk.running is False
    assert kiosk.next_application == "shutdown"