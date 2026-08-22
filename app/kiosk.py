"""Video Poker Arcade Kiosk - Application Coordinator.

Coordinates components and manages the main game loop.
Delegates input handling and session management to dedicated modules.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

import pygame

import config
from app import input_handlers, session_manager
from app.dialogs import render_atm_dialog, render_confirmation_dialog
from app.runtime import process_events, render_frame, update_game_state
from audio.sound_manager import SoundManager, create_placeholder_soundfiles
from display.advanced_features import AdvancedFeaturesViewer
from display.arcade_renderer import ArcadeRenderer
from display.menu import MenuRenderer
from display.paytable_viewer import PaytableViewer
from display.renderer import create_display
from display.slot_renderer import SlotRenderer
from display.tutorial import Tutorial
from game.achievements import AchievementTracker
from game.poker_game import VideoPokerGame
from game.statistics import CareerStatistics
from hardware.input_manager import InputAction, InputManager
from hardware.led_manager import LedManager
from hardware.ticket_printer import TicketPrinter


class VideoPokerKiosk:
    """Main application coordinator for video poker arcade kiosk.

    Initializes all components and delegates to specialized modules:
    - app.input_handlers: Input and button handling
    - app.session_manager: Game lifecycle and session management
    - app.runtime: Event processing and rendering loop
    - app.dialogs: Confirmation dialog rendering
    """
    
    def __init__(self):
        """Initialize the kiosk application"""
        print("Initializing Video Poker Arcade Kiosk...")
        print("=" * 50)
        
        # Create sound directory structure
        create_placeholder_soundfiles()
        
        # Initialize pygame and create display
        self.screen, self.clock = create_display(fullscreen=config.FULLSCREEN)
        
        # Initialize menu renderer
        self.menu_renderer = MenuRenderer(self.screen)
        
        # Game will be None until player selects from menu
        self.game: Optional[VideoPokerGame] = None
        self.balance_cents = int(round(config.ATM_STARTING_BALANCE_DOLLARS * 100))
        
        # Initialize game renderers and keep a swappable active renderer pointer.
        self.arcade_renderer = ArcadeRenderer(self.screen)
        self.slot_renderer = SlotRenderer(self.screen)
        self.renderer = self.arcade_renderer
        
        # Initialize educational overlays (conditionally for Pi performance)
        self.paytable_viewer: Optional[PaytableViewer] = None
        if config.ENABLE_TUTORIALS:
            self.tutorial = Tutorial(self.screen)
            self.arcade_renderer.set_tutorial(self.tutorial)
            self.slot_renderer.set_tutorial(self.tutorial)
        else:
            self.tutorial = None

        # Initialize Phase 5 advanced features (conditionally for Pi performance)
        if config.ENABLE_CAREER_STATS or config.ENABLE_ADVANCED_FEATURES:
            self.career_stats = CareerStatistics()
            self.advanced_features_viewer = AdvancedFeaturesViewer(
                self.screen,
                self.career_stats
            )
            self.arcade_renderer.set_advanced_features_viewer(self.advanced_features_viewer)
            self.slot_renderer.set_advanced_features_viewer(self.advanced_features_viewer)
        else:
            self.career_stats = None
            self.advanced_features_viewer = None
        
        # Initialize sound manager
        self.sound_manager = SoundManager(enabled=config.SOUND_ENABLED)
        self.arcade_renderer.set_sound_manager(self.sound_manager)
        self.slot_renderer.set_sound_manager(self.sound_manager)
        
        # Initialize ticket printer
        self.ticket_printer = TicketPrinter(
            enabled=config.ENABLE_TICKET_PRINTER,
            simulation_mode=config.TICKET_PRINTER_SIMULATION,
            ticket_dir=config.TICKET_DIR
        )
        
        # Initialize input manager
        self.input_manager = InputManager(
            simulation_mode=config.SIMULATION_MODE,
            joystick_button_mappings=config.USB_CONTROLLER_BUTTON_MAPPINGS,
        )

        # Initialize LED backlight manager
        self.led_manager = LedManager(
            enabled=config.ENABLE_LED_BACKLIGHT,
            simulation_mode=config.SIMULATION_MODE,
            gpio_mappings=config.LED_GPIO_MAPPINGS,
        )

        # Register input handlers
        self._register_input_handlers()
        
        # Game control flags
        self.running = True
        self.next_application: Optional[str] = None
        self.in_menu = True  # Start in menu
        self.paused = False
        self.speed_levels = config.SPEED_LEVELS  # Use simplified levels from config
        self.speed_idx = 1  # Start at Normal speed (1.5x)
        
        # Dialog/confirmation system
        self.pending_confirmation: Optional[Dict[str, Any]] = None
        self.dialog_yes_rect: Optional[pygame.Rect] = None
        self.dialog_no_rect: Optional[pygame.Rect] = None
        self.atm_dialog_rects: Dict[str, Any] = {}
        self.dialog_pointer_active = False
        self.session_archived = False
        
        # Show keyboard controls if in simulation mode
        if config.SIMULATION_MODE:
            print("\nKEYBOARD CONTROLS:")
            print("  Click on menu items to select")
            print("  ESC: Switch to RetroPie from menu / Open service controls from game")
            print("  C: Open ATM from menu")
            print("  I: Insert ticket (cash in)")
            print("  F: Trigger bonus Four of a Kind (poker debug/demo)")
            print("  S: Advanced stats / history (from menu only)")
            print("\n" + "=" * 50)
        
        # Start attract mode music
        self.sound_manager.start_attract_mode()
        
        print("Ready! Select a game from the menu to start.")
        print("=" * 50 + "\n")
    
    def _register_input_handlers(self):
        """Register callback functions for all input actions."""
        for i, action in enumerate(
            [InputAction.HOLD_1, InputAction.HOLD_2, InputAction.HOLD_3, InputAction.HOLD_4, InputAction.HOLD_5]
        ):
            self.input_manager.register_handler(action, lambda card_idx=i: input_handlers.handle_hold(self, card_idx))

        self.input_manager.register_handler(InputAction.BET_ONE, lambda: input_handlers.handle_bet_one(self))
        self.input_manager.register_handler(InputAction.MAX_BET, lambda: input_handlers.handle_max_bet(self))
        self.input_manager.register_handler(InputAction.BONUS_FOUR_KIND, lambda: input_handlers.handle_bonus_four_kind(self))
        self.input_manager.register_handler(InputAction.DEAL_DRAW, lambda: input_handlers.handle_deal_draw(self))
        self.input_manager.register_handler(InputAction.CASHOUT, lambda: input_handlers.handle_cashout(self))
        self.input_manager.register_handler(InputAction.CHANGE_VARIANT, lambda: input_handlers.handle_change_variant(self))
        self.input_manager.register_handler(InputAction.CHANGE_HANDS, lambda: input_handlers.handle_change_hands(self))
        self.input_manager.register_handler(InputAction.QUIT, lambda: input_handlers.handle_quit(self))
    
    # Delegated methods for compatibility with existing code
    def _handle_cash_in(self):
        """Delegate to input handler."""
        input_handlers.handle_cash_in(self)

    def _handle_pointer_down(self, pos):
        """Delegate to input handler."""
        input_handlers.handle_pointer_down(self, pos)

    def _handle_pointer_move(self, pos):
        """Delegate pointer move to input handler."""
        input_handlers.handle_pointer_move(self, pos)

    def _handle_pointer_up(self, pos):
        """Delegate pointer release to input handler."""
        input_handlers.handle_pointer_up(self, pos)

    def _handle_pointer_wheel(self, delta_y, pos):
        """Delegate pointer wheel to input handler."""
        input_handlers.handle_pointer_wheel(self, delta_y, pos)

    def handle_dialog_navigation(self, action: str) -> None:
        """
        Handle dialog button navigation (YES/NO)
        
        Args:
            action: Navigation action ('nav_left', 'nav_right', 'nav_up', 'nav_down')
        """
        if not self.pending_confirmation:
            return

        if self.pending_confirmation.get("action") == "atm":
            data = self.pending_confirmation["data"]
            if action == "nav_up":
                data["operation"] = "deposit"
            elif action == "nav_down":
                data["operation"] = "withdraw"
            elif action == "nav_left":
                data["amount_index"] = max(0, data["amount_index"] - 1)
            elif action == "nav_right":
                data["amount_index"] = min(
                    len(data["amount_options_cents"]) - 1,
                    data["amount_index"] + 1,
                )
            return
        
        # Initialize focused button if not set
        if 'focused_button' not in self.pending_confirmation:
            self.pending_confirmation['focused_button'] = 'yes'
        
        # Navigate left/right or up/down
        if action in ['nav_left', 'nav_up']:
            self.pending_confirmation['focused_button'] = 'yes'
        elif action in ['nav_right', 'nav_down']:
            self.pending_confirmation['focused_button'] = 'no'

    def handle_dialog_selection(self) -> Optional[bool]:
        """
        Handle dialog button selection
        
        Returns:
            True if YES was selected, False if NO was selected, None if no dialog
        """
        if not self.pending_confirmation:
            return None
        
        # Get focused button (default to YES)
        focused = self.pending_confirmation.get('focused_button', 'yes')
        return focused == 'yes'

    def _return_to_menu(self):
        """Delegate to session manager."""
        session_manager.return_to_menu(self)

    def _render_confirmation_dialog(self):
        """Render confirmation dialog overlay."""
        if self.pending_confirmation and self.pending_confirmation.get("action") == "atm":
            self.atm_dialog_rects = render_atm_dialog(self.screen, self.pending_confirmation)
            self.dialog_yes_rect = None
            self.dialog_no_rect = None
            return

        self.atm_dialog_rects = {}
        yes_rect, no_rect = render_confirmation_dialog(self.screen, self.pending_confirmation)
        self.dialog_yes_rect = yes_rect
        self.dialog_no_rect = no_rect

    def get_current_speed_idx(self) -> int:
        """Get current speed index for renderer."""
        return self.speed_idx
    
    def run(self):
        """Main game loop"""
        while self.running:
            delta_time = self.clock.get_time() / 1000.0

            process_events(self)
            update_game_state(self, delta_time)
            render_frame(self)

            if self.pending_confirmation:
                self._render_confirmation_dialog()
                pygame.display.flip()

            self.clock.tick(config.FPS)

        self.cleanup()
    
    def cleanup(self):
        """Clean up resources before exit"""
        print("Cleaning up...")
        self.led_manager.cleanup()
        self.sound_manager.cleanup()
        self.input_manager.cleanup()
        pygame.quit()
        print("Goodbye!")

