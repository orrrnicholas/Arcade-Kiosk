import pygame

import config
from hardware.input_manager import InputAction, InputManager


def test_all_ten_usb_buttons_are_assigned():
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
        7: InputAction.SELECT,
        8: InputAction.CASHOUT,
        9: InputAction.BACK,
    }


def test_joystick_button_press_returns_action_and_release_resets_it():
    manager = InputManager(
        joystick_button_mappings=config.USB_CONTROLLER_BUTTON_MAPPINGS,
    )

    pressed = manager.process_event(
        pygame.event.Event(pygame.JOYBUTTONDOWN, button=7)
    )
    manager.process_event(pygame.event.Event(pygame.JOYBUTTONUP, button=7))

    assert pressed is InputAction.SELECT
    assert manager.button_states[InputAction.SELECT] is False


def test_joystick_direction_returns_navigation_action():
    manager = InputManager(
        joystick_button_mappings=config.USB_CONTROLLER_BUTTON_MAPPINGS,
    )

    action = manager.process_event(
        pygame.event.Event(pygame.JOYAXISMOTION, axis=0, value=1.0)
    )

    assert action is InputAction.NAV_RIGHT