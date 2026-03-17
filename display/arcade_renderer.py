"""
Arcade-style video poker renderer
Displays video poker in professional arcade cabinet style matching industry standards
"""
import pygame
from typing import List, Tuple, Optional, Dict, Any
import sys
import os
import math
import re
import threading
import time
from queue import Queue

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config
from game.paytables import PayTable
from game.poker_game import GameState
from game.deck import Card
from display.paytable_viewer import PaytableViewer
from display.paytable_professional import ProfessionalPaytableRenderer
from display.tutorial import Tutorial
from display.advanced_features import AdvancedFeaturesViewer
from display.text_styles import create_cash_style_text_surface, render_cash_style_text, render_credits_win_display
from display.format_utils import format_denomination_label, normalize_denom_id
from display.image_loader import ImageLoader
from display.click_handler_mixin import ClickHandlerMixin
from game.strategy_advisor import EVComputationCancelled


# ============================================================================
# COLOR PALETTE - Arcade Standard
# ============================================================================
class ArcadeColors:
    """Standard arcade color scheme"""
    BG_DARK = (30, 60, 130)           # Main background - dark blue
    BG_PANEL = (20, 40, 100)          # Panel background - darker blue
    TEXT_WHITE = (255, 255, 255)
    TEXT_RED = (255, 20, 20)
    TEXT_YELLOW = (255, 215, 0)       # Bright yellow for highlights
    TEXT_ORANGE = (255, 140, 0)       # Orange for bets
    TEXT_BLACK = (0, 0, 0)
    
    CARD_BG = (255, 255, 255)         # White cards
    CARD_HELD_BG = (255, 255, 150)    # Yellow for held cards
    CARD_BORDER = (80, 80, 80)        # Dark gray border
    CARD_HELD_BORDER = (255, 215, 0)  # Bright yellow border when held
    
    BUTTON_BG = (255, 215, 0)         # Yellow buttons
    BUTTON_BORDER = (0, 0, 0)
    BUTTON_TEXT = (0, 0, 0)
    
    PAYTABLE_BG = (30, 60, 130)       # Dark blue paytable
    PAYTABLE_BORDER = (200, 200, 255)
    PAYTABLE_CHIP_NORMAL = (40, 90, 155)
    PAYTABLE_CHIP_SELECTED = (255, 215, 0)
    PAYTABLE_PAYOUT_BG = (250, 205, 80)
    
    WIN_GREEN = (0, 255, 100)
    ACCENT_GOLD = (255, 215, 0)


class ArcadeRenderer(ClickHandlerMixin):
    """
    Professional arcade-style video poker renderer matching industry standards
    
    Layout:
    - Header: Variant name, credits, bet, win amount
    - Left Side: Paytable (hand names in blue boxes, payouts in yellow)
    - Center: Grid of hands with actual cards and results
    - Right Side: Paytable reference list
    - Bottom: Action buttons (PAYS, HELP, MORE GAMES, SPEED, BET UP, BET MAX, DEAL)
    """
    
    def __init__(self, screen: pygame.Surface):
        """Initialize arcade renderer"""
        self.screen = screen
        self.width = screen.get_width()
        self.height = screen.get_height()
        
        # Color palette
        self.colors = ArcadeColors()
        
        # Initialize fonts
        pygame.font.init()
        self.font_title = pygame.font.Font(None, 52)
        self.font_large = pygame.font.Font(None, 44)
        self.font_medium = pygame.font.Font(None, 32)
        self.font_small = pygame.font.Font(None, 22)
        self.font_tiny = pygame.font.Font(None, 18)
        self.font_button = pygame.font.Font(None, 20)
        # Bold arcade button font
        self.font_button_bold = pygame.font.Font(None, 32)
        self.font_button_large = pygame.font.Font(None, 40)
        
        # Button rects for click detection
        self.button_rects: Dict[str, pygame.Rect] = {}
        self.disabled_button_keys: set[str] = set()
        self.card_rects: List[pygame.Rect] = []
        self.base_hand_rects: List[pygame.Rect] = []
        self.special_view_exit_rect: Optional[pygame.Rect] = None
        self.coin_rect: Optional[pygame.Rect] = None  # For denomination coin clicks
        self.credits_rect: Optional[pygame.Rect] = None  # For credits display clicks
        self.show_credits_as_dollars: bool = False  # Toggle between credits and dollars

        # Layout constants
        self.section_gap = 12  # Increased from 8 for better spacing
        self.bottom_bar_height = 140  # Increased for fullscreen button sizes
        self.button_y_offset = 140  # Adjusted for new button area
        self.paytable_width = 200  # Increased from 180 for better readability
        
        # Speed display state (set by kiosk before rendering)
        self.speed_idx = 1  # Default to NORMAL
        
        # Loading spinner animation (for EV calculations)
        self.spinner_angle = 0  # Rotation angle for spinner
        self.spinner_visible = False  # Whether to show the spinner
        self.ev_results_computed = False  # Whether EV results are ready for current hand
        self.last_ev_hand_signature = None  # Signature of last computed hand to detect changes
        self.ev_results_cache = None  # Cached rendered EV results surface
        
        # Threading for non-blocking EV computation (critical for Raspberry Pi performance)
        self.ev_computation_thread: Optional[threading.Thread] = None
        self.ev_computation_active = False  # Flag to check if thread is running
        self.ev_computation_result_queue: Queue = Queue()  # Thread-safe queue for results
        self.ev_computation_cancel_flag = False  # Signal to cancel current computation
        self.ev_computation_generation = 0  # Monotonic id used to cancel stale workers immediately
        self.ev_progress_percent = 0.0
        self.ev_progress_phase = "Computing EV"
        self.ev_computation_started_at = 0.0
        self.ev_computation_timeout_sec = 180.0
        self.ev_cancel_click_debounce_sec = 0.25
        self.ev_cancel_last_click_at = 0.0
        
        # Paytable viewer state
        self.view_mode = 'GAME'  # 'GAME', 'PAYS', 'HELP', 'EV'
        self.paytable_page = 0  # Current page of paytable
        self.total_paytable_pages = 1  # Will be calculated when showing paytable
        
        # Professional paytable renderer (passing bottom_bar_height to avoid overlap)
        self.professional_paytable = ProfessionalPaytableRenderer(screen, bottom_bar_height=self.bottom_bar_height)
        
        # Educational overlays
        self.paytable_viewer: Optional[PaytableViewer] = None
        self.tutorial: Optional[Tutorial] = None
        self.advanced_features_viewer: Optional[AdvancedFeaturesViewer] = None

        # Sound manager (set by main app)
        self.sound_manager = None
        self.last_base_deal_win_name: Optional[str] = None  # Track to avoid repeated sound plays
        self.badge_sounds_played: set = set()  # Track which hands have had badge sounds played

        self.project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.card_assets_dir = os.path.join(self.project_root, 'assets', 'cards')
        self.coin_assets_dir = os.path.join(self.project_root, 'assets', 'coins')
        self._card_back_original: Optional[pygame.Surface] = None
        self._card_back_scaled_cache: Dict[Tuple[int, int], pygame.Surface] = {}
        self._card_face_cache: Dict[Tuple[str, str, str, int, int], Optional[pygame.Surface]] = {}
        self._coin_image_loader = ImageLoader()  # Use consolidated image loader
        self._ultimate_x_active_badge_original: Optional[pygame.Surface] = None
        self._ultimate_x_inactive_badge_original: Optional[pygame.Surface] = None
        self._ultimate_x_badge_cache: Dict[Tuple[str, int, int], pygame.Surface] = {}
        self._load_card_back_image()
        self._load_ultimate_x_badge_image()

    def _load_card_back_image(self):
        """Load card-back art from disk with graceful fallback."""
        candidates = []
        
        # Check theme directory first
        if hasattr(config, 'ASSET_THEME') and config.ASSET_THEME:
            theme_cards_dir = os.path.join(self.project_root, 'themes', config.ASSET_THEME, 'cards')
            candidates.extend([
                os.path.join(theme_cards_dir, 'back.png'),
                os.path.join(theme_cards_dir, 'card_back.png'),
            ])
        
        # Then check default locations
        candidates.extend([
            os.path.join(self.project_root, 'back.png'),
            os.path.join(self.card_assets_dir, 'back.png'),
            os.path.join(self.card_assets_dir, 'card_back.png'),
        ])

        for path in candidates:
            if not os.path.exists(path):
                continue
            try:
                self._card_back_original = pygame.image.load(path).convert_alpha()
                return
            except pygame.error:
                continue

    def _load_ultimate_x_badge_image(self):
        """Load optional Ultimate X active/inactive badge images with graceful fallback."""
        active_candidates = [
            os.path.join(self.project_root, 'assets', 'buttons', 'ultimate_x_active.png'),
            os.path.join(self.project_root, 'assets', 'buttons', 'ultimate_x_badge.png'),
            os.path.join(self.project_root, 'assets', 'buttons', 'ux_active.png'),
        ]
        inactive_candidates = [
            os.path.join(self.project_root, 'assets', 'buttons', 'ultimate_x_inactive.png'),
            os.path.join(self.project_root, 'assets', 'buttons', 'ux_inactive.png'),
            os.path.join(self.project_root, 'assets', 'buttons', 'ultimate_x_waiting.png'),
        ]

        for path in active_candidates:
            if not os.path.exists(path):
                continue
            try:
                self._ultimate_x_active_badge_original = pygame.image.load(path).convert_alpha()
                break
            except pygame.error:
                continue

        for path in inactive_candidates:
            if not os.path.exists(path):
                continue
            try:
                self._ultimate_x_inactive_badge_original = pygame.image.load(path).convert_alpha()
                break
            except pygame.error:
                continue

    def _get_scaled_ultimate_x_badge(self, is_active: bool, width: int, height: int) -> Optional[pygame.Surface]:
        """Return cached/scaled Ultimate X badge image for current active state if available."""
        if width <= 0 or height <= 0:
            return None

        state_key = 'active' if is_active else 'inactive'
        source = self._ultimate_x_active_badge_original if is_active else self._ultimate_x_inactive_badge_original
        if source is None and is_active:
            # If active art is missing, fallback to inactive art instead of hiding panel entirely.
            source = self._ultimate_x_inactive_badge_original
        if source is None:
            return None

        cache_key = (state_key, width, height)
        cached = self._ultimate_x_badge_cache.get(cache_key)
        if cached is not None:
            return cached

        scaled = pygame.transform.smoothscale(source, (width, height))
        self._ultimate_x_badge_cache[cache_key] = scaled
        return scaled

    def _normalize_variant_tag(self, variant: Optional[str]) -> str:
        if not variant:
            return ''
        safe = []
        for ch in variant.lower():
            safe.append(ch if ch.isalnum() else '_')
        return ''.join(safe).strip('_')

    def _rank_token(self, rank: str) -> str:
        rank_map = {
            'A': 'ace',
            'K': 'king',
            'Q': 'queen',
            'J': 'jack',
            'Joker': 'joker',
        }
        return rank_map.get(rank, rank.lower())

    def _get_face_image_candidates(self, card, variant: Optional[str]) -> List[str]:
        rank_primary = self._rank_token(card.rank)
        rank_raw = card.rank.lower()
        suit = card.suit.lower()
        variant_tag = self._normalize_variant_tag(variant)

        base_names = [
            f'{rank_primary}_{suit}.png',
            f'{rank_raw}_{suit}.png',
            f'{rank_primary}-of-{suit}.png',
            f'{rank_primary}of{suit}.png',
        ]

        candidates: List[str] = []

        # Check theme directories first (highest priority)
        if hasattr(config, 'ASSET_THEME') and config.ASSET_THEME:
            theme_dir = os.path.join(self.project_root, 'themes', config.ASSET_THEME, 'cards')
            
            # Check theme variant folder first
            if variant_tag:
                theme_variant_dir = os.path.join(theme_dir, 'variants', variant_tag)
                for name in base_names:
                    candidates.append(os.path.join(theme_variant_dir, name))
            
            # Check theme deuces wild overrides
            if variant and 'deuces wild' in variant.lower() and card.rank == '2':
                deuces_names = [
                    f'{rank_primary}_{suit}_dw.png',
                    f'{rank_primary}_{suit}_deuces_wild.png',
                    f'{rank_primary}_{suit}_banner.png',
                    f'{rank_primary}_{suit}_deuces_banner.png',
                ]
                if variant_tag:
                    theme_variant_dir = os.path.join(theme_dir, 'variants', variant_tag)
                    for name in deuces_names:
                        candidates.append(os.path.join(theme_variant_dir, name))
                for name in deuces_names:
                    candidates.append(os.path.join(theme_dir, name))
            
            # Check theme base folder
            for name in base_names:
                candidates.append(os.path.join(theme_dir, name))

        # Check default asset folders (fallback)
        if variant_tag:
            variant_dir = os.path.join(self.card_assets_dir, 'variants', variant_tag)
            for name in base_names:
                candidates.append(os.path.join(variant_dir, name))

        if variant and 'deuces wild' in variant.lower() and card.rank == '2':
            deuces_names = [
                f'{rank_primary}_{suit}_dw.png',
                f'{rank_primary}_{suit}_deuces_wild.png',
                f'{rank_primary}_{suit}_banner.png',
                f'{rank_primary}_{suit}_deuces_banner.png',
            ]
            if variant_tag:
                variant_dir = os.path.join(self.card_assets_dir, 'variants', variant_tag)
                for name in deuces_names:
                    candidates.append(os.path.join(variant_dir, name))
            for name in deuces_names:
                candidates.append(os.path.join(self.card_assets_dir, name))

        for name in base_names:
            candidates.append(os.path.join(self.card_assets_dir, name))

        return candidates

    def _get_held_label_space(self) -> int:
        """Return vertical space needed below a card for the HELD label."""
        return self.font_medium.get_height() + 12

    def _get_card_face_image(self, card, width: int, height: int, variant: Optional[str]) -> Optional[pygame.Surface]:
        cache_key = (card.rank, card.suit, variant or '', width, height)
        if cache_key in self._card_face_cache:
            return self._card_face_cache[cache_key]

        # Check cache size to prevent memory bloat on Raspberry Pi
        if len(self._card_face_cache) >= config.MAX_CARD_CACHE_SIZE:
            # Remove oldest entries (approximate LRU)
            keys_to_remove = list(self._card_face_cache.keys())[:config.MAX_CARD_CACHE_SIZE // 4]
            for key in keys_to_remove:
                del self._card_face_cache[key]

        for path in self._get_face_image_candidates(card, variant):
            if not os.path.exists(path):
                continue
            try:
                image = pygame.image.load(path).convert_alpha()
                # Use faster scale on Raspberry Pi for better performance
                if config.CARD_IMAGE_USE_FAST_SCALE:
                    scaled = pygame.transform.scale(image, (width, height))
                else:
                    scaled = pygame.transform.smoothscale(image, (width, height))
                self._card_face_cache[cache_key] = scaled
                return scaled
            except pygame.error:
                continue

        self._card_face_cache[cache_key] = None
        return None

    def _get_coin_image_path(self, denomination_label: str, state: str = '') -> Optional[str]:
        """Return the coin PNG path if it exists."""
        normalized_id = normalize_denom_id(denomination_label)
        state_suffix = f'_{state}' if state else ''
        filename = f'{normalized_id}{state_suffix}.png'
        path = os.path.join(self.coin_assets_dir, filename)
        return path if os.path.exists(path) else None

    def _load_coin_image(self, denomination_label: str, size: int, state: str = '') -> Optional[pygame.Surface]:
        """Load and scale a coin image from disk with caching."""
        normalized_id = normalize_denom_id(denomination_label)
        cache_key = (normalized_id, size, state)

        path = self._get_coin_image_path(denomination_label, state)
        if not path:
            return None

        return self._coin_image_loader.load_and_cache_image(path, size, size, cache_key)

    def _draw_coin_with_image(self, coin_center: Tuple[int, int], denomination_label: str,
                              size: int, selected: bool = False) -> bool:
        """Draw denomination coin PNG when available, else signal fallback."""
        state = 'selected' if selected else ''
        image = self._load_coin_image(denomination_label, size, state)

        if image is None and state:
            image = self._load_coin_image(denomination_label, size, '')

        if image is None:
            return False

        top_left = (coin_center[0] - size // 2, coin_center[1] - size // 2)
        self.screen.blit(image, top_left)
        return True

    def _get_scaled_card_back(self, width: int, height: int) -> Optional[pygame.Surface]:
        if self._card_back_original is None:
            return None

        cache_key = (width, height)
        if cache_key in self._card_back_scaled_cache:
            return self._card_back_scaled_cache[cache_key]

        # Use faster scale on Raspberry Pi for better performance
        if config.CARD_IMAGE_USE_FAST_SCALE:
            scaled = pygame.transform.scale(self._card_back_original, (width, height))
        else:
            scaled = pygame.transform.smoothscale(self._card_back_original, (width, height))
        self._card_back_scaled_cache[cache_key] = scaled
        return scaled

    def _get_layout_constants(self, game) -> Dict[str, int]:
        """Return layout constants tuned by hand-count density."""
        return {
            'header_height': 20,  # Minimal header since nothing renders there
            'bottom_height': 140,  # Increased for fullscreen button sizes
            'show_paytable': True,  # Show paytable for multi-hand modes
        }

    def _get_paytable_order(self, game, available_names: List[str]) -> List[str]:
        """Return deterministic paytable row order for cabinet-like display."""
        variant_orders = {
            'Jacks or Better': [
                'Royal Flush', 'Straight Flush', 'Four of a Kind', 'Full House',
                'Flush', 'Straight', 'Three of a Kind', 'Two Pair', 'Jacks or Better'
            ],
            'Double Bonus': [
                'Royal Flush', 'Straight Flush', 'Four Aces', 'Four 2-4', 'Four 5-K',
                'Full House', 'Flush', 'Straight', 'Three of a Kind', 'Two Pair', 'Jacks or Better'
            ],
            'Double Double Bonus': [
                'Royal Flush', 'Straight Flush', 'Four Aces with 2-4 Kicker',
                'Four 2-4 with A-4 Kicker', 'Four Aces', 'Four 2-4', 'Four 5-K',
                'Full House', 'Flush', 'Straight', 'Three of a Kind', 'Two Pair', 'Jacks or Better'
            ],
            'Full-Pay Deuces Wild': [
                'Natural Royal Flush', 'Four Deuces', 'Wild Royal Flush', 'Five of a Kind',
                'Straight Flush', 'Four of a Kind', 'Full House', 'Flush', 'Straight', 'Three of a Kind'
            ],
            'Super Triple Play - Full-Pay Deuces Wild': [
                'Royal Flush no Deuces', 'Four Deuces', 'Royal Flush w/ Deuces', 'Five of a Kind',
                'Straight Flush', 'Four of a Kind', 'Full House', 'Flush', 'Straight', 'Three of a Kind'
            ],
            'NSUD Deuces Wild': [
                'Natural Royal Flush', 'Four Deuces', 'Wild Royal Flush', 'Five of a Kind',
                'Straight Flush', 'Four of a Kind', 'Full House', 'Flush', 'Straight', 'Three of a Kind'
            ],
        }

        preferred = variant_orders.get(game.variant, [])
        ordered = [name for name in preferred if name in available_names]
        remaining = [name for name in available_names if name not in ordered]
        remaining.sort(key=lambda h: game.paytable.get_payout(h, game.paytable.get_max_bet()), reverse=True)

        return ordered + remaining

    def _get_paytable_rows(self, game) -> List[Tuple[str, List[int]]]:
        """Build paytable rows as (hand_name, [bet1..bet_max payouts])."""
        rows: List[Tuple[str, List[int]]] = []
        available_names = game.paytable.get_sorted_hands()
        max_bet = game.paytable.get_max_bet()
        for hand_name in self._get_paytable_order(game, available_names):
            payouts = [game.paytable.get_payout(hand_name, bet) for bet in range(1, max_bet + 1)]
            if any(payouts):
                rows.append((hand_name, payouts))
        return rows

    def _calculate_side_paytable_width(self, rows: List[Tuple[str, List[int]]]) -> int:
        """Calculate optimal width for side paytable based on content."""
        if not rows:
            return 120  # Minimum width
        
        hand_font = pygame.font.Font(None, 20)
        payout_font = pygame.font.Font(None, 28)
        
        max_width = 0
        max_name_width = 200
        
        # Measure width needed for hand names and payouts
        for hand_name, payouts in rows:
            # Measure wrapped hand-name line widths so long names can wrap naturally.
            wrapped_lines = self._wrap_side_paytable_name(hand_name, hand_font, max_name_width, max_lines=2)
            for line in wrapped_lines:
                hand_text_width = hand_font.size(line)[0]
                max_width = max(max_width, hand_text_width)
            
            # Measure payout values width
            for payout in payouts:
                payout_text_width = payout_font.size(str(payout))[0]
                max_width = max(max_width, payout_text_width)
        
        # Add padding for borders (4px border on each side) and internal margins (16px)
        return max_width + 24

    def _wrap_side_paytable_name(self, hand_name: str, font: pygame.font.Font, max_width: int,
                                 max_lines: int = 2) -> List[str]:
        """Wrap side-paytable hand names into up to two lines by pixel width."""
        words = hand_name.split()
        if not words:
            return [hand_name]

        lines: List[str] = []
        current_line = ""
        idx = 0

        while idx < len(words):
            word = words[idx]
            trial = f"{current_line} {word}".strip()

            if not current_line or font.size(trial)[0] <= max_width:
                current_line = trial
                idx += 1
                continue

            lines.append(current_line)
            current_line = ""

            if len(lines) == max_lines - 1:
                remaining = " ".join(words[idx:])
                if font.size(remaining)[0] <= max_width:
                    lines.append(remaining)
                else:
                    clipped = remaining
                    while clipped and font.size(clipped + "...")[0] > max_width:
                        clipped = clipped[:-1]
                    lines.append((clipped + "...") if clipped else "...")
                return lines

        if current_line and len(lines) < max_lines:
            lines.append(current_line)

        return lines[:max_lines]


    def _render_side_paytable(self, game, rows: List[Tuple[str, List[int]]], x: int, y: int, width: int, height: int, side: str = 'left'):
        """Render professional side paytable with individual standalone cells (name on top, payout below)"""
        if not rows:
            return
        
        # Get current bet (default to 1 if not set or 0)
        max_bet = game.paytable.get_max_bet()
        default_bet = max_bet if getattr(game, 'super_triple_play', False) else 1
        current_bet = max(1, min(max_bet, game.current_bet if game.current_bet > 0 else default_bet))
        bet_idx = current_bet - 1  # Convert to 0-based index
        
        # NO outer border - each cell is standalone like professional arcade cabinets
        
        # Calculate dimensions - larger cells for professional cabinet appearance
        num_rows = len(rows)
        cell_gap = 4  # Gap between individual cells
        fixed_row_height = 55  # Larger cells to match professional arcade cabinets
        
        # Calculate actual space needed vs available space (include gaps)
        total_rows_needed = num_rows
        total_height_needed = (total_rows_needed * fixed_row_height) + ((total_rows_needed - 1) * cell_gap)
        
        # If content fits, use fixed height; otherwise scale down slightly
        if total_height_needed <= height:
            row_height = fixed_row_height
        else:
            row_height = max(24, (height - (num_rows - 1) * cell_gap) // max(1, num_rows))
        
        current_y = y
        
        # Draw each hand as a completely standalone cell
        for idx, (hand_name, payouts) in enumerate(rows):
            # Stop if we've exceeded the visible area
            if current_y + row_height > y + height:
                break
            
            # Split cell vertically: top half for name, bottom half for payout
            name_height = int(row_height * 0.5)
            payout_height = row_height - name_height
            is_super_row = bool(
                hasattr(game.paytable, 'is_super_row')
                and game.paytable.is_super_row(hand_name)
                and side == 'left'
            )
            
            # Hand name cell (top) - blue background with red border, white text
            name_rect = pygame.Rect(x, current_y, width, name_height)
            pygame.draw.rect(self.screen, self.colors.BG_PANEL, name_rect)
            pygame.draw.rect(self.screen, self.colors.TEXT_RED, name_rect, 2)  # Red border like reference image
            
            # Render wrapped hand name to match cabinet side-paytable style.
            hand_font = pygame.font.Font(None, 20)
            name_padding = 6
            line_gap = 1
            max_name_text_width = max(20, width - (name_padding * 2) - 4)
            wrapped_lines = self._wrap_side_paytable_name(hand_name, hand_font, max_name_text_width, max_lines=2)
            rendered_lines = [hand_font.render(line, True, self.colors.TEXT_WHITE) for line in wrapped_lines]

            total_text_height = sum(line.get_height() for line in rendered_lines)
            if len(rendered_lines) > 1:
                total_text_height += line_gap * (len(rendered_lines) - 1)

            text_y = name_rect.centery - (total_text_height // 2)
            for rendered in rendered_lines:
                line_rect = rendered.get_rect(centerx=name_rect.centerx, y=text_y)
                self.screen.blit(rendered, line_rect)
                text_y += rendered.get_height() + line_gap
            
            # Payout cell (bottom) - SUPER rows are blue in the left paytable.
            payout_rect = pygame.Rect(x, current_y + name_height, width, payout_height)
            payout_fill = (40, 170, 255) if is_super_row else self.colors.PAYTABLE_PAYOUT_BG
            payout_text_color = self.colors.TEXT_WHITE if is_super_row else self.colors.TEXT_BLACK
            pygame.draw.rect(self.screen, payout_fill, payout_rect)
            pygame.draw.rect(self.screen, self.colors.TEXT_RED, payout_rect, 2)  # Red border like reference image
            
            # Display payout value for current bet with larger, bold font
            if payouts and bet_idx < len(payouts):
                payout_value = payouts[bet_idx]
                payout_font = pygame.font.Font(None, 28)
                payout_text = payout_font.render(str(payout_value), True, payout_text_color)
                payout_text_rect = payout_text.get_rect(center=payout_rect.center)
                self.screen.blit(payout_text, payout_text_rect)

            if is_super_row:
                badge_h = max(16, name_height - 4)
                super_badge = pygame.Rect(x + width - 56, current_y + 2, 54, badge_h)
                pygame.draw.rect(self.screen, (40, 170, 255), super_badge, border_radius=3)
                pygame.draw.rect(self.screen, (255, 20, 20), super_badge, width=2, border_radius=3)
                super_text = pygame.font.Font(None, 18).render('SUPER', True, self.colors.TEXT_WHITE)
                super_text_rect = super_text.get_rect(center=super_badge.center)
                self.screen.blit(super_text, super_text_rect)
            
            # Move to next cell position (add gap between cells)
            current_y += row_height + cell_gap

    def _render_paytable_panel(self, game, rows: List[Tuple[str, List[int]]], x: int, y: int, width: int, height: int):
        """Render a paytable panel with 1-max bet columns and highlighted current bet."""
        if not rows:
            return

        panel_rect = pygame.Rect(x, y, width, height)
        pygame.draw.rect(self.screen, self.colors.PAYTABLE_BG, panel_rect)
        pygame.draw.rect(self.screen, self.colors.ACCENT_GOLD, panel_rect, width=2)

        header_h = 30
        name_h = 14
        chip_h = 14
        row_h = name_h + chip_h + 8
        name_font = self.font_tiny
        payout_font = pygame.font.Font(None, 14)

        max_bet = game.paytable.get_max_bet()
        default_bet = max_bet if getattr(game, 'super_triple_play', False) else 1
        current_bet = game.current_bet if game.current_bet > 0 else default_bet

        title_text = pygame.font.Font(None, 20).render("PAYTABLE", True, self.colors.TEXT_YELLOW)
        self.screen.blit(title_text, (x + 6, y + 3))

        chip_start_x = x + 6
        max_bet = game.paytable.get_max_bet()
        chip_area_width = width - 12
        chip_width = max(18, chip_area_width // max_bet)

        for idx in range(max_bet):
            chip_x = chip_start_x + idx * chip_width
            chip_rect = pygame.Rect(chip_x, y + 16, chip_width - 2, 11)
            is_selected = (idx + 1) == current_bet
            chip_color = self.colors.PAYTABLE_CHIP_SELECTED if is_selected else self.colors.PAYTABLE_CHIP_NORMAL
            text_color = self.colors.TEXT_BLACK if is_selected else self.colors.TEXT_WHITE
            pygame.draw.rect(self.screen, chip_color, chip_rect)
            pygame.draw.rect(self.screen, (220, 220, 220), chip_rect, width=1)
            chip_text = payout_font.render(str(idx + 1), True, text_color)
            chip_text_rect = chip_text.get_rect(center=chip_rect.center)
            self.screen.blit(chip_text, chip_text_rect)

        max_rows = max(1, (height - header_h - 6) // row_h)
        visible_rows = rows[:max_rows]
        y_offset = y + header_h + 1

        for hand_name, payouts in visible_rows:
            name_rect = pygame.Rect(x + 4, y_offset, width - 8, name_h)
            pygame.draw.rect(self.screen, (30, 70, 130), name_rect)
            pygame.draw.rect(self.screen, self.colors.PAYTABLE_BORDER, name_rect, width=1)

            name_text = name_font.render(hand_name, True, self.colors.TEXT_WHITE)
            self.screen.blit(name_text, (x + 6, y_offset + 1))

            payout_y = y_offset + name_h + 1
            for idx, payout in enumerate(payouts):
                chip_x = chip_start_x + idx * chip_width
                payout_rect = pygame.Rect(chip_x, payout_y, chip_width - 2, chip_h)
                is_selected = (idx + 1) == current_bet
                bg = self.colors.PAYTABLE_CHIP_SELECTED if is_selected else self.colors.PAYTABLE_PAYOUT_BG
                pygame.draw.rect(self.screen, bg, payout_rect)
                pygame.draw.rect(self.screen, self.colors.TEXT_BLACK, payout_rect, width=1)

                payout_text = payout_font.render(str(payout), True, self.colors.TEXT_BLACK)
                payout_text_rect = payout_text.get_rect(center=payout_rect.center)
                self.screen.blit(payout_text, payout_text_rect)

            y_offset += row_h
    
    def render(self, game):
        """Main render function with view mode support"""
        # Reset badge sounds when starting a new round
        from game.poker_game import GameState
        if game.state in [GameState.IDLE, GameState.BETTING, GameState.INITIAL_DEAL]:
            self.badge_sounds_played.clear()
        
        # Clear screen - arcade blue background
        # (Skip clearing for EV view since it handles its own screen management)
        if self.view_mode != 'EV':
            self.screen.fill(self.colors.BG_DARK)
        
        self.special_view_exit_rect = None

        # Render based on current view mode
        if self.view_mode == 'PAYS':
            self._render_paytable_page(game)
            self._render_bottom_buttons(game)  # Render bottom bar for BACK button
            # Set special_view_exit_rect to the PAYS button rect for click detection
            if 'PAYS' in self.button_rects:
                self.special_view_exit_rect = self.button_rects['PAYS']
        elif self.view_mode == 'HELP':
            self._render_help_screen(game)
            self._render_bottom_buttons(game)  # Render bottom bar for BACK button
            # Set special_view_exit_rect to the HELP button rect for click detection
            if 'HELP' in self.button_rects:
                self.special_view_exit_rect = self.button_rects['HELP']
        elif self.view_mode == 'EV':
            self._render_ev_ranking_screen(game)  # Handles its own rendering and display.flip()
            return  # Skip the final flip below since EV handles it
        else:
            # Normal game view
            self._render_game_view(game)
        
        # Render educational overlays (on top of everything) - only in GAME view
        if self.view_mode == 'GAME':
            if self.paytable_viewer:
                self.paytable_viewer.render()
            if self.tutorial:
                self.tutorial.render()
            if self.advanced_features_viewer:
                self.advanced_features_viewer.render()
        
        pygame.display.flip()
    
    def _render_game_view(self, game):
        """Render the normal game playing view"""
        # Check for single hand mode - use dedicated layout
        if game.num_hands == 1:
            self._render_single_hand_view(game)
            return
        
        layout = self._get_layout_constants(game)
        header_height = layout['header_height']
        bottom_height = layout['bottom_height']
        show_paytable = layout['show_paytable']
        
        # Calculate total rows including base hand
        all_hands = [h for h in game.hands if h is not None]
        if len(all_hands) <= 1:
            return  # Only base hand or no hands
        
        grid_hands = all_hands[1:]
        num_grid_hands = len(grid_hands)
        
        # Define grid layout based on number of hands
        if num_grid_hands <= 2:  # 3 hands total (2 above base)
            grid_cols = 1
            grid_rows = 2
        elif num_grid_hands <= 4:  # 5 hands total (4 above base)
            grid_cols = 2
            grid_rows = 2
        else:  # 10 hands total (9 above base)
            grid_cols = 3
            grid_rows = 3
        
        # Total rows = grid rows + 1 for base hand
        total_rows = grid_rows + 1
        
        # Calculate available vertical space for all hands (grid + base)
        total_hands_height = self.height - header_height - bottom_height
        
        # Calculate card dimensions based on total rows
        top_padding = 6
        bottom_padding = 16
        base_hand_top_padding = 35  # Space above base hand for win label
        base_hand_held_space = self._get_held_label_space()  # HELD label + margin below cards
        available_height = max(60, total_hands_height - top_padding - bottom_padding - base_hand_top_padding - base_hand_held_space)
        
        # Inter-row gaps
        row_gap = max(8, 18 - min(total_rows, 10))
        card_height = max(12, (available_height - max(0, total_rows - 1) * row_gap) // max(1, total_rows))
        
        # Now split the vertical space: grid area gets grid_rows, base gets 1 row
        grid_row_height = card_height + row_gap
        middle_height = top_padding + (grid_rows * grid_row_height) - row_gap + bottom_padding
        base_hand_height = card_height + base_hand_top_padding + base_hand_held_space + bottom_padding
        
        # Render header
        self._render_header(game)
        
        # Determine if we should show side paytables
        show_side_paytables = show_paytable
        
        if show_side_paytables:
            # Split paytable: left side gets higher-paying hands, right side gets lower-paying hands
            all_rows = self._get_paytable_rows(game)
            split_point = len(all_rows) // 2 + (len(all_rows) % 2)  # Put extra row on left if odd
            left_rows = all_rows[:split_point]  # Higher-paying (top half)
            right_rows = all_rows[split_point:]  # Lower-paying (bottom half)
            
            # Calculate optimal width for each side paytable based on content
            left_paytable_width = self._calculate_side_paytable_width(left_rows)
            right_paytable_width = self._calculate_side_paytable_width(right_rows)
            
            # Position paytables and calculate game area from inner cell edges
            left_paytable_x = self.section_gap
            right_paytable_x = self.width - right_paytable_width - self.section_gap

            # Side paytable cells use a 2px border; use inner edges as usable bounds
            paytable_inner_border = 2
            center_side_padding = 4  # tighter padding so grid cards can be larger
            left_inner_right = left_paytable_x + left_paytable_width - paytable_inner_border
            right_inner_left = right_paytable_x + paytable_inner_border

            game_area_x = left_inner_right + center_side_padding
            game_area_width = right_inner_left - game_area_x - center_side_padding

            # Fallback safety for narrow screens
            if game_area_width < 200:
                game_area_x = left_paytable_x + left_paytable_width + self.section_gap
                game_area_width = right_paytable_x - game_area_x - self.section_gap
            
            # Render left and right paytables with different rows
            self._render_side_paytable(game, left_rows, left_paytable_x, header_height, left_paytable_width, middle_height, 'left')
            self._render_side_paytable(game, right_rows, right_paytable_x, header_height, right_paytable_width, middle_height, 'right')
        else:
            # Full width for dense layouts
            game_area_x = self.section_gap
            game_area_width = self.width - (self.section_gap * 2)
        
        # Render center game area with calculated card dimensions
        self._render_center_hands(game, game_area_x, header_height, game_area_width, middle_height, card_height)
        
        # Render strategy advisor if enabled and in HOLDING state
        if game.state == GameState.HOLDING and game.strategy_advisor.enabled:
            advice = game.get_strategy_advice()
            if advice:
                self._render_strategy_advisor_panel(game, advice)
        
        # Base hand at bottom with calculated card dimensions
        self._render_base_hand(game, self.section_gap, header_height + middle_height, self.width - (self.section_gap * 2), base_hand_height, card_height)
        
        # Bottom info (credits and winnings)
        self._render_bottom_info(game)
        
        # Bottom buttons
        self._render_bottom_buttons(game)
    
    def _render_single_hand_view(self, game):
        """Render single hand mode with large cards and full-width paytable anchored at top"""
        # Don't render the standard header in single-hand mode - anchor paytable to top
        # Credits/bet info shown in bottom panel
        
        # Define layout for single hand - paytable anchored to top
        paytable_top_margin = 8  # Small margin from top
        bottom_height = 140  # Increased for fullscreen button sizes
        paytable_rows = self._get_paytable_rows(game)
        row_count = max(1, len(paytable_rows))

        # Size paytable larger with more space available
        header_row_height = 45  # Increased from 38 for better readability
        target_row_height = 28  # Increased from 20 for better readability
        desired_paytable_height = header_row_height + (row_count * target_row_height)
        max_paytable_height = max(
            220,
            self.height - paytable_top_margin - bottom_height - (self.section_gap * 2) - 240,
        )
        paytable_height = min(max_paytable_height, max(240, desired_paytable_height))
        paytable_y = paytable_top_margin  # Anchor to top
        
        # Calculate available space between paytable and buttons
        paytable_bottom = paytable_y + paytable_height
        buttons_top = self.height - bottom_height
        available_space = buttons_top - paytable_bottom
        
        # Calculate card dimensions to determine actual hand height
        width = self.width - (self.section_gap * 2)
        card_width = max(90, int(width / 7.5))
        card_height = int(card_width * 1.38)
        card_spacing = 15
        
        # Calculate total height needed for hand (cards + label space + held text)
        hand_label_space = 40  # Space above cards for win label
        held_text_space = self._get_held_label_space()  # Space below cards for HELD text
        total_hand_height = hand_label_space + card_height + held_text_space
        
        # Ensure cards fit in available space
        if total_hand_height > available_space - 20:
            # Need to resize cards to fit
            adjusted_card_height = available_space - hand_label_space - held_text_space - 20
            card_height = max(60, adjusted_card_height)
            card_width = int(card_height / 1.38)
            total_hand_height = hand_label_space + card_height + held_text_space
        
        # Center the hand vertically in available space
        cards_y = paytable_bottom + (available_space - total_hand_height) // 2
        cards_height = total_hand_height
        
        # Render full-width paytable with current bet highlighted
        self._render_single_hand_paytable(
            game,
            self.section_gap,
            paytable_y,
            self.width - (self.section_gap * 2),
            paytable_height,
            paytable_rows,
        )
        
        # Render single hand with much larger cards - now centered
        self._render_single_hand_cards(game, self.section_gap, cards_y, 
                                       self.width - (self.section_gap * 2), cards_height)
        
        # Render strategy advisor if enabled and in HOLDING state
        if game.state == GameState.HOLDING and game.strategy_advisor.enabled:
            advice = game.get_strategy_advice()
            if advice:
                self._render_strategy_advisor_panel(game, advice)
        
        # Bottom info (credits and winnings)
        self._render_bottom_info(game)
        
        # Bottom buttons
        self._render_bottom_buttons(game)
    
    def _render_single_hand_paytable(self, game, x: int, y: int, width: int, height: int,
                                     paytable_rows: Optional[List[Tuple[str, List[int]]]] = None):
        """Render single hand paytable with dynamic bet columns and current bet highlighted in red"""
        if paytable_rows is None:
            paytable_rows = self._get_paytable_rows(game)
        max_bet = game.paytable.get_max_bet()
        default_bet = max_bet if getattr(game, 'super_triple_play', False) else 1
        current_bet = max(1, min(max_bet, game.current_bet if game.current_bet > 0 else default_bet))
        
        # Calculate dimensions - scale to fit all rows
        num_rows = len(paytable_rows)
        available_height = height - 38  # Reserve 38 for header
        row_height = max(12, available_height // max(1, num_rows))
        col_width = width // (max_bet + 1)  # 1 for hand names, remainder for bet amounts
        hand_name_font_size = max(14, min(22, row_height - 2))
        payout_font_size = max(16, min(24, row_height))
        
        # Draw header row with bet amounts (1-max)
        header_y = y
        header_height = 38
        
        # Draw entire header background first
        header_bg_rect = pygame.Rect(x, header_y, width, header_height)
        pygame.draw.rect(self.screen, self.colors.BG_PANEL, header_bg_rect)
        
        # Hand name column header
        hand_header_rect = pygame.Rect(x, header_y, col_width, header_height)
        hand_font = pygame.font.Font(None, 24)
        hand_header_text = hand_font.render("HAND", True, self.colors.TEXT_YELLOW)
        hand_header_rect_text = hand_header_text.get_rect(center=hand_header_rect.center)
        self.screen.blit(hand_header_text, hand_header_rect_text)
        
        # Bet columns (1-max) with current bet highlighted in red
        for bet_idx in range(1, max_bet + 1):
            bet_col_x = x + (bet_idx * col_width)
            bet_rect = pygame.Rect(bet_col_x, header_y, col_width, header_height)
            
            # Highlight current bet column in red/bright red
            if bet_idx == current_bet:
                pygame.draw.rect(self.screen, (220, 50, 50), bet_rect)  # Red for current bet
                text_color = self.colors.TEXT_WHITE
            else:
                pygame.draw.rect(self.screen, self.colors.BG_PANEL, bet_rect)
                text_color = self.colors.TEXT_YELLOW
            
            bet_text = hand_font.render(str(bet_idx), True, text_color)
            bet_text_rect = bet_text.get_rect(center=bet_rect.center)
            self.screen.blit(bet_text, bet_text_rect)
        
        # Draw paytable rows
        row_y = header_y + header_height
        for hand_name, payouts in paytable_rows:
            if row_y + row_height > y + height:
                break
            
            # Hand name cell
            name_rect = pygame.Rect(x, row_y, col_width, row_height)
            pygame.draw.rect(self.screen, self.colors.BG_PANEL, name_rect)
            
            hand_text = pygame.font.Font(None, hand_name_font_size).render(hand_name[:25], True, self.colors.TEXT_WHITE)
            hand_text_rect = hand_text.get_rect(center=name_rect.center)
            self.screen.blit(hand_text, hand_text_rect)
            
            # Payout cells for each bet amount
            for bet_idx in range(1, max_bet + 1):
                payout_col_x = x + (bet_idx * col_width)
                payout_rect = pygame.Rect(payout_col_x, row_y, col_width, row_height)
                
                # Highlight current bet column in red
                if bet_idx == current_bet:
                    pygame.draw.rect(self.screen, (180, 50, 50), payout_rect)  # Red for current bet payout cells
                    text_color = self.colors.TEXT_WHITE
                else:
                    pygame.draw.rect(self.screen, self.colors.PAYTABLE_PAYOUT_BG, payout_rect)
                    text_color = self.colors.TEXT_BLACK
                
                # Payout value
                payout_idx = bet_idx - 1
                if payout_idx < len(payouts):
                    payout_value = payouts[payout_idx]
                    payout_text = pygame.font.Font(None, payout_font_size).render(str(payout_value), True, text_color)
                    payout_text_rect = payout_text.get_rect(center=payout_rect.center)
                    self.screen.blit(payout_text, payout_text_rect)
            
            row_y += row_height
    
    def _render_single_hand_cards(self, game, x: int, y: int, width: int, height: int):
        """Render single hand with much larger cards centered on screen"""
        base_hand = game.hands[0] if game.hands else None
        if not base_hand:
            return
        
        # Slightly larger card sizes for single hand (reduced from 6.5 to 7.5 for better paytable readability)
        card_width = max(90, int(width / 7.5))  # 5 cards + margins
        card_height = int(card_width * 1.38)  # Standard card ratio
        
        # Ensure cards fit vertically - account for label space above and held text below
        hand_label_space = 40
        held_text_space = self._get_held_label_space()
        available_card_height = height - hand_label_space - held_text_space
        if card_height > available_card_height:
            card_height = max(60, available_card_height)
            card_width = int(card_height / 1.38)
        
        card_spacing = 15
        
        # Center cards horizontally
        total_width = 5 * card_width + 4 * card_spacing
        start_x = x + (width - total_width) // 2
        
        # Position cards vertically with label space
        start_y = y + hand_label_space
        
        # Get visible card count for dealing animation
        visible_cards = game.get_visible_card_count()
        
        # Display winning hand name if applicable (unified method)
        self._render_base_hand_win_label(game, base_hand, x + width // 2, y, font_size=32)
        
        self.base_hand_rects = []
        
        # Draw 5 very large cards
        for i in range(5):
            card_x = start_x + i * (card_width + card_spacing)
            card_y = start_y
            
            # Only show card if it's been dealt in animation
            if i < visible_cards and i < len(base_hand.cards):
                card = base_hand.cards[i]
                rect = self._draw_large_card(card, card_x, card_y, card_width, card_height,
                                            base_hand.held[i] if i < len(base_hand.held) else False,
                                            game.variant)
            else:
                # Draw card back if not dealt yet
                rect = pygame.Rect(card_x, card_y, card_width, card_height)
                self._draw_card_back(card_x, card_y, card_width, card_height)
            
            self.base_hand_rects.append(rect)
        
        # Show result badge overlay for base hand
        if visible_cards >= 5:
            base_result = self._get_grid_hand_result_for_overlay(game, 0, base_hand)
            if base_result is not None:
                hand_name, payout, _hand_details = base_result
                # Play win sound when badge first appears
                self._play_badge_win_sound(0, hand_name, payout, game.current_bet)
                # Calculate center based on middle card position (card index 2) for proper centering
                hand_center_x = start_x + 2 * (card_width + card_spacing) + card_width // 2
                self._draw_base_result_badge(hand_center_x, start_y, card_width, card_height, hand_name, payout, game=game, hand_details=_hand_details)
    
    def _render_header(self, game):
        """Render top header - currently unused, kept for future expansion"""
        pass
    
    def _render_denomination_coin(self, game):
        """Render denomination as a prominent coin/chip icon (arcade standard)"""
        # Position in button panel (centered)
        coin_size = 85  # Increased for fullscreen
        coin_x = (self.width - coin_size) // 2
        coin_y = self.height - self.bottom_bar_height + 25
        coin_center = (coin_x + coin_size // 2, coin_y + coin_size // 2)
        
        # Store rect for click detection
        self.coin_rect = pygame.Rect(coin_x, coin_y, coin_size, coin_size)

        denom_str = format_denomination_label(game.denomination)

        # Match main menu behavior: draw coin PNG if available.
        image_drawn = self._draw_coin_with_image(coin_center, denom_str, coin_size, selected=True)

        if not image_drawn:
            # Draw outer circle (gold border)
            pygame.draw.circle(self.screen, self.colors.ACCENT_GOLD, coin_center, coin_size // 2, 0)
            pygame.draw.circle(self.screen, (180, 140, 0), coin_center, coin_size // 2, 3)

            # Draw inner circle (darker)
            pygame.draw.circle(self.screen, (200, 160, 20), coin_center, coin_size // 2 - 6, 0)

            # Draw denomination value (large, centered)
            denom_font = pygame.font.Font(None, 40 if len(denom_str) <= 3 else 34)
            denom_text = denom_font.render(denom_str, True, (0, 0, 0))
            denom_rect = denom_text.get_rect(center=coin_center)
            self.screen.blit(denom_text, denom_rect)
        
        # Draw "TAP TO CHANGE" hint below coin (small text)
        hint_font = pygame.font.Font(None, 18)
        hint_text = hint_font.render("TAP TO CHANGE", True, self.colors.TEXT_WHITE)
        hint_rect = hint_text.get_rect(centerx=coin_center[0], top=coin_y + coin_size + 3)
        self.screen.blit(hint_text, hint_rect)
    
    def _render_left_paytable(self, game, x: int, y: int, width: int, height: int):
        """Render left side paytable - currently unused, kept for PAYS button future expansion."""
        pass
    
    def _render_center_hands(self, game, x: int, y: int, width: int, height: int, card_height: int):
        """Render grid of hands in center area - excludes base hand, centers grid on screen
        
        Args:
            card_height: Pre-calculated card height to match base hand sizing
        """
        from game.poker_game import GameState
        
        # Get valid hands, but exclude hand 0 (the base hand displayed separately)
        all_hands = [h for h in game.hands if h is not None]
        if len(all_hands) <= 1:
            return  # Only base hand, nothing to show here
        
        # Use all hands except the first one (which is the base hand)
        grid_hands = all_hands[1:]
        num_grid_hands = len(grid_hands)
        
        # Define grid layout based on number of hands
        # 3 hands total: show 2 above base (2 rows × 1 col)
        # 5 hands total: show 4 above base (2 rows × 2 cols)
        # 10 hands total: show 9 above base (3 rows × 3 cols)
        
        if num_grid_hands <= 2:  # 3 hands total (2 above base)
            cols = 1
            rows = 2
        elif num_grid_hands <= 4:  # 5 hands total (4 above base)
            cols = 2
            rows = 2
        else:  # 10 hands total (9 above base)
            cols = 3
            rows = 3

        # Use the pre-calculated card_height to ensure uniform sizing with base hand
        top_padding = 6
        bottom_padding = 16
        outer_padding_x = 2
        available_height = max(60, height - top_padding - bottom_padding)

        # Small inter-row gaps keep rows readable while maximizing card size.
        row_gap = max(8, 18 - min(rows, 10))

        # Calculate card_width based on card_height and aspect ratio
        card_width = max(10, int(card_height / 1.38))

        # Reserve a left lane for per-hand multiplier labels in Ultimate X mode.
        label_lane_width = 0
        if getattr(game, 'ultimate_x_enabled', False):
            label_lane_width = self._get_multiplier_label_size(card_height)[0] + 6
        
        if cols > 1:
            overlap_ratio = 0.32
            inter_hand_gap = 8
            card_step_x = max(int(card_width * overlap_ratio), 4)
            hand_width = card_width + (4 * card_step_x)
            slot_width = hand_width + label_lane_width
            hand_spacing_x = slot_width + inter_hand_gap
            
            # Verify it fits, otherwise shrink
            usable_width = max(80, width - (outer_padding_x * 2))
            total_needed_width = (cols * slot_width) + ((cols - 1) * inter_hand_gap)
            if total_needed_width > usable_width:
                # Recalculate with smaller card width
                est_card_width = max(10, int((usable_width - (cols * label_lane_width)) / (cols * (1.0 + (4.0 * overlap_ratio)))))
                card_width = est_card_width
                while card_width > 10:
                    candidate_step = max(int(card_width * overlap_ratio), 4)
                    candidate_hand_width = card_width + (4 * candidate_step)
                    candidate_slot_width = candidate_hand_width + label_lane_width
                    candidate_total_width = (cols * candidate_slot_width) + ((cols - 1) * inter_hand_gap)
                    if candidate_total_width <= usable_width:
                        break
                    card_width -= 1
                card_step_x = max(int(card_width * overlap_ratio), 4)
                hand_width = card_width + (4 * card_step_x)
                slot_width = hand_width + label_lane_width
                hand_spacing_x = slot_width + inter_hand_gap
        else:
            card_gap = 5
            card_step_x = card_width + card_gap
            hand_width = (5 * card_width) + (4 * card_gap)
            slot_width = hand_width + label_lane_width
            hand_spacing_x = slot_width
            
            # Verify it fits, otherwise shrink
            usable_width = max(80, width - (outer_padding_x * 2))
            if slot_width > usable_width:
                card_width = max(18, (usable_width - label_lane_width - (4 * card_gap)) // 5)
                card_step_x = card_width + card_gap
                hand_width = (5 * card_width) + (4 * card_gap)
                slot_width = hand_width + label_lane_width
                hand_spacing_x = slot_width

        hand_slot_width = hand_width + label_lane_width
        total_grid_width = (cols * hand_slot_width) + ((cols - 1) * (hand_spacing_x - hand_slot_width))
        total_grid_height = (rows * card_height) + ((rows - 1) * row_gap)

        # Center in the available middle area.
        grid_start_x = x + max(0, (width - total_grid_width) // 2)
        grid_start_y = y + top_padding + max(0, (available_height - total_grid_height) // 2)
        hand_spacing_y = card_height + row_gap
        
        # Render each hand in the grid
        for grid_idx, hand in enumerate(grid_hands):
            if grid_idx >= cols * rows:  # Don't exceed grid capacity
                break
            
            row = grid_idx // cols
            col = grid_idx % cols
            hand_slot_x = grid_start_x + col * hand_spacing_x
            hand_x = hand_slot_x + label_lane_width
            hand_y = grid_start_y + row * hand_spacing_y
            
            # Check if this hand is beyond playable hands
            actual_hand_idx = grid_idx + 1
            is_playable = actual_hand_idx < game.playable_hands
            
            # Determine if we should show card faces or backs
            # Casino standard: non-base hands show card backs EXCEPT for held positions from base hand
            # This applies during HOLDING and DRAWING states
            show_all_faces = game.state not in [GameState.INITIAL_DEAL, GameState.HOLDING, GameState.DRAWING]
            
            # Calculate how many cards this hand should display during dealing animation
            # Get the actual hand index: grid_idx 0 = hand 1, grid_idx 1 = hand 2, etc.
            visible_cards_count = game.get_visible_card_count(actual_hand_idx)
            
            # Get base hand held status to determine which cards to show face-up
            base_hand = game.hands[0] if game.hands else None
            
            # Draw cards (5 cards in a row, properly spaced)
            card_slot_width = card_step_x
            
            for card_idx in range(5):
                card_x = hand_x + card_idx * card_slot_width
                card_y = hand_y
                
                # Non-playable hands always show card backs - never show actual cards
                if not is_playable:
                    self._draw_card_back(card_x, card_y, card_width, card_height)
                    continue
                
                # During dealing animation, only show cards that have been revealed
                if game.state == GameState.INITIAL_DEAL and game.dealing_cards and card_idx >= visible_cards_count:
                    # Draw empty space for cards not yet dealt
                    empty_rect = pygame.Rect(card_x, card_y, card_width, card_height)
                    pygame.draw.rect(self.screen, self.colors.BG_DARK, empty_rect)
                    pygame.draw.rect(self.screen, (80, 80, 80), empty_rect, width=1)
                    continue
                
                # Casino standard: During HOLDING state, show face-up only for held positions
                # During DRAWING state, show held positions face-up, and non-held positions face-up if dealt
                if game.state == GameState.HOLDING and base_hand:
                    is_base_held = base_hand.held[card_idx] if card_idx < len(base_hand.held) else False
                    if is_base_held and card_idx < len(hand.cards):
                        # Show face-up for held positions
                        card = hand.cards[card_idx]
                        if card is not None:
                            # Never pass is_held=True for grid cards (no HELD label on grid hands)
                            self._draw_grid_card(card, card_x, card_y, card_width, card_height,
                                                False, game.variant)
                        else:
                            self._draw_card_back(card_x, card_y, card_width, card_height)
                    else:
                        # Show card back for non-held positions
                        self._draw_card_back(card_x, card_y, card_width, card_height)
                # During DRAWING animation
                elif game.state == GameState.DRAWING and base_hand:
                    is_base_held = base_hand.held[card_idx] if card_idx < len(base_hand.held) else False
                    if is_base_held:
                        # Held positions always show face-up during draw
                        if card_idx < len(hand.cards):
                            card = hand.cards[card_idx]
                            if card is not None:
                                self._draw_grid_card(card, card_x, card_y, card_width, card_height,
                                                    False, game.variant)
                            else:
                                self._draw_card_back(card_x, card_y, card_width, card_height)
                        else:
                            self._draw_card_back(card_x, card_y, card_width, card_height)
                    else:
                        # Non-held positions: check if replacement card has been dealt yet
                        # Check if this position appears in the dealt positions so far
                        position_dealt = False
                        if game.drawing_cards and hasattr(game, 'dealing_positions'):
                            dealt_positions = game.dealing_positions[:game.current_dealing_step]
                            position_dealt = (actual_hand_idx, card_idx) in dealt_positions
                        
                        if position_dealt and card_idx < len(hand.cards):
                            # Replacement card has been dealt, show it face-up
                            card = hand.cards[card_idx]
                            if card is not None:
                                self._draw_grid_card(card, card_x, card_y, card_width, card_height,
                                                    False, game.variant)
                            else:
                                self._draw_card_back(card_x, card_y, card_width, card_height)
                        else:
                            # Replacement not dealt yet, show card back
                            self._draw_card_back(card_x, card_y, card_width, card_height)
                # Draw actual card after draw phase (show all faces)
                elif show_all_faces and card_idx < len(hand.cards):
                    card = hand.cards[card_idx]
                    if card is not None:  # Ensure card exists before drawing
                        # Never pass is_held=True for grid cards (no HELD label on grid hands)
                        self._draw_grid_card(card, card_x, card_y, card_width, card_height,
                                            False, game.variant)
                    else:
                        # Placeholder if card slot is empty
                        self._draw_card_back(card_x, card_y, card_width, card_height)
                else:
                    # Draw card back if not dealt yet or during initial deal
                    self._draw_card_back(card_x, card_y, card_width, card_height)
            
            # Draw casino-style result badge overlay (red hand name + yellow payout)
            # Only show badges for playable hands
            if is_playable and num_grid_hands <= 10:
                result = self._get_grid_hand_result_for_overlay(game, actual_hand_idx, hand)
                if result is not None:
                    hand_name, payout, hand_details = result
                    # Play win sound when badge first appears
                    self._play_badge_win_sound(actual_hand_idx, hand_name, payout, game.current_bet)
                    # Calculate center based on middle card position (card index 2) for proper centering with overlap
                    hand_center_x = hand_x + 2 * card_slot_width + card_width // 2
                    self._draw_grid_result_badge(
                        hand_center_x,
                        hand_y,
                        card_width,
                        card_height,
                        hand_name,
                        payout,
                        hand_idx=grid_idx,
                        game=game,
                        hand_details=hand_details,
                    )

            # Show persistent NEXT multiplier in Ultimate X mode so players can see carry-over state
            # even when no result badge is visible.
            if is_playable:
                self._draw_next_multiplier_label(game, hand_x, hand_y, actual_hand_idx, card_height, hand=hand)
            
            # Gray out non-playable hands with semi-transparent overlay and "NOT PLAYED" label
            if not is_playable:
                # Create semi-transparent overlay rectangle covering the entire hand
                hand_rect = pygame.Rect(hand_x, hand_y, hand_width, card_height)
                overlay_surface = pygame.Surface((hand_width, card_height))
                overlay_surface.set_alpha(140)  # Semi-transparent
                overlay_surface.fill((100, 100, 100))  # Gray overlay
                self.screen.blit(overlay_surface, (hand_x, hand_y))
                
                # Draw "NOT PLAYED" text on the grayed-out hand
                not_played_font = pygame.font.Font(None, max(12, int(card_height // 3)))
                not_played_text = not_played_font.render("NOT PLAYED", True, (255, 255, 255))
                not_played_rect = not_played_text.get_rect(center=hand_rect.center)
                self.screen.blit(not_played_text, not_played_rect)

    def _is_grid_hand_draw_complete(self, game, hand_idx: int) -> bool:
        """Return True once this hand has received all replacement cards in DRAWING animation."""
        required_positions = [pos for h_idx, pos in game.dealing_positions if h_idx == hand_idx]
        if not required_positions:
            return True

        dealt_positions = {
            pos for h_idx, pos in game.dealing_positions[:game.current_dealing_step]
            if h_idx == hand_idx
        }
        return all(pos in dealt_positions for pos in required_positions)

    def _get_grid_hand_result_for_overlay(self, game, hand_idx: int, hand) -> Optional[Tuple[str, int, Dict[str, Any]]]:
        """Get hand result for grid overlay, including live per-hand evaluation during DRAWING."""
        from game.poker_game import GameState
        from game.hand import HandEvaluator, DeucesWildEvaluator

        if hand is None or len(hand.cards) < 5 or any(card is None for card in hand.cards):
            return None

        # Final evaluated results (normal end state)
        if game.state in [GameState.COUNTING_UP, GameState.SHOWING_RESULTS] and hand.final_hand_name:
            if hand.payout > 0:
                return hand.final_hand_name, hand.payout, getattr(hand, 'final_hand_details', {})
            return None

        # Live per-hand reveal during drawing animation
        if game.state == GameState.DRAWING and game.drawing_cards:
            if not self._is_grid_hand_draw_complete(game, hand_idx):
                return None

            if game.variant in ["Deuces Wild", "Full-Pay Deuces Wild", "NSUD Deuces Wild"]:
                evaluator = DeucesWildEvaluator
            else:
                evaluator = HandEvaluator

            hand_name, hand_details = evaluator.evaluate(hand.cards, variant=game.variant)
            payout = game.paytable.get_payout(hand_name, game.current_bet, hand_details)

            # During live reveal, mirror final Ultimate X math so badge values are
            # correct immediately, not only after full-round evaluation completes.
            if payout > 0 and hasattr(game, 'is_ultimate_x_active') and game.is_ultimate_x_active():
                ux_engine = getattr(game, 'ultimate_x_engine', None)
                if ux_engine and hand_idx < len(ux_engine.current_multipliers):
                    payout *= ux_engine.current_multipliers[hand_idx]

            if payout > 0:
                return hand_name, payout, hand_details

        return None

    def _get_current_base_deal_win_name(self, game, base_hand) -> Optional[str]:
        """Return current winning hand name for base hand during HOLDING, if any."""
        from game.poker_game import GameState
        from game.hand import HandEvaluator, DeucesWildEvaluator

        if game.state != GameState.HOLDING:
            return None

        if base_hand is None or len(base_hand.cards) < 5 or any(card is None for card in base_hand.cards):
            return None

        if game.variant in ["Deuces Wild", "Full-Pay Deuces Wild", "NSUD Deuces Wild"]:
            evaluator = DeucesWildEvaluator
        else:
            evaluator = HandEvaluator

        hand_name, hand_details = evaluator.evaluate(base_hand.cards, variant=game.variant)
        payout = game.paytable.get_payout(hand_name, game.current_bet, hand_details)
        if payout <= 0:
            return None

        return hand_name

    def _render_base_hand_win_label(self, game, base_hand, center_x: int, text_y: int, font_size: int = 32):
        """Unified method to display winning hand name above base hand with sound management.
        
        Args:
            game: The game instance
            base_hand: The base hand to check for wins
            center_x: X coordinate for center of text
            text_y: Y coordinate for top of text
            font_size: Font size for the label (default 32)
        """
        from game.hand import HandEvaluator, DeucesWildEvaluator
        
        current_win_name = self._get_current_base_deal_win_name(game, base_hand)
        if not current_win_name:
            # Reset tracker when no qualifying hand
            self.last_base_deal_win_name = None
            return
        
        # Evaluate hand once (needed for sound selection and color detection)
        if game.variant in ["Deuces Wild", "Full-Pay Deuces Wild", "NSUD Deuces Wild"]:
            evaluator = DeucesWildEvaluator
        else:
            evaluator = HandEvaluator
        hand_name, hand_details = evaluator.evaluate(base_hand.cards, variant=game.variant)

        # Play sound once when we first detect a qualifying hand
        if current_win_name != self.last_base_deal_win_name and self.sound_manager:
            payout = game.paytable.get_payout(hand_name, game.current_bet, hand_details)
            self.sound_manager.play_win(payout, game.current_bet, hand_name)

        self.last_base_deal_win_name = current_win_name

        # Determine label color: blue for SUPER boosted outcomes in Super Triple Play
        is_super_boosted = False
        if getattr(game, 'super_triple_play', False):
            paytable = getattr(game, 'paytable', None)
            if paytable and hasattr(paytable, 'get_outcome_name') and hasattr(paytable, 'is_super_row'):
                outcome_name = paytable.get_outcome_name(hand_name, hand_details or {})
                is_super_boosted = bool(paytable.is_super_row(outcome_name))
        label_color = (40, 170, 255) if is_super_boosted else (255, 255, 255)

        # Render the winning hand name
        label_font = pygame.font.Font(None, font_size)
        suggestion_surface = label_font.render(current_win_name, True, label_color)
        suggestion_rect = suggestion_surface.get_rect(center=(center_x, text_y))
        self.screen.blit(suggestion_surface, suggestion_rect)

    def _play_badge_win_sound(self, hand_idx: int, hand_name: str, payout: int, current_bet: int):
        """Play win sound when a badge first appears for a hand.
        
        Args:
            hand_idx: Index of the hand (used for tracking)
            hand_name: Name of the winning hand
            payout: Payout amount
            current_bet: Current bet amount
        """
        if not self.sound_manager:
            return
        
        # Create a unique key for this hand's badge
        badge_key = f"{hand_idx}_{hand_name}_{payout}"
        
        # Only play if we haven't played for this badge yet
        if badge_key not in self.badge_sounds_played:
            self.badge_sounds_played.add(badge_key)
            # Play appropriate win sound based on payout
            self.sound_manager.play_win(payout, current_bet, hand_name)

    def _draw_grid_result_badge(self, hand_x: int, hand_y: int, hand_width: int, card_height: int,
                                hand_name: str, payout: int, hand_idx: int = 0, game: Optional[Any] = None,
                                hand_details: Optional[Dict[str, Any]] = None):
        """Draw casino-style two-column badge over cards (red name panel + yellow payout panel).
        
        Args:
            hand_x: X coordinate of the visual center of the hand (middle card center)
            hand_y: Y coordinate of the top of the cards
            hand_width: Width of a single card (for sizing calculations)
            card_height: Height of the cards
            hand_name: Name of the winning hand
            payout: Payout amount
            hand_idx: Index of the hand (for Ultimate X multiplier lookup)
            game: Game object (for accessing Ultimate X engine)
        """
        if card_height >= 120:
            badge_height = 40
            name_font = pygame.font.Font(None, 20)
            payout_font = pygame.font.Font(None, 30)
            name_char_limit = 10
            mult_font = pygame.font.Font(None, 28)  # For multiplier display
        elif card_height >= 70:
            badge_height = 34
            name_font = pygame.font.Font(None, 16)
            payout_font = pygame.font.Font(None, 22)
            name_char_limit = 8
            mult_font = pygame.font.Font(None, 20)
        else:
            badge_height = 26
            name_font = pygame.font.Font(None, 13)
            payout_font = pygame.font.Font(None, 18)
            name_char_limit = 6
            mult_font = pygame.font.Font(None, 16)

        # Check if this is Ultimate X game with multipliers
        current_mult = 1
        next_mult = 1
        base_payout = payout  # Actual payout (after multiplier already applied)
        is_ultimate_x_mode = bool(game and getattr(game, 'ultimate_x_enabled', False))
        
        if is_ultimate_x_mode:
            ux_engine = game.ultimate_x_engine
            if ux_engine:
                # Get multipliers for this hand (hand_idx refers to grid index, so actual hand is hand_idx + 1)
                actual_hand_idx = hand_idx + 1
                
                if actual_hand_idx < len(ux_engine.current_multipliers):
                    current_mult = ux_engine.current_multipliers[actual_hand_idx]
                    next_mult = ux_engine.next_multipliers[actual_hand_idx]
                    
                    # Calculate base payout (divide final payout by current multiplier)
                    if current_mult > 0:
                        base_payout = max(0, payout // current_mult)

        # Determine whether this result is a boosted SUPER row.
        is_super_boosted = False
        if game and getattr(game, 'super_triple_play', False):
            paytable = getattr(game, 'paytable', None)
            if paytable and hasattr(paytable, 'get_outcome_name') and hasattr(paytable, 'is_super_row'):
                outcome_name = paytable.get_outcome_name(hand_name, hand_details or {})
                is_super_boosted = bool(paytable.is_super_row(outcome_name))

        # Wrap text into lines based on character limit
        words = hand_name.split()
        lines: List[str] = []
        current_line = ""
        for word in words:
            trial = f"{current_line} {word}".strip()
            if len(trial) <= name_char_limit or not current_line:
                current_line = trial
            else:
                lines.append(current_line)
                current_line = word
            if len(lines) == 2:
                break
        if current_line and len(lines) < 2:
            lines.append(current_line)
        if not lines:
            lines = [hand_name]

        # For Ultimate X, show multiplier calculation in payout line
        if is_ultimate_x_mode:
            payout_display = f"{base_payout} x {current_mult} = {payout}"
        else:
            payout_display = str(max(0, payout))

        name_color = self.colors.TEXT_WHITE
        payout_color = self.colors.TEXT_BLACK

        # Measure text to determine badge width
        rendered_lines = [name_font.render(line, True, name_color) for line in lines]
        max_text_width = max(surf.get_width() for surf in rendered_lines)
        payout_text = payout_font.render(payout_display, True, payout_color)
        ux_single_name_text = name_font.render(hand_name, True, self.colors.TEXT_WHITE)
        
        # Badge width based on text content with padding
        name_panel_width = max_text_width + 20  # padding
        payout_panel_width = payout_text.get_width() + 14  # padding
        # Limit badge width to reasonable size relative to card width
        max_badge_width = hand_width * 3  # Allow badge to span ~3 overlapping cards
        badge_width = max(60, min(max_badge_width, name_panel_width + payout_panel_width))

        # For Ultimate X, prefer a single-line hand name and allow wider badge.
        if is_ultimate_x_mode:
            ux_name_width = ux_single_name_text.get_width() + 20
            ux_math_width = payout_font.render(payout_display, True, self.colors.TEXT_YELLOW).get_width() + 16
            ux_target_width = max(ux_name_width, ux_math_width)
            ux_max_badge_width = int(hand_width * 4.4)
            badge_width = max(86, min(ux_max_badge_width, ux_target_width))

        # Center badge on the hand center X position (middle card)
        badge_x = hand_x - badge_width // 2
        badge_y = hand_y + int(card_height * 0.58)

        # Keep on-screen for dense grids
        if badge_y + badge_height > self.height - self.bottom_bar_height - 4:
            badge_y = self.height - self.bottom_bar_height - badge_height - 4

        if is_ultimate_x_mode:
            # Ultimate X badge style: single rectangle, hand on top, math line on bottom.
            ux_badge_height = max(30, int(badge_height * 1.45))
            ux_badge_rect = pygame.Rect(badge_x, badge_y, badge_width, ux_badge_height)
            pygame.draw.rect(self.screen, (8, 8, 18), ux_badge_rect, border_radius=5)
            pygame.draw.rect(self.screen, (130, 90, 210), ux_badge_rect, width=2, border_radius=5)

            top_text = ux_single_name_text
            bottom_text = payout_font.render(payout_display, True, self.colors.TEXT_YELLOW)

            top_rect = top_text.get_rect(centerx=ux_badge_rect.centerx, y=ux_badge_rect.y + 4)
            bottom_rect = bottom_text.get_rect(centerx=ux_badge_rect.centerx, bottom=ux_badge_rect.bottom - 4)
            self.screen.blit(top_text, top_rect)
            self.screen.blit(bottom_text, bottom_rect)
            return

        badge_rect = pygame.Rect(badge_x, badge_y, badge_width, badge_height)
        left_width = int(badge_width * 0.68)
        left_rect = pygame.Rect(badge_x, badge_y, left_width, badge_height)
        right_rect = pygame.Rect(badge_x + left_width, badge_y, badge_width - left_width, badge_height)

        # Super Triple Play boosted rows use blue badge styling to match side paytables.
        if is_super_boosted:
            left_bg = (25, 90, 200)
            right_bg = (40, 170, 255)
            border_color = (255, 20, 20)
            name_color = self.colors.TEXT_WHITE
            payout_color = self.colors.TEXT_WHITE
        else:
            left_bg = (220, 25, 25)
            right_bg = (250, 210, 45)
            border_color = (25, 90, 200)
            name_color = self.colors.TEXT_WHITE
            payout_color = self.colors.TEXT_BLACK

        # Re-render text with final style colors for this badge theme.
        rendered_lines = [name_font.render(line, True, name_color) for line in lines]
        payout_text = payout_font.render(payout_display, True, payout_color)

        pygame.draw.rect(self.screen, left_bg, left_rect, border_radius=4)
        pygame.draw.rect(self.screen, right_bg, right_rect, border_radius=4)

        # Outer + divider lines for authentic cabinet badge feel
        pygame.draw.rect(self.screen, border_color, badge_rect, width=2, border_radius=4)
        pygame.draw.line(self.screen, border_color,
                         (right_rect.left, badge_y + 2),
                         (right_rect.left, badge_y + badge_height - 2), 2)

        # Draw hand-name lines centered in left panel
        if len(rendered_lines) == 1:
            name_rect = rendered_lines[0].get_rect(center=left_rect.center)
            self.screen.blit(rendered_lines[0], name_rect)
        else:
            line_gap = max(2, badge_height // 10)
            total_text_height = sum(surf.get_height() for surf in rendered_lines) + line_gap
            y_cursor = left_rect.centery - total_text_height // 2
            for rendered in rendered_lines:
                line_rect = rendered.get_rect(centerx=left_rect.centerx, y=y_cursor)
                self.screen.blit(rendered, line_rect)
                y_cursor += rendered.get_height() + line_gap

        payout_rect = payout_text.get_rect(center=right_rect.center)
        self.screen.blit(payout_text, payout_rect)
        
        # Draw Ultimate X multiplier indicators if enabled
        if current_mult > 1:
            # Current multiplier: lower left corner
            curr_mult_text = mult_font.render(f"{current_mult}X", True, self.colors.TEXT_YELLOW)
            curr_mult_rect = curr_mult_text.get_rect(left=badge_x + 4, bottom=badge_y - 2)
            pygame.draw.rect(self.screen, (30, 30, 80), pygame.Rect(curr_mult_rect.x - 2, curr_mult_rect.y - 2, curr_mult_rect.width + 4, curr_mult_rect.height + 4), border_radius=2)
            self.screen.blit(curr_mult_text, curr_mult_rect)
            
            # Next multiplier: upper left corner
            if next_mult != current_mult:
                next_text = mult_font.render(f"NEXT {next_mult}X", True, self.colors.TEXT_YELLOW if next_mult > 1 else (150, 150, 150))
                next_rect = next_text.get_rect(left=badge_x + 4, top=badge_y - curr_mult_rect.height - 8)
                pygame.draw.rect(self.screen, (30, 30, 80), pygame.Rect(next_rect.x - 2, next_rect.y - 2, next_rect.width + 4, next_rect.height + 4), border_radius=2)
                self.screen.blit(next_text, next_rect)

    def _get_multiplier_label_size(self, card_height: int) -> Tuple[int, int]:
        """Return width/height needed for text-only current/next multiplier labels."""
        small_font = pygame.font.Font(None, max(10, card_height // 8))
        next_value_font = pygame.font.Font(None, max(14, int(card_height * 0.35)))
        current_value_font = pygame.font.Font(None, max(18, int(card_height * 0.44)))

        next_label = small_font.render("NEXT", True, self.colors.TEXT_YELLOW)
        hand_label = small_font.render("HAND", True, self.colors.TEXT_YELLOW)
        next_value = next_value_font.render("12X", True, self.colors.TEXT_YELLOW)
        current_value = current_value_font.render("12X", True, self.colors.TEXT_YELLOW)

        prefix_width = max(next_label.get_width(), hand_label.get_width())
        top_width = prefix_width + 3 + next_value.get_width()
        lane_width = max(top_width, current_value.get_width()) + 4

        top_height = max(next_label.get_height() + hand_label.get_height() - 3, next_value.get_height())
        lane_height = top_height + current_value.get_height() + 5
        return lane_width, lane_height

    def _get_live_next_multiplier_for_hand(self, game, hand_idx: int, hand) -> int:
        """Return NEXT multiplier for display, with live per-hand preview during DRAWING."""
        ux_engine = getattr(game, 'ultimate_x_engine', None)
        if ux_engine is None:
            return 1

        default_next = ux_engine.next_multipliers[hand_idx] if hand_idx < len(ux_engine.next_multipliers) else 1

        # Live reveal behavior: as each hand finishes drawing, immediately show what NEXT will be.
        from game.poker_game import GameState
        from game.hand import HandEvaluator, DeucesWildEvaluator

        if game.state != GameState.DRAWING or not game.drawing_cards:
            return default_next
        if hand_idx >= getattr(game, 'playable_hands', 0):
            return default_next
        if not hasattr(game, 'is_ultimate_x_active') or not game.is_ultimate_x_active():
            return default_next
        if hand is None:
            if hand_idx < len(game.hands):
                hand = game.hands[hand_idx]
            else:
                return default_next
        if len(hand.cards) < 5 or any(card is None for card in hand.cards):
            return default_next
        if not self._is_grid_hand_draw_complete(game, hand_idx):
            return default_next

        if game.variant in ["Deuces Wild", "Full-Pay Deuces Wild", "NSUD Deuces Wild"]:
            evaluator = DeucesWildEvaluator
        else:
            evaluator = HandEvaluator

        hand_name, hand_details = evaluator.evaluate(hand.cards, variant=game.variant)
        payout = game.paytable.get_payout(hand_name, game.current_bet, hand_details)
        if payout <= 0:
            return 1

        table = ux_engine.multiplier_table if hasattr(ux_engine, 'multiplier_table') else {}
        return table.get(hand_name, 1)

    def _draw_next_multiplier_label(self, game, hand_x: int, hand_y: int, hand_idx: int, card_height: int, hand=None):
        """Draw text-only current/next multipliers near a hand in Ultimate X mode."""
        if not getattr(game, 'ultimate_x_enabled', False):
            return

        ux_engine = getattr(game, 'ultimate_x_engine', None)
        if ux_engine is None or hand_idx >= len(ux_engine.next_multipliers):
            return

        current_mult = ux_engine.current_multipliers[hand_idx] if hand_idx < len(ux_engine.current_multipliers) else 1
        next_mult = self._get_live_next_multiplier_for_hand(game, hand_idx, hand)
        is_active_now = game.is_ultimate_x_active() if hasattr(game, 'is_ultimate_x_active') else False

        # Match real Ultimate X behavior: do not display 1X labels.
        show_current = current_mult > 1
        show_next = next_mult > 1
        if not show_current and not show_next:
            return

        small_font = pygame.font.Font(None, max(10, card_height // 8))
        next_value_font = pygame.font.Font(None, max(14, int(card_height * 0.35)))
        current_value_font = pygame.font.Font(None, max(18, int(card_height * 0.44)))

        active_color = self.colors.TEXT_YELLOW
        inactive_color = (185, 185, 185)
        current_color = active_color if is_active_now else inactive_color
        next_color = active_color if is_active_now else inactive_color

        next_word = small_font.render("NEXT", True, active_color) if show_next else None
        hand_word = small_font.render("HAND", True, active_color) if show_next else None
        next_value = next_value_font.render(f"{next_mult}X", True, next_color) if show_next else None
        current_value = current_value_font.render(f"{current_mult}X", True, current_color) if show_current else None

        lane_y = max(2, hand_y + 2)

        top_width = 0
        top_height = 0
        prefix_width = 0
        if show_next and next_word is not None and hand_word is not None and next_value is not None:
            prefix_width = max(next_word.get_width(), hand_word.get_width())
            top_width = prefix_width + 3 + next_value.get_width()
            top_height = max(next_word.get_height() + hand_word.get_height() - 3, next_value.get_height())

        current_width = current_value.get_width() if current_value is not None else 0
        content_width = max(top_width, current_width)
        lane_x = max(2, hand_x - content_width - 4)

        if show_next and next_word is not None and hand_word is not None and next_value is not None:
            next_word_y = lane_y
            hand_word_y = next_word_y + next_word.get_height() - 3
            self.screen.blit(next_word, (lane_x, next_word_y))
            self.screen.blit(hand_word, (lane_x, hand_word_y))

            next_value_y = lane_y + max(0, (top_height - next_value.get_height()) // 2)
            self.screen.blit(next_value, (lane_x + prefix_width + 3, next_value_y))

        if show_current and current_value is not None:
            if show_next:
                current_y = lane_y + top_height + 1
            else:
                # If only current multiplier is visible, place near lower-left of hand.
                current_y = hand_y + card_height - current_value.get_height() - 2
            max_current_y = hand_y + card_height - current_value.get_height() - 2
            current_y = min(current_y, max_current_y)
            self.screen.blit(current_value, (lane_x, max(lane_y, current_y)))

    def _render_ultimate_x_status_panel(self, game, panel_x: int, panel_y: int, panel_width: int, panel_height: int):
        """Render Ultimate X status panel with optional image template space."""
        if not getattr(game, 'ultimate_x_enabled', False):
            return

        panel_width = max(72, panel_width)
        panel_height = max(72, panel_height)
        panel_rect = pygame.Rect(panel_x, panel_y, panel_width, panel_height)

        is_active_now = game.is_ultimate_x_active() if hasattr(game, 'is_ultimate_x_active') else False
        badge_image = self._get_scaled_ultimate_x_badge(is_active_now, panel_width, panel_height)
        if badge_image is not None:
            self.screen.blit(badge_image, panel_rect)
            return

        pygame.draw.rect(self.screen, (18, 28, 90), panel_rect, border_radius=10)
        pygame.draw.rect(self.screen, (255, 215, 0), panel_rect, width=3, border_radius=10)

        title_font = pygame.font.Font(None, max(20, panel_height // 5))
        state_font = pygame.font.Font(None, max(24, panel_height // 4))
        hint_font = pygame.font.Font(None, max(16, panel_height // 7))

        title = title_font.render("ULTIMATE X", True, self.colors.TEXT_YELLOW)
        self.screen.blit(title, title.get_rect(centerx=panel_rect.centerx, top=panel_rect.y + max(6, panel_height // 12)))

        state_label = "ACTIVE" if is_active_now else "MAX BET"
        state_color = self.colors.WIN_GREEN if is_active_now else self.colors.TEXT_ORANGE
        state = state_font.render(state_label, True, state_color)
        self.screen.blit(state, state.get_rect(centerx=panel_rect.centerx, top=panel_rect.y + max(24, panel_height // 3)))

        hint_label = "Multipliers live" if is_active_now else "to activate"
        hint = hint_font.render(hint_label, True, self.colors.TEXT_WHITE)
        self.screen.blit(hint, hint.get_rect(centerx=panel_rect.centerx, top=panel_rect.y + max(42, int(panel_height * 0.64))))

        # Template marker so designers can swap in provided art file later.
        frame_height = max(12, panel_height // 10)
        frame_rect = pygame.Rect(panel_rect.x + 8, panel_rect.y + panel_rect.height - frame_height - 8, panel_rect.width - 16, frame_height)
        pygame.draw.rect(self.screen, (40, 60, 120), frame_rect, border_radius=3)
        pygame.draw.rect(self.screen, (180, 180, 220), frame_rect, width=1, border_radius=3)
        tag = hint_font.render("BADGE SLOT", True, (180, 180, 220))
        self.screen.blit(tag, tag.get_rect(center=frame_rect.center))


    def _draw_base_result_badge(self, hand_x: int, hand_y: int, hand_width: int, card_height: int,
                                hand_name: str, payout: int, game: Optional[Any] = None,
                                hand_details: Optional[Dict[str, Any]] = None):
        """Draw larger casino-style badge over base hand cards.
        
        Args:
            hand_x: X coordinate of the visual center of the hand (middle card center)
            hand_y: Y coordinate of the top of the cards
            hand_width: Width of a single card (for sizing calculations)
            card_height: Height of the cards
            hand_name: Name of the winning hand
            payout: Payout amount
        """
        # Badge width proportional to card size
        badge_width = min(260, max(185, int(hand_width * 2.5)))
        badge_height = 50 if card_height >= 130 else 42
        name_font = pygame.font.Font(None, 24 if card_height >= 130 else 20)
        payout_font = pygame.font.Font(None, 36 if card_height >= 130 else 28)

        current_mult = 1
        base_payout = payout
        is_ultimate_x_mode = bool(game and getattr(game, 'ultimate_x_enabled', False))
        if is_ultimate_x_mode and game and getattr(game, 'ultimate_x_engine', None):
            ux_engine = game.ultimate_x_engine
            if ux_engine and len(ux_engine.current_multipliers) > 0:
                current_mult = ux_engine.current_multipliers[0]
                if current_mult > 0:
                    base_payout = max(0, payout // current_mult)
        
        # Character limit for base badge line wrapping (larger space than grid badges)
        name_char_limit = 18

        # Center badge on the hand center X position (middle card)
        badge_x = hand_x - badge_width // 2
        badge_y = hand_y + int(card_height * 0.5)

        max_y = self.height - self.bottom_bar_height - badge_height - 4
        badge_y = min(badge_y, max_y)

        # Use word-wrapping algorithm to fit full hand names.
        words = hand_name.split()
        lines: List[str] = []
        current_line = ""
        for word in words:
            trial = f"{current_line} {word}".strip()
            if len(trial) <= name_char_limit or not current_line:
                current_line = trial
            else:
                lines.append(current_line)
                current_line = word
            if len(lines) == 2:
                break
        if current_line and len(lines) < 2:
            lines.append(current_line)
        if not lines:
            lines = [hand_name]

        if is_ultimate_x_mode:
            ux_badge_height = max(44, int(badge_height * 1.35))
            ux_badge_rect = pygame.Rect(badge_x, badge_y, badge_width, ux_badge_height)
            pygame.draw.rect(self.screen, (8, 8, 18), ux_badge_rect, border_radius=6)
            pygame.draw.rect(self.screen, (130, 90, 210), ux_badge_rect, width=3, border_radius=6)

            top_text = name_font.render(lines[0], True, self.colors.TEXT_WHITE)
            bottom_line = f"{base_payout} x {current_mult} = {payout}"
            bottom_text = payout_font.render(bottom_line, True, self.colors.TEXT_YELLOW)

            top_rect = top_text.get_rect(centerx=ux_badge_rect.centerx, y=ux_badge_rect.y + 4)
            bottom_rect = bottom_text.get_rect(centerx=ux_badge_rect.centerx, bottom=ux_badge_rect.bottom - 4)
            self.screen.blit(top_text, top_rect)
            self.screen.blit(bottom_text, bottom_rect)
            return

        # Determine SUPER boosted styling
        is_super_boosted = False
        if getattr(game, 'super_triple_play', False):
            paytable = getattr(game, 'paytable', None)
            if paytable and hasattr(paytable, 'get_outcome_name') and hasattr(paytable, 'is_super_row'):
                outcome_name = paytable.get_outcome_name(hand_name, hand_details or {})
                is_super_boosted = bool(paytable.is_super_row(outcome_name))

        if is_super_boosted:
            left_bg = (25, 90, 200)
            right_bg = (40, 170, 255)
            border_color = (255, 20, 20)
            payout_color = self.colors.TEXT_WHITE
        else:
            left_bg = (220, 25, 25)
            right_bg = (250, 210, 45)
            border_color = (25, 90, 200)
            payout_color = self.colors.TEXT_BLACK

        badge_rect = pygame.Rect(badge_x, badge_y, badge_width, badge_height)
        left_width = int(badge_width * 0.68)
        left_rect = pygame.Rect(badge_x, badge_y, left_width, badge_height)
        right_rect = pygame.Rect(badge_x + left_width, badge_y, badge_width - left_width, badge_height)

        pygame.draw.rect(self.screen, left_bg, left_rect, border_radius=5)
        pygame.draw.rect(self.screen, right_bg, right_rect, border_radius=5)
        pygame.draw.rect(self.screen, border_color, badge_rect, width=2, border_radius=5)
        pygame.draw.line(self.screen, border_color,
                         (right_rect.left, badge_y + 2),
                         (right_rect.left, badge_y + badge_height - 2), 2)

        # Draw hand-name lines centered in left panel
        if len(lines) == 1:
            name_surface = name_font.render(lines[0], True, self.colors.TEXT_WHITE)
            name_rect = name_surface.get_rect(center=left_rect.center)
            self.screen.blit(name_surface, name_rect)
        else:
            line_gap = max(2, badge_height // 10)
            total_text_height = 0
            rendered_lines = []
            for line in lines[:2]:
                rendered = name_font.render(line, True, self.colors.TEXT_WHITE)
                rendered_lines.append(rendered)
                total_text_height += rendered.get_height()
            total_text_height += line_gap
            y_cursor = left_rect.centery - total_text_height // 2
            for rendered in rendered_lines:
                line_rect = rendered.get_rect(centerx=left_rect.centerx, y=y_cursor)
                self.screen.blit(rendered, line_rect)
                y_cursor += rendered.get_height() + line_gap

        payout_surface = payout_font.render(str(max(0, payout)), True, payout_color)
        payout_rect = payout_surface.get_rect(center=right_rect.center)
        self.screen.blit(payout_surface, payout_rect)
    
    def _draw_grid_card(self, card, x: int, y: int, width: int, height: int, is_held: bool,
                       variant: Optional[str] = None):
        """Draw a grid card with adaptive font sizing - NO HELD indicator for grid cards (casino standard)"""
        rect = pygame.Rect(x, y, width, height)

        custom_face = self._get_card_face_image(card, width, height, variant)
        if custom_face is not None:
            self.screen.blit(custom_face, rect)

            # Grid cards never show held border or label (casino standard)
            border_color = self.colors.CARD_BORDER
            border_width = 1
            pygame.draw.rect(self.screen, border_color, rect, width=border_width, border_radius=2)
            return
        
        # Card background - grid cards never show held background (casino standard)
        bg_color = self.colors.CARD_BG
        pygame.draw.rect(self.screen, bg_color, rect, border_radius=2)
        
        # Border - grid cards never show held border (casino standard)
        border_color = self.colors.CARD_BORDER
        border_width = 1
        pygame.draw.rect(self.screen, border_color, rect, width=border_width, border_radius=2)
        
        # Choose font size based on card size
        if width >= 70:
            rank_font = self.font_medium
            suit_font = self.font_large
        elif width >= 22:
            rank_font = self.font_small
            suit_font = self.font_medium
        else:
            rank_font = self.font_tiny
            suit_font = self.font_tiny
        
        # Rank (top of card)
        rank_text = rank_font.render(card.rank, True, card.color)
        rank_rect = rank_text.get_rect(centerx=x + width // 2, centery=y + height // 3)
        self.screen.blit(rank_text, rank_rect)
        
        # Suit symbol (bottom of card)
        suit_text = suit_font.render(card.symbol, True, card.color)
        suit_rect = suit_text.get_rect(centerx=x + width // 2, centery=y + height * 2 // 3)
        self.screen.blit(suit_text, suit_rect)
        
        # NO HELD label for grid cards - only base hand shows HELD labels (casino standard)
    
    def _render_right_paytable(self, game, x: int, y: int, width: int, height: int):
        """Render right side paytable - currently unused, kept for PAYS button future expansion."""
        pass
    
    def _draw_card_back(self, x: int, y: int, width: int, height: int):
        """Draw the back of a card (deck design)"""
        rect = pygame.Rect(x, y, width, height)

        back_image = self._get_scaled_card_back(width, height)
        if back_image is not None:
            self.screen.blit(back_image, rect)
            pygame.draw.rect(self.screen, self.colors.CARD_BORDER, rect, width=1, border_radius=2)
            return
        
        # Card back background - dark blue with pattern
        pygame.draw.rect(self.screen, (20, 40, 120), rect, border_radius=2)
        
        # Border
        pygame.draw.rect(self.screen, self.colors.CARD_BORDER, rect, width=1, border_radius=2)
        
        # Draw a simple pattern on the back
        pattern_color = (50, 80, 180)
        
        # Horizontal lines pattern
        line_spacing = height // 4
        for i in range(1, 4):
            line_y = y + i * line_spacing
            pygame.draw.line(self.screen, pattern_color, (x + 2, line_y), (x + width - 2, line_y), width=1)
        
        # Vertical lines pattern
        col_spacing = width // 4
        for i in range(1, 4):
            line_x = x + i * col_spacing
            pygame.draw.line(self.screen, pattern_color, (line_x, y + 2), (line_x, y + height - 2), width=1)
    
    def _render_base_hand(self, game, x: int, y: int, width: int, height: int, card_height: int):
        """Render the large base hand in center-bottom area
        
        Args:
            card_height: Pre-calculated card height to match grid hand sizing
        """

        # Get first hand (the main playable hand)
        base_hand = game.hands[0] if game.hands else None
        if not base_hand:
            return
        
        # Get visible card count for dealing animation
        visible_cards = game.get_visible_card_count()
        
        # Use calculated card dimensions to match grid hands
        card_width = max(10, int(card_height / 1.38))
        card_spacing = 10

        # Reserve horizontal space for the Ultimate X badge next to the base hand.
        status_gap = 12
        reserve_status_width = 0
        reserve_status_height = 0
        if getattr(game, 'ultimate_x_enabled', False):
            reserve_status_height = max(80, min(150, int(card_height * 1.05)))
            reserve_status_width = int(reserve_status_height * 0.85)
        
        # Center horizontally, position in available area with explicit top/bottom text space
        held_text_space = self._get_held_label_space()
        total_width = 5 * card_width + 4 * card_spacing
        layout_width = total_width + (reserve_status_width + status_gap if reserve_status_width > 0 else 0)
        start_x = x + max(0, (width - layout_width) // 2)
        start_y = y + 35  # Space for win label above cards

        # Ensure card plus HELD label fits in the provided base-hand region.
        max_card_height = max(12, height - 35 - held_text_space)
        if card_height > max_card_height:
            card_height = max_card_height
            card_width = max(10, int(card_height / 1.38))
            total_width = 5 * card_width + 4 * card_spacing
            layout_width = total_width + (reserve_status_width + status_gap if reserve_status_width > 0 else 0)
            start_x = x + max(0, (width - layout_width) // 2)

        # Display winning hand name if applicable (unified method)
        # Position above base hand with sufficient clearance from grid
        text_y = start_y - 15
        self._render_base_hand_win_label(game, base_hand, x + width // 2, text_y, font_size=24)
        
        self.base_hand_rects = []
        
        # Draw 5 large cards (respecting animation state)
        for i in range(5):
            card_x = start_x + i * (card_width + card_spacing)
            card_y = start_y
            
            # Only show card if it's been dealt in animation
            if i < visible_cards and i < len(base_hand.cards):
                card = base_hand.cards[i]
                rect = self._draw_large_card(card, card_x, card_y, card_width, card_height,
                                            base_hand.held[i] if i < len(base_hand.held) else False,
                                            game.variant)
            else:
                # Draw card back if not dealt yet
                rect = pygame.Rect(card_x, card_y, card_width, card_height)
                self._draw_card_back(card_x, card_y, card_width, card_height)
            
            self.base_hand_rects.append(rect)
        
        # Show casino-style result badge overlay for base hand
        if visible_cards >= 5:
            base_result = self._get_grid_hand_result_for_overlay(game, 0, base_hand)
            if base_result is not None:
                hand_name, payout, _hand_details = base_result
                # Play win sound when badge first appears
                self._play_badge_win_sound(0, hand_name, payout, game.current_bet)
                # Calculate center based on middle card position (card index 2) for proper centering
                hand_center_x = start_x + 2 * (card_width + card_spacing) + card_width // 2
                self._draw_base_result_badge(hand_center_x, start_y, card_width, card_height, hand_name, payout, game=game, hand_details=_hand_details)

        # Persistent base-hand NOW/NEXT multiplier indicator for Ultimate X mode.
        self._draw_next_multiplier_label(game, start_x, start_y, 0, card_height, hand=base_hand)

        # Ultimate X badge anchored next to the last base card on the right side.
        if getattr(game, 'ultimate_x_enabled', False):
            last_card_right = start_x + (4 * (card_width + card_spacing)) + card_width
            desired_panel_h = max(80, min(150, int(card_height * 1.05)))
            max_panel_h = max(72, self.height - self.bottom_bar_height - start_y - 8)
            panel_h = min(desired_panel_h, max_panel_h)
            panel_w = int(panel_h * 0.85)

            panel_x = last_card_right + status_gap
            panel_y = start_y + max(0, (card_height - panel_h) // 2)

            # Clamp badge near the base hand without covering bottom UI.
            if panel_x + panel_w > self.width - 6:
                panel_w = max(72, self.width - panel_x - 6)
            if panel_w < 72:
                panel_w = 72
                panel_x = max(6, self.width - panel_w - 6)
            panel_y = min(panel_y, self.height - self.bottom_bar_height - panel_h - 6)

            self._render_ultimate_x_status_panel(game, panel_x, panel_y, panel_w, panel_h)
    
    def _draw_large_card(self, card, x: int, y: int, width: int, height: int, is_held: bool,
                        variant: Optional[str] = None) -> pygame.Rect:
        """Draw a large card for the base hand with adaptive sizing"""
        card_rect = pygame.Rect(x, y, width, height)

        custom_face = self._get_card_face_image(card, width, height, variant)
        if custom_face is not None:
            self.screen.blit(custom_face, card_rect)

            border_color = self.colors.CARD_HELD_BORDER if is_held else self.colors.CARD_BORDER
            border_width = 3 if is_held else 2
            pygame.draw.rect(self.screen, border_color, card_rect, width=border_width, border_radius=6)

            if is_held:
                held_text = self.font_medium.render("HELD", True, self.colors.TEXT_WHITE)
                held_rect = held_text.get_rect(centerx=x + width // 2, top=y + height + 8)
                self.screen.blit(held_text, held_rect)
            return card_rect
        
        # Card background
        bg_color = self.colors.CARD_HELD_BG if is_held else self.colors.CARD_BG
        pygame.draw.rect(self.screen, bg_color, card_rect, border_radius=6)
        
        # Border
        border_color = self.colors.CARD_HELD_BORDER if is_held else self.colors.CARD_BORDER
        border_width = 3 if is_held else 2
        pygame.draw.rect(self.screen, border_color, card_rect, width=border_width, border_radius=6)
        
        # Choose font size based on card size
        if width >= 100:
            rank_font = self.font_title
            suit_font = self.font_title
        else:
            rank_font = self.font_medium
            suit_font = self.font_large
        
        # Rank (top of card)
        rank_text = rank_font.render(card.rank, True, card.color)
        rank_rect = rank_text.get_rect(centerx=x + width // 2, top=y + 10)
        self.screen.blit(rank_text, rank_rect)
        
        # Suit symbol (bottom of card)
        suit_text = suit_font.render(card.symbol, True, card.color)
        suit_rect = suit_text.get_rect(centerx=x + width // 2, bottom=y + height - 10)
        self.screen.blit(suit_text, suit_rect)
        
        # HELD label if held
        if is_held:
            held_text = self.font_medium.render("HELD", True, self.colors.TEXT_WHITE)
            held_rect = held_text.get_rect(centerx=x + width // 2, top=y + height + 8)
            self.screen.blit(held_text, held_rect)
        
        return card_rect
    
    def _render_bottom_info(self, game):
        """Render credits (lower right) and winnings (lower left) - casino standard layout with arcade styling"""
        from game.poker_game import GameState
        
        # Position above the buttons
        info_y = self.height - self.bottom_bar_height - 90  # Adjusted for larger bottom bar
        side_padding = 24
        
        # WINNER PAID (lower left) - shows when there's a win (larger, more prominent)
        # During COUNTING_UP/SHOWING_RESULTS, use animated display_win value
        if game.state in [GameState.SHOWING_RESULTS, GameState.COUNTING_UP]:
            total_win = sum(h.payout for h in game.hands)
            if total_win > 0:
                # Use animated display_win during count-up, otherwise show total
                display_win = game.displayed_win if game.state == GameState.COUNTING_UP else total_win
                win_dollars = display_win * game.denomination
                
                # Toggle between credits and dollar display
                if self.show_credits_as_dollars:
                    winner_value_text = f"${win_dollars:.2f}"
                else:
                    winner_value_text = f"{display_win}"
                
                # Use shared rendering method
                render_credits_win_display(self.screen, "WIN", winner_value_text, side_padding, info_y, right_align=False)
        
        # CREDITS (lower right) - always visible
        # During COUNTING_UP, use animated displayed_credits, otherwise use actual credits
        display_credits = game.displayed_credits if game.state == GameState.COUNTING_UP else game.credits
        dollar_amount = display_credits * game.denomination
        
        # Toggle between credits and dollar display
        if self.show_credits_as_dollars:
            credit_value_text = f"${dollar_amount:.2f}"
        else:
            credit_value_text = f"{display_credits}"
        
        # Use shared rendering method with right alignment
        self.credits_rect = render_credits_win_display(self.screen, "CREDITS", credit_value_text, 
                                                       self.width - side_padding, info_y, right_align=True)

    def _create_cash_style_text_surface(self, text: str, font: pygame.font.Font) -> pygame.Surface:
        """Create outlined cash-display text that matches arcade value styling.
        
        Note: This method now delegates to the shared text_styles module.
        Kept for backward compatibility with any external callers.
        """
        return create_cash_style_text_surface(text, font)

    def _render_cash_style_text(self, text: str, font: pygame.font.Font, x: int, y: int) -> pygame.Rect:
        """Render cash-style outlined text and return its on-screen rect.
        
        Note: This method now delegates to the shared text_styles module.
        Kept for backward compatibility with any external callers.
        """
        return render_cash_style_text(self.screen, text, font, x, y)

    def _render_strategy_advisor_panel(self, game, advice):
        """Render strategy recommendation panel during HOLDING state"""
        from game.poker_game import GameState
        
        # Panel dimensions
        panel_width = 320
        panel_height = 100
        panel_x = (self.width - panel_width) // 2
        panel_y = 30  # Near top of screen, below header
        
        # Draw panel background with border
        panel_rect = pygame.Rect(panel_x, panel_y, panel_width, panel_height)
        pygame.draw.rect(self.screen, self.colors.PAYTABLE_BG, panel_rect)
        pygame.draw.rect(self.screen, self.colors.ACCENT_GOLD, panel_rect, 3)
        
        # Title
        if advice.is_optimal:
            title_color = self.colors.WIN_GREEN
            title_text = "OPTIMAL HOLD"
        else:
            title_color = self.colors.TEXT_YELLOW
            title_text = "RECOMMENDED HOLD"
        
        title = self.font_small.render(title_text, True, title_color)
        title_rect = title.get_rect(topleft=(panel_x + 10, panel_y + 8))
        self.screen.blit(title, title_rect)
        
        # Recommended hold indices
        if advice.recommended_hold:
            hold_str = " ".join(str(i+1) for i in sorted(advice.recommended_hold))
            hold_text = self.font_large.render(f"HOLD: [{hold_str}]", True, self.colors.TEXT_WHITE)
        else:
            hold_text = self.font_large.render("HOLD: NONE", True, self.colors.TEXT_WHITE)
        
        hold_rect = hold_text.get_rect(topleft=(panel_x + 10, panel_y + 32))
        self.screen.blit(hold_text, hold_rect)
        
        # Explanation - truncate if too long
        explanation = advice.reason[:50] + "..." if len(advice.reason) > 50 else advice.reason
        reason_text = self.font_tiny.render(explanation, True, self.colors.TEXT_YELLOW)
        reason_rect = reason_text.get_rect(topleft=(panel_x + 10, panel_y + 65))
        self.screen.blit(reason_text, reason_rect)
    
    def _render_bottom_buttons(self, game):
        """Render action buttons at bottom - arcade cabinet style with 3D beveled effect"""
        from game.poker_game import GameState
        
        # Background bar - darker panel for buttons
        bar_rect = pygame.Rect(0, self.height - self.bottom_bar_height, self.width, self.bottom_bar_height)
        pygame.draw.rect(self.screen, (20, 20, 60), bar_rect)  # Darker background
        
        # Top border line
        pygame.draw.line(self.screen, (255, 215, 0), (0, self.height - self.bottom_bar_height), 
                        (self.width, self.height - self.bottom_bar_height), width=4)
        
        # Denomination coin (center of button panel - arcade standard)
        self._render_denomination_coin(game)
        
        # Button positioning - arcade style (split left and right of denomination coin)
        button_y = self.height - 90  # Increased vertical position for larger buttons
        button_width = 145  # Increased for fullscreen
        button_height = 60  # Increased for fullscreen
        button_gap = 10  # Slightly larger gap
        
        # Deal label changes based on state
        deal_label = 'DRAW' if game.state == GameState.HOLDING else 'DEAL'
        
        # Buttons change to BACK when in their respective views
        pays_label = 'BACK' if self.view_mode == 'PAYS' else 'PAYS'
        help_label = 'BACK' if self.view_mode == 'HELP' else 'HELP'
        ev_label = 'BACK' if self.view_mode == 'EV' else 'EV'
        
        # Button definitions - split into left and right groups
        left_buttons = [
            {'label': pays_label, 'key': 'PAYS'},
            {'label': help_label, 'key': 'HELP'},
            {'label': ev_label, 'key': 'EV'},
            {'label': 'MORE\nGAMES', 'key': 'MORE GAMES'},
        ]
        
        right_buttons = [
            {'label': 'SPEED', 'key': 'SPEED', 'special': 'speed'},
            {'label': deal_label, 'key': 'DEAL DRAW'},
            {'label': 'BET\nONE', 'key': 'BET ONE'},
            {'label': 'BET\nMAX', 'key': 'BET MAX'},
        ]
        
        self.button_rects = {}
        self.disabled_button_keys = set()
        
        # Calculate positions
        coin_width = 120  # Approximate coin + spacing (increased for larger coin)
        center_x = self.width // 2
        
        # Left buttons - position to the left of the coin
        num_left = len(left_buttons)
        left_buttons_width = num_left * button_width + (num_left - 1) * button_gap
        left_start_x = center_x - coin_width // 2 - button_gap * 2 - left_buttons_width
        
        # Right buttons - position to the right of the coin
        right_start_x = center_x + coin_width // 2 + button_gap * 2
        
        # Render left buttons
        for idx, button in enumerate(left_buttons):
            button_label = button['label']
            button_key = button['key']
            button_x = left_start_x + idx * (button_width + button_gap)
            button['disabled'] = self._is_bottom_button_disabled(game, button_key)
            self._render_single_button(button_x, button_y, button_width, button_height, button_label, button_key, button)
        
        # Render right buttons
        for idx, button in enumerate(right_buttons):
            button_label = button['label']
            button_key = button['key']
            button_x = right_start_x + idx * (button_width + button_gap)
            button['disabled'] = self._is_bottom_button_disabled(game, button_key)
            self._render_single_button(button_x, button_y, button_width, button_height, button_label, button_key, button)
        
        # Render game name and bet info in lower left corner (small white text)
        variant_text = self.font_medium.render(game.variant.upper(), True, self.colors.TEXT_WHITE)
        variant_x = 20
        variant_y = self.height - 24
        self.screen.blit(variant_text, (variant_x, variant_y))
        
        # Bet info to the right of game name
        if game.current_bet > 0:
            bet_display = game.get_bet_cost_per_hand() * game.num_hands
            bet_text = self.font_medium.render(
                f"BET {bet_display}", True, self.colors.TEXT_WHITE
            )
            bet_x = variant_x + variant_text.get_width() + 24
            self.screen.blit(bet_text, (bet_x, variant_y))
    
    def _render_single_button(self, button_x, button_y, button_width, button_height, button_label, button_key, button):
        """Render a single button with 3D effect"""
        button_rect = pygame.Rect(button_x, button_y, button_width, button_height)
        self.button_rects[button_key] = button_rect
        
        # Draw 3D beveled button effect (arcade style)
        # Main button surface - bright yellow
        pygame.draw.rect(self.screen, (255, 215, 0), button_rect, border_radius=4)
        
        # Top/left highlight (lighter yellow) - 3D effect
        highlight_rect = pygame.Rect(button_x + 2, button_y + 2, button_width - 4, 3)
        pygame.draw.rect(self.screen, (255, 255, 200), highlight_rect)
        
        # Bottom/right shadow (darker) - 3D effect
        shadow_rect = pygame.Rect(button_x + 2, button_y + button_height - 5, button_width - 4, 3)
        pygame.draw.rect(self.screen, (200, 160, 0), shadow_rect)
        
        # Border - dark/black
        pygame.draw.rect(self.screen, (0, 0, 0), button_rect, width=2, border_radius=4)
        
        # Check if button is disabled for current game state
        is_disabled = button.get('disabled', False)
        if is_disabled:
            self.disabled_button_keys.add(button_key)
            # Draw disabled overlay in gray
            gray_surface = pygame.Surface((button_width, button_height))
            gray_surface.set_alpha(180)
            gray_surface.fill((80, 80, 80))  # Gray overlay
            self.screen.blit(gray_surface, (button_x, button_y))
            # Darken text color
            text_color = (100, 100, 100)  # Dark gray text
        else:
            text_color = (0, 0, 0)  # Normal black text
        
        # Special handling for SPEED button with red arrows
        if button.get('special') == 'speed':
            self._render_speed_button(button_rect, button_label)
        # Draw button text - bold and larger
        elif '\n' in button_label:
            lines = button_label.split('\n')
            # For multi-line buttons, position better
            if len(lines) == 2:
                # Two lines
                line_font = self.font_button_bold
                text1 = line_font.render(lines[0], True, text_color)
                text2 = line_font.render(lines[1], True, text_color)
                
                rect1 = text1.get_rect(centerx=button_rect.centerx, top=button_y + 10)
                rect2 = text2.get_rect(centerx=button_rect.centerx, top=button_y + 34)
                
                self.screen.blit(text1, rect1)
                self.screen.blit(text2, rect2)
        else:
            # Single line - center in button
            text_font = self.font_button_bold
            text_surface = text_font.render(button_label, True, text_color)
            text_rect = text_surface.get_rect(center=button_rect.center)
            self.screen.blit(text_surface, text_rect)

    def _is_bottom_button_disabled(self, game, button_key: str) -> bool:
        """Return whether a bottom button should be disabled for current game state."""
        state = game.state
        max_bet = game.paytable.get_max_bet()

        if button_key == 'BET ONE':
            if bool(getattr(game, 'ultimate_x_enabled', False)) or bool(getattr(game, 'super_triple_play', False)):
                return True

            if state == GameState.IDLE:
                return not game.can_bet(1)

            if state == GameState.BETTING:
                next_bet = game.current_bet + 1 if game.current_bet < max_bet else 1
                return not game.can_bet(next_bet)

            if state == GameState.SHOWING_RESULTS:
                return game.current_bet <= 0 or not game.can_bet(game.current_bet)

            return True

        if button_key == 'BET MAX':
            if state not in {GameState.IDLE, GameState.BETTING, GameState.SHOWING_RESULTS}:
                return True

            cost_per_hand = game.get_bet_cost_per_hand(max_bet)
            if cost_per_hand <= 0:
                return True

            playable_hands = min(game.num_hands, game.credits // cost_per_hand)
            if playable_hands < 1:
                return True

            # Ultimate X requires full hand count at max bet.
            if game.ultimate_x_enabled and playable_hands < game.num_hands:
                return True

            return False

        if button_key == 'DEAL DRAW':
            if state in {GameState.BETTING, GameState.HOLDING}:
                return False

            if state == GameState.SHOWING_RESULTS:
                return game.current_bet <= 0 or not game.can_bet(game.current_bet)

            return True

        if button_key == 'EV':
            return game.state not in {GameState.INITIAL_DEAL, GameState.HOLDING}

        if button_key == 'MORE GAMES':
            # While viewing overlays (PAYS/HELP/EV), force return via BACK first.
            if self.view_mode != 'GAME':
                return True
            return game.state in {
                GameState.INITIAL_DEAL,
                GameState.HOLDING,
                GameState.DRAWING,
                GameState.EVALUATING,
                GameState.COUNTING_UP,
            }

        return False

    def _render_speed_button(self, button_rect: pygame.Rect, button_label: str):
        """Render SPEED button with red arrows below text"""
        # Render "SPEED" text at top
        text_font = self.font_button_bold
        text_surface = text_font.render(button_label, True, (0, 0, 0))
        text_rect = text_surface.get_rect(centerx=button_rect.centerx, top=button_rect.top + 8)
        self.screen.blit(text_surface, text_rect)
        
        # Draw red arrows based on speed_idx
        # Red arrow color
        arrow_color = (255, 20, 20)  # Bright red
        
        # Number of arrows to draw (1, 2, or 3 based on speed_idx)
        # speed_idx: 0=slow(1), 1=normal(2), 2=fast(3)
        num_arrows = min(self.speed_idx + 1, 3)
        
        # Arrow positions - spread them horizontally
        arrow_y = button_rect.top + 36  # Adjusted for larger button
        arrow_width = 9  # Slightly larger arrows
        arrow_height = 12  # Slightly larger arrows
        
        # Calculate starting position to center arrows horizontally
        total_arrow_width = (num_arrows * arrow_width) + ((num_arrows - 1) * 4)
        arrows_start_x = button_rect.centerx - (total_arrow_width // 2)
        
        # Draw each arrow (using right-pointing triangles)
        for i in range(num_arrows):
            arrow_x = arrows_start_x + i * (arrow_width + 4)
            # Draw right-pointing triangle/arrow
            arrow_points = [
                (arrow_x, arrow_y),                    # Left point
                (arrow_x, arrow_y + arrow_height),     # Bottom left
                (arrow_x + arrow_width, arrow_y + arrow_height // 2)  # Right point
            ]
            pygame.draw.polygon(self.screen, arrow_color, arrow_points)
    

    def get_clicked_card(self, pos: Tuple, hand_index: int = 0) -> Optional[int]:
        """Check if a base hand card was clicked and return card index"""
        for i, rect in enumerate(self.base_hand_rects):
            if rect.collidepoint(pos):
                return i
        return None
    
    # Click detection methods are provided by ClickHandlerMixin
    
    def is_return_to_menu_clicked(self, pos: Tuple, game_state) -> bool:
        """Check if a button was clicked that returns to menu (handled via input manager)"""
        return False
    
    # ============================================================================
    # PAYTABLE VIEWING SYSTEM
    # ============================================================================
    
    def _render_paytable_page(self, game):
        """
        Render professional casino-style paytable on single page.
        Includes Ultimate X multiplier table with scrollbar if applicable.
        """
        # Get all paytable rows
        all_rows = self._get_paytable_rows(game)
        
        # Get RTP if available
        rtp = None
        if hasattr(game, 'paytable') and hasattr(game.paytable, 'rtp'):
            rtp = game.paytable.rtp
        
        # Get Ultimate X multipliers if available
        ultimate_x_multipliers = None
        if getattr(game, 'ultimate_x_enabled', False):
            ultimate_x_multipliers = self._get_ultimate_x_multiplier_items(game)
        
        # Use professional renderer with Ultimate X support
        self.professional_paytable.render_poker_paytable(
            game_name="VIDEO POKER",
            variant=getattr(game, 'variant', 'Unknown').upper(),
            hands=all_rows,
            rtp=rtp,
            game_obj=game,
            ultimate_x_multipliers=ultimate_x_multipliers
        )

    def _get_ultimate_x_multiplier_items(self, game) -> List[Tuple[str, int]]:
        """Return sorted Ultimate X multiplier entries for the active game, if any."""
        if not getattr(game, 'ultimate_x_enabled', False):
            return []

        engine = getattr(game, 'ultimate_x_engine', None)
        if engine is None:
            return []

        table = getattr(engine, 'multiplier_table', None)
        if not table:
            return []

        hand_names = list(table.keys())
        ordered_names = self._get_paytable_order(game, hand_names)
        for hand_name in hand_names:
            if hand_name not in ordered_names:
                ordered_names.append(hand_name)

        return [(name, int(table[name])) for name in ordered_names if name in table]

    def _render_ultimate_x_multiplier_panel(self, game, x: int, y: int, width: int,
                                            items: List[Tuple[str, int]]) -> int:
        """Render the Ultimate X next-hand multiplier table on the PAYS screen."""
        if not items:
            return 0

        panel_title_font = pygame.font.Font(None, 26)
        row_font = pygame.font.Font(None, 20)
        line_height = row_font.get_height() + 4
        num_cols = 2
        rows_per_col = max(1, math.ceil(len(items) / num_cols))

        title_h = panel_title_font.get_height() + 8
        panel_height = title_h + (rows_per_col * line_height) + 14
        panel_rect = pygame.Rect(x, y, width, panel_height)

        pygame.draw.rect(self.screen, (16, 32, 80), panel_rect, border_radius=8)
        pygame.draw.rect(self.screen, self.colors.ACCENT_GOLD, panel_rect, width=2, border_radius=8)

        play_count = getattr(game, 'num_hands', 1)
        title_text = panel_title_font.render(
            f"ULTIMATE X NEXT-HAND MULTIPLIERS ({play_count} HANDS)",
            True,
            self.colors.TEXT_YELLOW,
        )
        self.screen.blit(title_text, (x + 10, y + 6))

        col_width = (width - 24) // num_cols
        text_y0 = y + title_h + 4

        for idx, (hand_name, multiplier) in enumerate(items):
            col = idx // rows_per_col
            row = idx % rows_per_col
            if col >= num_cols:
                break

            text_x = x + 12 + (col * col_width)
            text_y = text_y0 + (row * line_height)
            max_name_width = max(40, col_width - 64)
            clipped_name = self._wrap_side_paytable_name(hand_name, row_font, max_name_width, max_lines=1)[0]
            row_text = row_font.render(f"{clipped_name}: {multiplier}X", True, self.colors.TEXT_WHITE)
            self.screen.blit(row_text, (text_x, text_y))

        return panel_height
    
    def _render_help_screen(self, game):
        """Render comprehensive professional casino-style help screen with game-specific content"""
        from display.help_content import CasinoHelpContent, HelpSection
        
        # Get variant-specific help content
        help_provider = CasinoHelpContent()
        content = help_provider.get_help_content(game)
        variant = getattr(game, 'variant', None)
        
        # Header with game variant
        title_y = 20
        title_font = pygame.font.Font(None, 56)
        game_name = getattr(game, 'variant', 'VIDEO POKER')
        title_text = title_font.render(f"HELP: {game_name.upper()}", True, self.colors.TEXT_YELLOW)
        title_rect = title_text.get_rect(centerx=self.width // 2, top=title_y)
        self.screen.blit(title_text, title_rect)
        
        # Define content area
        content_top = 90
        content_left = 40
        content_width = self.width - 80
        content_height = self.height - content_top - self.bottom_bar_height - 20
        
        # Initialize scrolling state if not exists
        if not hasattr(self, 'help_scroll_offset'):
            self.help_scroll_offset = 0
        
        # Section rendering
        current_y = content_top
        line_height = 28
        section_gap = 35
        
        # Fonts
        section_title_font = pygame.font.Font(None, 36)
        content_font = pygame.font.Font(None, 24)
        header_font = pygame.font.Font(None, 28)
        
        # Track total content height for scrolling
        total_content_height = 0
        
        # Render sections in order
        section_order = [
            HelpSection.OVERVIEW,
            HelpSection.OBJECTIVE,
            HelpSection.GAMEPLAY,
            HelpSection.HAND_RANKINGS,
            HelpSection.BETTING,
            HelpSection.CONTROLS,
            HelpSection.STRATEGY_TIPS,
            HelpSection.SPECIAL_FEATURES,
        ]
        
        for section in section_order:
            if section not in content:
                continue
            
            section_content = content[section]
            if not section_content:
                continue
            
            # Section title
            section_name = section.value.replace('_', ' ').title()
            title_surface = section_title_font.render(section_name.upper(), True, self.colors.ACCENT_GOLD)
            
            # Check if section is visible
            section_top = current_y - self.help_scroll_offset
            if section_top < self.height - self.bottom_bar_height:
                if section_top + title_surface.get_height() > content_top:
                    self.screen.blit(title_surface, (content_left, max(content_top, section_top)))
            
            current_y += title_surface.get_height() + 10
            
            # Render section content
            for item in section_content:
                # Handle different content types
                if isinstance(item, str):
                    # Regular text line
                    if item == "":
                        # Blank line for spacing
                        current_y += line_height // 2
                    else:
                        # Render text line
                        text_y = current_y - self.help_scroll_offset
                        if content_top <= text_y < self.height - self.bottom_bar_height:
                            # Determine color based on content
                            if item.startswith('•') or item.startswith('-'):
                                text_color = self.colors.WIN_GREEN
                            elif item.startswith('  '):
                                text_color = (200, 200, 200)
                            else:
                                text_color = self.colors.TEXT_WHITE
                            
                            text_surface = content_font.render(item, True, text_color)
                            self.screen.blit(text_surface, (content_left, text_y))
                        
                        current_y += line_height
                
                elif isinstance(item, tuple):
                    # Hand ranking entry. Support both 2-tuple
                    # (name, example) and 3-tuple (name, example, payout).
                    hand_name = item[0] if len(item) > 0 else ""
                    example_cards = item[1] if len(item) > 1 else ""
                    payout_text = item[2] if len(item) > 2 else ""
                    
                    text_y = current_y - self.help_scroll_offset
                    if content_top <= text_y < self.height - self.bottom_bar_height:
                        # Render hand name
                        hand_surface = header_font.render(hand_name, True, self.colors.TEXT_YELLOW)
                        self.screen.blit(hand_surface, (content_left + 10, text_y))

                        # Render real card art for hand examples.
                        cards_x = content_left + 250
                        cards_y = text_y - 9
                        cards_max_width = max(120, self.width - cards_x - 170)
                        card_block_height = self._render_help_example_cards(
                            str(example_cards), cards_x, cards_y, cards_max_width, variant
                        )

                        # Render payout text when available (newer help content format)
                        if payout_text:
                            payout_font = pygame.font.Font(None, 22)
                            payout_surface = payout_font.render(str(payout_text), True, self.colors.ACCENT_GOLD)
                            payout_rect = payout_surface.get_rect(right=self.width - 90, centery=text_y + 11)
                            self.screen.blit(payout_surface, payout_rect)
                    else:
                        card_block_height = 0
                    
                    current_y += max(line_height + 5, card_block_height + 8)
            
            # Add gap between sections
            current_y += section_gap
        
        # Store total content height for scroll bounds
        total_content_height = current_y - content_top
        max_scroll = max(0, total_content_height - content_height + 50)
        self.help_scroll_offset = max(0, min(self.help_scroll_offset, max_scroll))
        
        # Render scroll indicator if content is scrollable
        if max_scroll > 0:
            scroll_indicator_x = self.width - 60
            scroll_indicator_y = content_top + 20
            scroll_indicator_height = content_height - 40
            
            # Scroll bar background
            scroll_bg_rect = pygame.Rect(scroll_indicator_x, scroll_indicator_y, 8, scroll_indicator_height)
            pygame.draw.rect(self.screen, (50, 50, 80), scroll_bg_rect, border_radius=4)
            
            # Scroll bar position
            if max_scroll > 0:
                scroll_ratio = self.help_scroll_offset / max_scroll
                bar_height = max(30, scroll_indicator_height * (content_height / total_content_height))
                bar_y = scroll_indicator_y + int((scroll_indicator_height - bar_height) * scroll_ratio)
                bar_rect = pygame.Rect(scroll_indicator_x, bar_y, 8, bar_height)
                pygame.draw.rect(self.screen, self.colors.ACCENT_GOLD, bar_rect, border_radius=4)
            
            # Scroll hints
            hint_font = pygame.font.Font(None, 20)
            scroll_hint = hint_font.render("USE ARROW KEYS TO SCROLL", True, (150, 150, 150))
            hint_rect = scroll_hint.get_rect(centerx=self.width // 2, bottom=self.height - self.bottom_bar_height - 5)
            self.screen.blit(scroll_hint, hint_rect)
        
        # "Press HELP or BACK to return" instruction
        footer_font = pygame.font.Font(None, 24)
        footer_text = footer_font.render("Press HELP or BACK to return to game", True, self.colors.TEXT_YELLOW)
        footer_rect = footer_text.get_rect(centerx=self.width // 2, top=15)
        # Draw subtle background for visibility
        bg_rect = pygame.Rect(footer_rect.left - 10, footer_rect.top - 5, footer_rect.width + 20, footer_rect.height + 10)
        pygame.draw.rect(self.screen, (20, 40, 80), bg_rect, border_radius=5)
        self.screen.blit(footer_text, footer_rect)

    def _parse_help_example_cards(self, example_text: str) -> Tuple[List[Card], int]:
        """Parse a help example string into explicit cards plus unknown placeholders."""
        suit_map = {
            '\u2665': 'Hearts',
            '\u2666': 'Diamonds',
            '\u2663': 'Clubs',
            '\u2660': 'Spades',
        }
        card_pattern = re.compile(r'(10|[2-9JQKA])([\u2660\u2665\u2666\u2663])')
        cards: List[Card] = []

        for rank, suit_symbol in card_pattern.findall(example_text or ''):
            suit = suit_map.get(suit_symbol)
            if not suit:
                continue
            try:
                cards.append(Card(rank, suit))
            except ValueError:
                continue

        lower = (example_text or '').lower()
        if '+ any two' in lower:
            unknown_slots = 2
        elif '+ any' in lower:
            unknown_slots = 1
        else:
            unknown_slots = max(0, 5 - len(cards))

        total_slots = min(5, len(cards) + unknown_slots)
        unknown_slots = max(0, total_slots - len(cards))
        return cards[:5], unknown_slots

    def _render_help_example_cards(self, example_text: str, x: int, y: int, max_width: int,
                                   variant: Optional[str]) -> int:
        """Render card-image examples on the help screen; returns rendered block height."""
        cards, unknown_slots = self._parse_help_example_cards(example_text)
        total_slots = min(5, len(cards) + unknown_slots)
        if total_slots <= 0:
            return 0

        card_width = 42
        card_height = int(card_width * 1.38)
        spacing = 6

        total_width = (total_slots * card_width) + ((total_slots - 1) * spacing)
        if total_width > max_width and total_slots > 0:
            card_width = max(28, (max_width - ((total_slots - 1) * spacing)) // total_slots)
            card_height = int(card_width * 1.38)

        for idx in range(total_slots):
            card_x = x + idx * (card_width + spacing)

            if idx < len(cards):
                card = cards[idx]
                card_rect = pygame.Rect(card_x, y, card_width, card_height)
                card_image = self._get_card_face_image(card, card_width, card_height, variant)
                if card_image is not None:
                    self.screen.blit(card_image, card_rect)
                    pygame.draw.rect(self.screen, self.colors.CARD_BORDER, card_rect, width=1, border_radius=2)
                else:
                    # Fallback to card back if face art is unavailable.
                    self._draw_card_back(card_x, y, card_width, card_height)
            else:
                # Unknown cards (e.g. "+ any") are represented as card backs.
                self._draw_card_back(card_x, y, card_width, card_height)

        return card_height
    
    def scroll_help_screen(self, direction: int):
        """Scroll help screen content up or down
        
        Args:
            direction: Positive to scroll down, negative to scroll up
        """
        if not hasattr(self, 'help_scroll_offset'):
            self.help_scroll_offset = 0
        
        scroll_speed = 30
        self.help_scroll_offset += direction * scroll_speed
        self.help_scroll_offset = max(0, self.help_scroll_offset)
    
    def _render_loading_spinner(self, message: str = "Computing optimal play..."):
        """
        Render a loading spinner animation with message
        
        Args:
            message: Text to display above the spinner
        """
        # Center of screen
        center_x = self.width // 2
        center_y = self.height // 2

        phase = self.ev_progress_phase or message
        percent = max(0.0, min(self.ev_progress_percent, 100.0))

        # Status text
        msg_font = pygame.font.Font(None, 44)
        msg_text = msg_font.render(phase, True, self.colors.TEXT_YELLOW)
        msg_rect = msg_text.get_rect(center=(center_x, center_y - 90))
        self.screen.blit(msg_text, msg_rect)

        # Bar frame
        bar_width = min(700, self.width - 120)
        bar_height = 38
        bar_x = center_x - (bar_width // 2)
        bar_y = center_y - 10
        outer_rect = pygame.Rect(bar_x, bar_y, bar_width, bar_height)
        pygame.draw.rect(self.screen, self.colors.TEXT_WHITE, outer_rect, width=2, border_radius=8)

        # Bar fill
        fill_width = int((percent / 100.0) * (bar_width - 4))
        if fill_width > 0:
            fill_rect = pygame.Rect(bar_x + 2, bar_y + 2, fill_width, bar_height - 4)
            pygame.draw.rect(self.screen, self.colors.WIN_GREEN, fill_rect, border_radius=6)

        # Percent text
        pct_font = pygame.font.Font(None, 40)
        pct_text = pct_font.render(f"{percent:.1f}%", True, self.colors.TEXT_WHITE)
        pct_rect = pct_text.get_rect(center=(center_x, bar_y + bar_height + 38))
        self.screen.blit(pct_text, pct_rect)

        # Elapsed runtime
        elapsed = max(0.0, time.time() - self.ev_computation_started_at)
        hint_font = pygame.font.Font(None, 28)
        hint_text = hint_font.render(f"Elapsed: {elapsed:.1f}s", True, (210, 210, 210))
        hint_rect = hint_text.get_rect(center=(center_x, bar_y + bar_height + 72))
        self.screen.blit(hint_text, hint_rect)

        # Wild-card variants are substantially heavier to evaluate exactly.
        note_font = pygame.font.Font(None, 26)
        note_text = note_font.render(
            "Note: Wild-card games take significantly longer to calculate.",
            True,
            (225, 225, 170),
        )
        note_rect = note_text.get_rect(center=(center_x, bar_y + bar_height + 104))
        self.screen.blit(note_text, note_rect)

        # Cancel button: lets the player stop EV computation and return to hand.
        button_width = 200
        button_height = 58
        button_x = center_x - (button_width // 2)
        button_y = min(self.height - 90, bar_y + bar_height + 140)
        self.special_view_exit_rect = pygame.Rect(button_x, button_y, button_width, button_height)

        pygame.draw.rect(self.screen, self.colors.ACCENT_GOLD, self.special_view_exit_rect, border_radius=10)
        pygame.draw.rect(self.screen, self.colors.TEXT_BLACK, self.special_view_exit_rect, width=3, border_radius=10)

        cancel_text = self.font_button_bold.render("CANCEL", True, self.colors.TEXT_BLACK)
        cancel_rect = cancel_text.get_rect(center=self.special_view_exit_rect.center)
        self.screen.blit(cancel_text, cancel_rect)
    
    def clear_ev_cache(self):
        """Clear EV results cache and state (call when exiting EV view)"""
        self.ev_results_cache = None
        self.ev_results_computed = False
        self.last_ev_hand_signature = None
        self.spinner_angle = 0
        self.ev_progress_percent = 0.0
        self.ev_progress_phase = "Computing EV"
        # Cancel and cleanup any active computation thread
        self._cancel_ev_computation()
    
    def _cancel_ev_computation(self):
        """Cancel active EV computation thread"""
        self.ev_computation_cancel_flag = True
        self.ev_computation_generation += 1
        self.ev_computation_active = False

        # Do not block UI thread waiting for worker shutdown.
        # Worker cooperatively exits once it sees generation mismatch/cancel flag.
        while not self.ev_computation_result_queue.empty():
            try:
                self.ev_computation_result_queue.get_nowait()
            except:
                break

    def _should_cancel_generation(self, generation: int) -> bool:
        """Return True when a worker generation is no longer current."""
        return self.ev_computation_cancel_flag or generation != self.ev_computation_generation
    
    def _ev_computation_worker(self, strategy_advisor, cards, hand_signature, generation: int):
        """
        Background worker thread for EV computation
        This runs in a separate thread to keep UI responsive on slower hardware (e.g., Raspberry Pi)
        
        Args:
            strategy_advisor: StrategyAdvisor instance
            cards: List of Card objects to analyze
            hand_signature: Tuple signature of the hand for validation
            generation: Worker generation id used for cancellation validation
        """
        try:
            # Check for cancellation before starting
            if self._should_cancel_generation(generation):
                return

            def progress_callback(phase: str, processed: int, total: int):
                if self._should_cancel_generation(generation):
                    return
                total = max(total, 1)
                percent = (processed / total) * 100.0
                self.ev_computation_result_queue.put({
                    'type': 'progress',
                    'phase': phase,
                    'percent': max(0.0, min(percent, 100.0)),
                    'generation': generation,
                })

            def should_cancel() -> bool:
                return self._should_cancel_generation(generation)
            
            # Compute rankings (this is the expensive operation)
            rankings_data = strategy_advisor.get_hold_rankings(
                cards,
                progress_callback=progress_callback,
                should_cancel=should_cancel,
            )
            
            # Check for cancellation before posting result
            if self._should_cancel_generation(generation):
                return
            
            # Post result to queue with signature for validation
            self.ev_computation_result_queue.put({
                'type': 'result',
                'success': True,
                'hand_signature': hand_signature,
                'data': rankings_data,
                'generation': generation,
            })
        except EVComputationCancelled:
            # Expected path when player cancels EV view.
            return
        except Exception as e:
            # Post error to queue
            if not self._should_cancel_generation(generation):
                self.ev_computation_result_queue.put({
                    'type': 'result',
                    'success': False,
                    'error': str(e),
                    'hand_signature': hand_signature,
                    'generation': generation,
                })
        finally:
            if generation == self.ev_computation_generation:
                self.ev_computation_active = False
    
    def _start_ev_computation(self, strategy_advisor, cards, hand_signature):
        """
        Start background EV computation thread
        
        Args:
            strategy_advisor: StrategyAdvisor instance
            cards: List of Card objects to analyze
            hand_signature: Tuple signature of the hand
        """
        # Cancel any existing computation
        self._cancel_ev_computation()

        # Create a fresh generation for this request.
        self.ev_computation_cancel_flag = False
        self.ev_computation_generation += 1
        generation = self.ev_computation_generation

        self.ev_progress_percent = 0.0
        self.ev_progress_phase = "Analyzing hold EV"
        self.ev_computation_started_at = time.time()
        
        # Start new computation thread
        self.ev_computation_active = True
        self.ev_computation_thread = threading.Thread(
            target=self._ev_computation_worker,
            args=(strategy_advisor, cards, hand_signature, generation),
            daemon=True
        )
        self.ev_computation_thread.start()
    
    def _check_ev_computation_result(self, expected_hand_signature, expected_generation: int):
        """
        Check if EV computation has completed and return result
        
        Args:
            expected_hand_signature: Expected hand signature to validate result
            expected_generation: Expected computation generation to validate result
            
        Returns:
            Dict with result data if ready, None otherwise
        """
        while not self.ev_computation_result_queue.empty():
            try:
                item = self.ev_computation_result_queue.get_nowait()
                if item.get('generation') != expected_generation:
                    continue
                if item.get('type') == 'progress':
                    self.ev_progress_phase = item.get('phase', self.ev_progress_phase)
                    self.ev_progress_percent = item.get('percent', self.ev_progress_percent)
                    continue

                # Validate that result matches current hand
                if item.get('hand_signature') == expected_hand_signature:
                    self.ev_progress_percent = 100.0
                    return item
            except:
                return None
        return None
    
    def _render_ev_ranking_screen(self, game):
        """Render card holding EV ranking screen with actual card images"""
        # Get current hand and rankings
        if game.state not in [GameState.INITIAL_DEAL, GameState.HOLDING] or not game.hands:
            # Clear and render error message
            self.screen.fill(self.colors.BG_DARK)
            no_hand_text = pygame.font.Font(None, 36).render(
                "No hand in progress. Deal cards to see EV rankings.",
                True, self.colors.TEXT_WHITE
            )
            no_hand_rect = no_hand_text.get_rect(centerx=self.width // 2, centery=self.height // 2)
            self.screen.blit(no_hand_text, no_hand_rect)
            pygame.display.flip()
            return
        
        # Get first hand cards
        cards = game.hands[0].cards
        
        # Create a signature for the current hand to detect changes
        hand_signature = tuple(str(card) for card in cards)
        hand_changed = hand_signature != self.last_ev_hand_signature
        
        # If hand hasn't changed and we have cached results, just display them
        if not hand_changed and self.ev_results_cache is not None:
            # Simply blit the cached content (which already includes exit button) and flip
            self.screen.blit(self.ev_results_cache, (0, 0))
            # Ensure button rect is set for click detection (even with cached content)
            # The EV button rect should be set from button_rects after rendering
            if 'EV' in self.button_rects:
                self.special_view_exit_rect = self.button_rects['EV']
            else:
                # Fallback: manually calculate button position (same as in _render_bottom_buttons)
                button_width = 145
                button_height = 60
                button_gap = 10
                button_y = self.height - 90
                coin_width = 120
                center_x = self.width // 2
                num_left = 4  # Number of left buttons
                left_buttons_width = num_left * button_width + (num_left - 1) * button_gap
                left_start_x = center_x - coin_width // 2 - button_gap * 2 - left_buttons_width
                # EV is the 3rd button (index 2) in the left group
                button_x = left_start_x + 2 * (button_width + button_gap)
                self.special_view_exit_rect = pygame.Rect(button_x, button_y, button_width, button_height)
            pygame.display.flip()
            return
        
        # Get strategy advisor
        if not hasattr(game, 'strategy_advisor') or game.strategy_advisor is None:
            # Clear and render error message
            self.screen.fill(self.colors.BG_DARK)
            error_text = pygame.font.Font(None, 36).render(
                "Strategy advisor not initialized.",
                True, self.colors.TEXT_RED
            )
            error_rect = error_text.get_rect(centerx=self.width // 2, centery=self.height // 2)
            self.screen.blit(error_text, error_rect)
            pygame.display.flip()
            return
        
        # Hand changed - start new computation in background thread
        if hand_changed:
            self.ev_results_computed = False
            self.last_ev_hand_signature = hand_signature
            self._start_ev_computation(game.strategy_advisor, cards, hand_signature)

        # Always poll queue first so progress messages update while worker is active.
        result = self._check_ev_computation_result(hand_signature, self.ev_computation_generation)
        
        # Check if computation is still running
        if self.ev_computation_active:
            # Failsafe timeout: never allow infinite loading.
            if (time.time() - self.ev_computation_started_at) > self.ev_computation_timeout_sec:
                self._cancel_ev_computation()
                self.screen.fill(self.colors.BG_DARK)
                error_text = pygame.font.Font(None, 34).render(
                    "EV computation timed out.",
                    True, self.colors.TEXT_RED
                )
                error_rect = error_text.get_rect(centerx=self.width // 2, centery=self.height // 2 - 20)
                self.screen.blit(error_text, error_rect)
                retry_text = pygame.font.Font(None, 28).render(
                    "Press EV again to retry.",
                    True, self.colors.TEXT_YELLOW
                )
                retry_rect = retry_text.get_rect(centerx=self.width // 2, centery=self.height // 2 + 20)
                self.screen.blit(retry_text, retry_rect)
                pygame.display.flip()
                return

            # Show loading spinner and return (non-blocking - keeps UI responsive)
            self.screen.fill(self.colors.BG_DARK)
            self._render_loading_spinner("Computing optimal play...")
            pygame.display.flip()
            return  # EXIT EARLY - UI stays responsive!

        if result is None and not self.ev_results_computed:
            # Worker ended without a result: fail fast instead of spinning forever.
            if not self.ev_computation_active:
                self.screen.fill(self.colors.BG_DARK)
                error_text = pygame.font.Font(None, 34).render(
                    "EV computation did not return a result.",
                    True, self.colors.TEXT_RED
                )
                error_rect = error_text.get_rect(centerx=self.width // 2, centery=self.height // 2 - 20)
                self.screen.blit(error_text, error_rect)
                retry_text = pygame.font.Font(None, 28).render(
                    "Press EV again to retry.",
                    True, self.colors.TEXT_YELLOW
                )
                retry_rect = retry_text.get_rect(centerx=self.width // 2, centery=self.height // 2 + 20)
                self.screen.blit(retry_text, retry_rect)
                pygame.display.flip()
                return

            self.screen.fill(self.colors.BG_DARK)
            self._render_loading_spinner("Computing optimal play...")
            pygame.display.flip()
            return
        
        # Handle computation result
        if result:
            if result.get('success'):
                rankings_data = result['data']
                self.ev_results_computed = True
            else:
                # Error occurred
                self.screen.fill(self.colors.BG_DARK)
                error_text = pygame.font.Font(None, 32).render(
                    f"Computation error: {result.get('error', 'Unknown')}",
                    True, self.colors.TEXT_RED
                )
                error_rect = error_text.get_rect(centerx=self.width // 2, centery=self.height // 2)
                self.screen.blit(error_text, error_rect)
                pygame.display.flip()
                return
        elif self.ev_results_computed:
            # Use cached results (from strategy_advisor's internal cache)
            rankings_data = game.strategy_advisor.get_hold_rankings(cards)
        else:
            # Should not reach here, but handle gracefully
            self.screen.fill(self.colors.BG_DARK)
            self._render_loading_spinner("Computing optimal play...")
            pygame.display.flip()
            return
        
        # Extract data from rankings
        top_holds = rankings_data.get('top_5_holds', [])
        expected_hand_return = rankings_data.get(
            'expected_hand_return',
            rankings_data.get('expected_session_profit', 0.0)
        )
        bet_amount = rankings_data.get('bet_amount', 1)
        optimal_hand_frequencies = rankings_data.get('optimal_hand_frequencies', {})
        optimal_hand_odds = rankings_data.get('optimal_hand_odds', {})
        
        # Clear screen and render content to keep on display
        self.screen.fill(self.colors.BG_DARK)
        
        # Header
        title_y = 20
        title_font = pygame.font.Font(None, 56)
        title_text = title_font.render("EV CARD RANKINGS", True, self.colors.TEXT_YELLOW)
        title_rect = title_text.get_rect(centerx=self.width // 2, top=title_y)
        self.screen.blit(title_text, title_rect)
        
        # Layout: Side-by-side (left optimal play, right top 5 holds)
        left_col_x = 20
        right_col_x = self.width // 2 + 20
        col_width = (self.width - 60) // 2
        
        # Card sizing - ENLARGED for better visibility
        card_width = 90
        card_height = 130
        card_spacing = 8
        
        # ===== LEFT COLUMN: OPTIMAL PLAY INFO =====
        optimal_hold = top_holds[0] if top_holds else None
        
        # Title
        title_font = pygame.font.Font(None, 48)
        title_text = title_font.render("EXPECTED HAND RETURN", True, self.colors.TEXT_YELLOW)
        self.screen.blit(title_text, (left_col_x, 100))
        
        # Expected Profit (large, prominent)
        profit_large_font = pygame.font.Font(None, 64)
        profit_large = profit_large_font.render(f"{expected_hand_return:.2f}", True, self.colors.WIN_GREEN)
        self.screen.blit(profit_large, (left_col_x, 155))
        
        profit_label_font = pygame.font.Font(None, 28)
        profit_label = profit_label_font.render("Credits Expected", True, (180, 180, 180))
        self.screen.blit(profit_label, (left_col_x, 230))
        
        # Optimal play section
        if optimal_hold:
            optimal_y = 290
            optimal_title = pygame.font.Font(None, 38).render("OPTIMAL PLAY:", True, self.colors.WIN_GREEN)
            self.screen.blit(optimal_title, (left_col_x, optimal_y))
            
            # Display optimal hold cards
            held_cards = optimal_hold['held_cards']
            card_y = optimal_y + 50
            
            if not held_cards:
                draw_all_text = pygame.font.Font(None, 36).render("DRAW ALL 5 CARDS", True, (200, 180, 0))
                self.screen.blit(draw_all_text, (left_col_x, card_y))
            else:
                card_x = left_col_x
                for card in held_cards:
                    card_image = self._get_card_face_image(card, card_width, card_height, game.variant)
                    if card_image:
                        self.screen.blit(card_image, (card_x, card_y))
                        card_x += card_width + card_spacing
                    else:
                        fallback_text = pygame.font.Font(None, 32).render(f"{card.rank}", True, card.color)
                        self.screen.blit(fallback_text, (card_x, card_y + 40))
                        card_x += card_width + card_spacing
            
            # EV for optimal play
            ev_display_font = pygame.font.Font(None, 42)
            ev_text = ev_display_font.render(f"EV: {optimal_hold['ev']:.3f}", True, self.colors.WIN_GREEN)
            self.screen.blit(ev_text, (left_col_x, card_y + 145))

            likely_outcomes_bottom_y = card_y + 185
            
            # Hand frequency distribution
            if optimal_hand_frequencies:
                freq_title = pygame.font.Font(None, 32).render("LIKELY OUTCOMES:", True, self.colors.TEXT_YELLOW)
                self.screen.blit(freq_title, (left_col_x, card_y + 195))
                
                small_font = pygame.font.Font(None, 26)
                sorted_hands = sorted(optimal_hand_frequencies.items(), key=lambda x: x[1], reverse=True)
                
                freq_y = card_y + 235
                # Use all available vertical space for likely outcomes.
                bottom_reserved = 150  # Bottom button bar and margin
                available_for_outcomes = (self.height - bottom_reserved) - freq_y
                if available_for_outcomes < 0:
                    max_outcomes = 0
                else:
                    max_outcomes = min(len(sorted_hands), (available_for_outcomes // 35) + 1)

                for hand_name, freq_percent in sorted_hands[:max_outcomes]:
                    # Get "1 in X" format from odds dict
                    odds = optimal_hand_odds.get(hand_name, 0)
                    if odds > 0:
                        hand_text = f"{hand_name}: 1 in {odds}"
                    else:
                        hand_text = f"{hand_name}: {freq_percent:.1f}%"
                    freq_text = small_font.render(hand_text, True, (220, 220, 220))
                    self.screen.blit(freq_text, (left_col_x, freq_y))
                    freq_y += 35

                likely_outcomes_bottom_y = freq_y
        
        # ===== RIGHT COLUMN: TOP 5 HOLDS RANKING =====
        right_title = pygame.font.Font(None, 42).render("TOP HOLDS RANKED", True, self.colors.TEXT_YELLOW)
        self.screen.blit(right_title, (right_col_x, 100))
        
        # Compact display for top 5
        ranking_y = 170
        line_spacing = 160
        small_card_width = 65
        small_card_height = 95
        
        for idx, hold_info in enumerate(top_holds[:5], 1):
            # Background highlight for #1
            if idx == 1:
                highlight_rect = pygame.Rect(right_col_x - 5, ranking_y - 5, col_width - 10, 140)
                pygame.draw.rect(self.screen, (50, 100, 50), highlight_rect, border_radius=4)
            
            rank_font = pygame.font.Font(None, 40)
            rank_color = self.colors.WIN_GREEN if idx == 1 else self.colors.TEXT_YELLOW
            rank_text = rank_font.render(f"#{idx}", True, rank_color)
            self.screen.blit(rank_text, (right_col_x, ranking_y))
            
            # Cards in compact format
            held_cards = hold_info['held_cards']
            card_x = right_col_x + 90
            
            if not held_cards:
                draw_text = pygame.font.Font(None, 28).render("DRAW ALL", True, (180, 180, 180))
                self.screen.blit(draw_text, (card_x, ranking_y + 20))
            else:
                for card in held_cards:
                    card_image = self._get_card_face_image(card, small_card_width, small_card_height, game.variant)
                    if card_image:
                        self.screen.blit(card_image, (card_x, ranking_y))
                        card_x += small_card_width + 3
            
            # EV value - positioned to the right with enough space for 5 cards
            ev_val = hold_info['ev']
            ev_color = self.colors.WIN_GREEN if ev_val > 0.5 else self.colors.TEXT_WHITE if ev_val > 0.2 else (200, 200, 0)
            ev_font = pygame.font.Font(None, 32)
            ev_text = ev_font.render(f"EV: {ev_val:.3f}", True, ev_color)
            # 5 cards * 65px + 4 gaps * 3px = 325 + 12 = 337px, add margin
            self.screen.blit(ev_text, (right_col_x + 450, ranking_y + 30))
            
            ranking_y += line_spacing
        
        # Render bottom bar buttons for navigation back to game
        self._render_bottom_buttons(game)
        
        # Set special_view_exit_rect to the EV button rect for click detection
        if 'EV' in self.button_rects:
            self.special_view_exit_rect = self.button_rects['EV']
        
        # Cache the rendered content for this hand
        self.ev_results_cache = self.screen.copy()
        
        # Display the final result
        pygame.display.flip()
    
    def _render_paytable_exit_button(self, game):
        """Render exit/back button for paytable views"""
        button_width = 160
        button_height = 52
        button_x = (self.width - button_width) // 2
        button_y = self.height - button_height - 20

        self.special_view_exit_rect = pygame.Rect(button_x, button_y, button_width, button_height)

        pygame.draw.rect(self.screen, self.colors.ACCENT_GOLD, self.special_view_exit_rect, border_radius=8)
        pygame.draw.rect(self.screen, self.colors.TEXT_BLACK, self.special_view_exit_rect, width=3, border_radius=8)

        back_text = self.font_button_bold.render("BACK", True, self.colors.TEXT_BLACK)
        back_text_rect = back_text.get_rect(center=self.special_view_exit_rect.center)
        self.screen.blit(back_text, back_text_rect)

    def is_special_view_exit_clicked(self, pos: Tuple) -> bool:
        """Return True if a special-view exit control (BACK/CANCEL) was clicked."""
        if not (self.special_view_exit_rect and self.special_view_exit_rect.collidepoint(pos)):
            return False

        # Debounce repeated CANCEL taps while EV computation is shutting down.
        if self.view_mode == 'EV' and self.ev_computation_active:
            now = time.monotonic()
            if (now - self.ev_cancel_last_click_at) < self.ev_cancel_click_debounce_sec:
                return False
            self.ev_cancel_last_click_at = now

        return True
    
    # ========================================================================
    # EDUCATIONAL OVERLAYS - Paytable Viewer and Tutorial
    # ========================================================================
    
    def set_paytable_viewer(self, paytable_viewer: PaytableViewer):
        """Set the paytable viewer instance"""
        self.paytable_viewer = paytable_viewer
    
    def show_paytable(self, paytable: PayTable):
        """Show paytable viewer for a given paytable"""
        if self.paytable_viewer is None:
            self.paytable_viewer = PaytableViewer(self.screen, paytable)
        self.paytable_viewer.show()
    
    def hide_paytable(self):
        """Hide paytable viewer"""
        if self.paytable_viewer:
            self.paytable_viewer.hide()
    
    def set_tutorial(self, tutorial: Tutorial):
        """Set the tutorial instance"""
        self.tutorial = tutorial

    def set_advanced_features_viewer(self, advanced_features_viewer: AdvancedFeaturesViewer):
        """Set the advanced features overlay instance"""
        self.advanced_features_viewer = advanced_features_viewer
    
    def set_sound_manager(self, sound_manager):
        """Set the sound manager instance"""
        self.sound_manager = sound_manager
    
    def show_tutorial(self):
        """Show tutorial"""
        if self.tutorial is None:
            self.tutorial = Tutorial(self.screen)
        self.tutorial.show()
    
    def hide_tutorial(self):
        """Hide tutorial"""
        if self.tutorial:
            self.tutorial.hide()
    
    def handle_paytable_input(self, key: int):
        """Handle keyboard input for paytable viewer"""
        if self.paytable_viewer:
            self.paytable_viewer.handle_input(key)
    
    def handle_tutorial_input(self, key: int):
        """Handle keyboard input for tutorial"""
        if self.tutorial:
            self.tutorial.handle_input(key)

    def handle_advanced_features_input(self, key: int):
        """Handle keyboard input for advanced features viewer"""
        if self.advanced_features_viewer:
            self.advanced_features_viewer.handle_input(key)




def create_display():
    """Create and return pygame display for arcade renderer"""
    pygame.display.init()
    pygame.display.set_caption("Video Poker - Arcade Kiosk")
    screen = pygame.display.set_mode((config.SCREEN_WIDTH, config.SCREEN_HEIGHT))
    return screen
