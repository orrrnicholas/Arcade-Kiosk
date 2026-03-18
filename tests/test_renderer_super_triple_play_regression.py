"""Regression tests for renderer overlay tuple handling in Super Triple Play."""

import os
from types import SimpleNamespace

import pygame

from display.arcade_renderer import ArcadeRenderer
from display.paytable_professional import ProfessionalPaytableRenderer


def _init_pygame_for_tests():
    """Initialize pygame in headless mode when available."""
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    if not pygame.get_init():
        pygame.init()


def _make_game_stub():
    hand = SimpleNamespace(
        cards=["c1", "c2", "c3", "c4", "c5"],
        held=[False, False, False, False, False],
    )

    paytable = SimpleNamespace(
        # Mark Straight Flush as boosted row to mirror blue Super Triple Play badges.
        get_outcome_name=lambda hand_name, hand_details: hand_name,
        is_super_row=lambda outcome_name: outcome_name == "Straight Flush",
    )

    return SimpleNamespace(
        hands=[hand],
        current_bet=6,
        variant="Jacks or Better",
        super_triple_play=True,
        ultimate_x_enabled=False,
        paytable=paytable,
        get_visible_card_count=lambda *_: 5,
    )


def _make_renderer_with_noop_drawing(screen):
    renderer = ArcadeRenderer(screen)
    renderer._render_base_hand_win_label = lambda *args, **kwargs: None
    renderer._draw_large_card = lambda *args, **kwargs: pygame.Rect(0, 0, 10, 10)
    renderer._draw_card_back = lambda *args, **kwargs: None
    renderer._play_badge_win_sound = lambda *args, **kwargs: None
    renderer._draw_base_result_badge = lambda *args, **kwargs: None
    renderer._draw_next_multiplier_label = lambda *args, **kwargs: None
    renderer._render_ultimate_x_status_panel = lambda *args, **kwargs: None
    return renderer


def test_render_base_hand_accepts_boosted_overlay_triplet():
    """Base-hand renderer should not crash when overlay returns hand details tuple."""
    _init_pygame_for_tests()
    screen = pygame.display.set_mode((1280, 720))

    renderer = _make_renderer_with_noop_drawing(screen)
    game = _make_game_stub()

    renderer._get_grid_hand_result_for_overlay = lambda *args, **kwargs: (
        "Straight Flush",
        300,
        {"source": "super_triple_play_boost"},
    )

    # Regression assertion: this used to raise "too many values to unpack".
    renderer._render_base_hand(game, 20, 120, 1240, 260, 180)


def test_render_single_hand_accepts_boosted_overlay_triplet():
    """Single-hand renderer path should also accept 3-value overlay results."""
    _init_pygame_for_tests()
    screen = pygame.display.set_mode((1280, 720))

    renderer = _make_renderer_with_noop_drawing(screen)
    game = _make_game_stub()

    renderer._get_grid_hand_result_for_overlay = lambda *args, **kwargs: (
        "Straight Flush",
        300,
        {"source": "super_triple_play_boost"},
    )

    # Regression assertion: this path had the same unpacking bug.
    renderer._render_single_hand_cards(game, 40, 80, 1200, 560)


def test_professional_paytable_renders_six_bet_columns_for_super_triple_play():
    """PAYS renderer should accept 6-column payout rows used by Super Triple Play."""
    _init_pygame_for_tests()
    screen = pygame.display.set_mode((1280, 720))

    renderer = ProfessionalPaytableRenderer(screen)
    hands = [
        ("Royal Flush", [0, 0, 0, 0, 0, 4000]),
        ("Straight Flush", [0, 0, 0, 0, 0, 300]),
        ("Four of a Kind", [0, 0, 0, 0, 0, 500]),
    ]

    # Regression assertion: 6th-column values should render without truncation-related errors.
    renderer.render_poker_paytable(
        game_name="VIDEO POKER",
        variant="SUPER TRIPLE PLAY - JACKS OR BETTER",
        hands=hands,
    )
