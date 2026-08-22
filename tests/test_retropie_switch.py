"""Tests for switching between Arcade Kiosk and RetroPie."""

from types import SimpleNamespace
from unittest.mock import Mock, patch

import pygame

import main
from app import input_handlers
from app.runtime import _handle_keydown
from display.menu import MenuRenderer


def _kiosk_stub():
    return SimpleNamespace(
        in_menu=True,
        running=True,
        next_application=None,
        pending_confirmation=None,
        advanced_features_viewer=None,
        sound_manager=SimpleNamespace(play_button_click=Mock()),
    )


def test_retropie_menu_button_returns_launch_action():
    menu = MenuRenderer.__new__(MenuRenderer)
    menu.credits_rect = None
    menu.atm_button_rect = None
    menu.retropie_button_rect = pygame.Rect(10, 10, 140, 60)
    menu.stats_button_rect = None
    menu.menu_back_button_rect = None

    assert menu.handle_click((20, 20)) == {"action": "launch_retropie"}


def test_back_from_main_menu_opens_retropie_confirmation():
    kiosk = _kiosk_stub()
    event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)

    _handle_keydown(kiosk, event)

    assert kiosk.running is True
    assert kiosk.pending_confirmation["action"] == "launch_retropie"
    assert kiosk.pending_confirmation["focused_button"] == "no"


def test_confirming_retropie_stops_kiosk_with_launch_request():
    kiosk = _kiosk_stub()
    input_handlers.open_retropie_dialog(kiosk)

    input_handlers.confirm_dialog_yes(kiosk)

    assert kiosk.running is False
    assert kiosk.next_application == "retropie"
    assert kiosk.pending_confirmation is None


def test_launch_retropie_waits_for_emulationstation():
    with (
        patch("main.shutil.which", return_value="/usr/bin/emulationstation"),
        patch("main.subprocess.run") as run,
    ):
        main.launch_retropie()

    run.assert_called_once_with(["/usr/bin/emulationstation"], check=False)