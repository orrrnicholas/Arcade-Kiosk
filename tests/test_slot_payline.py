from types import SimpleNamespace

import pygame

from display.slot_renderer import SlotRenderer


def test_three_reel_payline_remains_visible_without_win(monkeypatch):
    renderer = SlotRenderer.__new__(SlotRenderer)
    renderer.screen = object()
    renderer.width = 1920
    renderer._payline_current_index = 0
    renderer._payline_display_timer = 0.0
    renderer._last_winning_lines = []

    draw_calls = []
    monkeypatch.setattr(
        pygame.draw,
        "line",
        lambda surface, color, start, end, width: draw_calls.append(
            (surface, color, start, end, width)
        ),
    )
    game = SimpleNamespace(reels=["CHERRY", "BAR", "SEVEN"], winning_lines=[])

    renderer._render_payline(game)

    assert draw_calls == [
        (renderer.screen, (0, 0, 0), (440, 400), (1480, 400), 6)
    ]