from types import SimpleNamespace
from unittest.mock import Mock, patch

import pygame

from app.runtime import _handle_keydown
from display.arcade_renderer import ArcadeRenderer
from display.menu import MenuRenderer
from display.slot_renderer import SlotRenderer
from game.poker_game import GameState


def test_game_control_navigation_skips_disabled_buttons():
    renderer = ArcadeRenderer.__new__(ArcadeRenderer)
    renderer.focused_control_key = "DEAL DRAW"
    renderer._is_bottom_button_disabled = lambda _game, key: key == "BET ONE"
    game = SimpleNamespace(state=GameState.BETTING)

    assert renderer.handle_control_navigation("nav_right", game) == "BET MAX"
    assert renderer.handle_control_navigation("nav_right", game) == "PAYS"
    assert renderer.handle_control_navigation("nav_left", game) == "BET MAX"


def test_slot_control_navigation_uses_same_focus_contract():
    renderer = SlotRenderer.__new__(SlotRenderer)
    renderer.focused_control_key = "DEAL DRAW"
    renderer._is_bottom_button_disabled = lambda _game, key: key == "SPEED"
    game = SimpleNamespace(state=GameState.BETTING)

    assert renderer.handle_control_navigation("nav_right", game) == "BET ONE"
    assert renderer.handle_control_navigation("nav_left", game) == "DEAL DRAW"


def test_select_activates_focused_game_control():
    renderer = SimpleNamespace(
        view_mode="GAME",
        get_focused_control=Mock(return_value="HELP"),
    )
    kiosk = SimpleNamespace(
        in_menu=False,
        game=SimpleNamespace(game_type="POKER"),
        renderer=renderer,
        paytable_viewer=None,
        tutorial=None,
        advanced_features_viewer=None,
        pending_confirmation=None,
        sound_manager=SimpleNamespace(play_error=Mock()),
    )

    with patch("app.input_handlers.handle_button_click") as handle_button_click:
        _handle_keydown(kiosk, pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))

    handle_button_click.assert_called_once_with(kiosk, "HELP")


def test_select_activates_focused_control_from_special_view():
    renderer = SimpleNamespace(
        view_mode="PAYS",
        professional_paytable=SimpleNamespace(),
        get_focused_control=Mock(return_value="PAYS"),
    )
    kiosk = SimpleNamespace(
        in_menu=False,
        game=SimpleNamespace(game_type="POKER"),
        renderer=renderer,
        paytable_viewer=None,
        tutorial=None,
        advanced_features_viewer=None,
        pending_confirmation=None,
        sound_manager=SimpleNamespace(play_error=Mock()),
    )

    with patch("app.input_handlers.handle_button_click") as handle_button_click:
        _handle_keydown(kiosk, pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))

    handle_button_click.assert_called_once_with(kiosk, "PAYS")
    renderer.get_focused_control.assert_called_once_with(kiosk.game, {"PAYS", "HELP"})


def test_select_changes_focused_denomination():
    game = SimpleNamespace(game_type="POKER", cycle_denomination=Mock())
    renderer = SimpleNamespace(
        view_mode="GAME",
        get_focused_control=Mock(return_value="DENOMINATION"),
    )
    kiosk = SimpleNamespace(
        in_menu=False,
        game=game,
        renderer=renderer,
        paytable_viewer=None,
        tutorial=None,
        advanced_features_viewer=None,
        pending_confirmation=None,
        sound_manager=SimpleNamespace(play_button_click=Mock(), play_error=Mock()),
    )

    _handle_keydown(kiosk, pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))

    game.cycle_denomination.assert_called_once_with()
    kiosk.sound_manager.play_button_click.assert_called_once_with()


def test_menu_controls_are_reachable_and_selectable():
    menu = MenuRenderer.__new__(MenuRenderer)
    menu.menu_focus = "denom"
    menu.selected_control_idx = 0
    menu.stats_available = True
    menu.has_active_game = True
    menu.current_credits = 10

    menu.handle_navigation("nav_right")

    assert menu.menu_focus == "controls"
    assert menu.handle_menu_selection() == {"action": "show_stats"}

    menu.handle_navigation("nav_right")
    assert menu.handle_menu_selection() == {"action": "return_to_game"}

    menu.handle_navigation("nav_right")
    assert menu.handle_menu_selection() == {"action": "atm"}