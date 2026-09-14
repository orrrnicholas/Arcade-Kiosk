"""
Menu system for arcade kiosk with sidebar play-type selection.

Menu layout:
- Left sidebar: Play types (SINGLE PLAY, TRIPLE PLAY, FIVE PLAY, TEN PLAY, ULTIMATE X, SUPER TRIPLE PLAY)
- Center grid: Specific games for the selected play type
- Bottom bar: Denomination and control buttons
"""
import pygame
from typing import List, Tuple, Optional, Dict, Any
import sys
import os
from enum import Enum

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config
from display.text_styles import render_credits_win_display
from display.format_utils import format_denomination_label, normalize_denom_id
from display.image_loader import ImageLoader


# ============================================================================
# MENU LEVEL TRACKING
# ============================================================================
class MenuLevel(Enum):
    """Current level in the menu hierarchy"""
    GAME_TYPES = 1      # POKER, SLOTS, TABLE GAMES, etc.
    VARIANTS = 2        # SINGLE PLAY, TRIPLE PLAY, FIVE PLAY, etc.
    GAMES = 3          # Jacks or Better, Double Double Bonus, etc.


# ============================================================================
# COLOR PALETTE - Arcade Standard (matches arcade_renderer.py)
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
    
    ACCENT_GOLD = (255, 215, 0)
    WIN_GREEN = (0, 255, 100)


class MenuItem:
    """Represents a selectable menu item (game type, variant, game, or denomination)"""
    
    def __init__(self, label: str, value: Any, item_id: str = "", 
                 color: Tuple[int, int, int] = (255, 100, 100), enabled: bool = True):
        self.label = label
        self.value = value
        self.item_id = item_id  # Unique identifier for routing
        self.color = color
        self.enabled = enabled  # False = grayed out "Coming Soon"
        self.rect: Optional[pygame.Rect] = None
        self.hovered = False


class MenuRenderer:
    """
    Renders game selection menu for arcade kiosk

    Menu structure:
    - Sidebar: Play types (SINGLE PLAY, TRIPLE PLAY, FIVE PLAY, TEN PLAY, ULTIMATE X, SUPER TRIPLE PLAY)
    - Center: Games for selected play type
    - Bottom: Denomination selection and controls
    """

    HAND_COUNT_TAB_VALUES = [3, 5, 10]
    
    def __init__(self, screen: pygame.Surface):
        """
        Initialize menu renderer
        
        Args:
            screen: Pygame surface to render to
        """
        self.screen = screen
        self.width = screen.get_width()
        self.height = screen.get_height()
        
        # Color palette
        self.colors = ArcadeColors()
        
        # Initialize fonts
        pygame.font.init()
        self.font_title = pygame.font.Font(None, 72)
        self.font_large = pygame.font.Font(None, 48)
        self.font_medium = pygame.font.Font(None, 36)
        self.font_small = pygame.font.Font(None, 28)
        
        # Button image assets
        self.project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.button_assets_dir = os.path.join(self.project_root, 'assets', 'buttons')
        self._button_image_loader = ImageLoader()  # Consolidated image loader
        
        # Coin image assets
        self.coin_assets_dir = os.path.join(self.project_root, 'assets', 'coins')
        self._coin_image_loader = ImageLoader()  # Consolidated image loader
        
        # Menu state
        self.current_level = MenuLevel.GAMES
        self.selected_game_type: Optional[str] = 'POKER'
        self.selected_variant: Optional[str] = 'SINGLE_PLAY'
        self.selected_game_idx: Optional[int] = None   # Index in current center items
        
        # Menu items per level
        self.game_type_items: List[MenuItem] = []      # Level 1
        self.variant_items: List[MenuItem] = []        # Level 2
        self.game_items: List[MenuItem] = []           # Level 3
        self.denom_items: List[MenuItem] = []          # Bottom bar (always)
        
        # Track sidebar items based on current level
        self.sidebar_items: List[MenuItem] = []
        self.center_items: List[MenuItem] = []
        
        # Current selections
        self.selected_sidebar_idx: int = 0
        self.selected_center_idx: int = 0
        self.selected_denom_idx: int = 2  # Default to 25¢
        self.selected_control_idx: int = 0
        self.menu_focus: str = 'center'
        self.selected_ultimate_x_hands: int = 3
        self.selected_ultimate_x_tab_idx: int = 0
        self._ultimate_x_tab_rects: List[pygame.Rect] = []

        # Sidebar scrolling (no visual scrollbar).
        self._sidebar_scroll_offset: float = 0.0
        self._sidebar_content_height: int = 0
        self._sidebar_drag_active: bool = False
        self._sidebar_drag_started: bool = False
        self._sidebar_drag_start_y: float = 0.0
        self._sidebar_drag_start_offset: float = 0.0
        self._sidebar_pointer_down_pos: Optional[Tuple[int, int]] = None
        self._sidebar_touch_slop: int = 12
        self._sidebar_viewport_rect: Optional[pygame.Rect] = None
        
        # Credits and denomination tracking
        self.current_credits: int = 0
        self.current_denomination: float = 0.25
        self.current_balance_cents: int = 0
        self.show_credits_as_dollars: bool = False  # Toggle between credits and dollars
        self.credits_rect: Optional[pygame.Rect] = None  # For credits display clicks
        
        # Control bar button rects
        self.atm_button_rect: Optional[pygame.Rect] = None
        self.retropie_button_rect: Optional[pygame.Rect] = None
        self.stats_button_rect: Optional[pygame.Rect] = None
        self.menu_back_button_rect: Optional[pygame.Rect] = None
        self.has_active_game: bool = False
        self.stats_available: bool = False
        
        # Game/variant data structure
        self.game_data = self._create_game_data()
        
        # Initialize menu items
        self._create_menu_items()
        self._update_sidebar_and_center()
    
    def _normalize_button_id(self, button_id: str) -> str:
        """Normalize button identifier to filename format (lowercase with underscores)"""
        if not button_id:
            return ''
        safe = []
        for ch in button_id.lower():
            safe.append(ch if ch.isalnum() else '_')
        return ''.join(safe).strip('_')
    
    def _get_button_image_path(self, button_type: str, button_id: str, state: str = '') -> Optional[str]:
        """
        Get the file path for a button image
        
        Args:
            button_type: Type of button ('sidebar', 'grid', 'bottom')
            button_id: Button identifier (e.g., 'poker', 'jacks_or_better')
            state: Button state ('', 'hover', 'disabled')
        
        Returns:
            File path if exists, None otherwise
        """
        normalized_id = self._normalize_button_id(button_id)
        state_suffix = f'_{state}' if state else ''
        filename = f'{normalized_id}{state_suffix}.png'
        
        path = os.path.join(self.button_assets_dir, button_type, filename)
        return path if os.path.exists(path) else None
    
    def _load_button_image(self, button_type: str, button_id: str, width: int, height: int, 
                          state: str = '') -> Optional[pygame.Surface]:
        """
        Load and scale a button image from disk with caching
        
        Args:
            button_type: Type of button ('sidebar', 'grid', 'bottom')
            button_id: Button identifier
            width: Target width in pixels
            height: Target height in pixels
            state: Button state ('', 'hover', 'disabled')
        
        Returns:
            Scaled pygame Surface if image found, None otherwise
        """
        # Try to load image
        path = self._get_button_image_path(button_type, button_id, state)
        if not path:
            return None
        
        # Create cache key
        cache_key = (button_type, button_id, width, height)
        state_key = (f'{button_type}_{state}', button_id, width, height) if state else cache_key
        
        return self._button_image_loader.load_and_cache_image(path, width, height, state_key)
    
    def _draw_button_with_image(self, rect: pygame.Rect, button_type: str, button_id: str,
                                hovered: bool = False, disabled: bool = False) -> bool:
        """
        Draw a button using custom image if available
        
        Args:
            rect: Button rectangle
            button_type: Type of button ('sidebar', 'grid', 'bottom')
            button_id: Button identifier
            hovered: Whether button is hovered
            disabled: Whether button is disabled
        
        Returns:
            True if image was drawn, False if fallback to programmatic drawing needed
        """
        # Determine state
        state = 'disabled' if disabled else ('hover' if hovered else '')
        requested_state = state
        
        # Try to load image
        image = self._load_button_image(button_type, button_id, rect.width, rect.height, state)
        
        # Fallback to normal state if hover/disabled image not found
        used_default_fallback = False
        if image is None and state:
            image = self._load_button_image(button_type, button_id, rect.width, rect.height, '')
            used_default_fallback = image is not None
        
        # Draw image if available
        if image is not None:
            self.screen.blit(image, rect.topleft)
            # Guarantee visible disabled treatment even without *_disabled art.
            if disabled and requested_state == 'disabled' and used_default_fallback:
                disabled_overlay = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
                disabled_overlay.fill((70, 70, 70, 165))
                self.screen.blit(disabled_overlay, rect.topleft)
                pygame.draw.rect(self.screen, (110, 110, 110), rect, width=2, border_radius=4)
            return True
        
        return False
    
    def _get_coin_image_path(self, denomination_label: str, state: str = '') -> Optional[str]:
        """
        Get the file path for a coin image
        
        Args:
            denomination_label: Denomination label (e.g., '5¢', '25¢', '$1')
            state: Coin state ('', 'hover', 'selected')
        
        Returns:
            File path if exists, None otherwise
        """
        normalized_id = normalize_denom_id(denomination_label)
        state_suffix = f'_{state}' if state else ''
        filename = f'{normalized_id}{state_suffix}.png'
        
        path = os.path.join(self.coin_assets_dir, filename)
        return path if os.path.exists(path) else None
    
    def _load_coin_image(self, denomination_label: str, size: int, state: str = '') -> Optional[pygame.Surface]:
        """
        Load and scale a coin image from disk with caching
        
        Args:
            denomination_label: Denomination label (e.g., '5¢', '25¢', '$1')
            size: Target diameter in pixels
            state: Coin state ('', 'hover', 'selected')
        
        Returns:
            Scaled pygame Surface if image found, None otherwise
        """
        normalized_id = normalize_denom_id(denomination_label)
        cache_key = (normalized_id, size, state)
        
        path = self._get_coin_image_path(denomination_label, state)
        if not path:
            return None
        
        return self._coin_image_loader.load_and_cache_image(path, size, size, cache_key)
    
    def _draw_coin_with_image(self, coin_center: Tuple[int, int], denomination_label: str, 
                             size: int, hovered: bool = False, selected: bool = False) -> bool:
        """
        Draw a coin using custom image if available
        
        Args:
            coin_center: Center position (x, y) of the coin
            denomination_label: Denomination label (e.g., '5¢', '25¢', '$1')
            size: Diameter in pixels
            hovered: Whether coin is hovered
            selected: Whether coin is selected
        
        Returns:
            True if image was drawn, False if fallback to programmatic drawing needed
        """
        # Determine state
        state = 'selected' if selected else ('hover' if hovered else '')
        
        # Try to load image
        image = self._load_coin_image(denomination_label, size, state)
        
        # Fallback to normal state if hover/selected image not found
        if image is None and state:
            image = self._load_coin_image(denomination_label, size, '')
        
        # Draw image if available
        if image is not None:
            # Position at center (image is square, art should be circular)
            top_left = (coin_center[0] - size // 2, coin_center[1] - size // 2)
            self.screen.blit(image, top_left)
            return True
        
        return False
    
    def _create_game_data(self) -> Dict[str, Any]:
        """
        Create the hierarchical game data structure
        
        Returns:
            Dictionary with game types, variants, and games
        """
        return {
            'POKER': {
                'display_name': 'SINGLE\nPLAY',
                'color': (200, 50, 50),
                'enabled': True,
                'variants': {
                    'SINGLE_PLAY': {
                        'display_name': 'SINGLE\nPLAY',
                        'hands': 1,
                        'color': (80, 120, 200),
                        'enabled': True,
                        'ultimate_x': False,
                        'games': [
                            ('Jacks or Better', 'Jacks or Better', True, (220, 50, 50)),
                            ('Deuces Wild', 'Deuces Wild', True, (50, 100, 255)),
                            ('Double Double\nBonus', 'Double Double Bonus', True, (220, 50, 50)),
                        ]
                    },
                    'TRIPLE_PLAY': {
                        'display_name': 'TRIPLE\nPLAY',
                        'hands': 3,
                        'color': (80, 120, 200),
                        'enabled': True,
                        'ultimate_x': False,
                        'games': [
                            ('Jacks or Better', 'Jacks or Better', True, (220, 50, 50)),
                            ('Deuces Wild', 'Deuces Wild', True, (50, 100, 255)),
                            ('Double Double\nBonus', 'Double Double Bonus', True, (220, 50, 50)),
                        ]
                    },
                    'FIVE_PLAY': {
                        'display_name': 'FIVE\nPLAY',
                        'hands': 5,
                        'color': (80, 120, 200),
                        'enabled': True,
                        'ultimate_x': False,
                        'games': [
                            ('Jacks or Better', 'Jacks or Better', True, (220, 50, 50)),
                            ('Deuces Wild', 'Deuces Wild', True, (50, 100, 255)),
                            ('Double Double\nBonus', 'Double Double Bonus', True, (220, 50, 50)),
                        ]
                    },
                    'TEN_PLAY': {
                        'display_name': 'TEN\nPLAY',
                        'hands': 10,
                        'color': (80, 120, 200),
                        'enabled': True,
                        'ultimate_x': False,
                        'games': [
                            ('Jacks or Better', 'Jacks or Better', True, (220, 50, 50)),
                            ('Deuces Wild', 'Deuces Wild', True, (50, 100, 255)),
                            ('Double Double\nBonus', 'Double Double Bonus', True, (220, 50, 50)),
                        ]
                    },
                    'ULTIMATE_X': {
                        'display_name': 'ULTIMATE\nX',
                        'hands': 3,
                        'color': (255, 140, 0),
                        'enabled': True,
                        'ultimate_x': True,
                        'games': [
                            ('Jacks or Better', 'Jacks or Better', True, (220, 50, 50)),
                            ('Deuces Wild', 'Deuces Wild', True, (50, 100, 255)),
                            ('Double Double\nBonus', 'Double Double Bonus', True, (220, 50, 50)),
                        ]
                    },
                    'SUPER_TRIPLE_PLAY': {
                        'display_name': 'SUPER\nTRIPLE\nPLAY',
                        'hands': 3,
                        'color': (40, 170, 255),
                        'enabled': True,
                        'ultimate_x': False,
                        'super_triple_play': True,
                        'games': [
                            ('Jacks or Better', 'Jacks or Better', True, (220, 50, 50)),
                            ('Deuces Wild', 'Deuces Wild', True, (50, 100, 255)),
                            ('Double Double\nBonus', 'Double Double Bonus', True, (220, 50, 50)),
                        ]
                    },
                }
            },
            'SLOTS': {
                'display_name': 'SLOTS',
                'color': (255, 120, 40),
                'enabled': True,
                'games': [
                    ('Pinball', 'Pinball', True, (255, 120, 40), {'item_id': 'pinball'}),
                    ('Double Top\nDollar', 'Double Top Dollar', True, (36, 156, 130), {'item_id': 'double_top_dollar'}),
                ],
            },
        }

    def _parse_game_entry(self, game_entry: Tuple[Any, ...]) -> Tuple[str, Any, bool, Tuple[int, int, int], Dict[str, Any]]:
        """Parse a game tuple, supporting optional per-item metadata."""
        game_label, game_value, enabled, color = game_entry[:4]
        meta = game_entry[4] if len(game_entry) > 4 and isinstance(game_entry[4], dict) else {}
        return game_label, game_value, enabled, color, meta
    
    def _create_menu_items(self):
        """Create all menu items from game data"""
        # Variant items (sidebar) - for POKER
        if 'POKER' in self.game_data:
            for variant_id, variant_data in self.game_data['POKER']['variants'].items():
                item = MenuItem(
                    label=variant_data['display_name'],
                    value=variant_id,
                    item_id=variant_id,
                    color=variant_data['color'],
                    enabled=variant_data['enabled']
                )
                self.variant_items.append(item)

        # Add slots access entry in sidebar.
        slots_data = self.game_data.get('SLOTS')
        if slots_data:
            self.variant_items.append(
                MenuItem(
                    label=slots_data.get('display_name', 'SLOTS'),
                    value='SLOTS',
                    item_id='SLOTS',
                    color=slots_data.get('color', (255, 120, 40)),
                    enabled=slots_data.get('enabled', True),
                )
            )
        
        # Game items (Level 3) - for POKER variants
        if 'POKER' in self.game_data:
            for variant_id, variant_data in self.game_data['POKER']['variants'].items():
                for game_entry in variant_data['games']:
                    game_label, game_value, enabled, color, meta = self._parse_game_entry(game_entry)
                    item = MenuItem(
                        label=game_label,
                        value=game_value,
                        item_id=meta.get('item_id', game_value),
                        color=color,
                        enabled=enabled
                    )
                    self.game_items.append(item)
        
        # Denomination items (Bottom bar)
        denoms = [
            ('5¢', 0.05),
            ('10¢', 0.10),
            ('25¢', 0.25),
            ('50¢', 0.50),
            ('$1', 1.00),
        ]
        
        for label, value in denoms:
            item = MenuItem(label, value, f"denom_{label}", (200, 150, 50), enabled=True)
            self.denom_items.append(item)
    
    def _update_sidebar_and_center(self):
        """Update sidebar variants and center games for current play type"""
        # Sidebar: always play variants
        self.sidebar_items = self.variant_items.copy()

        # Highlight currently selected variant in sidebar
        self.selected_sidebar_idx = 0
        for i, item in enumerate(self.sidebar_items):
            if item.item_id == self.selected_variant:
                self.selected_sidebar_idx = i
                break

        # Center: games for selected variant
        self.center_items = []
        
        if self.selected_variant == 'SLOTS':
            slots_data = self.game_data.get('SLOTS', {})
            for game_entry in slots_data.get('games', []):
                game_label, game_value, enabled, color, meta = self._parse_game_entry(game_entry)
                item = MenuItem(
                    label=game_label,
                    value=game_value,
                    item_id=meta.get('item_id', game_value),
                    color=color,
                    enabled=enabled,
                )
                item.hands = 1
                item.ultimate_x = False
                item.game_type = 'SLOTS'
                self.center_items.append(item)
            self.selected_game_type = 'SLOTS'
        elif self.selected_variant:
            variant_data = self.game_data['POKER']['variants'].get(self.selected_variant, {})

            if self._variant_has_hand_count_tabs(self.selected_variant):
                ux_hands = self.selected_ultimate_x_hands
                self.selected_ultimate_x_tab_idx = self.HAND_COUNT_TAB_VALUES.index(ux_hands) if ux_hands in self.HAND_COUNT_TAB_VALUES else 0
            else:
                ux_hands = None
            
            # Build items from games directly
            for game_entry in variant_data.get('games', []):
                game_label, game_value, enabled, color, meta = self._parse_game_entry(game_entry)
                item = MenuItem(
                    label=game_label,
                    value=game_value,
                    item_id=meta.get('item_id', game_value),
                    color=color,
                    enabled=enabled
                )
                # Allow per-grid item overrides (used by Ultimate X play-count options).
                default_hands = ux_hands if ux_hands is not None else variant_data.get('hands', 1)
                item.hands = meta.get('hands', default_hands)
                item.ultimate_x = meta.get('ultimate_x', variant_data.get('ultimate_x', False))
                item.super_triple_play = meta.get('super_triple_play', variant_data.get('super_triple_play', False))
                item.game_type = 'POKER'
                self.center_items.append(item)
            self.selected_game_type = 'POKER'

        # Keep center selection valid across variant changes.
        if not self.center_items:
            self.selected_center_idx = 0
        else:
            self.selected_center_idx = max(0, min(self.selected_center_idx, len(self.center_items) - 1))
            enabled_idx = self._find_enabled_index(self.center_items, self.selected_center_idx)
            if enabled_idx is not None:
                self.selected_center_idx = enabled_idx

        if self.sidebar_items:
            self.selected_sidebar_idx = max(0, min(self.selected_sidebar_idx, len(self.sidebar_items) - 1))
            enabled_sidebar_idx = self._find_enabled_index(self.sidebar_items, self.selected_sidebar_idx)
            if enabled_sidebar_idx is not None:
                self.selected_sidebar_idx = enabled_sidebar_idx
            self._ensure_sidebar_index_visible(self.selected_sidebar_idx)
        else:
            self._sidebar_scroll_offset = 0.0

    def _find_enabled_index(self, items: List[MenuItem], start_idx: int = 0) -> Optional[int]:
        """Find nearest enabled item index starting at a preferred index."""
        if not items:
            return None

        clamped = max(0, min(start_idx, len(items) - 1))
        if items[clamped].enabled:
            return clamped

        # Prefer nearby options before wrapping around.
        for offset in range(1, len(items)):
            left = clamped - offset
            if left >= 0 and items[left].enabled:
                return left
            right = clamped + offset
            if right < len(items) and items[right].enabled:
                return right

        return None

    def _move_selection_to_enabled(self, items: List[MenuItem], current_idx: int, step: int) -> int:
        """Move selection by step, stopping on the next enabled item if present."""
        if not items:
            return current_idx

        idx = current_idx
        for _ in range(len(items)):
            next_idx = idx + step
            if next_idx < 0 or next_idx >= len(items):
                break
            idx = next_idx
            if items[idx].enabled:
                return idx

        return current_idx

    def set_credits(self, credits: int, denomination: float):
        """Update current credits and denomination from game"""
        self.current_credits = credits
        self.current_denomination = denomination

    def set_balance(self, balance_cents: int) -> None:
        """Update the cash balance shown on the main menu."""
        self.current_balance_cents = max(0, int(balance_cents))

    def set_control_availability(self, has_active_game: bool, stats_available: bool) -> None:
        """Update bottom-bar control availability from runtime context."""
        self.has_active_game = bool(has_active_game)
        self.stats_available = bool(stats_available)

    def _is_cashout_available(self) -> bool:
        """Cashout is only valid while resuming an active game with credits."""
        return self.has_active_game and self.current_credits > 0

    def _is_back_available(self) -> bool:
        """Back to game is only valid while resuming an active game with credits."""
        return self.has_active_game and self.current_credits > 0

    def _is_stats_available(self) -> bool:
        """Stats is available only when the viewer feature is enabled at runtime."""
        return self.stats_available

    def handle_navigation(self, action: str) -> None:
        """
        Handle menu navigation via button input

        The center area is a 3-column grid.  Left/right move between columns and
        only cross zone boundaries at the edges; up/down jump a full row at a time.

        Args:
            action: Navigation action ('nav_up', 'nav_down', 'nav_left', 'nav_right')
        """
        # Track menu focus: 'sidebar', 'center', 'denom'
        if not hasattr(self, 'menu_focus'):
            self.menu_focus = 'center'

        # Must match the `cols` value returned by _get_menu_column_layout.
        cols = 3

        if action == 'nav_left':
            if self.menu_focus == 'center':
                col = self.selected_center_idx % cols
                if col == 0:
                    # Already at the leftmost column — cross into sidebar.
                    self.menu_focus = 'sidebar'
                else:
                    self.selected_center_idx = self._move_selection_to_enabled(
                        self.center_items, self.selected_center_idx, -1)
            elif self.menu_focus == 'ultimate_x_tabs':
                if self.selected_ultimate_x_tab_idx > 0:
                    self.selected_ultimate_x_tab_idx -= 1
                    self.selected_ultimate_x_hands = self.HAND_COUNT_TAB_VALUES[self.selected_ultimate_x_tab_idx]
                    self._update_sidebar_and_center()
            elif self.menu_focus == 'denom':
                controls = self._get_enabled_control_actions()
                if controls:
                    self.menu_focus = 'controls'
                    self.selected_control_idx = min(1, len(controls) - 1)
            elif self.menu_focus == 'controls':
                controls = self._get_enabled_control_actions()
                if controls:
                    self.selected_control_idx = (self.selected_control_idx - 1) % len(controls)

        elif action == 'nav_right':
            if self.menu_focus == 'sidebar':
                self.menu_focus = 'center'
            elif self.menu_focus == 'ultimate_x_tabs':
                if self.selected_ultimate_x_tab_idx < len(self.HAND_COUNT_TAB_VALUES) - 1:
                    self.selected_ultimate_x_tab_idx += 1
                    self.selected_ultimate_x_hands = self.HAND_COUNT_TAB_VALUES[self.selected_ultimate_x_tab_idx]
                    self._update_sidebar_and_center()
            elif self.menu_focus == 'center':
                col = self.selected_center_idx % cols
                is_last_col = (col == cols - 1)
                is_last_item = (self.selected_center_idx >= len(self.center_items) - 1)
                if is_last_col or is_last_item:
                    # Already at the rightmost column / last item — cross into denom.
                    self.menu_focus = 'denom'
                else:
                    self.selected_center_idx = self._move_selection_to_enabled(
                        self.center_items, self.selected_center_idx, 1)
            elif self.menu_focus == 'denom':
                controls = self._get_enabled_control_actions()
                if controls:
                    self.menu_focus = 'controls'
                    self.selected_control_idx = next(
                        (index for index, action_name in enumerate(controls) if action_name in {'show_stats', 'return_to_game'}),
                        0,
                    )
            elif self.menu_focus == 'controls':
                controls = self._get_enabled_control_actions()
                if controls:
                    self.selected_control_idx = (self.selected_control_idx + 1) % len(controls)

        elif action == 'nav_up':
            if self.menu_focus == 'sidebar' and self.selected_sidebar_idx > 0:
                self.selected_sidebar_idx = self._move_selection_to_enabled(
                    self.sidebar_items,
                    self.selected_sidebar_idx,
                    -1,
                )
                # D-pad navigation should preview/update variant immediately.
                if self.selected_sidebar_idx < len(self.sidebar_items):
                    selected_item = self.sidebar_items[self.selected_sidebar_idx]
                    if selected_item.enabled:
                        self.select_variant(selected_item.item_id)
            elif self.menu_focus == 'center':
                if not hasattr(self, 'selected_center_idx'):
                    self.selected_center_idx = 0
                # At the top row: optionally enter the hand-count tabs strip.
                if self._variant_has_hand_count_tabs(self.selected_variant) and self.selected_center_idx < cols:
                    self.menu_focus = 'ultimate_x_tabs'
                elif self.selected_center_idx >= cols:
                    # Jump up a full row.
                    self.selected_center_idx = self._move_selection_to_enabled(
                        self.center_items,
                        self.selected_center_idx,
                        -cols,
                    )
            elif self.menu_focus == 'ultimate_x_tabs':
                if self.selected_ultimate_x_tab_idx > 0:
                    self.selected_ultimate_x_tab_idx -= 1
                    self.selected_ultimate_x_hands = self.HAND_COUNT_TAB_VALUES[self.selected_ultimate_x_tab_idx]
                    self._update_sidebar_and_center()
            elif self.menu_focus == 'denom' and self.selected_denom_idx > 0:
                self.selected_denom_idx -= 1
                self.current_denomination = self.denom_items[self.selected_denom_idx].value
            elif self.menu_focus == 'controls':
                self.menu_focus = 'center'

        elif action == 'nav_down':
            if self.menu_focus == 'sidebar' and self.selected_sidebar_idx < len(self.sidebar_items) - 1:
                self.selected_sidebar_idx = self._move_selection_to_enabled(
                    self.sidebar_items,
                    self.selected_sidebar_idx,
                    1,
                )
                # D-pad navigation should preview/update variant immediately.
                if self.selected_sidebar_idx < len(self.sidebar_items):
                    selected_item = self.sidebar_items[self.selected_sidebar_idx]
                    if selected_item.enabled:
                        self.select_variant(selected_item.item_id)
            elif self.menu_focus == 'center':
                if not hasattr(self, 'selected_center_idx'):
                    self.selected_center_idx = 0
                # Only jump down if a full row exists below.
                if self.selected_center_idx + cols < len(self.center_items):
                    self.selected_center_idx = self._move_selection_to_enabled(
                        self.center_items,
                        self.selected_center_idx,
                        cols,
                    )
                else:
                    self.menu_focus = 'denom'
            elif self.menu_focus == 'ultimate_x_tabs':
                self.menu_focus = 'center'
            elif self.menu_focus == 'denom' and self.selected_denom_idx < len(self.denom_items) - 1:
                self.selected_denom_idx += 1
                self.current_denomination = self.denom_items[self.selected_denom_idx].value

    def _get_enabled_control_actions(self) -> List[str]:
        """Return enabled bottom-bar controls in visual left-to-right order."""
        controls = ['atm', 'launch_retropie']
        if self._is_stats_available():
            controls.append('show_stats')
        if self._is_back_available():
            controls.append('return_to_game')
        return controls
    
    def handle_menu_selection(self) -> Optional[Dict[str, Any]]:
        """
        Handle menu selection via SELECT button
        
        Returns:
            Game selection dict if a game was selected, None otherwise
        """
        # Initialize focus if not set
        if not hasattr(self, 'menu_focus'):
            self.menu_focus = 'center'
        if not hasattr(self, 'selected_center_idx'):
            self.selected_center_idx = 0
        
        if self.menu_focus == 'sidebar':
            if self.selected_sidebar_idx < len(self.sidebar_items):
                selected_variant = self.sidebar_items[self.selected_sidebar_idx]
                if selected_variant.enabled:
                    self.select_variant(selected_variant.item_id)
            return None

        if self.menu_focus == 'denom':
            if self.selected_denom_idx < len(self.denom_items):
                selected_denom = self.denom_items[self.selected_denom_idx]
                self.current_denomination = selected_denom.value
            return None

        if self.menu_focus == 'ultimate_x_tabs':
            return None

        if self.menu_focus == 'controls':
            controls = self._get_enabled_control_actions()
            if controls:
                self.selected_control_idx %= len(controls)
                return {'action': controls[self.selected_control_idx]}
            return None

        # Start game when focused on center game list.
        if self.menu_focus == 'center' and self.selected_center_idx < len(self.center_items):
            selected_game = self.center_items[self.selected_center_idx]
            if not selected_game.enabled:
                return None
            
            # Ensure variant is selected
            if self.selected_sidebar_idx < len(self.sidebar_items):
                selected_variant = self.sidebar_items[self.selected_sidebar_idx]
                if not selected_variant.enabled:
                    return None
                self.selected_variant = selected_variant.value
            
            # Ensure denomination is selected
            if self.selected_denom_idx < len(self.denom_items):
                selected_denom = self.denom_items[self.selected_denom_idx]
                denom_value = selected_denom.value
            else:
                denom_value = 0.25
            
            hands = getattr(selected_game, 'hands', 1)
            ultimate_x = getattr(selected_game, 'ultimate_x', False)
            super_triple_play = getattr(selected_game, 'super_triple_play', False)
            game_type = getattr(selected_game, 'game_type', 'POKER')

            return {
                'game_type': game_type,
                'variant': selected_game.value,
                'hands': hands,
                'denomination': denom_value,
                'ultimate_x': ultimate_x,
                'super_triple_play': super_triple_play,
            }
        
        return None
    
    def get_menu_focus_rects(self) -> Dict[str, Optional[pygame.Rect]]:
        """
        Get rectangles for current menu focus indicators
        
        Returns:
            Dict with 'sidebar', 'center', 'denom' focus rectangles
        """
        focus_rects: Dict[str, Optional[pygame.Rect]] = {
            'sidebar': None,
            'center': None,
            'denom': None,
            'ultimate_x_tabs': None,
            'controls': None,
        }
        
        if not hasattr(self, 'menu_focus'):
            self.menu_focus = 'center'
        
        if not hasattr(self, 'selected_center_idx'):
            self.selected_center_idx = 0
        
        # Track rectangles for items (set during rendering)
        if not hasattr(self, '_sidebar_item_rects'):
            self._sidebar_item_rects = []
        if not hasattr(self, '_center_item_rects'):
            self._center_item_rects = []
        if not hasattr(self, '_denom_item_rects'):
            self._denom_item_rects = []
        
        # Return currently focused item rectangle
        if self.menu_focus == 'sidebar' and self.selected_sidebar_idx < len(self._sidebar_item_rects):
            focus_rects['sidebar'] = self._sidebar_item_rects[self.selected_sidebar_idx]
        elif self.menu_focus == 'center' and self.selected_center_idx < len(self._center_item_rects):
            focus_rects['center'] = self._center_item_rects[self.selected_center_idx]
        elif self.menu_focus == 'denom' and self.selected_denom_idx < len(self._denom_item_rects):
            focus_rects['denom'] = self._denom_item_rects[self.selected_denom_idx]
        elif self.menu_focus == 'ultimate_x_tabs' and self.selected_ultimate_x_tab_idx < len(self._ultimate_x_tab_rects):
            focus_rects['ultimate_x_tabs'] = self._ultimate_x_tab_rects[self.selected_ultimate_x_tab_idx]
        elif self.menu_focus == 'controls':
            actions = self._get_enabled_control_actions()
            rects = {
                'atm': self.atm_button_rect,
                'launch_retropie': self.retropie_button_rect,
                'show_stats': self.stats_button_rect,
                'return_to_game': self.menu_back_button_rect,
            }
            if actions:
                focus_rects['controls'] = rects[actions[self.selected_control_idx % len(actions)]]
        
        return focus_rects

    def render(self, mouse_pos: Optional[Tuple[int, int]] = None, present: bool = True):
        """
        Render the menu based on current level

        Args:
            mouse_pos: Current mouse position for hover effects
        """
        # Clear screen with dark blue background
        self.screen.fill(self.colors.BG_DARK)

        # Render sections
        self._render_header()
        self._render_selection_stage_background()
        self._render_left_sidebar(mouse_pos)
        self._render_center_grid(mouse_pos)
        self._render_bottom_bar(mouse_pos)
        self._render_credits_display()

        if present:
            pygame.display.flip()
    
    def _render_header(self):
        """Render header with title and context"""
        if self.selected_variant == 'SLOTS':
            variant_display = self.game_data.get('SLOTS', {}).get('display_name', 'SLOTS')
            subtitle = 'Select Slot'
        else:
            variant_display = self.game_data['POKER']['variants'].get(self.selected_variant, {}).get('display_name', 'SINGLE\nPLAY')
            subtitle = 'Select Game'
        main_title = variant_display.replace('\n', ' ')
        
        # Main title
        title = self.font_title.render(main_title, True, self.colors.TEXT_RED)
        title_rect = title.get_rect(centerx=self.width // 2, top=20)
        self.screen.blit(title, title_rect)
        
        # Subtitle
        subtitle_text = self.font_small.render(subtitle, True, self.colors.TEXT_YELLOW)
        subtitle_rect = subtitle_text.get_rect(centerx=self.width // 2, top=90)
        self.screen.blit(subtitle_text, subtitle_rect)

    def _get_selection_stage_layout(self) -> Tuple[pygame.Rect, pygame.Rect, pygame.Rect]:
        """Get panel rectangles for the menu selection stage (sidebar + game grid)."""
        sidebar_x, sidebar_y, sidebar_width, grid_x, _, cols, tile_width, _, tile_spacing = self._get_menu_column_layout()
        grid_width = cols * tile_width + (cols - 1) * tile_spacing

        stage_top = sidebar_y - 12
        stage_bottom = self.height - 150
        stage_width = (grid_x + grid_width) - sidebar_x + 12
        stage_height = stage_bottom - stage_top
        stage_rect = pygame.Rect(sidebar_x - 8, stage_top, stage_width, stage_height)

        sidebar_lane_rect = pygame.Rect(
            stage_rect.x + 8,
            stage_rect.y + 8,
            sidebar_width + 12,
            stage_rect.height - 16,
        )

        grid_area_rect = pygame.Rect(
            grid_x - 8,
            stage_rect.y + 8,
            grid_width + 16,
            stage_rect.height - 16,
        )

        return stage_rect, sidebar_lane_rect, grid_area_rect

    def _get_sidebar_scroll_metrics(self, stage_rect: pygame.Rect) -> Tuple[int, int, int, int, int, int]:
        """Return sidebar layout metrics including max scroll range."""
        button_spacing = 10
        top_pad = 14
        bottom_pad = 14

        available_height = stage_rect.height - top_pad - bottom_pad
        item_count = max(1, len(self.sidebar_items))
        total_spacing = button_spacing * max(0, item_count - 1)

        if item_count <= 5:
            # Preserve the current roomy look when the list is short.
            button_height = (available_height - total_spacing) // item_count
            button_height = max(50, min(80, button_height))
        else:
            # Keep a stable, touch-friendly row height when scrolling is needed.
            button_height = 64

        content_height = top_pad + item_count * button_height + total_spacing + bottom_pad + 5
        max_scroll = max(0, content_height - stage_rect.height)

        return top_pad, bottom_pad, button_spacing, button_height, content_height, max_scroll

    def _clamp_sidebar_scroll(self, stage_rect: pygame.Rect) -> None:
        """Clamp the sidebar scroll offset to valid bounds."""
        _, _, _, _, _, max_scroll = self._get_sidebar_scroll_metrics(stage_rect)
        if max_scroll <= 0:
            self._sidebar_scroll_offset = 0.0
        else:
            self._sidebar_scroll_offset = max(0.0, min(float(max_scroll), self._sidebar_scroll_offset))

    def _ensure_sidebar_index_visible(self, index: int) -> None:
        """Auto-scroll sidebar so the requested item remains fully visible."""
        if not self.sidebar_items:
            self._sidebar_scroll_offset = 0.0
            return

        stage_rect, _, _ = self._get_selection_stage_layout()
        top_pad, _, button_spacing, button_height, _, max_scroll = self._get_sidebar_scroll_metrics(stage_rect)

        idx = max(0, min(index, len(self.sidebar_items) - 1))
        item_top = stage_rect.y + top_pad + idx * (button_height + button_spacing) + 5
        item_bottom = item_top + button_height

        visible_top = stage_rect.y + 8
        visible_bottom = stage_rect.bottom - 8

        # Keep selection in view when navigating via keyboard/buttons.
        if item_top - self._sidebar_scroll_offset < visible_top:
            self._sidebar_scroll_offset = item_top - visible_top
        elif item_bottom - self._sidebar_scroll_offset > visible_bottom:
            self._sidebar_scroll_offset = item_bottom - visible_bottom

        if max_scroll <= 0:
            self._sidebar_scroll_offset = 0.0
        else:
            self._sidebar_scroll_offset = max(0.0, min(float(max_scroll), self._sidebar_scroll_offset))

    def _build_sidebar_button_rects(self, stage_rect: pygame.Rect, sidebar_x: int, sidebar_width: int) -> List[pygame.Rect]:
        """Build sidebar button rects so border and item rendering stay visually aligned."""
        if not self.sidebar_items:
            self._sidebar_content_height = 0
            self._sidebar_scroll_offset = 0.0
            return []

        top_pad, _, button_spacing, button_height, content_height, max_scroll = self._get_sidebar_scroll_metrics(stage_rect)
        self._sidebar_content_height = content_height

        if max_scroll <= 0:
            self._sidebar_scroll_offset = 0.0
        else:
            self._sidebar_scroll_offset = max(0.0, min(float(max_scroll), self._sidebar_scroll_offset))

        rects: List[pygame.Rect] = []
        for i in range(len(self.sidebar_items)):
            y = stage_rect.y + top_pad + i * (button_height + button_spacing) - int(self._sidebar_scroll_offset)
            rects.append(pygame.Rect(sidebar_x, y + 5, sidebar_width, button_height))
        return rects

    def handle_pointer_down(self, pos: Tuple[int, int]) -> None:
        """Start sidebar swipe/drag tracking when pointer presses inside sidebar viewport."""
        if not self._sidebar_viewport_rect or not self._sidebar_viewport_rect.collidepoint(pos):
            self._sidebar_drag_active = False
            self._sidebar_drag_started = False
            self._sidebar_pointer_down_pos = None
            return

        self._sidebar_drag_active = True
        self._sidebar_drag_started = False
        self._sidebar_drag_start_y = float(pos[1])
        self._sidebar_drag_start_offset = float(self._sidebar_scroll_offset)
        self._sidebar_pointer_down_pos = pos

    def handle_pointer_move(self, pos: Tuple[int, int]) -> bool:
        """Update sidebar scroll while dragging; returns True when drag has started."""
        if not self._sidebar_drag_active:
            return False

        drag_delta = float(pos[1]) - self._sidebar_drag_start_y
        if abs(drag_delta) >= self._sidebar_touch_slop:
            self._sidebar_drag_started = True

        if self._sidebar_drag_started:
            stage_rect, _, _ = self._get_selection_stage_layout()
            self._sidebar_scroll_offset = self._sidebar_drag_start_offset - drag_delta
            self._clamp_sidebar_scroll(stage_rect)
            return True

        return False

    def handle_pointer_up(self, pos: Tuple[int, int]) -> Optional[Dict]:
        """Finish sidebar gesture: tap selects, drag only scrolls."""
        was_tracking_sidebar = self._sidebar_drag_active
        was_dragging = self._sidebar_drag_started

        self._sidebar_drag_active = False
        self._sidebar_drag_started = False
        self._sidebar_pointer_down_pos = None

        if was_tracking_sidebar and was_dragging:
            return None

        return self.handle_click(pos)

    def handle_pointer_wheel(self, delta_y: int, mouse_pos: Optional[Tuple[int, int]] = None) -> bool:
        """Scroll sidebar with wheel/trackpad (hidden scrollbar interaction)."""
        if delta_y == 0:
            return False

        if mouse_pos is None:
            mouse_pos = pygame.mouse.get_pos()

        if not self._sidebar_viewport_rect or not self._sidebar_viewport_rect.collidepoint(mouse_pos):
            return False

        stage_rect, _, _ = self._get_selection_stage_layout()
        old_offset = self._sidebar_scroll_offset
        self._sidebar_scroll_offset -= float(delta_y) * 48.0
        self._clamp_sidebar_scroll(stage_rect)
        return abs(self._sidebar_scroll_offset - old_offset) > 0.5

    def _render_selection_stage_background(self) -> None:
        """Render unified background and border only around selected sidebar button (or Ultimate X tab) + grid."""
        stage_rect, sidebar_lane_rect, grid_area_rect = self._get_selection_stage_layout()
        sidebar_x, _, sidebar_width, grid_x, _, _, _, _, _ = self._get_menu_column_layout()
        sidebar_button_rects = self._build_sidebar_button_rects(stage_rect, sidebar_x, sidebar_width)

        # Main container matching arcade cabinet style - dark blue background only.
        pygame.draw.rect(self.screen, (22, 28, 120), stage_rect, border_radius=28)

        # Sidebar rail and grid backgrounds are subtly tinted to separate zones.
        pygame.draw.rect(self.screen, (8, 12, 68), sidebar_lane_rect, border_radius=14)
        pygame.draw.rect(self.screen, (28, 34, 152), grid_area_rect, border_radius=16)

        # Draw border only around the selected element and the grid area.
        border_color = (255, 215, 0)
        border_width = 4

        # Determine which element to frame based on variant
        selected_element_rect = None
        use_ultimate_x_tab_frame = False

        if self._variant_has_hand_count_tabs(self.selected_variant) and hasattr(self, '_ultimate_x_tab_rects') and self._ultimate_x_tab_rects:
            # Ultimate X mode: frame the selected tab instead of sidebar button
            tab_idx = max(0, min(self.selected_ultimate_x_tab_idx, len(self._ultimate_x_tab_rects) - 1))
            selected_element_rect = self._ultimate_x_tab_rects[tab_idx]
            use_ultimate_x_tab_frame = True
        elif sidebar_button_rects:
            # Normal mode: frame the selected sidebar button
            selected_idx = max(0, min(self.selected_sidebar_idx, len(sidebar_button_rects) - 1))
            selected_element_rect = sidebar_button_rects[selected_idx]

        if selected_element_rect:
            # Create a frame that connects selected element to grid area
            sel_l = selected_element_rect.x - 4
            sel_t = selected_element_rect.y - 4
            sel_r = selected_element_rect.right + 4

            grid_l = grid_area_rect.x - 8
            grid_t = grid_area_rect.y
            grid_r = grid_area_rect.right + 8
            grid_b = grid_area_rect.bottom

            if use_ultimate_x_tab_frame:
                # Ultimate X tabs: frame only the tab top and the full grid.
                border_points = [
                    (sel_l, sel_t),
                    (sel_r, sel_t),
                    (sel_r, grid_t),
                    (grid_r, grid_t),
                    (grid_r, grid_b),
                    (grid_l, grid_b),
                    (grid_l, grid_t),
                    (sel_l, grid_t),
                    (sel_l, sel_t),
                ]
            else:
                # Sidebar buttons: frame only the selected button and connect it into the grid frame.
                sel_b = selected_element_rect.bottom + 4
                connector_top = max(grid_t, sel_t)
                connector_bottom = min(grid_b, sel_b)

                border_points = [
                    (sel_l, sel_t),
                    (sel_r, sel_t),
                    (sel_r, connector_top),
                    (grid_l, connector_top),
                    (grid_l, grid_t),
                    (grid_r, grid_t),
                    (grid_r, grid_b),
                    (grid_l, grid_b),
                    (grid_l, connector_bottom),
                    (sel_r, connector_bottom),
                    (sel_r, sel_b),
                    (sel_l, sel_b),
                    (sel_l, sel_t),
                ]

            # Draw the border outline
            pygame.draw.lines(self.screen, border_color, True, border_points, border_width)
    
    def _render_left_sidebar(self, mouse_pos: Optional[Tuple[int, int]]):
        """Render left sidebar with navigation items"""
        if not self.sidebar_items:
            return  # Don't render sidebar if no items to show

        sidebar_x, _, sidebar_width, _, _, _, _, _, _ = self._get_menu_column_layout()
        stage_rect, sidebar_lane_rect, _ = self._get_selection_stage_layout()
        self._sidebar_viewport_rect = sidebar_lane_rect.inflate(-4, -4)
        sidebar_rects = self._build_sidebar_button_rects(stage_rect, sidebar_x, sidebar_width)

        self._sidebar_item_rects = []
        old_clip = self.screen.get_clip()
        self.screen.set_clip(self._sidebar_viewport_rect)
        
        # Render sidebar items
        for i, item in enumerate(self.sidebar_items):
            rect = sidebar_rects[i] if i < len(sidebar_rects) else pygame.Rect(sidebar_x, stage_rect.y + 20, sidebar_width, 60)
            item.rect = rect
            self._sidebar_item_rects.append(rect)

            # Skip draw work for items fully outside the visible sidebar viewport.
            if not rect.colliderect(self._sidebar_viewport_rect):
                continue
            
            is_focus_hover = self.menu_focus == 'sidebar' and i == self.selected_sidebar_idx and item.enabled
            mouse_hover = (rect.collidepoint(mouse_pos) and item.enabled) if mouse_pos else False
            item.hovered = mouse_hover or is_focus_hover
            
            # Check if this item is the currently selected variant
            is_selected = item.item_id == self.selected_variant
            
            # Try to draw with custom image first
            image_drawn = self._draw_button_with_image(rect, 'sidebar', item.item_id,
                                                       hovered=item.hovered, disabled=not item.enabled)

            if image_drawn and not is_selected and item.enabled:
                # Keep non-selected buttons visible but muted in the background.
                dim_overlay = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
                dim_overlay.fill((20, 20, 32, 150))
                self.screen.blit(dim_overlay, rect.topleft)
                pygame.draw.rect(self.screen, (110, 110, 120), rect, width=2, border_radius=4)
            elif image_drawn and is_selected:
                pygame.draw.rect(self.screen, (255, 215, 0), rect, width=4, border_radius=4)
            
            if not image_drawn:
                # Fallback: Draw button with yellow arcade style
                if not item.enabled:
                    # Disabled appearance (gray)
                    pygame.draw.rect(self.screen, (80, 80, 80), rect, border_radius=4)
                    pygame.draw.rect(self.screen, (100, 100, 100), rect, width=2, border_radius=4)
                elif not is_selected:
                    # Enabled but de-emphasized: keep in background until selected.
                    fill = (36, 44, 90) if not item.hovered else (52, 60, 118)
                    pygame.draw.rect(self.screen, fill, rect, border_radius=4)
                    pygame.draw.rect(self.screen, (115, 115, 132), rect, width=2, border_radius=4)
                else:
                    # Yellow arcade button style
                    pygame.draw.rect(self.screen, (255, 215, 0), rect, border_radius=4)
                    
                    # 3D highlight effect
                    highlight_rect = pygame.Rect(rect.x + 2, rect.y + 2, rect.width - 4, 3)
                    pygame.draw.rect(self.screen, (255, 255, 200), highlight_rect)
                    
                    # 3D shadow effect
                    shadow_rect = pygame.Rect(rect.x + 2, rect.y + rect.height - 5, rect.width - 4, 3)
                    pygame.draw.rect(self.screen, (200, 160, 0), shadow_rect)
                    
                    # Border (thicker if selected or hovered)
                    border_width = 4 if is_selected else (3 if item.hovered else 2)
                    pygame.draw.rect(self.screen, (0, 0, 0), rect, width=border_width, border_radius=4)
                
                # Draw text (handle multi-line)
                lines = item.label.split('\n')
                button_height = rect.height
                line_step = 24 if button_height <= 60 else 30
                total_height = len(lines) * line_step
                start_y = rect.centery - total_height // 2
                
                if not item.enabled:
                    text_color = (120, 120, 120)
                elif not is_selected:
                    text_color = (155, 170, 185)
                else:
                    text_color = (0, 0, 0)
                
                for j, line in enumerate(lines):
                    font = self.font_small if button_height <= 60 else self.font_medium
                    text = font.render(line, True, text_color)
                    text_rect = text.get_rect(centerx=rect.centerx, top=start_y + j * line_step)
                    self.screen.blit(text, text_rect)
                
                # Draw "Coming Soon" for unimplemented items
                if not item.enabled:
                    soon_text = self.font_small.render("Coming Soon", True, (120, 120, 120))
                    soon_rect = soon_text.get_rect(centerx=rect.centerx, bottom=rect.bottom - 5)
                    self.screen.blit(soon_text, soon_rect)

            self.screen.set_clip(old_clip)

    
    def _render_center_grid(self, mouse_pos: Optional[Tuple[int, int]]):
        """Render grid of game tiles (only at Levels 2 and 3)"""
        if not self.center_items:
            return

        _, _, _, grid_x, grid_y, cols, tile_width, tile_height, tile_spacing = self._get_menu_column_layout()
        self._center_item_rects = []
        self._ultimate_x_tab_rects = []

        if self._variant_has_hand_count_tabs(self.selected_variant):
            grid_y = self._render_ultimate_x_tabs(mouse_pos, grid_x, grid_y, cols, tile_width, tile_spacing)
        
        # Render grid without sections (all variants use standard layout)
        for i, item in enumerate(self.center_items):
            row = i // cols
            col = i % cols
            
            x = grid_x + col * (tile_width + tile_spacing)
            y = grid_y + row * (tile_height + tile_spacing)
            
            rect = pygame.Rect(x, y, tile_width, tile_height)
            item.rect = rect
            self._center_item_rects.append(rect)
            
            is_focus_hover = self.menu_focus == 'center' and i == self.selected_center_idx and item.enabled
            mouse_hover = (rect.collidepoint(mouse_pos) and item.enabled) if mouse_pos else False
            item.hovered = mouse_hover or is_focus_hover
            
            # Try to draw with custom image first
            image_drawn = self._draw_button_with_image(rect, 'grid', item.item_id,
                                                       hovered=item.hovered, disabled=not item.enabled)
            
            if not image_drawn:
                self._render_game_tile_fallback(rect, item)

    def _render_ultimate_x_tabs(
        self,
        mouse_pos: Optional[Tuple[int, int]],
        grid_x: int,
        grid_y: int,
        cols: int,
        tile_width: int,
        tile_spacing: int,
    ) -> int:
        """Render Ultimate X play-count tabs above the game grid and return adjusted grid y."""
        labels = ['TRIPLE PLAY', 'FIVE PLAY', 'TEN PLAY']
        values = self.HAND_COUNT_TAB_VALUES
        tab_height = 52
        top_margin = 4
        bottom_margin = 14
        total_width = cols * tile_width + (cols - 1) * tile_spacing
        tab_spacing = 8
        tab_width = (total_width - tab_spacing * 2) // 3

        for i, (label, hands_value) in enumerate(zip(labels, values)):
            x = grid_x + i * (tab_width + tab_spacing)
            y = grid_y + top_margin
            rect = pygame.Rect(x, y, tab_width, tab_height)
            self._ultimate_x_tab_rects.append(rect)

            is_selected = self.selected_ultimate_x_hands == hands_value
            is_focus = self.menu_focus == 'ultimate_x_tabs' and i == self.selected_ultimate_x_tab_idx
            hovered = rect.collidepoint(mouse_pos) if mouse_pos else False

            tab_prefix = 'ultimate_x' if self.selected_variant == 'ULTIMATE_X' else 'super_triple_play'
            image_id = f'{tab_prefix}_{label.lower().replace(" ", "_")}'
            image_drawn = self._draw_button_with_image(rect, 'grid', image_id, hovered=is_focus or hovered, disabled=False)

            if not image_drawn:
                fill = (255, 215, 0) if (is_selected or is_focus) else (220, 180, 20)
                pygame.draw.rect(self.screen, fill, rect, border_radius=4)
                border_width = 4 if (is_selected or is_focus) else 2
                pygame.draw.rect(self.screen, (0, 0, 0), rect, width=border_width, border_radius=4)
                text = self.font_medium.render(label, True, (0, 0, 0))
                text_rect = text.get_rect(center=rect.center)
                self.screen.blit(text, text_rect)

        return grid_y + tab_height + top_margin + bottom_margin
    
    def _render_game_tile_fallback(self, rect: pygame.Rect, item: MenuItem):
        """Render fallback game tile appearance when no image is available"""
        x, y = rect.x, rect.y
        tile_width, tile_height = rect.width, rect.height
        
        if not item.enabled:
            # Disabled appearance (gray)
            pygame.draw.rect(self.screen, (80, 80, 80), rect, border_radius=4)
            pygame.draw.rect(self.screen, (100, 100, 100), rect, width=2, border_radius=4)
        else:
            # Yellow arcade button style
            pygame.draw.rect(self.screen, (255, 215, 0), rect, border_radius=4)
            
            # 3D highlight effect
            highlight_rect = pygame.Rect(x + 2, y + 2, tile_width - 4, 3)
            pygame.draw.rect(self.screen, (255, 255, 200), highlight_rect)
            
            # 3D shadow effect
            shadow_rect = pygame.Rect(x + 2, y + tile_height - 5, tile_width - 4, 3)
            pygame.draw.rect(self.screen, (200, 160, 0), shadow_rect)
            
            # Border (thicker if hovered)
            border_width = 3 if item.hovered else 2
            pygame.draw.rect(self.screen, (0, 0, 0), rect, width=border_width, border_radius=4)
        
        # Draw game name (handle multi-line)
        lines = item.label.split('\n')
        total_height = len(lines) * 28
        start_y = rect.centery - total_height // 2
        
        text_color = (0, 0, 0) if item.enabled else (120, 120, 120)
        
        for j, line in enumerate(lines):
            text = self.font_medium.render(line, True, text_color)
            text_rect = text.get_rect(centerx=rect.centerx, top=start_y + j * 28)
            self.screen.blit(text, text_rect)
        
        # Draw game type label
        game_type_label = 'SLOTS' if self.selected_variant == 'SLOTS' else 'POKER'
        poker_text = self.font_small.render(game_type_label, True, (0, 0, 0) if item.enabled else (120, 120, 120))
        poker_rect = poker_text.get_rect(centerx=rect.centerx, bottom=rect.bottom - 8)
        self.screen.blit(poker_text, poker_rect)
        
        # Draw "Coming Soon" for unimplemented games
        if not item.enabled:
            soon_text = self.font_small.render("Coming Soon", True, (120, 120, 120))
            soon_rect = soon_text.get_rect(centerx=rect.centerx, top=rect.top + 8)
            self.screen.blit(soon_text, soon_rect)

    def _get_menu_column_layout(self) -> Tuple[int, int, int, int, int, int, int, int, int]:
        """Calculate responsive 4-column layout: 1 sidebar + 3 game columns."""
        margin_left = 20
        margin_right = 20
        column_gap = 15
        total_columns = 4

        usable_width = self.width - margin_left - margin_right - column_gap * (total_columns - 1)
        column_width = max(90, usable_width // total_columns)

        sidebar_x = margin_left
        sidebar_y = 140
        sidebar_width = column_width

        grid_x = sidebar_x + sidebar_width + column_gap
        grid_y = 140
        cols = 3
        tile_width = column_width
        tile_height = 100
        tile_spacing = column_gap

        return sidebar_x, sidebar_y, sidebar_width, grid_x, grid_y, cols, tile_width, tile_height, tile_spacing
    
    def _render_navigation(self, mouse_pos: Optional[Tuple[int, int]]):
        """Render back button (only show when not at game type level)"""
        if self.current_level == MenuLevel.GAME_TYPES:
            return  # Kept for compatibility
        
        button_width = 80
        button_height = 50
        button_x = 20
        button_y = self.height - 230  # Position above denomination bar
        
        rect = pygame.Rect(button_x, button_y, button_width, button_height)
        self.back_button_rect = rect
        
        # Check hover
        hovered = mouse_pos and rect.collidepoint(mouse_pos)
        
        # Button color
        color = (100, 150, 200) if hovered else (80, 120, 180)
        border_color = self.colors.TEXT_WHITE if hovered else (150, 150, 150)
        
        # Draw button
        pygame.draw.rect(self.screen, color, rect, border_radius=8)
        pygame.draw.rect(self.screen, border_color, rect, width=3, border_radius=8)
        
        # Draw text
        text = self.font_medium.render("BACK", True, self.colors.TEXT_WHITE)
        text_rect = text.get_rect(center=rect.center)
        self.screen.blit(text, text_rect)
    
    def _render_bottom_bar(self, mouse_pos: Optional[Tuple[int, int]]):
        """Render unified bottom bar with all elements in a single horizontal row (matching game layout)"""
        # Match game button container height
        bar_height = 140
        bar_y = self.height - bar_height
        bar_x = 0
        bar_width = self.width
        
        # Background - darker panel
        bar_rect = pygame.Rect(bar_x, bar_y, bar_width, bar_height)
        pygame.draw.rect(self.screen, (20, 20, 60), bar_rect)
        
        # Top border line (like game layout)
        pygame.draw.line(self.screen, (255, 215, 0), (bar_x, bar_y), 
                        (bar_x + bar_width, bar_y), width=4)
        
        # Everything on one row, vertically centered
        content_y = bar_y + (bar_height // 2)
        
        # Button dimensions
        button_width = 140
        button_height = 60
        button_spacing = 15
        
        # 1. ATM button (left side)
        atm_x = bar_x + 20
        atm_y = bar_y + (bar_height - button_height) // 2
        atm_rect = pygame.Rect(atm_x, atm_y, button_width, button_height)
        self.atm_button_rect = atm_rect

        focused_action = None
        enabled_controls = self._get_enabled_control_actions()
        if self.menu_focus == 'controls' and enabled_controls:
            focused_action = enabled_controls[self.selected_control_idx % len(enabled_controls)]
        atm_hovered = bool(mouse_pos and atm_rect.collidepoint(mouse_pos)) or focused_action == 'atm'
        image_drawn = self._draw_button_with_image(atm_rect, 'bottom', 'atm', hovered=atm_hovered)
        
        if not image_drawn:
            pygame.draw.rect(self.screen, (20, 150, 90), atm_rect, border_radius=4)
            pygame.draw.rect(self.screen, (100, 255, 180), atm_rect, width=3 if atm_hovered else 2, border_radius=4)
            atm_text = self.font_medium.render("ATM", True, self.colors.TEXT_WHITE)
            self.screen.blit(atm_text, atm_text.get_rect(center=atm_rect.center))

        retropie_x = atm_rect.right + button_spacing
        retropie_rect = pygame.Rect(retropie_x, atm_y, button_width, button_height)
        self.retropie_button_rect = retropie_rect
        retropie_hovered = bool(mouse_pos and retropie_rect.collidepoint(mouse_pos)) or focused_action == 'launch_retropie'
        image_drawn = self._draw_button_with_image(
            retropie_rect,
            'bottom',
            'retropie',
            hovered=retropie_hovered,
        )

        if not image_drawn:
            pygame.draw.rect(self.screen, (185, 45, 45), retropie_rect, border_radius=4)
            pygame.draw.rect(
                self.screen,
                (255, 180, 90),
                retropie_rect,
                width=3 if retropie_hovered else 2,
                border_radius=4,
            )
            label = "EXIT" if config.RUNNING_FROM_RETROPIE else "RETROPIE"
            retropie_text = self.font_small.render(label, True, self.colors.TEXT_WHITE)
            self.screen.blit(retropie_text, retropie_text.get_rect(center=retropie_rect.center))
        
        # 2. Denomination coins (centered)
        coin_size = 85
        coin_spacing = 15
        
        # Calculate total width of all coins
        total_coins_width = len(self.denom_items) * coin_size + (len(self.denom_items) - 1) * coin_spacing
        
        # Start position to center the coins
        current_x = bar_x + (bar_width - total_coins_width) // 2
        
        for i, item in enumerate(self.denom_items):
            coin_center = (current_x + coin_size // 2, content_y)
            
            # Store rect for click detection
            rect = pygame.Rect(current_x, content_y - coin_size // 2, coin_size, coin_size)
            item.rect = rect
            
            is_focus_hover = self.menu_focus == 'denom' and i == self.selected_denom_idx
            mouse_hover = rect.collidepoint(mouse_pos) if mouse_pos else False
            item.hovered = mouse_hover or is_focus_hover
            
            # Determine coin state
            is_selected = (i == self.selected_denom_idx)
            
            # Try to draw with custom image first
            image_drawn = self._draw_coin_with_image(coin_center, item.label, coin_size,
                                                     hovered=item.hovered, selected=is_selected)
            
            if not image_drawn:
                # Fallback: Draw coin programmatically
                # Coin appearance
                if is_selected:
                    outer_color = self.colors.ACCENT_GOLD
                    border_color = self.colors.TEXT_WHITE
                    inner_color = (200, 160, 20)
                    border_width = 4
                elif item.hovered:
                    outer_color = (255, 230, 50)
                    border_color = self.colors.TEXT_WHITE
                    inner_color = (220, 180, 40)
                    border_width = 3
                else:
                    outer_color = (220, 180, 20)
                    border_color = (180, 140, 0)
                    inner_color = (180, 140, 10)
                    border_width = 3
                
                # Draw coin
                pygame.draw.circle(self.screen, outer_color, coin_center, coin_size // 2, 0)
                pygame.draw.circle(self.screen, border_color, coin_center, coin_size // 2, border_width)
                pygame.draw.circle(self.screen, inner_color, coin_center, coin_size // 2 - 5, 0)
                
                # Denomination text
                text_size = 28 if len(item.label) <= 3 else 24
                text_font = pygame.font.Font(None, text_size)
                text = text_font.render(item.label, True, self.colors.TEXT_BLACK)
                text_rect = text.get_rect(center=coin_center)
                self.screen.blit(text, text_rect)
            
            current_x += coin_size + coin_spacing
        
        # 3. Stats button (right side, left of back button)
        stats_x = bar_x + bar_width - (button_width * 2) - button_spacing - 20
        stats_y = bar_y + (bar_height - button_height) // 2
        stats_rect = pygame.Rect(stats_x, stats_y, button_width, button_height)
        self.stats_button_rect = stats_rect
        
        stats_available = self._is_stats_available()
        stats_hovered = bool(mouse_pos and stats_rect.collidepoint(mouse_pos) and stats_available) or focused_action == 'show_stats'
        stats_disabled = not stats_available
        
        # Try to draw stats button with custom image first
        image_drawn = self._draw_button_with_image(stats_rect, 'bottom', 'stats',
                                                   hovered=stats_hovered, disabled=stats_disabled)
        
        if not image_drawn:
            if stats_available:
                # Fallback: Yellow arcade button style
                pygame.draw.rect(self.screen, (255, 215, 0), stats_rect, border_radius=4)

                # 3D highlight effect
                highlight_rect = pygame.Rect(stats_x + 2, stats_y + 2, button_width - 4, 3)
                pygame.draw.rect(self.screen, (255, 255, 200), highlight_rect)

                # 3D shadow effect
                shadow_rect = pygame.Rect(stats_x + 2, stats_y + button_height - 5, button_width - 4, 3)
                pygame.draw.rect(self.screen, (200, 160, 0), shadow_rect)

                # Border
                border_width = 3 if stats_hovered else 2
                pygame.draw.rect(self.screen, (0, 0, 0), stats_rect, width=border_width, border_radius=4)
                stats_text_color = (0, 0, 0)
            else:
                pygame.draw.rect(self.screen, (80, 80, 80), stats_rect, border_radius=4)
                pygame.draw.rect(self.screen, (100, 100, 100), stats_rect, width=2, border_radius=4)
                stats_text_color = (120, 120, 120)

            stats_text = self.font_medium.render("STATS", True, stats_text_color)
            stats_text_rect = stats_text.get_rect(center=stats_rect.center)
            self.screen.blit(stats_text, stats_text_rect)
        
        # 4. Back button (right side)
        back_x = bar_x + bar_width - button_width - 20
        back_y = bar_y + (bar_height - button_height) // 2
        back_rect = pygame.Rect(back_x, back_y, button_width, button_height)
        self.menu_back_button_rect = back_rect
        
        back_available = self._is_back_available()
        back_hovered = bool(mouse_pos and back_rect.collidepoint(mouse_pos) and back_available) or focused_action == 'return_to_game'
        
        # Try to draw with custom image first
        image_drawn = self._draw_button_with_image(back_rect, 'bottom', 'back',
                                                   hovered=back_hovered, disabled=not back_available)
        
        if not image_drawn:
            if back_available:
                # Fallback: Yellow arcade button style
                pygame.draw.rect(self.screen, (255, 215, 0), back_rect, border_radius=4)

                # 3D highlight effect
                highlight_rect = pygame.Rect(back_x + 2, back_y + 2, button_width - 4, 3)
                pygame.draw.rect(self.screen, (255, 255, 200), highlight_rect)

                # 3D shadow effect
                shadow_rect = pygame.Rect(back_x + 2, back_y + button_height - 5, button_width - 4, 3)
                pygame.draw.rect(self.screen, (200, 160, 0), shadow_rect)

                # Border
                border_width = 3 if back_hovered else 2
                pygame.draw.rect(self.screen, (0, 0, 0), back_rect, width=border_width, border_radius=4)
                back_text_color = (0, 0, 0)
            else:
                pygame.draw.rect(self.screen, (80, 80, 80), back_rect, border_radius=4)
                pygame.draw.rect(self.screen, (100, 100, 100), back_rect, width=2, border_radius=4)
                back_text_color = (120, 120, 120)

            back_text = self.font_medium.render("BACK", True, back_text_color)
            back_text_rect = back_text.get_rect(center=back_rect.center)
            self.screen.blit(back_text, back_text_rect)
    
    def _render_credits_display(self):
        """Render the denomination-independent cash balance on the main menu."""
        # Position above the bottom bar, with extra lift so it clears the stage border.
        bar_height = 140
        info_y = self.height - bar_height - 104
        side_padding = 24
        
        balance_text = f"${self.current_balance_cents / 100:.2f}"
        self.credits_rect = render_credits_win_display(self.screen, "BALANCE", balance_text,
                                                       self.width - side_padding, info_y, right_align=True)
    
    def handle_click(self, pos: Tuple[int, int]) -> Optional[Dict]:
        """
        Handle mouse click on menu
        
        Args:
            pos: Mouse click position
            
        Returns:
            Dictionary with final selection when a game is selected,
            or action dictionary for cashout/back, or None otherwise
        """
        # Check credits display for toggle
        if hasattr(self, 'credits_rect') and self.credits_rect:
            if self.credits_rect.collidepoint(pos):
                self.show_credits_as_dollars = not self.show_credits_as_dollars
                return None
        
        # Check control bar buttons (ATM, RetroPie, stats, and back)
        if self.atm_button_rect and self.atm_button_rect.collidepoint(pos):
            return {'action': 'atm'}

        if self.retropie_button_rect and self.retropie_button_rect.collidepoint(pos):
            return {'action': 'launch_retropie'}
        
        if hasattr(self, 'stats_button_rect') and self.stats_button_rect:
            if self.stats_button_rect.collidepoint(pos):
                if not self._is_stats_available():
                    return {'action': 'disabled'}
                return {'action': 'show_stats'}
        
        if hasattr(self, 'menu_back_button_rect') and self.menu_back_button_rect:
            if self.menu_back_button_rect.collidepoint(pos):
                # Return to game only when a resumable game context exists.
                if self._is_back_available():
                    return {'action': 'return_to_game'}
                return {'action': 'disabled'}
        
        # Check BACK button (navigation) - removed, using control bar back button instead
        # if self.current_level != MenuLevel.GAME_TYPES and hasattr(self, 'back_button_rect'):
        #     if self.back_button_rect.collidepoint(pos):
        #         self.go_back()
        #         return None
        
        # Check sidebar items (play type / variant selection)
        for i, item in enumerate(self.sidebar_items):
            if item.rect and item.rect.collidepoint(pos):
                if item.enabled:
                    self.select_variant(item.item_id)
                    return None
                return {'action': 'disabled'}

        # Check play-count top tabs (Ultimate X and Super Triple Play)
        if self._variant_has_hand_count_tabs(self.selected_variant):
            for i, rect in enumerate(self._ultimate_x_tab_rects):
                if rect.collidepoint(pos):
                    self.selected_ultimate_x_tab_idx = i
                    self.selected_ultimate_x_hands = self.HAND_COUNT_TAB_VALUES[i]
                    self._update_sidebar_and_center()
                    return None
        
        # Check center items (games)
        for i, item in enumerate(self.center_items):
            if item.rect and item.rect.collidepoint(pos):
                if item.enabled:
                    self.selected_game_idx = i
                    return self.get_final_selection()
                return {'action': 'disabled'}
        
        # Check denomination buttons
        for i, item in enumerate(self.denom_items):
            if item.rect and item.rect.collidepoint(pos):
                self.selected_denom_idx = i
                self.current_denomination = item.value  # Update current denomination
                return None
        
        return None
    
    def select_game_type(self, game_type_id: str):
        """
        Select a game type and move to appropriate level
        
        Args:
            game_type_id: ID of game type (e.g., 'POKER', 'SLOTS')
        """
        # Compatibility API: selecting game type keeps poker and defaults to single play
        self.selected_game_type = 'POKER'
        self.selected_variant = 'SINGLE_PLAY'
        self.current_level = MenuLevel.GAMES
        self.selected_game_idx = None
        self._update_sidebar_and_center()
    
    def select_variant(self, variant_id: str):
        """Select a variant and move to games level"""
        if variant_id == 'SLOTS':
            if not self.game_data.get('SLOTS', {}).get('enabled', True):
                return
        else:
            variant_data = self.game_data.get('POKER', {}).get('variants', {}).get(variant_id, {})
            if not variant_data.get('enabled', True):
                return

        self.selected_variant = variant_id
        self.current_level = MenuLevel.GAMES
        self.selected_game_idx = None  # Reset game selection
        if not self._variant_has_hand_count_tabs(variant_id) and self.menu_focus == 'ultimate_x_tabs':
            self.menu_focus = 'center'
        self._update_sidebar_and_center()
    
    def go_back(self):
        """Navigate back to previous level"""
        # Flat menu flow: keep current play type, clear selected game
        self.current_level = MenuLevel.GAMES
        self.selected_game_idx = None
        self._update_sidebar_and_center()
    
    def get_current_selection(self) -> Dict:
        """Get current menu selections"""
        variant_data = {}
        hands = 1
        ultimate_x = False
        super_triple_play = False
        game_type = 'SLOTS' if self.selected_variant == 'SLOTS' else 'POKER'

        if game_type == 'POKER' and self.selected_variant:
            variant_data = self.game_data['POKER']['variants'].get(self.selected_variant, {})
            hands = variant_data.get('hands', 1)
            ultimate_x = variant_data.get('ultimate_x', False)
            super_triple_play = variant_data.get('super_triple_play', False)
            
            # For Ultimate X with sections, get hand count from selected game item
            if self.selected_game_idx is not None and self.center_items:
                game_item = self.center_items[self.selected_game_idx]
                hands = getattr(game_item, 'hands', hands)
                ultimate_x = getattr(game_item, 'ultimate_x', ultimate_x)
                super_triple_play = getattr(game_item, 'super_triple_play', super_triple_play)
        
        return {
            'game_type': game_type,
            'variant': self.selected_variant,
            'variant_display': variant_data.get('display_name', ''),
            'hands': hands,
            'game': self.center_items[self.selected_game_idx].value if self.selected_game_idx is not None and self.center_items else None,
            'denomination': self.denom_items[self.selected_denom_idx].value,
            'ultimate_x': ultimate_x,
            'super_triple_play': super_triple_play,
        }
    
    def get_final_selection(self) -> Dict:
        """Get final game configuration when START is clicked"""
        if self.current_level != MenuLevel.GAMES or self.selected_game_idx is None:
            return None
        
        game_item = self.center_items[self.selected_game_idx]
        
        # Get hand count and ultimate_x flag from the MenuItem
        # (These are set in _update_sidebar_and_center based on the selected variant)
        hands = getattr(game_item, 'hands', 1)
        ultimate_x = getattr(game_item, 'ultimate_x', False)
        super_triple_play = getattr(game_item, 'super_triple_play', False)
        
        return {
            'game_type': getattr(game_item, 'game_type', 'POKER'),
            'variant': game_item.value,  # Game variant (Jacks or Better, etc.)
            'hands': hands,  # Number of hands (1, 3, 5, or 10)
            'denomination': self.denom_items[self.selected_denom_idx].value,
            'ultimate_x': ultimate_x,  # Whether Ultimate X is enabled
            'super_triple_play': super_triple_play,
        }

    def _variant_has_hand_count_tabs(self, variant_id: Optional[str]) -> bool:
        """Return True when the selected variant uses top hand-count tabs."""
        return variant_id in {'ULTIMATE_X', 'SUPER_TRIPLE_PLAY'}
