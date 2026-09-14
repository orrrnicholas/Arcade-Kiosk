"""
Pygame renderer for video poker display
Handles card rendering, UI elements, and screen layout
"""
import pygame
from typing import List, Tuple, Optional, Dict
import sys
import os

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.deck import Card
from game.poker_game import VideoPokerGame, GameState, PokerHand
import config


class Renderer:
    """
    Handles all rendering for the video poker game
    
    Features:
    - Adaptive layout for 1, 3, 5, or 10 hands
    - Placeholder card graphics (rectangles with text)
    - Highlighting for held cards
    - Credit, bet, and payout display
    - Touch-friendly button areas
    """
    
    def __init__(self, screen: pygame.Surface):
        """
        Initialize renderer
        
        Args:
            screen: Pygame surface to render to
        """
        self.screen = screen
        self.width = screen.get_width()
        self.height = screen.get_height()
        
        # Initialize fonts
        pygame.font.init()
        self.font_large = pygame.font.Font(None, config.FONT_SIZE_LARGE)
        self.font_medium = pygame.font.Font(None, config.FONT_SIZE_MEDIUM)
        self.font_small = pygame.font.Font(None, config.FONT_SIZE_SMALL)
        self.font_card = pygame.font.Font(None, config.FONT_SIZE_CARD)
        
        # Card click areas (for mouse/touch input)
        self.card_rects: List[List[pygame.Rect]] = []  # [hand_index][card_index]
        
        # Button areas (for touch input)
        self.button_rects: Dict[str, pygame.Rect] = {}
        self.return_to_menu_rect: Optional[pygame.Rect] = None
    
    def render(self, game: VideoPokerGame):
        """
        Render the entire game screen
        
        Args:
            game: VideoPokerGame instance to render
        """
        # Clear screen
        self.screen.fill(config.BG_COLOR)
        
        # Render different sections
        self._render_header(game)
        self._render_hands(game)
        self._render_info_panel(game)
        self._render_controls(game)
        
        # Update display
        pygame.display.flip()
    
    def _render_header(self, game: VideoPokerGame):
        """Render header with game variant and credits"""
        # Game variant
        variant_text = self.font_large.render(game.variant, True, config.TEXT_COLOR)
        variant_rect = variant_text.get_rect(centerx=self.width // 2, top=20)
        self.screen.blit(variant_text, variant_rect)
        
        # Credits display with denomination
        denom_str = f"${game.denomination:.2f}" if game.denomination >= 1 else f"{int(game.denomination * 100)}¢"
        credits_text = self.font_medium.render(f"Credits: {game.credits} ({denom_str})", True, config.TEXT_COLOR)
        credits_rect = credits_text.get_rect(right=self.width - 180, top=20)
        self.screen.blit(credits_text, credits_rect)
        
        # Cash value display
        cash_value = game.credits * game.denomination
        cash_text = self.font_small.render(f"${cash_value:.2f}", True, (255, 255, 100))
        cash_rect = cash_text.get_rect(right=self.width - 180, top=50)
        self.screen.blit(cash_text, cash_rect)
        
        # Number of hands
        hands_text = self.font_small.render(f"{game.num_hands} Hand{'s' if game.num_hands > 1 else ''}", True, config.TEXT_COLOR)
        hands_rect = hands_text.get_rect(left=20, top=20)
        self.screen.blit(hands_text, hands_rect)
        
        # Return to Menu button
        button_width = 150
        button_height = 40
        button_x = self.width - button_width - 20
        button_y = 20
        
        self.return_to_menu_rect = pygame.Rect(button_x, button_y, button_width, button_height)
        
        # Button color (only enabled in IDLE state)
        if game.state == GameState.IDLE:
            button_color = (200, 100, 50)
            text_color = (255, 255, 255)
        else:
            button_color = (80, 80, 80)
            text_color = (150, 150, 150)
        
        # Draw button
        pygame.draw.rect(self.screen, button_color, self.return_to_menu_rect, border_radius=8)
        pygame.draw.rect(self.screen, (255, 255, 255), self.return_to_menu_rect, width=2, border_radius=8)
        
        # Button text
        menu_text = self.font_small.render("MENU", True, text_color)
        menu_rect = menu_text.get_rect(center=self.return_to_menu_rect.center)
        self.screen.blit(menu_text, menu_rect)
    
    def _render_hands(self, game: VideoPokerGame):
        """Render all poker hands"""
        num_hands = game.num_hands
        
        # Calculate layout based on number of hands
        if num_hands == 1:
            rows, cols = 1, 1
        elif num_hands == 3:
            rows, cols = 1, 3
        elif num_hands == 5:
            rows, cols = 2, 3  # 3 on top, 2 on bottom
        elif num_hands == 10:
            rows, cols = 2, 5
        else:
            rows, cols = 1, 1
        
        # Calculate hand area
        header_height = 80
        controls_height = 150
        hand_area_height = self.height - header_height - controls_height
        
        hand_area_top = header_height + 20
        hand_area_width = self.width - 40
        hand_area_left = 20
        
        # Calculate size for each hand
        hand_width = (hand_area_width - (cols - 1) * 20) // cols
        hand_height = (hand_area_height - (rows - 1) * 20) // rows
        
        # Clear card rects
        self.card_rects = []
        
        # Render each hand
        for i, hand in enumerate(game.hands):
            row = i // cols
            col = i % cols
            
            # Calculate position
            x = hand_area_left + col * (hand_width + 20)
            y = hand_area_top + row * (hand_height + 20)
            
            # Render hand
            hand_card_rects = self._render_single_hand(hand, x, y, hand_width, hand_height, game)
            self.card_rects.append(hand_card_rects)
    
    def _render_single_hand(self, hand: PokerHand, x: int, y: int, width: int, height: int, 
                           game: VideoPokerGame) -> List[pygame.Rect]:
        """
        Render a single poker hand
        
        Returns:
            List of card rectangles for hit detection
        """
        card_rects = []
        
        # Calculate card layout
        num_cards = len(hand.cards)
        if num_cards == 0:
            return card_rects
        
        # Scale card size to fit
        card_width = min(config.CARD_WIDTH, (width - 4 * config.CARD_SPACING) // 5)
        card_height = min(config.CARD_HEIGHT, int(card_width * 1.4))
        
        # Center cards horizontally
        total_card_width = num_cards * card_width + (num_cards - 1) * config.CARD_SPACING
        card_start_x = x + (width - total_card_width) // 2
        card_y = y + 30  # Leave room for hand label/payout
        
        # Render each card
        for i, card in enumerate(hand.cards):
            card_x = card_start_x + i * (card_width + config.CARD_SPACING)
            
            # Draw card
            is_held = hand.held[i] if i < len(hand.held) else False
            card_rect = self._draw_card(card, card_x, card_y, card_width, card_height, is_held)
            card_rects.append(card_rect)
            
            # Draw "HELD" text if card is held
            if is_held:
                held_text = self.font_small.render("HELD", True, config.CARD_HELD_COLOR)
                held_rect = held_text.get_rect(centerx=card_x + card_width // 2, 
                                               top=card_y + card_height + 5)
                self.screen.blit(held_text, held_rect)
        
        # Render hand info
        if game.state == GameState.SHOWING_RESULTS and hand.final_hand_name:
            # Show final hand name
            hand_text = self.font_small.render(hand.final_hand_name, True, config.TEXT_COLOR)
            hand_rect = hand_text.get_rect(centerx=x + width // 2, top=y + 5)
            self.screen.blit(hand_text, hand_rect)
            
            # Show payout
            if hand.payout > 0:
                payout_text = self.font_medium.render(f"Win: {hand.payout}", True, (255, 255, 0))
                payout_rect = payout_text.get_rect(centerx=x + width // 2, 
                                                   top=card_y + card_height + 35)
                self.screen.blit(payout_text, payout_rect)
        
        return card_rects
    
    def _draw_card(self, card: Card, x: int, y: int, width: int, height: int, 
                   is_held: bool = False) -> pygame.Rect:
        """
        Draw a single card (placeholder graphics)
        
        TODO: Replace with actual card artwork
        - Load card images from assets/cards/ folder
        - Name format: rank_suit.png (e.g., "A_hearts.png", "10_spades.png")
        - Use pygame.image.load() and pygame.transform.scale()
        
        Args:
            card: Card to draw
            x, y: Position to draw at
            width, height: Card dimensions
            is_held: Whether card is held (affects appearance)
            
        Returns:
            Rectangle representing card area (for click detection)
        """
        # Create card rectangle
        card_rect = pygame.Rect(x, y, width, height)
        
        # Draw card background
        bg_color = config.CARD_HELD_COLOR if is_held else config.CARD_COLOR
        pygame.draw.rect(self.screen, bg_color, card_rect, border_radius=config.CARD_CORNER_RADIUS)
        
        # Draw card border
        border_color = (255, 215, 0) if is_held else (0, 0, 0)
        border_width = 3 if is_held else 2
        pygame.draw.rect(self.screen, border_color, card_rect, width=border_width, 
                        border_radius=config.CARD_CORNER_RADIUS)
        
        # Draw rank in top-left
        rank_text = self.font_card.render(card.rank, True, card.color)
        rank_rect = rank_text.get_rect(left=x + 8, top=y + 5)
        self.screen.blit(rank_text, rank_rect)
        
        # Draw suit symbol in top-left (below rank)
        suit_text = self.font_card.render(card.symbol, True, card.color)
        suit_rect = suit_text.get_rect(left=x + 8, top=y + 25)
        self.screen.blit(suit_text, suit_rect)
        
        # Draw large centered rank and suit
        center_rank = self.font_medium.render(card.rank, True, card.color)
        center_rank_rect = center_rank.get_rect(centerx=x + width // 2, centery=y + height // 2 - 10)
        self.screen.blit(center_rank, center_rank_rect)
        
        center_suit = self.font_large.render(card.symbol, True, card.color)
        center_suit_rect = center_suit.get_rect(centerx=x + width // 2, centery=y + height // 2 + 20)
        self.screen.blit(center_suit, center_suit_rect)
        
        return card_rect
    
    def _render_info_panel(self, game: VideoPokerGame):
        """Render information panel with bet and state info"""
        # Calculate position (bottom of screen, above controls)
        info_y = self.height - 150
        
        # Current bet
        if game.current_bet > 0:
            bet_text = self.font_medium.render(f"Bet: {game.current_bet} x {game.num_hands} = {game.current_bet * game.num_hands}", 
                                              True, config.TEXT_COLOR)
            bet_rect = bet_text.get_rect(centerx=self.width // 2, top=info_y)
            self.screen.blit(bet_text, bet_rect)
        
        # Game state message
        state_message = self._get_state_message(game)
        if state_message:
            state_text = self.font_small.render(state_message, True, (255, 255, 200))
            state_rect = state_text.get_rect(centerx=self.width // 2, top=info_y + 35)
            self.screen.blit(state_text, state_rect)
        
        # Total payout if showing results
        if game.state == GameState.SHOWING_RESULTS:
            total_payout = game.get_total_payout()
            if total_payout > 0:
                payout_text = self.font_large.render(f"TOTAL WIN: {total_payout}!", True, (255, 255, 0))
                payout_rect = payout_text.get_rect(centerx=self.width // 2, top=info_y + 60)
                self.screen.blit(payout_text, payout_rect)
    
    def _get_state_message(self, game: VideoPokerGame) -> str:
        """Get message describing current game state"""
        state_messages = {
            GameState.IDLE: "Press BET ONE or MAX BET to start",
            GameState.BETTING: "Press DEAL to start",
            GameState.HOLDING: "Select cards to HOLD, then press DRAW",
            GameState.SHOWING_RESULTS: "Press any button to continue",
            GameState.GAME_OVER: "GAME OVER - Out of credits",
        }
        return state_messages.get(game.state, "")
    
    def _render_controls(self, game: VideoPokerGame):
        """Render control hints at bottom of screen"""
        controls_y = self.height - 80
        
        # Show keyboard controls in simulation mode
        if config.SIMULATION_MODE:
            controls = ["1-5: Hold", "B: Bet One", "M: Max Bet", "D: Deal/Draw", "C: Cashout"]
            controls_text = " | ".join(controls)
            
            text_surface = self.font_small.render(controls_text, True, (200, 200, 200))
            text_rect = text_surface.get_rect(centerx=self.width // 2, top=controls_y)
            self.screen.blit(text_surface, text_rect)
            
            # Additional controls  
            extra_controls = "ESC/MENU Button: Return to Menu"
            extra_surface = self.font_small.render(extra_controls, True, (150, 150, 150))
            extra_rect = extra_surface.get_rect(centerx=self.width // 2, top=controls_y + 25)
            self.screen.blit(extra_surface, extra_rect)
    
    def is_return_to_menu_clicked(self, pos: Tuple[int, int], game_state) -> bool:
        """
        Check if return to menu button was clicked
        
        Args:
            pos: Mouse click position
            game_state: Current game state
            
        Returns:
            True if button was clicked and is enabled
        """
        if self.return_to_menu_rect and self.return_to_menu_rect.collidepoint(pos):
            # Only allow return to menu in IDLE state
            return game_state == GameState.IDLE
        return False
    
    def get_clicked_card(self, pos: Tuple[int, int], hand_index: int = 0) -> Optional[int]:
        """
        Get index of card that was clicked
        
        Args:
            pos: Mouse position (x, y)
            hand_index: Which hand to check (default: 0, which affects all hands)
            
        Returns:
            Card index (0-4) if a card was clicked, None otherwise
        """
        if hand_index >= len(self.card_rects):
            return None
        
        hand_rects = self.card_rects[hand_index]
        
        for i, rect in enumerate(hand_rects):
            if rect.collidepoint(pos):
                return i
        
        return None
    
    def render_paytable(self, game: VideoPokerGame):
        """
        Render paytable overlay (optional feature)
        
        TODO: Implement paytable display
        - Show all hand types and their payouts
        - Display for current bet level
        - Can be toggled with a button press
        """
        pass


def create_display(fullscreen: bool = False) -> Tuple[pygame.Surface, pygame.time.Clock]:
    """
    Create and initialize pygame display with Raspberry Pi optimizations
    
    Args:
        fullscreen: Whether to create fullscreen display
        
    Returns:
        Tuple of (screen surface, clock)
    """
    pygame.init()
    
    fullscreen_enabled = fullscreen or config.FULLSCREEN

    # SDL 2 selects the current desktop mode when fullscreen is requested at
    # (0, 0). This avoids stale EmulationStation mode dimensions on RetroPie.
    if fullscreen_enabled and tuple(pygame.version.vernum) >= (2, 0, 0):
        display_size = (0, 0)
    elif fullscreen_enabled:
        info = pygame.display.Info()
        display_size = (info.current_w, info.current_h)
    else:
        display_size = (config.SCREEN_WIDTH, config.SCREEN_HEIGHT)
    
    # Set up display flags for optimal performance
    flags = 0
    if fullscreen_enabled:
        flags |= pygame.FULLSCREEN
    if config.USE_DOUBLEBUFFER:
        flags |= pygame.DOUBLEBUF
    
    screen = pygame.display.set_mode(display_size, flags)
    print(
        "Display mode: {} ({}x{})".format(
            "fullscreen" if fullscreen_enabled else "windowed",
            *screen.get_size(),
        )
    )
    
    pygame.display.set_caption("Video Poker - Arcade Kiosk")
    pygame.mouse.set_visible(not config.HIDE_MOUSE_CURSOR)
    clock = pygame.time.Clock()
    
    # Enable V-Sync if requested (helps with tearing on Pi)
    if config.ENABLE_VSYNC:
        # V-Sync is set at OS level for most Pi displays, but this hint may help
        pygame.event.set_allowed([pygame.QUIT, pygame.KEYDOWN, pygame.KEYUP, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP])
    
    return screen, clock
