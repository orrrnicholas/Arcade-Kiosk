"""Session and game lifecycle management for the kiosk application."""

from __future__ import annotations

from typing import TYPE_CHECKING, Dict

import config
from game.poker_game import VideoPokerGame
from game.slot_machine import SlotMachineGame
from game.black_stallion import BlackStallionSlot
from game.double_top_dollar import DoubleTopDollarSlot

if TYPE_CHECKING:
    from app.kiosk import VideoPokerKiosk


def archive_session(kiosk: VideoPokerKiosk) -> None:
    """Persist current session into career stats."""
    if not kiosk.game or kiosk.session_archived:
        return

    session_summary = kiosk.game.get_session_stats()
    if session_summary.get("hands_played", 0) <= 0:
        return

    # Poker sessions have richer state objects. Slot sessions already expose final values in summary.
    if hasattr(kiosk.game, "session_stats") and hasattr(kiosk.game.session_stats, "end_session"):
        kiosk.game.session_stats.ending_credits = kiosk.game.credits
        kiosk.game.session_stats.end_session()

    # Save career stats if enabled
    if config.ENABLE_CAREER_STATS and kiosk.career_stats:
        kiosk.career_stats.add_session(session_summary)

    kiosk.session_archived = True


def start_game_from_menu(kiosk: VideoPokerKiosk, selection: Dict) -> None:
    """
    Start a new game with menu selections.

    Args:
        kiosk: Kiosk application instance
        selection: Dictionary with variant, hands, denomination, and optional ultimate_x flag
    """
    denomination = selection["denomination"]
    if selection.get("variant") == "Black Stallion":
        denomination = 0.01
    denomination_cents = int(round(denomination * 100))
    starting_credits = kiosk.balance_cents // denomination_cents
    if starting_credits <= 0:
        kiosk.sound_manager.play_error()
        print("Insufficient ATM balance. Deposit money before starting a game.")
        return

    game_dollars = starting_credits * denomination_cents / 100

    print("\n" + "=" * 50)
    print("Starting new game:")
    print(f"  Game Type: {selection.get('game_type', 'POKER')}")
    print(f"  Variant: {selection['variant']}")
    print(f"  Hands: {selection.get('hands', 1)}")
    print(f"  Denomination: ${selection['denomination']:.2f}")

    game_type = selection.get("game_type", "POKER")
    ultimate_x_enabled = selection.get('ultimate_x', False)
    super_triple_play_enabled = selection.get('super_triple_play', False)

    if game_type == "SLOTS":
        variant = selection.get("variant", "Pinball")
        
        # Create appropriate slot machine based on variant
        if variant == "Black Stallion":
            kiosk.game = BlackStallionSlot(
                initial_dollars=game_dollars,
                denomination=selection.get("denomination", 0.01),
            )
        elif variant == "Double Top Dollar":
            kiosk.game = DoubleTopDollarSlot(
                initial_dollars=game_dollars,
                denomination=selection["denomination"],
            )
        else:  # Default to Pinball
            kiosk.game = SlotMachineGame(
                initial_dollars=game_dollars,
                denomination=selection["denomination"],
            )
        
        kiosk.renderer = kiosk.slot_renderer
    else:
        if ultimate_x_enabled:
            print("  Ultimate X: ENABLED")
        if super_triple_play_enabled:
            print("  Super Triple Play: ENABLED (max bet 6)")

        kiosk.game = VideoPokerGame(
            variant=selection["variant"],
            num_hands=selection.get("hands", 1),
            initial_dollars=game_dollars,
            denomination=selection["denomination"],
            ultimate_x=ultimate_x_enabled,
            super_triple_play=super_triple_play_enabled,
        )
        kiosk.renderer = kiosk.arcade_renderer

    kiosk.balance_cents -= starting_credits * denomination_cents

    print("=" * 50 + "\n")

    kiosk._register_input_handlers()

    kiosk.sound_manager.stop_attract_mode()

    kiosk.in_menu = False
    kiosk.session_archived = False

    print(f"Credits: {kiosk.game.credits}")
    print(f"Ready to play!\n")


def return_to_menu(kiosk: VideoPokerKiosk) -> None:
    """Return to main menu."""
    kiosk.sound_manager.play_button_click()

    if kiosk.game and kiosk.game.credits > 0:
        cash_value_cents = kiosk.game.credits * int(round(kiosk.game.denomination * 100))
        cash_value = cash_value_cents / 100
        kiosk.balance_cents += cash_value_cents
        print(f"\nCashing out: {kiosk.game.credits} credits (${cash_value:.2f})")

    archive_session(kiosk)

    print("Returning to menu...\n")

    kiosk.game = None
    kiosk.renderer = kiosk.arcade_renderer
    kiosk.in_menu = True

    kiosk.sound_manager.start_attract_mode()
