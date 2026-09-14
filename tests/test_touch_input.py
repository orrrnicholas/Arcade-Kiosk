"""Regression tests for touchscreen pointer event routing."""

import os
from types import SimpleNamespace
from unittest.mock import Mock

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

from app.runtime import FINGERDOWN, process_events


def _make_kiosk():
    return SimpleNamespace(
        running=True,
        game=None,
        in_menu=False,
        screen=SimpleNamespace(get_width=lambda: 1280, get_height=lambda: 720),
        _handle_pointer_down=Mock(),
        _handle_pointer_move=Mock(),
        _handle_pointer_up=Mock(),
        _handle_pointer_wheel=Mock(),
    )


def test_touch_mouse_event_is_not_dispatched_as_a_second_pointer_down(monkeypatch):
    if FINGERDOWN is None:
        return

    kiosk = _make_kiosk()
    events = [
        pygame.event.Event(FINGERDOWN, x=0.25, y=0.5),
        pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            button=1,
            pos=(320, 360),
            touch=True,
        ),
    ]
    monkeypatch.setattr(pygame.event, "get", lambda: events)

    process_events(kiosk)

    kiosk._handle_pointer_down.assert_called_once_with((320, 360))


def test_regular_mouse_event_is_still_dispatched(monkeypatch):
    kiosk = _make_kiosk()
    mouse_down = pygame.event.Event(
        pygame.MOUSEBUTTONDOWN,
        button=1,
        pos=(400, 300),
        touch=False,
    )
    monkeypatch.setattr(pygame.event, "get", lambda: [mouse_down])

    process_events(kiosk)

    kiosk._handle_pointer_down.assert_called_once_with((400, 300))