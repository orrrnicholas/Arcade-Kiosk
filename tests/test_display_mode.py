"""Regression tests for kiosk display mode selection."""

from unittest.mock import Mock

import pygame

from display.renderer import create_display


def test_pygame2_fullscreen_uses_current_desktop_mode(monkeypatch):
    if tuple(pygame.version.vernum) < (2, 0, 0):
        return

    screen = Mock()
    screen.get_size.return_value = (1280, 720)
    set_mode = Mock(return_value=screen)
    monkeypatch.setattr(pygame, "init", Mock())
    monkeypatch.setattr(pygame.display, "set_mode", set_mode)
    monkeypatch.setattr(pygame.display, "set_caption", Mock())
    monkeypatch.setattr(pygame.mouse, "set_visible", Mock())
    monkeypatch.setattr(pygame.event, "set_allowed", Mock())

    created_screen, _ = create_display(fullscreen=True)

    assert created_screen is screen
    assert set_mode.call_args.args[0] == (0, 0)
    assert set_mode.call_args.args[1] & pygame.FULLSCREEN