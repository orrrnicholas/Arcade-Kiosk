"""Input action handlers for the kiosk application."""

from __future__ import annotations

from typing import TYPE_CHECKING

import config
from game.poker_game import GameState
from hardware.input_manager import get_key_mapping_help

if TYPE_CHECKING:
    from app.kiosk import VideoPokerKiosk


def is_slots_game(kiosk: VideoPokerKiosk) -> bool:
    """Return True when the active game is the slot machine mode."""
    return bool(kiosk.game and getattr(kiosk.game, 'game_type', 'POKER') == 'SLOTS')


def is_hand_in_progress(kiosk: VideoPokerKiosk) -> bool:
    """Check if a hand/spin is currently in progress."""
    if not kiosk.game or kiosk.in_menu:
        return False
    if is_slots_game(kiosk):
        return kiosk.game.state in [GameState.INITIAL_DEAL, GameState.COUNTING_UP]
    return kiosk.game.state in [
        GameState.INITIAL_DEAL,
        GameState.HOLDING,
        GameState.DRAWING,
        GameState.EVALUATING,
        GameState.COUNTING_UP,
    ]


def handle_hold(kiosk: VideoPokerKiosk, card_index: int) -> None:
    """Handle hold button press."""
    if not kiosk.game or kiosk.in_menu:
        return
    if kiosk.game.state == GameState.HOLDING:
        was_held = kiosk.game.hands[0].held[card_index] if kiosk.game.hands else False
        if kiosk.game.toggle_hold(card_index):
            if was_held:
                kiosk.sound_manager.play_unhold()
            else:
                kiosk.sound_manager.play_hold()
            print(f"Toggled hold for card {card_index + 1}")


def handle_bet_one(kiosk: VideoPokerKiosk) -> None:
    """Handle bet one button press."""
    if not kiosk.game or kiosk.in_menu:
        return

    if is_slots_game(kiosk):
        kiosk.sound_manager.play_button_click()
        if getattr(kiosk.game, "bonus_entry_pending", False):
            if kiosk.game.continue_to_bonus_mode():
                print("Pinball bonus ready. Press DEAL to launch your first shot.")
            return
        if kiosk.game.state == GameState.SHOWING_RESULTS:
            kiosk.game.finish_round()
        if kiosk.game.bet_one():
            print(f"Bet set to {kiosk.game.current_bet} credit{'s' if kiosk.game.current_bet != 1 else ''}")
        else:
            kiosk.sound_manager.play_error()
            print("Insufficient credits for selected bet")
        return

    # Ultimate X and Super Triple Play don't allow cycling through bets.
    if kiosk.game.ultimate_x_enabled or getattr(kiosk.game, 'super_triple_play', False):
        kiosk.sound_manager.play_error()
        if kiosk.game.ultimate_x_enabled:
            print("Ultimate X requires maximum bet only")
        else:
            print("Super Triple Play requires maximum bet only (6 per hand)")
        return

    if kiosk.game.is_animating():
        kiosk.game.skip_animations()
        return

    kiosk.sound_manager.play_button_click()

    if kiosk.game.state == GameState.SHOWING_RESULTS:
        kiosk.game.finish_round()

    if kiosk.game.bet_one():
        per_hand_cost = kiosk.game.get_bet_cost_per_hand()
        total = kiosk.game.get_total_bet_cost()
        
        # Inform player if fewer hands will be played
        if kiosk.game.playable_hands < kiosk.game.num_hands:
            print(f"Only {kiosk.game.playable_hands} of {kiosk.game.num_hands} hands can be played")
        
        print(f"Bet: {per_hand_cost} x {kiosk.game.playable_hands} = {total} credits")
    else:
        if kiosk.game.state == GameState.IDLE and not kiosk.game.can_bet(1):
            kiosk.sound_manager.play_error()
            print("Insufficient credits or invalid bet")


def handle_max_bet(kiosk: VideoPokerKiosk) -> None:
    """Handle max bet button press."""
    if not kiosk.game or kiosk.in_menu:
        return

    if kiosk.game.is_animating():
        kiosk.game.skip_animations()
        return

    kiosk.sound_manager.play_button_click()

    if is_slots_game(kiosk) and getattr(kiosk.game, "bonus_entry_pending", False):
        if kiosk.game.continue_to_bonus_mode():
            print("Pinball bonus ready. Press DEAL to launch your first shot.")
        return

    if kiosk.game.state == GameState.SHOWING_RESULTS:
        kiosk.game.finish_round()

    if is_slots_game(kiosk):
        if kiosk.game.max_bet():
            print(f"Max bet set ({kiosk.game.current_bet}). Spinning...")
            handle_deal_draw(kiosk)
        else:
            kiosk.sound_manager.play_error()
            print("Insufficient credits for max bet")
        return

    if kiosk.game.max_bet():
        per_hand_cost = kiosk.game.get_bet_cost_per_hand()
        total = kiosk.game.get_total_bet_cost()
        
        # Inform player if fewer hands will be played
        if kiosk.game.playable_hands < kiosk.game.num_hands:
            print(f"Only {kiosk.game.playable_hands} of {kiosk.game.num_hands} hands can be played")
        
        print(f"Max Bet: {per_hand_cost} x {kiosk.game.playable_hands} = {total} credits")
        handle_deal_draw(kiosk)
    else:
        max_bet = kiosk.game.paytable.get_max_bet()
        if kiosk.game.state == GameState.IDLE and not kiosk.game.can_bet(max_bet):
            kiosk.sound_manager.play_error()
            print("Insufficient credits for max bet")


def handle_bonus_four_kind(kiosk: VideoPokerKiosk) -> None:
    """Trigger a debug/demo round that guarantees Four of a Kind in poker mode."""
    if not kiosk.game or kiosk.in_menu:
        return

    if is_slots_game(kiosk):
        kiosk.sound_manager.play_error()
        print("Bonus Four of a Kind trigger is only available in poker mode")
        return

    if kiosk.game.is_animating():
        kiosk.sound_manager.play_error()
        print("Wait for current animation to finish before triggering bonus hand")
        return

    if kiosk.game.trigger_bonus_four_of_a_kind():
        kiosk.sound_manager.play_button_click()
        print("Bonus trigger: guaranteed Four of a Kind hand queued")
    else:
        kiosk.sound_manager.play_error()
        print("Unable to trigger bonus hand in current game state")


def handle_deal_draw(kiosk: VideoPokerKiosk) -> None:
    """Handle deal/draw button press (also acts as rebet when showing results)."""
    if not kiosk.game or kiosk.in_menu:
        return

    if kiosk.game.is_animating():
        kiosk.game.skip_animations()
        return

    kiosk.sound_manager.play_button_click()

    if is_slots_game(kiosk):
        if getattr(kiosk.game, "bonus_entry_pending", False):
            if kiosk.game.continue_to_bonus_mode():
                print("Pinball bonus ready. Press DEAL to launch your first shot.")
            return

        if getattr(kiosk.game, "bonus_mode_active", False) and getattr(kiosk.game, "bonus_waiting_for_shot", False):
            if kiosk.game.launch_bonus_shot():
                print(f"Pinball bonus shot launched ({kiosk.game.bonus_shots_left} left)...")
            return

        if kiosk.game.state == GameState.SHOWING_RESULTS:
            last_bet = kiosk.game.current_bet
            kiosk.game.finish_round()
            if kiosk.game.credits > 0 and last_bet > 0:
                kiosk.game.place_bet(last_bet)
        if kiosk.game.state == GameState.BETTING and kiosk.game.deal_initial():
            print("Spinning reels...")
        return

    if kiosk.game.state == GameState.SHOWING_RESULTS:
        last_bet = kiosk.game.current_bet
        kiosk.game.finish_round()
        if kiosk.game.credits > 0:
            kiosk.game.place_bet(last_bet)
            if kiosk.game.deal_initial():
                kiosk.sound_manager.play_deal()
                print(f"Rebet {last_bet} credits. Dealt new hand.")
    elif kiosk.game.state == GameState.BETTING:
        if kiosk.game.deal_initial():
            print("Dealing initial hand...")
    elif kiosk.game.state == GameState.HOLDING:
        if kiosk.game.draw():
            print("\nDrawing replacement cards...")


def open_idle_service_dialog(kiosk: VideoPokerKiosk) -> None:
    """Open the compact service dialog used by the shared Back button."""
    if not kiosk.game or kiosk.in_menu or kiosk.game.state != GameState.IDLE:
        return

    kiosk.pending_confirmation = {
        "action": "idle_service",
        "message": "Exit Session?",
        "submessage": "MENU or CASH OUT",
        "yes_label": "MENU",
        "no_label": "CASH OUT",
        "data": {"credits": kiosk.game.credits, "denom": kiosk.game.denomination},
        "focused_button": "yes",
    }


def handle_cashout(kiosk: VideoPokerKiosk) -> None:
    """Handle cashout button press - shows confirmation dialog."""
    if not kiosk.game or kiosk.in_menu:
        return
    if kiosk.game.state != GameState.IDLE:
        return

    kiosk.sound_manager.play_button_click()

    if kiosk.game.credits > 0:
        kiosk.pending_confirmation = {
            "action": "cashout",
            "message": f"Cash out {kiosk.game.credits} credits?",
            "submessage": f"${kiosk.game.credits * kiosk.game.denomination:.2f}",
            "data": {"amount": kiosk.game.credits, "denom": kiosk.game.denomination},
            "yes_label": "YES",
            "no_label": "NO",
            "focused_button": "yes",
        }
    else:
        kiosk.sound_manager.play_error()
        print("No credits to cash out")


def open_atm_dialog(kiosk: VideoPokerKiosk) -> None:
    """Open the selectable deposit/withdraw dialog from the main menu."""
    if not kiosk.in_menu:
        return

    amount_options_cents = [int(round(amount * 100)) for amount in config.ATM_AMOUNT_OPTIONS_DOLLARS]
    default_index = amount_options_cents.index(2000) if 2000 in amount_options_cents else 0
    kiosk.pending_confirmation = {
        "action": "atm",
        "data": {
            "balance_cents": kiosk.balance_cents,
            "operation": "deposit",
            "amount_options_cents": amount_options_cents,
            "amount_index": default_index,
        },
    }
    kiosk.sound_manager.play_button_click()


def open_retropie_dialog(kiosk: VideoPokerKiosk) -> None:
    """Confirm leaving the kiosk main menu for RetroPie."""
    if not kiosk.in_menu:
        return

    kiosk.pending_confirmation = {
        "action": "launch_retropie",
        "message": "Switch to RetroPie?",
        "submessage": "Returns after RetroPie exits",
        "yes_label": "RETROPIE",
        "no_label": "CANCEL",
        "data": {},
        "focused_button": "no",
    }
    kiosk.sound_manager.play_button_click()


def confirm_atm_transaction(kiosk: VideoPokerKiosk) -> None:
    """Apply the selected ATM transaction and close the modal."""
    if not kiosk.pending_confirmation or kiosk.pending_confirmation.get("action") != "atm":
        return

    data = kiosk.pending_confirmation["data"]
    amount_cents = data["amount_options_cents"][data["amount_index"]]
    operation = data["operation"]

    if operation == "withdraw" and kiosk.balance_cents < amount_cents:
        kiosk.sound_manager.play_error()
        print("ATM withdrawal declined: insufficient balance\n")
        return

    if operation == "deposit":
        kiosk.balance_cents += amount_cents
    else:
        kiosk.balance_cents -= amount_cents

    kiosk.pending_confirmation = None
    kiosk.atm_dialog_rects = {}
    kiosk.sound_manager.play_button_click()
    print(f"ATM {operation}: ${amount_cents / 100:.2f}")
    print(f"New balance: ${kiosk.balance_cents / 100:.2f}\n")


def handle_atm_dialog_click(kiosk: VideoPokerKiosk, pos: tuple) -> None:
    """Handle pointer input for ATM operation, amount, and command controls."""
    controls = kiosk.atm_dialog_rects
    for operation, rect in controls.get("operations", {}).items():
        if rect.collidepoint(pos):
            kiosk.pending_confirmation["data"]["operation"] = operation
            kiosk.sound_manager.play_button_click()
            return

    amounts = kiosk.pending_confirmation["data"]["amount_options_cents"]
    for amount_cents, rect in controls.get("amounts", []):
        if rect.collidepoint(pos):
            kiosk.pending_confirmation["data"]["amount_index"] = amounts.index(amount_cents)
            kiosk.sound_manager.play_button_click()
            return

    confirm_rect = controls.get("confirm")
    if confirm_rect and confirm_rect.collidepoint(pos):
        confirm_atm_transaction(kiosk)
        return

    cancel_rect = controls.get("cancel")
    if cancel_rect and cancel_rect.collidepoint(pos):
        kiosk.pending_confirmation = None
        kiosk.atm_dialog_rects = {}
        kiosk.sound_manager.play_button_click()


def confirm_dialog_yes(kiosk: VideoPokerKiosk) -> None:
    """Handle left-side dialog confirmation."""
    if not kiosk.pending_confirmation:
        return

    action = kiosk.pending_confirmation["action"]
    data = kiosk.pending_confirmation["data"]

    if action == "cashout" and kiosk.game:
        from app.session_manager import archive_session

        amount = kiosk.game.cashout()
        if amount > 0:
            archive_session(kiosk)
            ticket = kiosk.ticket_printer.print_ticket(amount, data["denom"])

            if ticket:
                print(f"\n{'=' * 50}")
                print(f"CASHOUT: {amount} credits (${ticket.amount:.2f})")
                print(f"Ticket ID: {ticket.ticket_id}")
                print("Keep your ticket to cash in later!")
                print(f"{'=' * 50}\n")
            else:
                print(f"\n{'=' * 50}")
                print(f"CASHOUT: {amount} credits")
                print("Ticket printing unavailable")
                print(f"{'=' * 50}\n")

            kiosk.game.reset_game(0)
            kiosk.session_archived = False
            print("Ready for next player\n")
    elif action == "idle_service":
        kiosk.pending_confirmation = None
        from app import session_manager
        session_manager.return_to_menu(kiosk)
        return
    elif action == "launch_retropie":
        kiosk.next_application = "retropie"
        kiosk.running = False

    kiosk.pending_confirmation = None
    kiosk.sound_manager.play_button_click()


def confirm_dialog_no(kiosk: VideoPokerKiosk) -> None:
    """Handle right-side dialog confirmation or cancel."""
    if not kiosk.pending_confirmation:
        return

    action = kiosk.pending_confirmation["action"]
    data = kiosk.pending_confirmation["data"]
    kiosk.pending_confirmation = None

    if action == "idle_service":
        handle_cashout(kiosk)
        return

    kiosk.sound_manager.play_button_click()


def handle_change_variant(kiosk: VideoPokerKiosk) -> None:
    """Handle change variant button press."""
    if not kiosk.game or kiosk.in_menu:
        return
    if kiosk.game.state != GameState.IDLE:
        return

    if is_slots_game(kiosk):
        kiosk.sound_manager.play_error()
        print("Slot theme selection is done from the menu")
        return

    kiosk.sound_manager.play_button_click()

    current_idx = config.GAME_VARIANTS.index(kiosk.game.variant)
    next_idx = (current_idx + 1) % len(config.GAME_VARIANTS)
    new_variant = config.GAME_VARIANTS[next_idx]

    kiosk.game.change_variant(new_variant)
    print(f"Changed variant to: {new_variant}")


def handle_change_hands(kiosk: VideoPokerKiosk) -> None:
    """Handle change number of hands button press."""
    if not kiosk.game or kiosk.in_menu:
        return
    if kiosk.game.state != GameState.IDLE:
        return

    if is_slots_game(kiosk):
        kiosk.sound_manager.play_error()
        print("This slot runs as a classic single-line machine")
        return

    kiosk.sound_manager.play_button_click()

    hand_options = [3, 5, 10] if getattr(kiosk.game, 'super_triple_play', False) else config.MULTIHAND_OPTIONS
    current_idx = hand_options.index(kiosk.game.num_hands)
    next_idx = (current_idx + 1) % len(hand_options)
    new_hands = hand_options[next_idx]

    kiosk.game.change_num_hands(new_hands)
    print(f"Changed to {new_hands} hand{'s' if new_hands > 1 else ''}")


def handle_quit(kiosk: VideoPokerKiosk) -> None:
    """Handle quit action."""
    if is_hand_in_progress(kiosk):
        kiosk.sound_manager.play_error()
        print("Cannot quit during an active hand. Please finish the current hand first.")
        return

    print("\nShutting down...")
    kiosk.running = False


def handle_cash_in(kiosk: VideoPokerKiosk) -> None:
    """Handle cash in - user inserts ticket to load credits."""
    if not kiosk.ticket_printer.enabled:
        print("Ticket printer is disabled")
        return

    print("\n" + "=" * 50)
    print("CASH IN - INSERT TICKET")
    print("=" * 50)

    kiosk.ticket_printer.list_available_tickets()

    print("Enter ticket ID (or press Enter to cancel):")
    ticket_id = input("> ").strip().upper()

    if not ticket_id:
        print("Cash in cancelled\n")
        return

    ticket = kiosk.ticket_printer.redeem_ticket(ticket_id)

    if ticket:
        if kiosk.game and not kiosk.in_menu:
            kiosk.game.credits += ticket.credits
            print(f"Added {ticket.credits} credits to your game!")
            denom = kiosk.game.denomination
            print(f"New balance: {kiosk.game.credits} credits (${kiosk.game.credits * denom:.2f})\n")
        else:
            print(f"Ticket redeemed! {ticket.credits} credits (${ticket.amount:.2f}) available.")
            print(f"Select a game from the menu to use your credits.\n")
    else:
        print("Invalid or already redeemed ticket\n")


def handle_mouse_click(kiosk: VideoPokerKiosk, pos: tuple) -> None:
    """Handle mouse click (for card holds and button clicks)."""
    if kiosk.pending_confirmation:
        if kiosk.pending_confirmation.get("action") == "atm":
            handle_atm_dialog_click(kiosk, pos)
            return
        yes_rect = kiosk.dialog_yes_rect
        no_rect = kiosk.dialog_no_rect
        if yes_rect is not None and yes_rect.collidepoint(pos):
            confirm_dialog_yes(kiosk)
            return
        elif no_rect is not None and no_rect.collidepoint(pos):
            confirm_dialog_no(kiosk)
            return

    if not kiosk.game:
        return

    # Allow tap/click anywhere to continue into pending pinball bonus.
    if is_slots_game(kiosk) and getattr(kiosk.game, "bonus_entry_pending", False):
        kiosk.sound_manager.play_button_click()
        if kiosk.game.continue_to_bonus_mode():
            print("Pinball bonus ready. Press DEAL to launch your first shot.")
        return

    # Check if credits display was clicked (works in any state)
    if kiosk.renderer.is_credits_display_clicked(pos):
        kiosk.sound_manager.play_button_click()
        kiosk.renderer.toggle_credits_display()
        return

    if kiosk.game.state == GameState.IDLE and kiosk.renderer.is_denomination_coin_clicked(pos):
        kiosk.sound_manager.play_button_click()
        kiosk.game.cycle_denomination()
        return

    button = kiosk.renderer.get_clicked_button(pos)
    if button:
        handle_button_click(kiosk, button)
        return

    if kiosk.game.state != GameState.HOLDING:
        return

    card_index = kiosk.renderer.get_clicked_card(pos, hand_index=0)
    if card_index is not None:
        handle_hold(kiosk, card_index)


def handle_button_click(kiosk: VideoPokerKiosk, button_name: str) -> None:
    """Handle action button clicks."""
    if not kiosk.game:
        return

    # Defensive guard: renderer tracks currently disabled bottom buttons.
    if button_name in kiosk.renderer.disabled_button_keys:
        return

    button_map = {
        "PAYS": handle_see_pays,
        "HELP": handle_show_help,
        "EV": handle_show_ev_rankings,
        "MORE GAMES": handle_more_games,
        "SPEED": handle_speed_toggle,
        "BET ONE": handle_bet_one,
        "BET MAX": handle_max_bet,
        "DEAL DRAW": handle_deal_draw,
    }

    action = button_map.get(button_name)
    if action:
        action(kiosk)
    else:
        print(f"Unknown button action: {button_name}")


def handle_see_pays(kiosk: VideoPokerKiosk) -> None:
    """Handle PAYS button - toggle paytable/pays view for all games."""
    if kiosk.in_menu:
        return
    kiosk.sound_manager.play_button_click()

    # Unified toggle logic for all games
    if kiosk.renderer.view_mode == "PAYS":
        kiosk.renderer.view_mode = "GAME"
        print("Returning to game...")
    else:
        # Reset scroll position for multiplier table (only for poker renderer)
        if hasattr(kiosk.renderer, 'professional_paytable'):
            kiosk.renderer.professional_paytable.reset_scroll()
        
        # Set up paytable pagination for video poker
        if not is_slots_game(kiosk):
            all_rows = kiosk.renderer._get_paytable_rows(kiosk.game)
            hands_per_page = 8
            kiosk.renderer.total_paytable_pages = (len(all_rows) + hands_per_page - 1) // hands_per_page
            kiosk.renderer.paytable_page = 0
        kiosk.renderer.view_mode = "PAYS"
        print("Showing pays/paytable...")


def handle_show_help(kiosk: VideoPokerKiosk) -> None:
    """Handle HELP button - toggle help view."""
    if kiosk.in_menu:
        return

    kiosk.sound_manager.play_button_click()
    # Toggle between HELP view and GAME view for all game types.
    if kiosk.renderer.view_mode == "HELP":
        kiosk.renderer.view_mode = "GAME"
        print("Returning to game...")
    else:
        kiosk.renderer.view_mode = "HELP"
        print("Showing help screen...")


def handle_show_ev_rankings(kiosk: VideoPokerKiosk) -> None:
    """Handle EV button - toggle EV analysis view."""
    if kiosk.in_menu:
        return
    if is_slots_game(kiosk):
        kiosk.sound_manager.play_error()
        print("EV rankings are only available for poker hands")
        return

    kiosk.sound_manager.play_button_click()

    # If already in EV view, return to game
    if kiosk.renderer.view_mode == "EV":
        kiosk.renderer.clear_ev_cache()
        kiosk.renderer.view_mode = "GAME"
        print("Returning to game...")
        return

    # Check if game is in a state where we have cards
    if not kiosk.game or kiosk.game.state not in [GameState.INITIAL_DEAL, GameState.HOLDING]:
        kiosk.sound_manager.play_error()
        print("EV rankings only available during card selection (HOLDING state)")
        return
    
    # Make sure strategy advisor is enabled
    if not hasattr(kiosk.game, 'strategy_advisor') or kiosk.game.strategy_advisor is None:
        print("Strategy advisor not initialized for this game")
        return
    
    kiosk.renderer.view_mode = "EV"
    print("Showing EV card rankings...")


def handle_more_games(kiosk: VideoPokerKiosk) -> None:
    """Handle MORE GAMES button - return to startup menu."""
    if kiosk.in_menu:
        return

    if is_hand_in_progress(kiosk):
        kiosk.sound_manager.play_error()
        print("Cannot return to menu during an active hand. Please finish the current hand first.")
        return

    kiosk.sound_manager.play_button_click()
    from app.session_manager import return_to_menu

    return_to_menu(kiosk)


def show_help(kiosk: VideoPokerKiosk) -> None:
    """Show quick control help in console."""
    if kiosk.in_menu:
        return
    kiosk.sound_manager.play_button_click()
    print("\n" + get_key_mapping_help() + "\n")


def handle_speed_toggle(kiosk: VideoPokerKiosk) -> None:
    """Cycle speed setting for reference-like control behavior."""
    if kiosk.in_menu:
        return

    if is_slots_game(kiosk):
        kiosk.speed_idx = 0
        kiosk.sound_manager.play_error()
        print("Speed is fixed to SLOW for slots")
        return

    kiosk.sound_manager.play_button_click()
    kiosk.speed_idx = (kiosk.speed_idx + 1) % len(kiosk.speed_levels)
    speed = kiosk.speed_levels[kiosk.speed_idx]
    speed_names = ["SLOW", "NORMAL", "FAST", "VERY FAST"]
    speed_name = speed_names[kiosk.speed_idx]
    print(f"Speed set to {speed_name} ({speed:.1f}x)")


def _handle_menu_result(kiosk: VideoPokerKiosk, result) -> None:
    """Process menu action/game selection result."""
    if not result:
        return

    if result.get("action") == "atm":
        open_atm_dialog(kiosk)
    elif result.get("action") == "launch_retropie":
        open_retropie_dialog(kiosk)
    elif result.get("action") == "disabled":
        kiosk.sound_manager.play_error()
    elif result.get("action") == "show_stats":
        # Show advanced stats view (career stats available anytime)
        if kiosk.advanced_features_viewer and config.ENABLE_ADVANCED_FEATURES:
            kiosk.sound_manager.play_button_click()
            kiosk.advanced_features_viewer.show()
            kiosk.in_menu = False
            kiosk.sound_manager.stop_attract_mode()
    elif result.get("action") == "return_to_game":
        if kiosk.game and kiosk.game.credits > 0:
            kiosk.sound_manager.play_button_click()
            kiosk.in_menu = False
            kiosk.sound_manager.stop_attract_mode()
    else:
        kiosk.sound_manager.play_button_click()
        from app.session_manager import start_game_from_menu

        start_game_from_menu(kiosk, result)


def handle_menu_click(kiosk: VideoPokerKiosk, pos: tuple) -> None:
    """Legacy click path for menu interactions."""
    result = kiosk.menu_renderer.handle_click(pos)
    _handle_menu_result(kiosk, result)


def handle_menu_pointer_down(kiosk: VideoPokerKiosk, pos: tuple) -> None:
    """Start touch/mouse gesture in menu (tap or swipe)."""
    kiosk.menu_renderer.handle_pointer_down(pos)


def handle_menu_pointer_move(kiosk: VideoPokerKiosk, pos: tuple) -> None:
    """Update touch/mouse drag in menu for hidden sidebar scrolling."""
    kiosk.menu_renderer.handle_pointer_move(pos)


def handle_menu_pointer_up(kiosk: VideoPokerKiosk, pos: tuple) -> None:
    """Finish touch/mouse gesture in menu and trigger tap selection when appropriate."""
    result = kiosk.menu_renderer.handle_pointer_up(pos)
    _handle_menu_result(kiosk, result)


def handle_menu_pointer_wheel(kiosk: VideoPokerKiosk, delta_y: int, pos: tuple) -> None:
    """Scroll menu sidebar from wheel/trackpad without showing a scrollbar."""
    kiosk.menu_renderer.handle_pointer_wheel(delta_y, pos)


def handle_pointer_down(kiosk: VideoPokerKiosk, pos: tuple) -> None:
    """Handle pointer/touch press based on current UI mode."""
    if kiosk.pending_confirmation:
        kiosk.dialog_pointer_active = True
        handle_mouse_click(kiosk, pos)
        return

    # Priority 1: Check if advanced features viewer is open and handle back button
    if kiosk.advanced_features_viewer and kiosk.advanced_features_viewer.visible:
        if kiosk.advanced_features_viewer.handle_click(pos):
            kiosk.sound_manager.play_button_click()
            kiosk.advanced_features_viewer.hide()
            # Return to menu if there's no game
            if not kiosk.game:
                kiosk.in_menu = True
                kiosk.sound_manager.start_attract_mode()
        return
    
    if kiosk.in_menu:
        handle_menu_pointer_down(kiosk, pos)
        return

    if kiosk.renderer.view_mode != "GAME":
        # Check if HELP/PAYS/EV buttons were clicked (they toggle views)
        button = kiosk.renderer.get_clicked_button(pos)
        if button in ["HELP", "PAYS", "EV"]:
            handle_button_click(kiosk, button)
            return
        # Check if special view exit (BACK) button was clicked
        if kiosk.renderer.is_special_view_exit_clicked(pos):
            kiosk.sound_manager.play_button_click()
            # Clear EV cache when exiting EV view
            if kiosk.renderer.view_mode == "EV":
                if getattr(kiosk.renderer, 'ev_computation_active', False):
                    print("Cancelling EV calculation and returning to hand...")
                kiosk.renderer.clear_ev_cache()
            kiosk.renderer.view_mode = "GAME"
        return

    if kiosk.renderer.view_mode == "GAME":
        handle_mouse_click(kiosk, pos)


def handle_pointer_move(kiosk: VideoPokerKiosk, pos: tuple) -> None:
    """Handle pointer/touch movement for swipe scrolling in menu."""
    if kiosk.in_menu:
        handle_menu_pointer_move(kiosk, pos)


def handle_pointer_up(kiosk: VideoPokerKiosk, pos: tuple) -> None:
    """Handle pointer/touch release and resolve tap actions."""
    if kiosk.dialog_pointer_active:
        kiosk.dialog_pointer_active = False
        return

    if kiosk.in_menu:
        handle_menu_pointer_up(kiosk, pos)


def handle_pointer_wheel(kiosk: VideoPokerKiosk, delta_y: int, pos: tuple) -> None:
    """Handle pointer wheel input for menu sidebar scrolling."""
    if kiosk.in_menu:
        handle_menu_pointer_wheel(kiosk, delta_y, pos)
