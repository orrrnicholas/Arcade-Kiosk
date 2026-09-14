"""Compatibility helpers for RetroPie's system Pygame package."""

from __future__ import annotations

from typing import Any, Optional


def enable_legacy_pygame_compatibility(pygame_module: Optional[Any] = None) -> None:
    """Adapt Pygame 2-style drawing calls for Pygame 1.9."""
    if pygame_module is None:
        import pygame as pygame_module

    if tuple(pygame_module.version.vernum) >= (2, 0, 0):
        return
    if getattr(pygame_module.draw, "_arcade_kiosk_legacy_compat", False):
        return

    original_draw_rect = pygame_module.draw.rect
    original_draw_line = pygame_module.draw.line

    def draw_rect(surface: Any, color: Any, rect: Any, width: int = 0, **kwargs: Any) -> Any:
        return original_draw_rect(surface, color, rect, width)

    def draw_line(
        surface: Any,
        color: Any,
        start_pos: Any,
        end_pos: Any,
        width: int = 1,
    ) -> Any:
        return original_draw_line(surface, color, start_pos, end_pos, width)

    pygame_module.draw.rect = draw_rect
    pygame_module.draw.line = draw_line
    pygame_module.draw._arcade_kiosk_legacy_compat = True
