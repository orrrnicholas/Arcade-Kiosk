"""
Professional Casino-Style Paytable Renderer
============================================

Provides unified, consistent paytable display for all games:
- Poker variants (Jacks or Better, Deuces Wild, Bonus Poker, etc.)
- Slot machines (Pinball Bonus, classic 3-reel slots)

Features:
- Single-page layout with responsive sizing
- Card images for poker hands
- Symbol images for slot machines
- Professional casino aesthetic
- No emoji usage
- Optimized to reduce scrolling
"""

import os
import sys
import pygame
from typing import Optional, Tuple, List, Dict, Any

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from display.image_loader import ImageLoader


class ProfessionalPaytableRenderer:
    """
    Unified paytable renderer with professional casino styling.
    
    Displays paytable information with:
    - Game title and variant
    - Hand/symbol names with visual representations
    - Payout structure (1-5 coins for poker, per-bet for slots)
    - RTP/house information
    - Responsive layout for single-page viewing
    """
    
    def __init__(self, screen: pygame.Surface, bottom_bar_height: int = 140):
        """
        Initialize the paytable renderer.
        
        Args:
            screen: Pygame surface to render to
            bottom_bar_height: Height of bottom button bar to avoid overlapping
        """
        self.screen = screen
        self.width = screen.get_width()
        self.height = screen.get_height()
        self.bottom_bar_height = bottom_bar_height
        
        # Initialize fonts with size hierarchy
        pygame.font.init()
        self.font_title = pygame.font.Font(None, 64)
        self.font_variant = pygame.font.Font(None, 40)
        self.font_header = pygame.font.Font(None, 32)
        self.font_hand_name = pygame.font.Font(None, 28)
        self.font_payout = pygame.font.Font(None, 28)
        self.font_info = pygame.font.Font(None, 24)
        self.font_legend = pygame.font.Font(None, 22)
        
        # Professional casino color palette
        self.colors = {
            'bg_dark': (18, 22, 34),           # Dark background
            'bg_panel': (20, 40, 100),         # Panel background
            'bg_table': (15, 20, 40),          # Table background
            'accent_gold': (220, 180, 50),     # Gold accents
            'text_white': (255, 255, 255),     # Main text
            'text_gold': (255, 215, 0),        # Gold text
            'text_green': (100, 255, 100),     # Success/positive
            'text_orange': (255, 165, 0),      # Info/warnings
            'text_red': (255, 100, 100),       # Errors/warnings
            'table_border': (180, 140, 40),    # Table borders
            'row_alt': (25, 35, 60),           # Alternate row background
        }
        
        # Image loader for card and symbol assets
        self.project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.card_dir = os.path.join(self.project_root, 'assets', 'cards')
        self.slot_dir = os.path.join(self.project_root, 'assets', 'slots')
        self.image_loader = ImageLoader()
        
        # Layout configuration
        self.margin_top = 20
        self.margin_bottom = bottom_bar_height + 10  # Extra space to avoid button bar
        self.margin_sides = 20
        self.row_height = 50
        
        # Scrolling state for pages with multipliers
        self.scroll_offset = 0
        self.max_scroll_offset = 0
        
    def render_poker_paytable(self, game_name: str, variant: str, 
                             hands: List[Tuple[str, List[int]]], 
                             rtp: Optional[float] = None,
                             game_obj=None,
                             ultimate_x_multipliers: Optional[List[Tuple[str, int]]] = None):
        """
        Render professional casino-style paytable for poker games.
        Supports scrollable Ultimate X multiplier table below paytable.
        
        Note: Does NOT call pygame.display.flip() - parent renderer handles that.
        
        Args:
            game_name: Name of game (e.g., "Video Poker")
            variant: Poker variant (e.g., "Jacks or Better")
            hands: List of (hand_name, [payouts]) tuples
            rtp: Return to Player percentage
            game_obj: Game object for accessing additional info
            ultimate_x_multipliers: Optional list of (hand_name, multiplier) tuples for Ultimate X
        """
        # Clear screen
        self.screen.fill(self.colors['bg_dark'])
        
        # Render header
        self._render_header(game_name, variant)
        
        # Calculate layout
        content_top = self.margin_top + 120
        content_height = self.height - content_top - self.margin_bottom
        
        # If Ultimate X multipliers exist, create scrollable area
        if ultimate_x_multipliers:
            self._render_scrollable_poker_with_multipliers(hands, ultimate_x_multipliers, 
                                                          content_top, content_height)
        else:
            # Render main paytable only
            self._render_poker_table(hands, content_top, content_height)
        
        # Don't render footer info - buttons will be rendered separately on top
        # This avoids flickering when buttons are overlaid
        
        # NOTE: Do NOT call pygame.display.flip() here - parent renderer handles it
    
    def _render_scrollable_poker_with_multipliers(self, hands: List[Tuple[str, List[int]]],
                                                  multipliers: List[Tuple[str, int]],
                                                  start_y: int, available_height: int):
        """Render paytable and multiplier table with scrollbar."""
        # Calculate areas: paytable and multiplier table
        paytable_height = int(available_height * 0.6)  # 60% for paytable
        multiplier_height = available_height - paytable_height - 20  # Remaining for multipliers
        
        # Responsive font sizing
        multiplier_label_font = pygame.font.Font(None, 24)
        multiplier_font = pygame.font.Font(None, 20)
        
        # Render paytable (smaller, scrollable)
        row_height = min(40, paytable_height // min(8, len(hands)))
        self._render_poker_table_compact(hands, start_y, paytable_height, row_height)
        
        # Render multiplier section header
        mult_header_y = start_y + paytable_height + 10
        mult_header = multiplier_label_font.render("ULTIMATE X - NEXT HAND MULTIPLIERS", True, 
                                                    self.colors['text_gold'])
        mult_header_rect = mult_header.get_rect(centerx=self.width // 2, top=mult_header_y)
        self.screen.blit(mult_header, mult_header_rect)
        
        # Render multiplier table with scrollbar
        mult_table_y = mult_header_y + 35
        mult_table_height = multiplier_height - 40
        self._render_multiplier_table_scrollable(multipliers, mult_table_y, 
                                                 self.width - 2 * self.margin_sides,
                                                 mult_table_height, multiplier_font)
    
    def _render_poker_table_compact(self, hands: List[Tuple[str, List[int]]], 
                                   start_y: int, height: int, row_height: int):
        """Render compact poker paytable (used when multipliers are below)."""
        # Column headers
        col_heights = [
            pygame.Rect(self.margin_sides, start_y, self.width - 2 * self.margin_sides, 35)
        ]
        
        header_y = start_y
        header_bg = pygame.Rect(self.margin_sides, header_y, 
                               self.width - 2 * self.margin_sides, 35)
        pygame.draw.rect(self.screen, self.colors['bg_panel'], header_bg)
        pygame.draw.rect(self.screen, self.colors['accent_gold'], header_bg, width=2)
        
        # Header text (smaller font)
        hand_header = pygame.font.Font(None, 22).render("HAND", True, self.colors['text_gold'])
        self.screen.blit(hand_header, (self.margin_sides + 10, header_y + 6))
        
        # Bet column headers
        num_cols = max((len(payouts) for _, payouts in hands), default=1)
        col_width = (self.width - 2 * self.margin_sides - 200) // num_cols
        for bet in range(1, num_cols + 1):
            bet_x = 200 + self.margin_sides + (bet - 1) * col_width
            bet_text = pygame.font.Font(None, 20).render(f"{bet}", True, self.colors['text_gold'])
            bet_rect = bet_text.get_rect(centerx=bet_x + col_width // 2)
            bet_rect.top = header_y + 8
            self.screen.blit(bet_text, bet_rect)
        
        # Paytable rows (compact)
        row_y = header_y + 40
        small_font = pygame.font.Font(None, 20)
        
        for idx, (hand_name, payouts) in enumerate(hands):
            if row_y + row_height > start_y + height:
                break
            
            # Hand name with color coding
            color = self._get_hand_color(payouts[-1] if payouts else 0)
            hand_text = small_font.render(hand_name, True, color)
            self.screen.blit(hand_text, (self.margin_sides + 10, row_y + 4))
            
            # Payout values (smaller)
            for bet_idx, payout in enumerate(payouts[:num_cols]):
                pay_x = 200 + self.margin_sides + (bet_idx * col_width)
                payout_text = small_font.render(str(int(payout)), True, color)
                payout_rect = payout_text.get_rect(centerx=pay_x + col_width // 2)
                payout_rect.top = row_y + 4
                self.screen.blit(payout_text, payout_rect)
            
            row_y += row_height
    
    def _render_multiplier_table_scrollable(self, multipliers: List[Tuple[str, int]],
                                           start_y: int, width: int, height: int,
                                           font: pygame.font.Font):
        """Render scrollable multiplier table with scrollbar."""
        # Panel bounds
        panel_rect = pygame.Rect(self.margin_sides, start_y, width, height)
        pygame.draw.rect(self.screen, self.colors['bg_panel'], panel_rect, border_radius=8)
        pygame.draw.rect(self.screen, self.colors['accent_gold'], panel_rect, width=2, border_radius=8)
        
        # Scrollbar dimensions
        scrollbar_width = 16
        content_area = pygame.Rect(self.margin_sides + 8, start_y + 8, 
                                  width - scrollbar_width - 16, height - 16)
        
        # Calculate scroll parameters
        line_height = font.get_height() + 4
        total_content_height = len(multipliers) * line_height
        visible_lines = max(1, (content_area.height - 10) // line_height)
        
        # Update max scroll offset
        self.max_scroll_offset = max(0, len(multipliers) - visible_lines)
        
        # Clamp scroll offset
        self.scroll_offset = min(self.scroll_offset, self.max_scroll_offset)
        
        # Render visible multipliers
        y_pos = content_area.top + 5
        for idx in range(self.scroll_offset, min(self.scroll_offset + visible_lines, len(multipliers))):
            hand_name, multiplier = multipliers[idx]
            mult_text = font.render(f"{hand_name}: {multiplier}X", True, self.colors['text_white'])
            self.screen.blit(mult_text, (content_area.left + 10, y_pos))
            y_pos += line_height
        
        # Render scrollbar if needed
        if self.max_scroll_offset > 0:
            scrollbar_rect = pygame.Rect(self.margin_sides + width - scrollbar_width - 4,
                                        start_y + 8, scrollbar_width, height - 16)
            pygame.draw.rect(self.screen, (40, 50, 80), scrollbar_rect, border_radius=4)
            
            # Scroll thumb position
            thumb_height = max(20, int(scrollbar_rect.height * visible_lines / len(multipliers)))
            thumb_y = scrollbar_rect.top + int((scrollbar_rect.height - thumb_height) * 
                                               self.scroll_offset / max(1, self.max_scroll_offset))
            thumb_rect = pygame.Rect(scrollbar_rect.left, thumb_y, scrollbar_rect.width, thumb_height)
            pygame.draw.rect(self.screen, self.colors['accent_gold'], thumb_rect, border_radius=3)
    
    def scroll_multipliers_up(self):
        """Scroll multiplier table up."""
        if self.scroll_offset > 0:
            self.scroll_offset -= 1
    
    def scroll_multipliers_down(self):
        """Scroll multiplier table down."""
        if self.scroll_offset < self.max_scroll_offset:
            self.scroll_offset += 1
    
    def reset_scroll(self):
        """Reset scroll offset."""
        self.scroll_offset = 0
    
    def render_slot_paytable(self, game_name: str, variant: str,
                            symbol_payouts: List[Tuple[Any, List[int]]],
                            legend: Optional[List[str]] = None,
                            multiplier_info: Optional[str] = None,
                            skip_footer: bool = False):
        """
        Render professional paytable for slot games.
        
        Note: Does NOT call pygame.display.flip() - parent renderer handles that.
        
        Args:
            game_name: Name of game (e.g., "Pinball Bonus")
            variant: Slot variant/theme
            symbol_payouts: List of (symbol_spec, [payouts]) tuples
            legend: Optional legend text for special rules
            multiplier_info: Info about multipliers/wildcards
            skip_footer: Skip footer rendering if buttons will be rendered separately
        """
        # Clear screen
        self.screen.fill(self.colors['bg_dark'])
        
        # Render header
        self._render_header(game_name, variant)
        
        # Calculate layout
        content_top = self.margin_top + 120
        content_height = self.height - content_top - self.margin_bottom
        
        # Render main paytable
        self._render_slot_table(symbol_payouts, content_top, content_height)
        
        # Render legend/info only if not skipped
        if not skip_footer:
            info_y = self.height - self.margin_bottom + 30
            self._render_slot_footer(multiplier_info, legend, info_y)
        
        # NOTE: Do NOT call pygame.display.flip() here - parent renderer handles it
    
    def _render_header(self, game_name: str, variant: str):
        """Render professional header with game name and variant."""
        header_y = self.margin_top
        
        # Game name with gold border
        name_text = self.font_title.render(game_name, True, self.colors['text_gold'])
        name_rect = name_text.get_rect(centerx=self.width // 2, top=header_y)
        
        # Header background panel
        header_bg = pygame.Rect(
            name_rect.left - 20, header_y - 5,
            name_rect.width + 40, name_rect.height + 10
        )
        pygame.draw.rect(self.screen, self.colors['bg_panel'], header_bg)
        pygame.draw.rect(self.screen, self.colors['accent_gold'], header_bg, width=3)
        self.screen.blit(name_text, name_rect)
        
        # Variant subtitle
        variant_text = self.font_variant.render(variant, True, self.colors['text_white'])
        variant_rect = variant_text.get_rect(centerx=self.width // 2, 
                                             top=header_y + name_rect.height + 10)
        self.screen.blit(variant_text, variant_rect)
        
        # Separator line
        sep_y = header_y + name_rect.height + variant_rect.height + 30
        pygame.draw.line(self.screen, self.colors['accent_gold'],
                        (self.margin_sides, sep_y),
                        (self.width - self.margin_sides, sep_y), 3)
    
    def _render_poker_table(self, hands: List[Tuple[str, List[int]]], 
                           start_y: int, available_height: int):
        """
        Render poker paytable with card representations.
        
        Uses responsive columnar layout to fit on single page.
        """
        # Calculate responsive sizing
        row_height = min(60, available_height // len(hands))
        
        # Column headers
        col_heights = [
            pygame.Rect(self.margin_sides, start_y, self.width - 2 * self.margin_sides, 40)
        ]
        
        header_y = start_y
        header_bg = pygame.Rect(self.margin_sides, header_y, 
                               self.width - 2 * self.margin_sides, 40)
        pygame.draw.rect(self.screen, self.colors['bg_panel'], header_bg)
        pygame.draw.rect(self.screen, self.colors['accent_gold'], header_bg, width=2)
        
        # Header text
        hand_header = self.font_header.render("HAND", True, self.colors['text_gold'])
        self.screen.blit(hand_header, (self.margin_sides + 10, header_y + 6))
        
        # Bet column headers (dynamic: supports 5-coin and Super Triple Play 6-coin layouts)
        num_cols = max((len(payouts) for _, payouts in hands), default=1)
        col_width = (self.width - 2 * self.margin_sides - 250) // num_cols
        for bet in range(1, num_cols + 1):
            bet_x = 250 + self.margin_sides + (bet - 1) * col_width
            bet_text = self.font_header.render(f"{bet}", True, self.colors['text_gold'])
            bet_rect = bet_text.get_rect(centerx=bet_x + col_width // 2)
            bet_rect.top = header_y + 8
            self.screen.blit(bet_text, bet_rect)
        
        # Paytable rows
        row_y = header_y + 50
        for idx, (hand_name, payouts) in enumerate(hands):
            if row_y + row_height > self.height - self.margin_bottom:
                break
            
            # Alternate row background
            if idx % 2 == 1:
                row_bg = pygame.Rect(self.margin_sides, row_y,
                                    self.width - 2 * self.margin_sides, row_height)
                pygame.draw.rect(self.screen, self.colors['row_alt'], row_bg)
            
            # Hand name with color coding
            color = self._get_hand_color(payouts[-1] if payouts else 0)
            hand_text = self.font_hand_name.render(hand_name, True, color)
            self.screen.blit(hand_text, (self.margin_sides + 10, row_y + 10))
            
            # Payout values
            for bet_idx, payout in enumerate(payouts[:num_cols]):
                pay_x = 250 + self.margin_sides + (bet_idx * col_width)
                payout_text = self.font_payout.render(str(int(payout)), True, color)
                payout_rect = payout_text.get_rect(centerx=pay_x + col_width // 2)
                payout_rect.top = row_y + 10
                self.screen.blit(payout_text, payout_rect)
            
            row_y += row_height
    
    def _render_slot_table(self, symbol_payouts: List[Tuple[Any, List[int]]],
                          start_y: int, available_height: int):
        """
        Render slot paytable in responsive column layout.
        
        Supports 3-column layout for 3 bet levels or 5-column for 5 coins.
        """
        # Determine number of columns (bet levels)
        max_payouts = max(len(p[1]) for p in symbol_payouts) if symbol_payouts else 1
        num_cols = min(max_payouts, 5)
        
        # Calculate responsive layout
        col_width = (self.width - 2 * self.margin_sides) / num_cols
        row_height = min(70, available_height // len(symbol_payouts))
        
        # Header row
        header_y = start_y
        header_bg = pygame.Rect(self.margin_sides, header_y,
                               self.width - 2 * self.margin_sides, 40)
        pygame.draw.rect(self.screen, self.colors['bg_panel'], header_bg)
        pygame.draw.rect(self.screen, self.colors['accent_gold'], header_bg, width=2)
        
        # Column headers
        for col in range(num_cols):
            col_x = self.margin_sides + col * col_width
            col_label = self.font_header.render(f"BET {col + 1}", True, self.colors['text_gold'])
            col_rect = col_label.get_rect(centerx=col_x + col_width // 2)
            col_rect.top = header_y + 8
            self.screen.blit(col_label, col_rect)
        
        # Paytable rows
        row_y = header_y + 50
        for idx, (symbol_spec, payouts) in enumerate(symbol_payouts):
            if row_y + row_height > self.height - self.margin_bottom:
                break
            
            # Alternate row background
            if idx % 2 == 1:
                row_bg = pygame.Rect(self.margin_sides, row_y,
                                    self.width - 2 * self.margin_sides, row_height)
                pygame.draw.rect(self.screen, self.colors['row_alt'], row_bg)
            
            # Symbol display (text or image)
            symbol_y = row_y + 5
            # For now just render text, can enhance with images later
            
            # Payout values
            color = self._get_hand_color(payouts[-1] if payouts else 0)
            for col in range(min(num_cols, len(payouts))):
                col_x = self.margin_sides + col * col_width
                payout_text = self.font_payout.render(str(int(payouts[col])), True, color)
                payout_rect = payout_text.get_rect(centerx=col_x + col_width // 2)
                payout_rect.top = symbol_y + 15
                self.screen.blit(payout_text, payout_rect)
            
            row_y += row_height
    
    def _render_footer_info(self, rtp: Optional[float], y: int):
        """Render footer information for poker games."""
        footer_height = self.margin_bottom - 40
        footer_rect = pygame.Rect(self.margin_sides, y - 10,
                                 self.width - 2 * self.margin_sides, footer_height)
        pygame.draw.rect(self.screen, self.colors['bg_panel'], footer_rect, border_radius=8)
        pygame.draw.rect(self.screen, self.colors['accent_gold'], footer_rect, width=2, border_radius=8)
        
        info_lines = []
        if rtp is not None:
            info_lines.append(f"Return to Player: {rtp:.2f}%")
        
        info_lines.extend([
            "Maximum win on 5-coin bet • Color intensity indicates payout value",
            "Press 'D' or BACK button to return to game"
        ])
        
        line_y = y
        for line in info_lines:
            info_text = self.font_info.render(line, True, self.colors['text_white'])
            self.screen.blit(info_text, (self.margin_sides + 20, line_y))
            line_y += 30
    
    def _render_slot_footer(self, multiplier_info: Optional[str],
                           legend: Optional[List[str]], y: int):
        """Render footer information for slot games."""
        footer_height = self.margin_bottom - 40
        footer_rect = pygame.Rect(self.margin_sides, y - 10,
                                 self.width - 2 * self.margin_sides, footer_height)
        pygame.draw.rect(self.screen, self.colors['bg_panel'], footer_rect, border_radius=8)
        pygame.draw.rect(self.screen, self.colors['accent_gold'], footer_rect, width=2, border_radius=8)
        
        line_y = y
        
        # Multiplier info
        if multiplier_info:
            info_text = self.font_info.render(multiplier_info, True, self.colors['text_gold'])
            self.screen.blit(info_text, (self.margin_sides + 20, line_y))
            line_y += 30
        
        # Legend
        if legend:
            for legend_item in legend:
                leg_text = self.font_legend.render(f"• {legend_item}", True, self.colors['text_white'])
                self.screen.blit(leg_text, (self.margin_sides + 20, line_y))
                line_y += 25
        
        # Generic footer
        footer_text = self.font_info.render("Press 'D' or BACK button to return to game",
                                          True, self.colors['text_orange'])
        self.screen.blit(footer_text, (self.margin_sides + 20, line_y))
    
    def _get_hand_color(self, payout: int) -> Tuple[int, int, int]:
        """
        Get color based on payout value.
        
        Higher payouts = brighter/more gold color.
        """
        if payout >= 1000:
            return self.colors['text_gold']
        elif payout >= 500:
            return (255, 255, 0)  # Bright yellow
        elif payout >= 100:
            return self.colors['text_green']
        elif payout >= 10:
            return self.colors['text_orange']
        else:
            return self.colors['text_white']
    
    def _load_card_image(self, rank: str, suit: str, width: int, height: int) -> Optional[pygame.Surface]:
        """Load card image for poker hands."""
        # Format: "rank_suit.png" (e.g., "ace_hearts.png", "10_spades.png")
        filename = f"{rank.lower()}_{suit.lower()}.png"
        path = os.path.join(self.card_dir, filename)
        
        if not os.path.exists(path):
            return None
        
        cache_key = (filename, width, height)
        return self.image_loader.load_and_cache_image(path, width, height, cache_key, maintain_aspect=True)
    
    def _load_symbol_image(self, symbol: str, width: int, height: int) -> Optional[pygame.Surface]:
        """Load slot symbol image."""
        # Try various filename formats
        candidates = [
            f"{symbol.lower()}.png",
            f"{symbol.upper()}.png",
        ]
        
        for filename in candidates:
            path = os.path.join(self.slot_dir, filename)
            if os.path.exists(path):
                cache_key = (filename, width, height)
                return self.image_loader.load_and_cache_image(
                    path, width, height, cache_key, maintain_aspect=True
                )
        
        return None
