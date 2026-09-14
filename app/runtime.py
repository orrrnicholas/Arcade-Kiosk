"""Runtime loop helpers for the kiosk app."""

from __future__ import annotations

import time
from typing import Optional

import pygame

import config
from display.paytable_viewer import PaytableViewer
from game.poker_game import GameState
from hardware.input_manager import InputAction


MOUSEWHEEL = getattr(pygame, "MOUSEWHEEL", None)
FINGERDOWN = getattr(pygame, "FINGERDOWN", None)
FINGERMOTION = getattr(pygame, "FINGERMOTION", None)
FINGERUP = getattr(pygame, "FINGERUP", None)


def process_events(kiosk) -> None:
    """Process one pygame event cycle for the kiosk."""
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            kiosk.running = False
        elif event.type == pygame.KEYDOWN:
            _handle_keydown(kiosk, event)
        elif event.type == pygame.KEYUP:
            kiosk.input_manager.process_event(event)
        elif event.type in [
            pygame.JOYHATMOTION,
            pygame.JOYAXISMOTION,
            pygame.JOYBUTTONDOWN,
            pygame.JOYBUTTONUP,
        ]:
            _handle_joystick_event(kiosk, event)
        elif event.type == pygame.MOUSEBUTTONDOWN and not getattr(event, "touch", False):
            if event.button == 1:
                if _skip_slot_countup_on_input(kiosk):
                    continue
                kiosk._handle_pointer_down(event.pos)
            elif event.button == 4:
                kiosk._handle_pointer_wheel(1, event.pos)
            elif event.button == 5:
                kiosk._handle_pointer_wheel(-1, event.pos)
        elif event.type == pygame.MOUSEMOTION and not getattr(event, "touch", False):
            if event.buttons[0]:
                kiosk._handle_pointer_move(event.pos)
        elif event.type == pygame.MOUSEBUTTONUP and not getattr(event, "touch", False):
            if event.button == 1:
                kiosk._handle_pointer_up(event.pos)
        elif MOUSEWHEEL is not None and event.type == MOUSEWHEEL:
            kiosk._handle_pointer_wheel(event.y, pygame.mouse.get_pos())
        elif FINGERDOWN is not None and event.type == FINGERDOWN:
            if _skip_slot_countup_on_input(kiosk):
                continue
            touch_pos = (
                int(event.x * kiosk.screen.get_width()),
                int(event.y * kiosk.screen.get_height()),
            )
            kiosk._handle_pointer_down(touch_pos)
        elif FINGERMOTION is not None and event.type == FINGERMOTION:
            touch_pos = (
                int(event.x * kiosk.screen.get_width()),
                int(event.y * kiosk.screen.get_height()),
            )
            kiosk._handle_pointer_move(touch_pos)
        elif FINGERUP is not None and event.type == FINGERUP:
            touch_pos = (
                int(event.x * kiosk.screen.get_width()),
                int(event.y * kiosk.screen.get_height()),
            )
            kiosk._handle_pointer_up(touch_pos)


def _map_keydown_to_action(event) -> Optional[str]:
    """Map a KEYDOWN event to an InputAction name."""
    key_to_action_map = {
        pygame.K_UP: 'nav_up',
        pygame.K_DOWN: 'nav_down',
        pygame.K_LEFT: 'nav_left',
        pygame.K_RIGHT: 'nav_right',
        pygame.K_w: 'nav_up',
        pygame.K_s: 'nav_down',
        pygame.K_a: 'nav_left',
        pygame.K_d: 'nav_right',
        pygame.K_RETURN: 'select',
        pygame.K_SPACE: 'select',
        pygame.K_ESCAPE: 'back',
        pygame.K_1: 'hold_1',
        pygame.K_2: 'hold_2',
        pygame.K_3: 'hold_3',
        pygame.K_4: 'hold_4',
        pygame.K_5: 'hold_5',
        pygame.K_b: 'bet_one',
        pygame.K_m: 'max_bet',
        pygame.K_f: 'bonus_four_kind',
        pygame.K_c: 'cashout',
    }
    return key_to_action_map.get(event.key, None)


def _handle_joystick_event(kiosk, event) -> None:
    """Handle joystick events and route them to appropriate handlers."""
    if _skip_slot_countup_on_input(kiosk):
        return

    action = kiosk.input_manager.process_event(event)
    if action is None or event.type in [pygame.JOYBUTTONUP]:
        return

    contextual_keys = {
        'nav_up': pygame.K_UP,
        'nav_down': pygame.K_DOWN,
        'nav_left': pygame.K_LEFT,
        'nav_right': pygame.K_RIGHT,
        'select': pygame.K_RETURN,
        'back': pygame.K_ESCAPE,
        'cashout': pygame.K_c,
    }
    key = contextual_keys.get(action.value)
    if key is not None:
        _handle_keydown(kiosk, pygame.event.Event(pygame.KEYDOWN, key=key))


def _skip_slot_countup_on_input(kiosk) -> bool:
    """Skip slot count-up animation when the player provides any input."""
    if kiosk.in_menu or not kiosk.game:
        return False
    if getattr(kiosk.game, 'game_type', 'POKER') != 'SLOTS':
        return False
    if getattr(kiosk.game, 'state', None) != GameState.COUNTING_UP:
        return False

    kiosk.game.skip_animations()
    return True


def _handle_keydown(kiosk, event) -> None:
    """Handle KEYDOWN events with priority-based routing."""
    if _skip_slot_countup_on_input(kiosk):
        return

    # Map key to action name
    action = _map_keydown_to_action(event)
    
    # Handle BACK action (Escape key / shared service button)
    if action == 'back':
        # Priority 1: Check if confirmation dialog is open
        if kiosk.pending_confirmation:
            kiosk.pending_confirmation = None
            kiosk.sound_manager.play_button_click()
            return

        # Priority 2: Check if advanced features viewer is open
        if kiosk.advanced_features_viewer and kiosk.advanced_features_viewer.visible:
            kiosk.advanced_features_viewer.hide()
            kiosk.sound_manager.play_button_click()
            # Return to menu if there's no game
            if not kiosk.game:
                kiosk.in_menu = True
                kiosk.sound_manager.start_attract_mode()
            return

        # Priority 3: Handle menu exit
        if kiosk.in_menu:
            from app import input_handlers
            input_handlers.open_retropie_dialog(kiosk)
        else:
            if kiosk.renderer.view_mode != "GAME":
                kiosk.renderer.view_mode = "GAME"
                kiosk.sound_manager.play_button_click()
            elif kiosk.game and kiosk.game.state == GameState.IDLE:
                from app import input_handlers
                input_handlers.open_idle_service_dialog(kiosk)
            else:
                kiosk.sound_manager.play_error()
        return
    
    # Handle dialog navigation and selection
    if kiosk.pending_confirmation:
        if action and action.startswith('nav_'):
            kiosk.handle_dialog_navigation(action)
            kiosk.sound_manager.play_button_click()
            return
        elif action == 'select':
            if kiosk.pending_confirmation.get("action") == "atm":
                from app import input_handlers
                input_handlers.confirm_atm_transaction(kiosk)
                return
            result = kiosk.handle_dialog_selection()
            if result is True:
                from app import input_handlers
                input_handlers.confirm_dialog_yes(kiosk)
            elif result is False:
                from app import input_handlers
                input_handlers.confirm_dialog_no(kiosk)
            return
    
    # Handle menu navigation (in menu)
    if kiosk.in_menu and action and action.startswith('nav_'):
        kiosk.menu_renderer.handle_navigation(action)
        kiosk.sound_manager.play_button_click()
        return
    
    # Open the menu ATM with the cabinet CASHOUT key.
    if kiosk.in_menu and action == 'cashout':
        from app import input_handlers
        input_handlers.open_atm_dialog(kiosk)
        return

    # Handle menu selection (SELECT button in menu)
    if kiosk.in_menu and action == 'select':
        # Provide immediate feedback when focused item is disabled.
        menu_focus = getattr(kiosk.menu_renderer, 'menu_focus', 'center')
        is_disabled_focus = False

        if menu_focus == 'sidebar':
            idx = getattr(kiosk.menu_renderer, 'selected_sidebar_idx', 0)
            items = getattr(kiosk.menu_renderer, 'sidebar_items', [])
            if 0 <= idx < len(items):
                is_disabled_focus = not items[idx].enabled
        elif menu_focus == 'center':
            idx = getattr(kiosk.menu_renderer, 'selected_center_idx', 0)
            items = getattr(kiosk.menu_renderer, 'center_items', [])
            if 0 <= idx < len(items):
                is_disabled_focus = not items[idx].enabled

        if is_disabled_focus:
            kiosk.sound_manager.play_error()
            return

        selection = kiosk.menu_renderer.handle_menu_selection()
        if selection:
            from app import input_handlers
            input_handlers._handle_menu_result(kiosk, selection)
        return

    if kiosk.renderer.view_mode in {"PAYS", "HELP"}:
        if kiosk.renderer.view_mode == "PAYS" and hasattr(kiosk.renderer, 'professional_paytable'):
            if action == 'nav_up':
                kiosk.renderer.professional_paytable.scroll_multipliers_up()
                kiosk.sound_manager.play_button_click()
            elif action == 'nav_down':
                kiosk.renderer.professional_paytable.scroll_multipliers_down()
                kiosk.sound_manager.play_button_click()
        elif kiosk.renderer.view_mode == "HELP":
            if action == 'nav_up':
                kiosk.renderer.scroll_help_screen(-1)
                kiosk.sound_manager.play_button_click()
            elif action == 'nav_down':
                kiosk.renderer.scroll_help_screen(1)
                kiosk.sound_manager.play_button_click()

        view_controls = {'PAYS', 'HELP'}
        if action in {'nav_left', 'nav_right'} and hasattr(kiosk.renderer, 'handle_control_navigation'):
            kiosk.renderer.handle_control_navigation(action, kiosk.game, view_controls)
            kiosk.sound_manager.play_button_click()
        elif action == 'select':
            from app import input_handlers
            focused_control = (
                kiosk.renderer.get_focused_control(kiosk.game, view_controls)
                if hasattr(kiosk.renderer, 'get_focused_control')
                else kiosk.renderer.view_mode
            )
            if focused_control:
                input_handlers.handle_button_click(kiosk, focused_control)
        return

    # Handle advanced features viewer input (navigation)
    if kiosk.advanced_features_viewer and config.ENABLE_ADVANCED_FEATURES:
        if kiosk.advanced_features_viewer.visible:
            if action and action.startswith('nav_'):
                # Map action to pygame key for compatibility
                key_map = {
                    'nav_left': pygame.K_LEFT,
                    'nav_right': pygame.K_RIGHT,
                    'nav_up': pygame.K_UP,
                    'nav_down': pygame.K_DOWN,
                }
                if action in key_map:
                    kiosk.advanced_features_viewer.handle_input(key_map[action])
                    kiosk.sound_manager.play_button_click()
            elif action == 'select':
                # Handle selection in advanced features
                kiosk.sound_manager.play_button_click()
            return

    if kiosk.paytable_viewer and kiosk.paytable_viewer.visible:
        if action == 'back':
            kiosk.paytable_viewer.hide()
            kiosk.sound_manager.play_button_click()
        elif action and action.startswith('nav_'):
            # Map action to pygame key for compatibility
            key_map = {
                'nav_left': pygame.K_LEFT,
                'nav_right': pygame.K_RIGHT,
                'nav_up': pygame.K_UP,
                'nav_down': pygame.K_DOWN,
            }
            if action in key_map:
                kiosk.renderer.handle_paytable_input(key_map[action])
                kiosk.sound_manager.play_button_click()
        return

    if kiosk.tutorial and config.ENABLE_TUTORIALS and kiosk.tutorial.visible:
        if action in ['back', 'select']:
            kiosk.tutorial.hide()
            kiosk.sound_manager.play_button_click()
        elif action and action.startswith('nav_'):
            # Map action to pygame key for compatibility
            key_map = {
                'nav_left': pygame.K_LEFT,
                'nav_right': pygame.K_RIGHT,
                'nav_up': pygame.K_UP,
                'nav_down': pygame.K_DOWN,
            }
            if action in key_map:
                kiosk.renderer.handle_tutorial_input(key_map[action])
                kiosk.sound_manager.play_button_click()
        return

    # In-game paytable open with P key
    if event.key == pygame.K_p and not kiosk.in_menu and kiosk.game:
        if getattr(kiosk.game, 'game_type', 'POKER') != 'POKER':
            kiosk.sound_manager.play_error()
            return
        if kiosk.paytable_viewer is None:
            kiosk.paytable_viewer = PaytableViewer(kiosk.screen, kiosk.game.paytable)
            kiosk.renderer.set_paytable_viewer(kiosk.paytable_viewer)
        kiosk.paytable_viewer.show()
        kiosk.sound_manager.play_button_click()
        return

    # In-game tutorial open with H key
    if event.key == pygame.K_h and not kiosk.in_menu and config.ENABLE_TUTORIALS:
        kiosk.tutorial.show()
        kiosk.sound_manager.play_button_click()
        return

    # Debug slot feature trigger (press B)
    if event.key == pygame.K_b and config.SIMULATION_MODE and not kiosk.in_menu:
        if hasattr(kiosk.game, 'debug_trigger_hinge_spin'):
            if kiosk.game.debug_trigger_hinge_spin():
                kiosk.sound_manager.play_button_click()
                print("Debug: spinning into guaranteed hinge copy animation...")
                return
            kiosk.sound_manager.play_error()
            return
        if hasattr(kiosk.game, 'debug_trigger_bonus_spin'):
            if kiosk.game.debug_trigger_bonus_spin():
                kiosk.sound_manager.play_button_click()
                print("Debug: spinning into guaranteed pinball bonus...")
                return
            kiosk.sound_manager.play_error()
            return

    if (
        not kiosk.in_menu
        and kiosk.renderer.view_mode == "GAME"
        and (not kiosk.paytable_viewer or not kiosk.paytable_viewer.visible)
        and (not kiosk.tutorial or not config.ENABLE_TUTORIALS or not kiosk.tutorial.visible)
        and (not kiosk.advanced_features_viewer or not config.ENABLE_ADVANCED_FEATURES or not kiosk.advanced_features_viewer.visible)
    ):
        if action and action.startswith('nav_'):
            if hasattr(kiosk.renderer, 'handle_control_navigation'):
                kiosk.renderer.handle_control_navigation(action, kiosk.game)
                kiosk.sound_manager.play_button_click()
            return
        if action == 'select':
            from app import input_handlers
            focused_control = (
                kiosk.renderer.get_focused_control(kiosk.game)
                if hasattr(kiosk.renderer, 'get_focused_control')
                else 'DEAL DRAW'
            )
            if focused_control == 'DENOMINATION':
                kiosk.game.cycle_denomination()
                kiosk.sound_manager.play_button_click()
            elif focused_control:
                input_handlers.handle_button_click(kiosk, focused_control)
            else:
                kiosk.sound_manager.play_error()
            return
        kiosk.input_manager.process_event(event)


def update_game_state(kiosk, delta_time: float) -> None:
    """Update game state and animation-driven sounds."""
    if not kiosk.in_menu and kiosk.game and kiosk.renderer.view_mode == "GAME":
        was_bonus_active = bool(getattr(kiosk.game, "bonus_mode_active", False))

        if getattr(kiosk.game, 'game_type', 'POKER') == 'SLOTS' and kiosk.speed_idx != 0:
            kiosk.speed_idx = 0
        speed_multiplier = kiosk.speed_levels[kiosk.speed_idx]
        adjusted_delta = delta_time * speed_multiplier

        sounds = kiosk.game.update(adjusted_delta)

        if sounds.get("credit_tick"):
            kiosk.sound_manager.play_credit_tick()

        if getattr(kiosk.game, 'game_type', 'POKER') == 'SLOTS':
            if sounds.get("slot_spin"):
                kiosk.sound_manager.start_slot_reel_spin()
            else:
                kiosk.sound_manager.stop_slot_reel_spin()

            if sounds.get("slot_stop"):
                stop_count = int(sounds.get("slot_stop_count", 1) or 1)
                for _ in range(stop_count):
                    kiosk.sound_manager.play_deal()
            if sounds.get("slot_double_diamond"):
                kiosk.sound_manager.play_slot_double_diamond()
            if sounds.get("slot_bonus_reveal"):
                kiosk.sound_manager.play_slot_bonus_bell()
            if sounds.get("hinge_wild"):
                kiosk.sound_manager.play_slot_bonus_bell()
            if sounds.get("bonus_plunger"):
                kiosk.sound_manager.play_pinball_launch()
            if sounds.get("bonus_bounce"):
                bounce_count = int(sounds.get("bonus_bounce_count", 1) or 1)
                for _ in range(bounce_count):
                    kiosk.sound_manager.play_pinball_bounce()
            if sounds.get("slot_win") and kiosk.game.get_total_payout() > 0:
                kiosk.sound_manager.play_win(kiosk.game.get_total_payout(), kiosk.game.current_bet, kiosk.game.win_name)

            is_bonus_active = bool(getattr(kiosk.game, "bonus_mode_active", False))
            if is_bonus_active and not was_bonus_active:
                kiosk.sound_manager.start_bonus_music()
            elif was_bonus_active and not is_bonus_active:
                kiosk.sound_manager.stop_bonus_music()
        else:
            if sounds.get("card_deal"):
                kiosk.sound_manager.play_deal()
            if sounds.get("card_draw"):
                kiosk.sound_manager.play_card_flip()
                if kiosk.game.state in [GameState.COUNTING_UP, GameState.SHOWING_RESULTS]:
                    total_payout = kiosk.game.get_total_payout()
                    for i, hand in enumerate(kiosk.game.hands):
                        if hand.final_hand_name:
                            payout_str = f"Win: {hand.payout}" if hand.payout > 0 else "Lose"
                            print(f"  Hand {i + 1}: {hand.final_hand_name} - {payout_str}")
                    print(f"\nTotal Payout: {total_payout} credits")
                    if total_payout > 0:
                        winning_hands = kiosk.game.get_winning_hands()
                        hand_name = winning_hands[0].final_hand_name if winning_hands else ""
                        kiosk.sound_manager.play_win(total_payout, kiosk.game.current_bet, hand_name)

    kiosk.input_manager.update()
    _update_shutdown_chord(kiosk)
    kiosk.led_manager.update(kiosk)


def _update_shutdown_chord(kiosk, now: Optional[float] = None) -> None:
    """Request a safe OS shutdown after Cashout and Back are held together."""
    chord_pressed = kiosk.input_manager.are_actions_pressed(
        InputAction.CASHOUT,
        InputAction.BACK,
    )
    if not chord_pressed:
        kiosk.shutdown_chord_started_at = None
        return

    current_time = time.monotonic() if now is None else now
    if kiosk.shutdown_chord_started_at is None:
        kiosk.shutdown_chord_started_at = current_time
        kiosk.pending_confirmation = None
        print(f"Hold CASHOUT + BACK for {config.SHUTDOWN_HOLD_SECONDS:g} seconds to shut down...")
        return

    kiosk.pending_confirmation = None
    if current_time - kiosk.shutdown_chord_started_at >= config.SHUTDOWN_HOLD_SECONDS:
        print("Shutdown chord accepted. Closing the kiosk safely...")
        kiosk.next_application = "shutdown"
        kiosk.running = False


def render_frame(kiosk) -> None:
    """Render one frame of either menu or game UI."""
    if kiosk.in_menu:
        kiosk.menu_renderer.set_balance(kiosk.balance_cents)
        stats_available = bool(kiosk.advanced_features_viewer and config.ENABLE_ADVANCED_FEATURES)
        kiosk.menu_renderer.set_control_availability(
            has_active_game=bool(kiosk.game),
            stats_available=stats_available,
        )
        if kiosk.game:
            kiosk.menu_renderer.set_credits(kiosk.game.credits, kiosk.game.denomination)
        else:
            denomination = kiosk.menu_renderer.current_denomination
            denomination_cents = int(round(denomination * 100))
            kiosk.menu_renderer.set_credits(kiosk.balance_cents // denomination_cents, denomination)
        kiosk.menu_renderer.render(
            pygame.mouse.get_pos(),
            present=not bool(kiosk.pending_confirmation),
        )
        return

    # If advanced features viewer is visible, render just that
    if kiosk.advanced_features_viewer and kiosk.advanced_features_viewer.visible:
        kiosk.advanced_features_viewer.render()
        pygame.display.flip()
        return

    if kiosk.game:
        kiosk.renderer.speed_idx = kiosk.speed_idx
        kiosk.renderer.render(kiosk.game)
