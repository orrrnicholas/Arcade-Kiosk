"""
Paytable Viewer - Educational system for displaying poker hand payouts and odds

Features:
- 4 view modes: SUMMARY, DETAILED, ODDS, STRATEGY
- Shows payouts for all hand types
- Displays hand probabilities and RTP
- Interactive navigation (Pygame-based)
"""

import pygame
from enum import Enum
from typing import Optional, Tuple, List, Dict, Any
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from game.paytables import PayTable


class PaytableViewMode(Enum):
    """Paytable display modes"""
    SUMMARY = "SUMMARY"      # Top hands and payouts
    DETAILED = "DETAILED"    # All hands in table format
    ODDS = "ODDS"            # Hand probabilities and RTP
    STRATEGY = "STRATEGY"    # Optimal holds for hand types


class PaytableRenderer:
    """
    Renders interactive paytable viewer
    
    Displays:
    - Hand names and payouts
    - Probabilities and RTP
    - Optimal strategy hints
    - Navigation interface
    """
    
    def __init__(self, screen: pygame.Surface, paytable: PayTable):
        """
        Initialize paytable renderer
        
        Args:
            screen: Pygame surface to render to
            paytable: PayTable object containing payout information
        """
        self.screen = screen
        self.paytable = paytable
        self.width = screen.get_width()
        self.height = screen.get_height()
        
        # Current view mode
        self.mode = PaytableViewMode.SUMMARY
        
        # Initialize fonts
        pygame.font.init()
        self.font_title = pygame.font.Font(None, 64)
        self.font_mode = pygame.font.Font(None, 36)
        self.font_header = pygame.font.Font(None, 32)
        self.font_regular = pygame.font.Font(None, 28)
        self.font_small = pygame.font.Font(None, 24)
        
        # Colors
        self.bg_dark = (30, 60, 130)
        self.bg_panel = (20, 40, 100)
        self.text_white = (255, 255, 255)
        self.text_yellow = (255, 215, 0)
        self.text_gold = (218, 165, 32)
        self.text_green = (0, 255, 100)
        self.text_red = (255, 100, 100)
        self.text_orange = (255, 165, 0)
        
        # Hand probability data (typical VP values)
        # These are standard probabilities for 5-card draw poker
        self.hand_probabilities = {
            'Natural Royal Flush': 0.00015,
            'Royal Flush': 0.00015,
            'Straight Flush': 0.0014,
            'Four of a Kind': 0.0024,
            'Full House': 0.0026,
            'Flush': 0.0031,
            'Straight': 0.0046,
            'Three of a Kind': 0.021,
            'Two Pair': 0.048,
            'Pair': 0.42,
            'High Card': 0.50,
        }
        
        # RTP by variant (typical values)
        self.rtp_values = {
            'Jacks or Better': 99.54,
            'Full-Pay Deuces Wild': 100.76,
            'NSUD Deuces Wild': 98.91,
            'Double Bonus': 99.11,
            'Double Double Bonus': 98.98,
            'Deuces Wild': 100.76,
            'Bonus Poker': 99.17,
        }
        
        # Optimal holds for reference
        self.optimal_holds = {
            'Royal Flush (5 cards)': ['Hold all 5 cards', 'Maximum payout'],
            'Straight Flush': ['Hold all 5 cards', 'Break only for royal draw'],
            'Four of a Kind': ['Hold all 4 cards', 'Discard 1 card'],
            'Full House': ['Hold all 5 cards', 'Break only for royal/straight draw'],
            'Flush': ['Hold all 5 cards', 'Break only for royal draw'],
            'Straight': ['Hold all 5 cards', 'Break only for royal draw'],
            'Three of a Kind': ['Hold 3 cards', 'Discard 2 cards'],
            'Two Pair': ['Hold pairs', 'Discard odd card'],
            'Pair (J or Q or K or A)': ['Hold pair', 'Discard 3 cards'],
            'Pair (2-10)': ['Discard all', 'Draw to high cards'],
            'High Card': ['Look for straight/flush draws', 'Otherwise discard all'],
        }
        
        # Navigation state
        self.scroll_offset = 0
        self.items_per_page = 8
    
    def set_mode(self, mode: PaytableViewMode):
        """Change view mode"""
        self.mode = mode
        self.scroll_offset = 0
    
    def render(self, mouse_pos: Optional[Tuple[int, int]] = None):
        """
        Render the paytable based on current mode
        
        Args:
            mouse_pos: Current mouse position for hover detection
        """
        # Render background
        self.screen.fill(self.bg_dark)
        
        # Render main content area
        self._render_header()
        
        # Render content based on mode
        if self.mode == PaytableViewMode.SUMMARY:
            self._render_summary()
        elif self.mode == PaytableViewMode.DETAILED:
            self._render_detailed()
        elif self.mode == PaytableViewMode.ODDS:
            self._render_odds()
        elif self.mode == PaytableViewMode.STRATEGY:
            self._render_strategy()
        
        # Render mode buttons and navigation
        self._render_footer()
    
    def _render_header(self):
        """Render header with title and variant name"""
        header_rect = pygame.Rect(0, 0, self.width, 80)
        pygame.draw.rect(self.screen, self.bg_panel, header_rect)
        pygame.draw.line(self.screen, self.text_gold, (0, 80), (self.width, 80), 3)
        
        # Title
        title_text = self.font_title.render("PAYTABLE", True, self.text_yellow)
        title_rect = title_text.get_rect(left=20, centery=40)
        self.screen.blit(title_text, title_rect)
        
        # Variant name
        variant_text = self.font_mode.render(self.paytable.name, True, self.text_gold)
        variant_rect = variant_text.get_rect(right=self.width - 20, centery=40)
        self.screen.blit(variant_text, variant_rect)
    
    def _render_summary(self):
        """Render SUMMARY view - top hands and payouts"""
        y = 100
        header_y = y
        
        # Column headers
        header_text = self.font_header.render("HAND RANK", True, self.text_gold)
        self.screen.blit(header_text, (40, header_y))
        
        payout_text = self.font_header.render("1 COIN", True, self.text_gold)
        self.screen.blit(payout_text, (450, header_y))
        
        max_payout_text = self.font_header.render("MAX BET (5 COINS)", True, self.text_gold)
        self.screen.blit(max_payout_text, (700, header_y))
        
        pygame.draw.line(self.screen, self.text_gold, (20, header_y + 40), (self.width - 20, header_y + 40), 2)
        
        y = header_y + 60
        
        # Get sorted hands (highest payout first)
        hands = self.paytable.get_sorted_hands()[:8]  # Top 8 hands
        
        for i, hand in enumerate(hands):
            payout_1 = self.paytable.get_payout(hand, 1)
            payout_5 = self.paytable.get_payout(hand, 5)
            
            # Determine color based on payout
            if payout_5 >= 1000:
                color = self.text_gold
            elif payout_5 >= 500:
                color = self.text_yellow
            elif payout_5 >= 100:
                color = self.text_green
            else:
                color = self.text_white
            
            # Hand name
            hand_text = self.font_regular.render(hand, True, color)
            self.screen.blit(hand_text, (40, y))
            
            # 1-coin payout
            coin1_text = self.font_regular.render(f"{payout_1}", True, color)
            coin1_rect = coin1_text.get_rect(centerx=500, top=y)
            self.screen.blit(coin1_text, coin1_rect)
            
            # Max payout
            coin5_text = self.font_regular.render(f"{payout_5}", True, color)
            coin5_rect = coin5_text.get_rect(centerx=850, top=y)
            self.screen.blit(coin5_text, coin5_rect)
            
            y += 50
        
        # Drawing probability for reference
        info_y = y + 20
        info_text = self.font_small.render(
            "💡 TIP: Royal Flush (max bet bonus) pays 4000 coins with 5-coin bet!",
            True, self.text_orange
        )
        self.screen.blit(info_text, (40, info_y))
    
    def _render_detailed(self):
        """Render DETAILED view - all hands in table format"""
        y = 100
        header_y = y
        
        # Column headers
        col1_x = 40
        col2_x = 500
        col3_x = 700
        col4_x = 950
        
        header1 = self.font_header.render("HAND", True, self.text_gold)
        self.screen.blit(header1, (col1_x, header_y))
        
        header2 = self.font_header.render("1 COIN", True, self.text_gold)
        self.screen.blit(header2, (col2_x, header_y))
        
        header3 = self.font_header.render("5 COINS", True, self.text_gold)
        self.screen.blit(header3, (col3_x, header_y))
        
        header4 = self.font_header.render("PAYOUT RANK", True, self.text_gold)
        self.screen.blit(header4, (col4_x, header_y))
        
        pygame.draw.line(self.screen, self.text_gold, (20, header_y + 40), (self.width - 20, header_y + 40), 2)
        
        y = header_y + 60
        
        # Get all hands sorted by payout
        hands = self.paytable.get_sorted_hands()
        
        # Render items with scrolling
        visible_hands = hands[self.scroll_offset:self.scroll_offset + self.items_per_page]
        
        for i, hand in enumerate(visible_hands):
            payout_1 = self.paytable.get_payout(hand, 1)
            payout_5 = self.paytable.get_payout(hand, 5)
            
            # Color coding
            if payout_5 == 0:
                color = (150, 150, 150)  # Gray for non-paying hands
            elif payout_5 >= 1000:
                color = self.text_gold
            elif payout_5 >= 200:
                color = self.text_yellow
            else:
                color = self.text_green
            
            # Hand name
            hand_text = self.font_regular.render(hand, True, color)
            self.screen.blit(hand_text, (col1_x, y))
            
            # 1-coin
            coin1 = self.font_regular.render(f"{payout_1}", True, color)
            coin1_rect = coin1.get_rect(centerx=col2_x + 50, top=y)
            self.screen.blit(coin1, coin1_rect)
            
            # 5-coins
            coin5 = self.font_regular.render(f"{payout_5}", True, color)
            coin5_rect = coin5.get_rect(centerx=col3_x + 50, top=y)
            self.screen.blit(coin5, coin5_rect)
            
            # Rank
            rank_text = self.font_small.render(f"#{self.scroll_offset + i + 1}", True, color)
            rank_rect = rank_text.get_rect(centerx=col4_x + 50, top=y)
            self.screen.blit(rank_text, rank_rect)
            
            y += 45
        
        # Scroll hint
        if len(hands) > self.items_per_page:
            scroll_text = self.font_small.render(
                f"Items {self.scroll_offset + 1}-{min(self.scroll_offset + self.items_per_page, len(hands))} of {len(hands)} "
                "↑ UP/DOWN to scroll ↓",
                True, self.text_orange
            )
            self.screen.blit(scroll_text, (40, self.height - 60))
    
    def _render_odds(self):
        """Render ODDS view - probabilities and RTP"""
        y = 100
        
        # RTP section
        rtp = self.rtp_values.get(self.paytable.name, 98.0)
        
        rtp_label = self.font_header.render("RETURN TO PLAYER (RTP)", True, self.text_gold)
        self.screen.blit(rtp_label, (40, y))
        
        rtp_value = self.font_title.render(f"{rtp:.2f}%", True, self.text_yellow)
        rtp_rect = rtp_value.get_rect(centerx=self.width // 2, top=y + 50)
        self.screen.blit(rtp_value, rtp_rect)
        
        # House edge
        house_edge = 100 - rtp
        edge_text = self.font_regular.render(f"House Edge: {house_edge:.2f}%", True, self.text_orange)
        edge_rect = edge_text.get_rect(centerx=self.width // 2, top=y + 130)
        self.screen.blit(edge_text, edge_rect)
        
        # Hand probabilities
        y += 220
        prob_header = self.font_header.render("HAND PROBABILITIES (per 5-card hand)", True, self.text_gold)
        self.screen.blit(prob_header, (40, y))
        
        pygame.draw.line(self.screen, self.text_gold, (20, y + 40), (self.width - 20, y + 40), 2)
        y += 60
        
        # Display top hand probabilities
        sorted_probs = sorted(self.hand_probabilities.items(), key=lambda x: x[1], reverse=True)
        
        for i, (hand, prob) in enumerate(sorted_probs[:7]):
            if i >= 7:
                break
            
            percent = prob * 100
            
            # Hand name
            hand_text = self.font_regular.render(hand, True, self.text_white)
            self.screen.blit(hand_text, (40, y))
            
            # Probability bar (visual)
            bar_width = 300
            bar_height = 20
            bar_rect = pygame.Rect(400, y + 4, bar_width, bar_height)
            pygame.draw.rect(self.screen, self.bg_panel, bar_rect)
            pygame.draw.rect(self.screen, self.text_gold, bar_rect, 2)
            
            # Fill bar
            fill_width = min(bar_width, int(bar_width * (percent / 50)))  # Scale to 50% max
            fill_rect = pygame.Rect(400, y + 4, fill_width, bar_height)
            pygame.draw.rect(self.screen, self.text_green, fill_rect)
            
            # Percentage
            percent_text = self.font_regular.render(f"{percent:.3f}%", True, self.text_yellow)
            percent_rect = percent_text.get_rect(right=self.width - 40, top=y)
            self.screen.blit(percent_text, percent_rect)
            
            y += 45
        
        # Educational note
        note = self.font_small.render(
            "Higher RTP = Better odds for players | 99%+ is excellent",
            True, self.text_green
        )
        self.screen.blit(note, (40, self.height - 60))
    
    def _render_strategy(self):
        """Render STRATEGY view - optimal holds for hand types"""
        y = 100
        
        header = self.font_header.render("OPTIMAL HOLD STRATEGY", True, self.text_gold)
        self.screen.blit(header, (40, y))
        
        pygame.draw.line(self.screen, self.text_gold, (20, y + 45), (self.width - 20, y + 45), 2)
        y += 60
        
        # Display optimal plays with scrolling
        holds = list(self.optimal_holds.items())
        visible_holds = holds[self.scroll_offset:self.scroll_offset + self.items_per_page]
        
        for hand_type, tips in visible_holds:
            # Hand type
            hand_text = self.font_header.render(hand_type, True, self.text_yellow)
            self.screen.blit(hand_text, (40, y))
            y += 40
            
            # Tips
            for tip in tips:
                tip_text = self.font_regular.render(f"• {tip}", True, self.text_green)
                self.screen.blit(tip_text, (80, y))
                y += 35
            
            y += 10
        
        # Scroll hint
        if len(holds) > self.items_per_page:
            scroll_text = self.font_small.render(
                f"↑ UP/DOWN to scroll ↓ | Page {self.scroll_offset // self.items_per_page + 1} of "
                f"{(len(holds) + self.items_per_page - 1) // self.items_per_page}",
                True, self.text_orange
            )
            self.screen.blit(scroll_text, (40, self.height - 60))
    
    def _render_footer(self):
        """Render mode selection and navigation buttons"""
        footer_height = 70
        footer_rect = pygame.Rect(0, self.height - footer_height, self.width, footer_height)
        pygame.draw.rect(self.screen, self.bg_panel, footer_rect)
        pygame.draw.line(self.screen, self.text_gold, (0, self.height - footer_height), 
                        (self.width, self.height - footer_height), 3)
        
        # Mode buttons
        modes = [PaytableViewMode.SUMMARY, PaytableViewMode.DETAILED, 
                PaytableViewMode.ODDS, PaytableViewMode.STRATEGY]
        button_width = (self.width - 80) // 4
        button_height = 50
        
        for i, mode in enumerate(modes):
            x = 20 + i * (button_width + 10)
            button_rect = pygame.Rect(x, self.height - footer_height + 10, button_width, button_height)
            
            # Highlight current mode
            if self.mode == mode:
                pygame.draw.rect(self.screen, self.text_yellow, button_rect, 3)
                color = self.text_yellow
            else:
                pygame.draw.rect(self.screen, self.text_white, button_rect, 2)
                color = self.text_white
            
            # Button text
            mode_name = mode.value
            mode_text = self.font_small.render(mode_name, True, color)
            mode_rect = mode_text.get_rect(center=button_rect.center)
            self.screen.blit(mode_text, mode_rect)
        
        # Help text
        help_text = self.font_small.render("Press D to return to game", True, self.text_orange)
        help_rect = help_text.get_rect(right=self.width - 20, centery=self.height - footer_height // 2)
        self.screen.blit(help_text, help_rect)
    
    def scroll_up(self):
        """Scroll up in detailed/strategy views"""
        if self.scroll_offset > 0:
            self.scroll_offset -= 1
    
    def scroll_down(self):
        """Scroll down in detailed/strategy views"""
        max_offset = max(0, len(self.paytable.get_sorted_hands()) - self.items_per_page)
        if self.mode == PaytableViewMode.STRATEGY:
            max_offset = max(0, len(self.optimal_holds) - self.items_per_page)
        
        if self.scroll_offset < max_offset:
            self.scroll_offset += 1


class PaytableViewer:
    """
    Main paytable viewer interface
    
    Handles:
    - Display and navigation
    - Mode switching
    - Input processing
    """
    
    def __init__(self, screen: pygame.Surface, paytable: PayTable):
        """
        Initialize paytable viewer
        
        Args:
            screen: Pygame surface to render to
            paytable: PayTable object to display
        """
        self.renderer = PaytableRenderer(screen, paytable)
        self.visible = False
    
    def show(self):
        """Show the paytable viewer"""
        self.visible = True
    
    def hide(self):
        """Hide the paytable viewer"""
        self.visible = False
    
    def toggle(self):
        """Toggle visibility"""
        self.visible = not self.visible
    
    def handle_input(self, key: int):
        """
        Handle keyboard input
        
        Args:
            key: Pygame key constant
        """
        import pygame as pg
        
        if key == pg.K_RIGHT:
            # Next mode
            modes = list(PaytableViewMode)
            current_idx = modes.index(self.renderer.mode)
            next_idx = (current_idx + 1) % len(modes)
            self.renderer.set_mode(modes[next_idx])
        
        elif key == pg.K_LEFT:
            # Previous mode
            modes = list(PaytableViewMode)
            current_idx = modes.index(self.renderer.mode)
            prev_idx = (current_idx - 1) % len(modes)
            self.renderer.set_mode(modes[prev_idx])
        
        elif key == pg.K_UP:
            # Scroll up
            self.renderer.scroll_up()
        
        elif key == pg.K_DOWN:
            # Scroll down
            self.renderer.scroll_down()
        
        elif key == pg.K_d:
            # D key - close paytable
            self.hide()
    
    def render(self):
        """Render the paytable viewer if visible"""
        if self.visible:
            self.renderer.render()
