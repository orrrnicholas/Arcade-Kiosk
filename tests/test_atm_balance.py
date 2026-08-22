from types import SimpleNamespace
from unittest.mock import Mock

from app import input_handlers, session_manager
from app import kiosk as kiosk_module
from app import runtime as runtime_module


class SoundManagerStub:
    def __init__(self):
        self.errors = 0

    def play_button_click(self):
        pass

    def play_error(self):
        self.errors += 1

    def start_attract_mode(self):
        pass

    def stop_attract_mode(self):
        pass


def make_kiosk(balance_cents=0):
    sound_manager = SoundManagerStub()
    return SimpleNamespace(
        balance_cents=balance_cents,
        in_menu=True,
        pending_confirmation=None,
        atm_dialog_rects={},
        dialog_pointer_active=False,
        sound_manager=sound_manager,
        game=None,
        renderer=None,
        arcade_renderer=object(),
        session_archived=False,
        career_stats=None,
        _register_input_handlers=lambda: None,
    )


def test_atm_deposit_and_withdraw_change_cash_balance():
    kiosk = make_kiosk()

    input_handlers.open_atm_dialog(kiosk)
    kiosk.pending_confirmation["data"]["amount_index"] = 3
    input_handlers.confirm_atm_transaction(kiosk)
    assert kiosk.balance_cents == 5000

    input_handlers.open_atm_dialog(kiosk)
    kiosk.pending_confirmation["data"]["operation"] = "withdraw"
    kiosk.pending_confirmation["data"]["amount_index"] = 1
    input_handlers.confirm_atm_transaction(kiosk)
    assert kiosk.balance_cents == 4000


def test_atm_rejects_withdrawal_above_balance():
    kiosk = make_kiosk(balance_cents=1000)

    input_handlers.open_atm_dialog(kiosk)
    kiosk.pending_confirmation["data"]["operation"] = "withdraw"
    input_handlers.confirm_atm_transaction(kiosk)

    assert kiosk.balance_cents == 1000
    assert kiosk.sound_manager.errors == 1
    assert kiosk.pending_confirmation is not None


def test_atm_navigation_selects_operation_and_amount():
    kiosk = kiosk_module.VideoPokerKiosk.__new__(kiosk_module.VideoPokerKiosk)
    kiosk.pending_confirmation = {
        "action": "atm",
        "data": {
            "operation": "deposit",
            "amount_options_cents": [500, 1000, 2000, 5000, 10000],
            "amount_index": 2,
        },
    }

    kiosk.handle_dialog_navigation("nav_down")
    kiosk.handle_dialog_navigation("nav_right")

    assert kiosk.pending_confirmation["data"]["operation"] == "withdraw"
    assert kiosk.pending_confirmation["data"]["amount_index"] == 3


def test_game_uses_atm_balance_and_returns_remaining_money():
    kiosk = make_kiosk(balance_cents=2000)
    selection = {
        "game_type": "POKER",
        "variant": "Jacks or Better",
        "hands": 1,
        "denomination": 0.25,
    }

    session_manager.start_game_from_menu(kiosk, selection)

    assert kiosk.game.credits == 80
    assert kiosk.balance_cents == 0

    kiosk.game.credits = 72
    session_manager.return_to_menu(kiosk)

    assert kiosk.game is None
    assert kiosk.balance_cents == 1800


def test_game_does_not_start_without_one_credit():
    kiosk = make_kiosk(balance_cents=10)
    selection = {
        "game_type": "POKER",
        "variant": "Jacks or Better",
        "hands": 1,
        "denomination": 0.25,
    }

    session_manager.start_game_from_menu(kiosk, selection)

    assert kiosk.game is None
    assert kiosk.balance_cents == 10
    assert kiosk.sound_manager.errors == 1


def test_pending_atm_dialog_is_presented_after_render(monkeypatch):
    kiosk = kiosk_module.VideoPokerKiosk.__new__(kiosk_module.VideoPokerKiosk)
    kiosk.running = True
    kiosk.pending_confirmation = {"action": "atm"}
    kiosk.clock = SimpleNamespace(
        get_time=lambda: 0,
        tick=lambda _fps: setattr(kiosk, "running", False),
    )
    kiosk._render_confirmation_dialog = Mock()
    kiosk.cleanup = Mock()

    monkeypatch.setattr(kiosk_module, "process_events", lambda _kiosk: None)
    monkeypatch.setattr(kiosk_module, "update_game_state", lambda _kiosk, _delta: None)
    monkeypatch.setattr(kiosk_module, "render_frame", lambda _kiosk: None)
    display_flip = Mock()
    monkeypatch.setattr(kiosk_module.pygame.display, "flip", display_flip)

    kiosk.run()

    kiosk._render_confirmation_dialog.assert_called_once_with()
    display_flip.assert_called_once_with()


def test_menu_does_not_present_bare_frame_behind_pending_atm(monkeypatch):
    menu_renderer = Mock()
    menu_renderer.current_denomination = 0.25
    kiosk = SimpleNamespace(
        in_menu=True,
        pending_confirmation={"action": "atm"},
        menu_renderer=menu_renderer,
        balance_cents=0,
        advanced_features_viewer=None,
        game=None,
    )
    monkeypatch.setattr(runtime_module.pygame.mouse, "get_pos", lambda: (10, 20))

    runtime_module.render_frame(kiosk)

    menu_renderer.render.assert_called_once_with((10, 20), present=False)


def test_atm_pointer_release_does_not_reach_menu():
    kiosk = make_kiosk()
    kiosk.dialog_pointer_active = True
    kiosk.menu_renderer = Mock()

    input_handlers.handle_pointer_up(kiosk, (100, 100))

    assert kiosk.dialog_pointer_active is False
    kiosk.menu_renderer.handle_pointer_up.assert_not_called()