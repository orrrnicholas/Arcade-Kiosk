"""Regression coverage for RetroPie's legacy Pygame package."""

import os
from types import SimpleNamespace
from unittest.mock import Mock

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

from app.pygame_compat import enable_legacy_pygame_compatibility
from display.menu import MenuRenderer


def test_legacy_draw_keywords_are_converted_to_positional_arguments():
    rect = Mock(return_value="rect")
    line = Mock(return_value="line")
    legacy_pygame = SimpleNamespace(
        version=SimpleNamespace(vernum=(1, 9, 4)),
        draw=SimpleNamespace(rect=rect, line=line),
    )

    enable_legacy_pygame_compatibility(legacy_pygame)

    assert legacy_pygame.draw.rect(None, None, None, width=3, border_radius=8) == "rect"
    assert legacy_pygame.draw.line(None, None, (0, 0), (1, 1), width=4) == "line"
    rect.assert_called_once_with(None, None, None, 3)
    line.assert_called_once_with(None, None, (0, 0), (1, 1), 4)


def test_menu_renders_through_legacy_draw_wrappers():
    pygame.init()
    screen = pygame.display.set_mode((1280, 720))
    original_version = pygame.version.vernum
    original_rect = pygame.draw.rect
    original_line = pygame.draw.line

    try:
        pygame.version.vernum = (1, 9, 4)
        enable_legacy_pygame_compatibility(pygame)
        MenuRenderer(screen).render(present=False)
    finally:
        pygame.version.vernum = original_version
        pygame.draw.rect = original_rect
        pygame.draw.line = original_line
        if hasattr(pygame.draw, "_arcade_kiosk_legacy_compat"):
            del pygame.draw._arcade_kiosk_legacy_compat