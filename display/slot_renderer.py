"""Renderer for classic 3-reel slot machines."""

from __future__ import annotations

import math
import os
from typing import Dict, List, Optional, Set, Tuple

import pygame

import config
from display.text_styles import render_credits_win_display
from display.format_utils import format_denomination_label, normalize_denom_id
from display.image_loader import ImageLoader
from display.click_handler_mixin import ClickHandlerMixin
from game.poker_game import GameState


class SlotRenderer(ClickHandlerMixin):
    """Render a classic single-line 3-wheel slot machine cabinet."""

    SLOT_SYMBOL_ART_FILENAMES: Dict[str, Tuple[str, ...]] = {
        "BAR": ("bar.png",),
        "2BAR": ("double_bar.png", "2bar.png"),
        "3BAR": ("triple_bar.png", "3bar.png"),
        "CHERRY": ("cherry.png",),
        "SEVEN": ("red_7.png", "seven.png"),
        "RED7": ("red_7.png", "seven.png"),
        "BLUE7": ("blue_7.png", "seven.png", "red_7.png"),
        "BLACK7": ("black_7.png", "seven.png", "red_7.png"),
        "DOUBLE_DIAMOND": ("double_diamond.png", "double-diamond.png"),
        "PINBALL": ("pinball.png", "pinball_logo.png"),
        "TOP_DOLLAR": ("top_dollar.png", "double_top_dollar.png"),
        # Black Stallion symbols
        "LEMON": ("lemon.png",),
        "ORANGE": ("orange.png",),
        "PLUM": ("plum.png",),
        "WILD": ("wild.png",),
        "STALLION": ("stallion.png", "black_stallion.png"),
    }

    BONUS_BOARD_BASE_SIZE: Tuple[int, int] = (840, 600)

    BONUS_POCKET_LAYOUT: Dict[str, Tuple[float, float, int]] = {
        "C15": (0.40, 0.20, 15),
        "C25": (0.62, 0.21, 25),
        "C40": (0.31, 0.36, 40),
        "C80": (0.53, 0.36, 80),
        "C60": (0.70, 0.36, 60),
        "C100": (0.36, 0.52, 100),
        "C5": (0.54, 0.52, 5),
        "C10": (0.70, 0.52, 10),
        "B25": (0.38, 0.73, 25),
        "B50": (0.45, 0.78, 50),
        "B100": (0.55, 0.79, 100),
        "B500": (0.66, 0.77, 500),
        "B1000": (0.74, 0.71, 1000),
    }
    BONUS_POCKET_ORDER = (
        "C15",
        "C25",
        "C40",
        "C80",
        "C60",
        "C100",
        "C5",
        "C10",
        "B25",
        "B50",
        "B100",
        "B500",
        "B1000",
    )

    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.width = screen.get_width()
        self.height = screen.get_height()

        pygame.font.init()
        self.font_title = pygame.font.Font(None, 72)
        self.font_large = pygame.font.Font(None, 52)
        self.font_medium = pygame.font.Font(None, 38)
        self.font_small = pygame.font.Font(None, 28)
        self.font_button_bold = pygame.font.Font(None, 32)

        self.view_mode = "GAME"
        self.disabled_button_keys: set[str] = set()
        self.focused_control_key = "DEAL DRAW"
        self.speed_idx = 1

        self.button_rects: Dict[str, pygame.Rect] = {}
        self.coin_rect: Optional[pygame.Rect] = None
        self.credits_rect: Optional[pygame.Rect] = None
        self.show_credits_as_dollars = False

        self._sound_manager = None
        self._tutorial = None
        self._advanced = None

        self.bottom_bar_height = 140

        self.project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.coin_assets_dir = os.path.join(self.project_root, "assets", "coins")
        self.pinball_assets_dir = os.path.join(self.project_root, "assets", "pinball_bonus")
        self.slot_assets_dir = os.path.join(self.project_root, "assets", "slots")
        self.legacy_artwork_dir = os.path.join(self.project_root, "artwork")
        self._coin_image_loader = ImageLoader()  # Consolidated image loader
        self._bonus_image_loader = ImageLoader()  # Consolidated image loader
        self._slot_symbol_image_loader = ImageLoader()  # Consolidated image loader
        
        # Payline animation state
        self._payline_current_index = 0  # Index in winning_lines list
        self._payline_display_timer = 0.0  # Time displaying current line
        self._payline_blink_timer = 0.0  # Time for blink cycle
        self._payline_visible = True  # Blink state
        self._last_winning_lines = []  # Cache of winning lines

    def set_sound_manager(self, sound_manager) -> None:
        self._sound_manager = sound_manager

    def set_tutorial(self, tutorial) -> None:
        self._tutorial = tutorial

    def set_advanced_features_viewer(self, viewer) -> None:
        self._advanced = viewer

    def set_paytable_viewer(self, _viewer) -> None:
        """Compatibility no-op."""

    def handle_paytable_input(self, _key) -> None:
        """Compatibility no-op."""

    def handle_tutorial_input(self, _key) -> None:
        """Compatibility no-op."""

    def is_special_view_exit_clicked(self, _pos: Tuple[int, int]) -> bool:
        return False

    # Click detection methods are provided by ClickHandlerMixin

    def get_clicked_card(self, pos: Tuple[int, int], hand_index: int = 0):
        """Slots have no card interactions."""
        return None

    def render(self, game) -> None:
        self.screen.fill((18, 22, 34))

        if self.view_mode == "PAYS":
            self._render_pays_view(game)
            self._render_bottom_buttons(game)
        elif self.view_mode == "HELP":
            self._render_help_screen(game)
            self._render_bottom_buttons(game)
        else:
            if getattr(game, "bonus_mode_active", False):
                self._render_bonus_mode(game)
            else:
                self._render_reels(game)
                self._render_payline(game)
            self._render_bottom_info(game)
            self._render_bottom_buttons(game)

        pygame.display.flip()

    def _render_bonus_win_indicator(self, game) -> None:
        """Show BONUS WIN indicator and win name above reels."""
        # Show BONUS WIN indicator while pinball bonus is active.
        if getattr(game, "bonus_mode_active", False):
            bonus_text = self.font_large.render("BONUS WIN!", True, (255, 60, 60))
            bonus_rect = bonus_text.get_rect(centerx=self.width // 2, top=40)
            self.screen.blit(bonus_text, bonus_rect)
        
        if game.win_name:
            win_text = self.font_medium.render(f"{game.win_name}", True, (60, 255, 140))
            win_rect = win_text.get_rect(centerx=self.width // 2, top=40)
            self.screen.blit(win_text, win_rect)

    def _render_bonus_mode(self, game) -> None:
        if str(getattr(game, "variant", "")).lower() == "double top dollar":
            self._render_top_dollar_bonus(game)
            return

        board = self._get_bonus_board_rect()

        used_board_asset = self._render_bonus_board_background(board)
        if not used_board_asset:
            pygame.draw.rect(self.screen, (128, 18, 22), board, border_radius=18)
            pygame.draw.rect(self.screen, (229, 176, 48), board, width=5, border_radius=18)

            circle_center = (board.x + 490, board.y + 260)
            circle_radius = 200
            pygame.draw.circle(self.screen, (42, 30, 94), circle_center, circle_radius)
            pygame.draw.circle(self.screen, (77, 112, 255), circle_center, circle_radius, 5)
            pygame.draw.circle(self.screen, (34, 24, 74), circle_center, 130)

        self._render_bonus_pockets(game, board)
        self._render_bonus_status(game, board)
        self._render_bonus_ball(game, board)
        self._render_bonus_board_overlay(board)

    def _render_top_dollar_bonus(self, game) -> None:
        """Render the physical-style credit and multiplier lamp panel."""
        board = pygame.Rect(0, 0, self.width, self.height - self.bottom_bar_height)
        self.screen.fill((33, 10, 20))

        panel = board.inflate(-max(16, int(self.width * 0.05)), -8)
        pygame.draw.rect(self.screen, (59, 15, 27), panel, border_radius=6)
        pygame.draw.rect(self.screen, (194, 145, 53), panel, width=4, border_radius=6)
        for y in range(panel.top + 8, panel.bottom - 8, 20):
            pygame.draw.line(self.screen, (71, 20, 35), (panel.left + 6, y), (panel.right - 6, y), 1)

        title_font = pygame.font.Font(None, max(31, min(58, int(board.height * 0.13))))
        title_shadow = title_font.render("DOUBLE TOP DOLLAR", True, (34, 5, 12))
        title = title_font.render("DOUBLE TOP DOLLAR", True, (244, 216, 93))
        title_rect = title.get_rect(centerx=board.centerx, top=7)
        self.screen.blit(title_shadow, title_rect.move(2, 3))
        self.screen.blit(title, title_rect)

        lamp_values = tuple(getattr(game, "BONUS_CREDIT_LAMPS", (1000, 5, 20, 10, 50, 10, 5, 20, 100, 50)))
        lit_credit_mask = int(getattr(game, "bonus_lit_credit_mask", 0))
        multiplier_mask = int(getattr(game, "bonus_lit_multiplier_mask", 0))
        reveal_active = not bool(getattr(game, "bonus_offer_pending", False))
        reveal_stage = str(getattr(game, "_bonus_phase", ""))
        pulse = 0.78 + 0.22 * math.sin(pygame.time.get_ticks() * 0.016) if not reveal_active else 1.0

        matrix_top = title_rect.bottom + 2
        meter_height = 32
        matrix_bottom = board.bottom - meter_height - 8
        matrix_height = max(190, matrix_bottom - matrix_top)
        center_x = board.centerx
        spread_x = min(int(panel.width * 0.28), 215)
        middle_spread = min(int(panel.width * 0.18), 145)
        lamp_width = min(128, max(76, int(panel.width * 0.17)))
        lamp_height = min(52, max(34, int(matrix_height * 0.19)))

        positions = (
            (center_x, matrix_top + int(matrix_height * 0.08)),
            (center_x - middle_spread, matrix_top + int(matrix_height * 0.32)),
            (center_x, matrix_top + int(matrix_height * 0.30)),
            (center_x + middle_spread, matrix_top + int(matrix_height * 0.32)),
            (center_x - spread_x, matrix_top + int(matrix_height * 0.56)),
            (center_x, matrix_top + int(matrix_height * 0.54)),
            (center_x + spread_x, matrix_top + int(matrix_height * 0.56)),
            (center_x - middle_spread, matrix_top + int(matrix_height * 0.79)),
            (center_x + middle_spread, matrix_top + int(matrix_height * 0.79)),
            (center_x, matrix_top + int(matrix_height * 0.89)),
        )

        multiplier_size = max(40, min(62, int(matrix_height * 0.23)))
        multiplier_y = matrix_top + int(matrix_height * 0.10)
        self._render_top_dollar_multiplier(
            (center_x - spread_x, multiplier_y), multiplier_size, bool(multiplier_mask & 1), pulse
        )
        self._render_top_dollar_multiplier(
            (center_x + spread_x, multiplier_y), multiplier_size, bool(multiplier_mask & 2), pulse
        )

        for index, (value, center) in enumerate(zip(lamp_values, positions)):
            top_award = index == 0
            width = int(lamp_width * 1.25) if top_award else lamp_width
            height = int(lamp_height * 1.12) if top_award else lamp_height
            self._render_top_dollar_credit_lamp(
                value, center, (width, height), bool(lit_credit_mask & (1 << index)), pulse, top_award
            )

        offers_left = max(0, int(getattr(game, "MAX_BONUS_OFFERS", 4)) - int(getattr(game, "bonus_offer_number", 1)))
        current_offer = int(getattr(game, "bonus_current_offer", 0))
        meter_width = min(490, panel.width * 2 // 3)
        meter = pygame.Rect(center_x - meter_width // 2, board.bottom - meter_height - 4, meter_width, meter_height)
        pygame.draw.rect(self.screen, (4, 23, 25), meter, border_radius=4)
        pygame.draw.rect(self.screen, (79, 190, 181), meter, width=2, border_radius=4)
        meter_font = pygame.font.Font(None, max(20, int(meter.height * 0.8)))
        base_offer = int(getattr(game, "bonus_base_offer", 0))
        if reveal_stage == "credit_reveal":
            offer_text = "CREDIT TOTAL  ---"
        elif reveal_stage == "multiplier_reveal":
            offer_text = f"CREDIT TOTAL  {base_offer}"
        else:
            multiplier = 2 ** int(multiplier_mask.bit_count())
            if multiplier > 1:
                offer_text = f"OFFER  {base_offer} x{multiplier} = {current_offer}"
            else:
                offer_text = f"CURRENT OFFER  {current_offer}"
        left_text = f"OFFERS LEFT  {offers_left}"
        self.screen.blit(meter_font.render(offer_text, True, (83, 255, 218)), (meter.left + 12, meter.top + 5))
        right_surface = meter_font.render(left_text, True, (83, 255, 218))
        self.screen.blit(right_surface, right_surface.get_rect(right=meter.right - 12, top=meter.top + 5))

    def _render_top_dollar_credit_lamp(
        self,
        value: int,
        center: Tuple[int, int],
        size: Tuple[int, int],
        lit: bool,
        pulse: float,
        top_award: bool,
    ) -> None:
        rect = pygame.Rect(0, 0, *size)
        rect.center = center
        if lit:
            glow = pygame.Surface((rect.width + 24, rect.height + 20), pygame.SRCALPHA)
            pygame.draw.rect(glow, (255, 235, 117, int(125 * pulse)), glow.get_rect(), border_radius=9)
            self.screen.blit(glow, glow.get_rect(center=center))

        face_color = (251, 239, 182) if lit else (70, 45, 50)
        border_color = (255, 207, 45) if lit else (104, 67, 59)
        pygame.draw.rect(self.screen, (23, 8, 13), rect.move(4, 5), border_radius=4)
        pygame.draw.rect(self.screen, face_color, rect, border_radius=4)
        pygame.draw.rect(self.screen, border_color, rect, width=3, border_radius=4)

        font_size = max(24, int(rect.height * (0.74 if top_award else 0.68)))
        value_font = pygame.font.Font(None, font_size)
        text_color = (139, 24, 39) if lit else (106, 77, 80)
        value_surface = value_font.render(str(value), True, text_color)
        value_y = rect.centery - (3 if rect.height >= 44 else 0)
        self.screen.blit(value_surface, value_surface.get_rect(center=(rect.centerx, value_y)))

        if rect.height >= 44:
            label_font = pygame.font.Font(None, 14)
            label_color = (35, 57, 64) if lit else (75, 66, 68)
            label = label_font.render("CREDITS", True, label_color)
            self.screen.blit(label, label.get_rect(centerx=rect.centerx, bottom=rect.bottom - 2))

    def _render_top_dollar_multiplier(
        self,
        center: Tuple[int, int],
        size: int,
        lit: bool,
        pulse: float,
    ) -> None:
        diamond = pygame.Surface((size, size), pygame.SRCALPHA)
        points = ((size // 2, 1), (size - 2, size // 2), (size // 2, size - 2), (1, size // 2))
        fill = (247, 207, 61) if lit else (57, 47, 67)
        rim = (255, 244, 156) if lit else (109, 82, 82)
        if lit:
            glow = pygame.Surface((size + 24, size + 24), pygame.SRCALPHA)
            pygame.draw.circle(glow, (255, 222, 61, int(130 * pulse)), glow.get_rect().center, size // 2 + 10)
            self.screen.blit(glow, glow.get_rect(center=center))
        pygame.draw.polygon(diamond, fill, points)
        pygame.draw.polygon(diamond, rim, points, 3)
        font = pygame.font.Font(None, max(28, int(size * 0.62)))
        text = font.render("2x", True, (194, 29, 48) if lit else (116, 91, 104))
        diamond.blit(text, text.get_rect(center=diamond.get_rect().center))
        self.screen.blit(diamond, diamond.get_rect(center=center))

    def _get_bonus_board_rect(self) -> pygame.Rect:
        base_w, base_h = self.BONUS_BOARD_BASE_SIZE
        target_ratio = base_w / base_h

        # Leave a small frame around the board and reserve bottom controls.
        top_margin = 10
        side_margin = 14
        bottom_margin = 8
        available_w = max(320, self.width - side_margin * 2)
        available_h = max(240, self.height - self.bottom_bar_height - top_margin - bottom_margin)

        available_ratio = available_w / available_h
        if available_ratio >= target_ratio:
            board_h = available_h
            board_w = int(board_h * target_ratio)
        else:
            board_w = available_w
            board_h = int(board_w / target_ratio)

        board_x = (self.width - board_w) // 2
        board_y = top_margin + (available_h - board_h) // 2
        return pygame.Rect(board_x, board_y, board_w, board_h)

    def _render_bonus_board_background(self, board: pygame.Rect) -> bool:
        return self._blit_bonus_asset_to_rect("playfield_base.png", board)

    def _render_bonus_board_overlay(self, board: pygame.Rect) -> None:
        self._blit_bonus_asset_to_rect("playfield_overlay.png", board)

    def _render_bonus_status(self, game, board: pygame.Rect) -> None:
        status_x = board.x + 24
        status_y = board.bottom - 172
        status_panel_rect = pygame.Rect(status_x - 10, status_y - 14, 320, 162)
        self._blit_bonus_asset_to_rect("ui_panel_metal.png", status_panel_rect)

        shots_panel = [
            "3rd CREDIT: 3 SHOTS",
            "2nd CREDIT: 2 SHOTS",
            "1st CREDIT: 1 SHOT",
        ]
        current_y = status_y
        for idx, line in enumerate(shots_panel):
            t = self.font_small.render(line, True, (246, 242, 226))
            self.screen.blit(t, (status_x, current_y + idx * 22))
        
        current_y += len(shots_panel) * 22

        shots_text = self.font_medium.render(
            f"SHOTS LEFT {game.bonus_shots_left}/{game.bonus_shots_total}",
            True,
            (255, 227, 130),
        )
        self.screen.blit(shots_text, (status_x, current_y))

        if getattr(game, "bonus_waiting_for_shot", False):
            prompt = self.font_medium.render("PRESS DEAL TO SHOOT", True, (255, 120, 80))
            self.screen.blit(prompt, (status_x, current_y + 30))

        total_text = self.font_large.render(f"BONUS {game.bonus_total_win}", True, (255, 220, 90))
        self.screen.blit(total_text, (status_x, current_y + 58))

        if game.bonus_last_award > 0:
            award_text = self.font_medium.render(f"LAST AWARD {game.bonus_last_award}", True, (255, 120, 80))
            self.screen.blit(award_text, (status_x, current_y + 106))

    def _render_bonus_pockets(self, game, board: pygame.Rect) -> None:
        for key, (nx, ny, _value) in self._get_bonus_pocket_layout(game).items():
            px = board.x + int(nx * board.width)
            py = board.y + int(ny * board.height)
            pocket_size = self._get_bonus_pocket_size(key)

            pocket_lit = game.bonus_last_pocket == key and game.bonus_last_award > 0
            if pocket_lit:
                self._render_bonus_pocket_glow((px, py))

            used_sprite = self._render_bonus_pocket_sprite(key, (px, py), pocket_lit, pocket_size)

            if not used_sprite:
                is_bottom = key.startswith("B")
                base_color = (196, 128, 36) if not is_bottom else (208, 146, 40)
                rim_color = (251, 212, 96)

                if pocket_lit:
                    base_color = (255, 96, 58)

                pocket_rect = pygame.Rect(
                    px - pocket_size[0] // 2,
                    py - pocket_size[1] // 2,
                    pocket_size[0],
                    pocket_size[1],
                )
                pygame.draw.ellipse(self.screen, base_color, pocket_rect)
                pygame.draw.ellipse(self.screen, rim_color, pocket_rect, 2)

        spring_base = self._get_bonus_board_point(board, self._get_bonus_spring_position(game))

        if self._render_bonus_spring_assets(spring_base):
            return

        pygame.draw.rect(
            self.screen,
            (66, 60, 80),
            (spring_base[0] - 14, spring_base[1] - 132, 28, 132),
            border_radius=6,
        )
        pygame.draw.line(self.screen, (205, 205, 220), (spring_base[0], spring_base[1] - 124), (spring_base[0], spring_base[1] - 10), 3)

    def _render_bonus_ball(self, game, board: pygame.Rect) -> None:
        ball_pos = getattr(game, "bonus_ball_position", None)
        if not ball_pos:
            return

        bx = board.x + int(ball_pos[0] * board.width)
        by = board.y + int(ball_pos[1] * board.height)
        if self._blit_centered_bonus_asset("ball.png", (bx, by), (48, 48)):
            self._blit_centered_bonus_asset("ball_specular.png", (bx - 4, by - 4), (18, 18))
            return

        pygame.draw.circle(self.screen, (210, 226, 255), (bx, by), 18)
        pygame.draw.circle(self.screen, (80, 110, 160), (bx, by), 18, 3)
        pygame.draw.circle(self.screen, (255, 255, 255), (bx - 5, by - 5), 5)

    def _render_bonus_pocket_sprite(
        self,
        pocket_key: str,
        center: Tuple[int, int],
        lit: bool,
        size: Tuple[int, int],
    ) -> bool:
        state = "lit" if lit else "off"
        if self._blit_centered_bonus_asset(f"pocket_{pocket_key}_{state}.png", center, size):
            return True

        # Temporary art alias: reuse C60 artwork for C80 until dedicated C80 art exists.
        if pocket_key == "C80" and self._blit_centered_bonus_asset(f"pocket_C60_{state}.png", center, size):
            return True

        return self._blit_centered_bonus_asset(f"pocket_{state}.png", center, size)

    def _get_bonus_pocket_size(self, pocket_key: str) -> Tuple[int, int]:
        if pocket_key.startswith("C"):
            return (108, 70)
        return (102, 66)

    def _render_bonus_pocket_glow(self, center: Tuple[int, int]) -> None:
        # Strong pulse makes lit pocket state obvious even with bright artwork.
        phase = pygame.time.get_ticks() * 0.012
        pulse = 0.5 + 0.5 * math.sin(phase)
        glow_w = 114
        glow_h = 70
        alpha = int(85 + 95 * pulse)

        glow_surface = pygame.Surface((glow_w, glow_h), pygame.SRCALPHA)
        pygame.draw.ellipse(glow_surface, (255, 224, 105, alpha), glow_surface.get_rect())
        inner_rect = pygame.Rect(16, 10, glow_w - 32, glow_h - 20)
        pygame.draw.ellipse(glow_surface, (255, 246, 190, min(230, alpha + 30)), inner_rect)
        self.screen.blit(glow_surface, glow_surface.get_rect(center=center))

    def _get_bonus_pocket_layout(self, game) -> Dict[str, Tuple[float, float, int]]:
        positions = getattr(game, "_bonus_pocket_positions", None)
        payouts = getattr(game, "BONUS_POCKETS", None)
        if not isinstance(positions, dict) or not isinstance(payouts, dict):
            return self.BONUS_POCKET_LAYOUT

        layout: Dict[str, Tuple[float, float, int]] = {}
        for key in self.BONUS_POCKET_ORDER:
            pos = positions.get(key)
            value = payouts.get(key)
            if pos is None or value is None:
                continue
            layout[key] = (float(pos[0]), float(pos[1]), int(value))
        return layout or self.BONUS_POCKET_LAYOUT

    def _render_bonus_spring_assets(self, spring_base: Tuple[int, int]) -> bool:
        spring_drawn = self._blit_centered_bonus_asset("spring.png", (spring_base[0], spring_base[1] - 69), (40, 156))
        handle_drawn = self._blit_centered_bonus_asset(
            "plunger_handle.png", (spring_base[0], spring_base[1] - 132), (36, 18)
        )
        return spring_drawn or handle_drawn

    def _get_bonus_spring_position(self, game) -> Tuple[float, float]:
        pos = getattr(game, "_bonus_spring_pos", None)
        if isinstance(pos, tuple) and len(pos) == 2:
            return (float(pos[0]), float(pos[1]))
        return (0.90, 0.89)

    def _get_bonus_board_point(self, board: pygame.Rect, normalized_pos: Tuple[float, float]) -> Tuple[int, int]:
        return (
            board.x + int(normalized_pos[0] * board.width),
            board.y + int(normalized_pos[1] * board.height),
        )

    def _blit_bonus_asset_to_rect(self, filename: str, target_rect: pygame.Rect) -> bool:
        image = self._load_bonus_image(filename, target_rect.width, target_rect.height)
        if image is None:
            return False
        self.screen.blit(image, target_rect.topleft)
        return True

    def _blit_centered_bonus_asset(self, filename: str, center: Tuple[int, int], size: Tuple[int, int]) -> bool:
        image = self._load_bonus_image(filename, size[0], size[1])
        if image is None:
            return False
        rect = image.get_rect(center=center)
        self.screen.blit(image, rect)
        return True

    def _load_bonus_image(self, filename: str, width: int, height: int) -> Optional[pygame.Surface]:
        """Load and cache bonus game image."""
        cache_key = (filename, width, height)
        path = os.path.join(self.pinball_assets_dir, filename)
        return self._bonus_image_loader.load_and_cache_image(path, width, height, cache_key)

    def _render_reels(self, game) -> None:
        self._render_bonus_win_indicator(game)
        
        # Detect if this is a 5-reel slot (like Black Stallion)
        num_reels = len(game.reels) if hasattr(game, 'reels') else 3
        
        if num_reels == 5:
            self._render_5_reels(game)
        else:
            self._render_3_reels(game)
    
    def _render_3_reels(self, game) -> None:
        """Render classic 3-reel slot machine."""
        frame_rect = pygame.Rect(self.width // 2 - 560, 80, 1120, 640)
        pygame.draw.rect(self.screen, (42, 48, 72), frame_rect, border_radius=20)
        pygame.draw.rect(self.screen, (220, 170, 30), frame_rect, width=6, border_radius=20)

        reel_width = 300
        symbol_height = 180  # Height per symbol position
        gap = 60
        start_x = self.width // 2 - ((reel_width * 3 + gap * 2) // 2)
        top_y = frame_rect.y + 50

        symbols = game.spin_buffer if game.is_animating() else game.reels
        is_animating = game.is_animating()

        for idx in range(3):
            center_symbol = symbols[idx]
            x = start_x + idx * (reel_width + gap)
            reel_stopped = game.is_reel_stopped(idx)
            
            # Draw 3 symbol positions: above, center (payline), below
            for row_offset in [-1, 0, 1]:
                y_pos = top_y + (row_offset + 1) * symbol_height
                symbol_rect = pygame.Rect(x, y_pos, reel_width, symbol_height)
                
                # Background for this symbol position
                pygame.draw.rect(self.screen, (245, 245, 245), symbol_rect, border_radius=12)
                pygame.draw.rect(self.screen, (24, 26, 34), symbol_rect, width=4, border_radius=12)
                
                # Get the appropriate symbol for this position
                if reel_stopped:
                    # When this reel has stopped, show locked symbols from reel strip
                    symbol = game.get_reel_symbol_at_offset(idx, row_offset)
                else:
                    # While still spinning, use synchronized animated symbols
                    symbol = game.get_spin_symbol_at_row(idx, row_offset)
                
                # Draw the symbol
                if self._draw_slot_symbol_with_art(symbol, symbol_rect):
                    continue

                # Format IGT Pinball symbol names for display
                display_text = self._format_symbol_display(symbol)
                if display_text:
                    font = pygame.font.Font(None, 56) if len(display_text) > 8 else pygame.font.Font(None, 72)
                    symbol_text = font.render(display_text, True, (20, 20, 20))
                    text_rect = symbol_text.get_rect(center=symbol_rect.center)
                    self.screen.blit(symbol_text, text_rect)
    
    def _render_5_reels(self, game) -> None:
        """Render 5-reel video slot machine (like Black Stallion)."""
        # Outer frame
        frame_rect = pygame.Rect(self.width // 2 - 640, 70, 1280, 660)
        pygame.draw.rect(self.screen, (42, 48, 72), frame_rect, border_radius=20)
        pygame.draw.rect(self.screen, (220, 170, 30), frame_rect, width=6, border_radius=20)

        reel_width = 220
        symbol_height = 180
        gap = 20
        start_x = self.width // 2 - ((reel_width * 5 + gap * 4) // 2)
        top_y = frame_rect.y + 50

        is_animating = game.is_animating()

        # Draw each reel (5 reels x 3 rows)
        for reel_idx in range(5):
            x = start_x + reel_idx * (reel_width + gap)
            reel_stopped = game.is_reel_stopped(reel_idx)
            
            # Draw 3 symbol rows for this reel
            for row in range(3):
                y_pos = top_y + row * symbol_height
                symbol_rect = pygame.Rect(x, y_pos, reel_width, symbol_height)
                
                # Background
                pygame.draw.rect(self.screen, (245, 245, 245), symbol_rect, border_radius=12)
                pygame.draw.rect(self.screen, (24, 26, 34), symbol_rect, width=4, border_radius=12)
                
                # Get symbol to display
                symbol = game.get_reel_symbol_at_row(reel_idx, row)
                
                # Draw the symbol
                if self._draw_slot_symbol_with_art(symbol, symbol_rect):
                    continue

                # Fallback text rendering
                display_text = self._format_symbol_display(symbol)
                if display_text:
                    font = pygame.font.Font(None, 48) if len(display_text) > 8 else pygame.font.Font(None, 56)
                    symbol_text = font.render(display_text, True, (20, 20, 20))
                    text_rect = symbol_text.get_rect(center=symbol_rect.center)
                    self.screen.blit(symbol_text, text_rect)
        
        # Draw hinges if present
        if hasattr(game, 'active_hinges') and game.active_hinges:
            self._render_hinges(game, start_x, top_y, reel_width, symbol_height, gap)
        
        # Draw hinge wild animation if active
        if hasattr(game, '_hinge_animation_active') and game._hinge_animation_active:
            self._render_hinge_wild_animation(game, start_x, top_y, reel_width, symbol_height, gap)
    
    def _render_hinges(self, game, start_x: int, top_y: int, reel_width: int, symbol_height: int, gap: int) -> None:
        """Render mechanical-looking hinges between reels."""
        for (between_reel, row) in game.active_hinges:
            # Calculate position between reels
            left_reel_x = start_x + between_reel * (reel_width + gap) + reel_width
            hinge_x = left_reel_x + gap // 2
            hinge_y = top_y + row * symbol_height + symbol_height // 2

            # Metal palette for a hardware hinge look.
            metal_dark = (86, 74, 48)
            metal_mid = (166, 136, 68)
            metal_light = (232, 199, 110)
            shadow = (20, 20, 20)

            plate_w = max(12, gap // 2 - 7)
            plate_h = 24
            plate_radius = 4

            left_plate = pygame.Rect(left_reel_x + 2, hinge_y - plate_h // 2, plate_w, plate_h)
            right_plate = pygame.Rect(hinge_x + 5, hinge_y - plate_h // 2, plate_w, plate_h)

            # Mount plates
            pygame.draw.rect(self.screen, metal_mid, left_plate, border_radius=plate_radius)
            pygame.draw.rect(self.screen, metal_mid, right_plate, border_radius=plate_radius)
            pygame.draw.rect(self.screen, metal_dark, left_plate, width=2, border_radius=plate_radius)
            pygame.draw.rect(self.screen, metal_dark, right_plate, width=2, border_radius=plate_radius)

            # Plate highlights
            pygame.draw.line(self.screen, metal_light, (left_plate.left + 2, left_plate.top + 3), (left_plate.right - 2, left_plate.top + 3), 2)
            pygame.draw.line(self.screen, metal_light, (right_plate.left + 2, right_plate.top + 3), (right_plate.right - 2, right_plate.top + 3), 2)

            # Hinge knuckles + pin (center barrel style)
            barrel_r = 8
            knuckle_offset = 5
            pygame.draw.circle(self.screen, metal_dark, (hinge_x, hinge_y - knuckle_offset), barrel_r)
            pygame.draw.circle(self.screen, metal_dark, (hinge_x, hinge_y + knuckle_offset), barrel_r)
            pygame.draw.circle(self.screen, metal_mid, (hinge_x, hinge_y), barrel_r + 1)
            pygame.draw.circle(self.screen, metal_dark, (hinge_x, hinge_y), barrel_r + 1, 2)

            # Pin through the barrel
            pin_rect = pygame.Rect(hinge_x - 2, hinge_y - 12, 4, 24)
            pygame.draw.rect(self.screen, metal_light, pin_rect, border_radius=2)
            pygame.draw.rect(self.screen, shadow, pin_rect, width=1, border_radius=2)

            # Tiny screw heads on plates
            for screw_x in (left_plate.centerx, right_plate.centerx):
                pygame.draw.circle(self.screen, metal_dark, (screw_x, hinge_y - 6), 2)
                pygame.draw.circle(self.screen, metal_dark, (screw_x, hinge_y + 6), 2)
    
    def _render_hinge_wild_animation(self, game, start_x: int, top_y: int, reel_width: int, symbol_height: int, gap: int) -> None:
        """Render hinge wild copying animation with visual effects."""
        if not hasattr(game, 'hinge_wilds_triggered') or not game.hinge_wilds_triggered:
            return

        progress = max(0.0, min(1.0, getattr(game, '_hinge_animation_progress', 0.0)))
        triggers = list(game.hinge_wilds_triggered)
        if not triggers:
            return

        # Contiguous hinges should fire in succession for suspense.
        segment = 1.0 / len(triggers)

        for idx, trigger in enumerate(triggers):
            if len(trigger) >= 4:
                from_reel, row, to_reel, copied_symbol = trigger
            else:
                from_reel, row, to_reel = trigger
                copied_symbol = "WILD"

            # Convert global progress into local per-trigger progress [0..1].
            start_t = idx * segment
            end_t = start_t + segment
            if progress <= start_t:
                local_progress = 0.0
            elif progress >= end_t:
                local_progress = 1.0
            else:
                local_progress = (progress - start_t) / segment

            # Add deliberate pause at destination for each flip.
            # First 72% of a segment moves, last 28% holds to build suspense.
            move_fraction = 0.72
            if local_progress <= 0.0:
                continue
            if local_progress >= move_fraction:
                motion_progress = 1.0
            else:
                motion_progress = local_progress / move_fraction

            # Skip drawing future triggers until their turn begins.
            if local_progress <= 0.0:
                continue
            # Calculate source and destination positions
            from_x = start_x + from_reel * (reel_width + gap) + reel_width // 2
            from_y = top_y + row * symbol_height + symbol_height // 2
            
            to_x = start_x + to_reel * (reel_width + gap) + reel_width // 2
            to_y = top_y + row * symbol_height + symbol_height // 2
            
            # Interpolate position
            current_x = int(from_x + (to_x - from_x) * motion_progress)
            current_y = int(from_y + (to_y - from_y) * motion_progress)
            
            # Draw glowing effect at hinge
            hinge_between = min(from_reel, to_reel)
            hinge_x = start_x + hinge_between * (reel_width + gap) + reel_width + gap // 2
            hinge_y = top_y + row * symbol_height + symbol_height // 2
            
            # Pulsing glow at hinge
            pulse = 0.5 + 0.5 * abs(0.5 - motion_progress)
            glow_radius = int(30 * pulse)
            glow_surface = pygame.Surface((glow_radius * 2, glow_radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(glow_surface, (255, 215, 0, 100), (glow_radius, glow_radius), glow_radius)
            self.screen.blit(glow_surface, (hinge_x - glow_radius, hinge_y - glow_radius))
            
            # Draw wild symbol moving from source to destination
            wild_size = int(100 * (1.0 + 0.3 * pulse))  # Slightly scale during animation
            wild_image = self._load_slot_symbol_image(copied_symbol, wild_size, wild_size)
            
            if wild_image:
                wild_rect = wild_image.get_rect(center=(current_x, current_y))
                # Add a glowing outline
                glow_size = wild_size + 20
                glow_surf = pygame.Surface((glow_size, glow_size), pygame.SRCALPHA)
                pygame.draw.circle(glow_surf, (255, 215, 0, 150), (glow_size // 2, glow_size // 2), glow_size // 2)
                self.screen.blit(glow_surf, (current_x - glow_size // 2, current_y - glow_size // 2))
                self.screen.blit(wild_image, wild_rect)
            else:
                # Fallback: draw copied symbol text
                font = pygame.font.Font(None, 56)
                wild_text = font.render(copied_symbol, True, (255, 215, 0))
                text_rect = wild_text.get_rect(center=(current_x, current_y))
                self.screen.blit(wild_text, text_rect)
            
            # Draw trail effect
            if motion_progress > 0.2:
                trail_segments = 5
                for i in range(trail_segments):
                    trail_progress = motion_progress - (i * 0.15)
                    if trail_progress > 0:
                        trail_x = int(from_x + (to_x - from_x) * trail_progress)
                        trail_y = int(from_y + (to_y - from_y) * trail_progress)
                        trail_alpha = int(100 * (1.0 - i / trail_segments))
                        trail_size = int(20 - i * 3)
                        trail_surf = pygame.Surface((trail_size * 2, trail_size * 2), pygame.SRCALPHA)
                        pygame.draw.circle(trail_surf, (255, 215, 0, trail_alpha), (trail_size, trail_size), trail_size)
                        self.screen.blit(trail_surf, (trail_x - trail_size, trail_y - trail_size))


    def _draw_slot_symbol_with_art(self, symbol: str, reel_rect: pygame.Rect) -> bool:
        padded_width = max(20, reel_rect.width - 32)
        padded_height = max(20, reel_rect.height - 32)
        image = self._load_slot_symbol_image(symbol, padded_width, padded_height)
        if image is None:
            if symbol == "TOP_DOLLAR":
                emblem_size = min(reel_rect.width - 40, reel_rect.height - 18)
                emblem = pygame.Surface((emblem_size, emblem_size), pygame.SRCALPHA)
                center = emblem_size // 2
                outer = ((center, 2), (emblem_size - 2, center), (center, emblem_size - 2), (2, center))
                inner_margin = max(8, emblem_size // 12)
                inner = (
                    (center, inner_margin),
                    (emblem_size - inner_margin, center),
                    (center, emblem_size - inner_margin),
                    (inner_margin, center),
                )
                pygame.draw.polygon(emblem, (242, 173, 61), outer)
                pygame.draw.polygon(emblem, (116, 25, 31), outer, 5)
                pygame.draw.polygon(emblem, (255, 221, 111), inner)
                pygame.draw.polygon(emblem, (202, 47, 45), inner, 4)

                banner_height = max(38, int(emblem_size / 3.5))
                banner = pygame.Rect(5, center - banner_height // 2, emblem_size - 10, banner_height)
                pygame.draw.rect(emblem, (249, 207, 102), banner, border_radius=4)
                pygame.draw.rect(emblem, (151, 31, 34), banner, width=3, border_radius=4)
                dollar_font = pygame.font.Font(None, max(38, emblem_size // 2))
                dollar = dollar_font.render("$", True, (190, 40, 39))
                emblem.blit(dollar, dollar.get_rect(center=(center, center)))

                word_font = pygame.font.Font(None, max(16, emblem_size // 7))
                top = word_font.render("TOP DOLLAR", True, (139, 28, 31))
                double = word_font.render("DOUBLE", True, (139, 28, 31))
                emblem.blit(top, top.get_rect(center=(center, max(15, center // 2))))
                emblem.blit(double, double.get_rect(center=(center, emblem_size - max(15, center // 2))))
                self.screen.blit(emblem, emblem.get_rect(center=reel_rect.center))
                return True
            return False

        image_rect = image.get_rect(center=reel_rect.center)
        self.screen.blit(image, image_rect)
        return True

    def _load_slot_symbol_image(self, symbol: str, width: int, height: int) -> Optional[pygame.Surface]:
        """Load and cache slot symbol image with aspect ratio maintained."""
        normalized_symbol = symbol.upper().strip()
        cache_key = (normalized_symbol, width, height)

        candidate_filenames = self.SLOT_SYMBOL_ART_FILENAMES.get(
            normalized_symbol,
            (f"{normalized_symbol.lower()}.png",),
        )

        # Build list of directories to check.
        # When a theme is active, use themed slots first and avoid relying on assets/slots.
        search_dirs = []

        if hasattr(config, 'ASSET_THEME') and config.ASSET_THEME:
            theme_slots_dir = os.path.join(self.project_root, 'themes', config.ASSET_THEME, 'slots')
            search_dirs.append(theme_slots_dir)
            # Keep legacy artwork fallback for compatibility with older cabinets.
            search_dirs.append(self.legacy_artwork_dir)
        else:
            search_dirs.extend([self.slot_assets_dir, self.legacy_artwork_dir])

        # Try each filename in each directory
        for directory in search_dirs:
            for filename in candidate_filenames:
                path = os.path.join(directory, filename)
                if not os.path.exists(path):
                    continue

                # Use ImageLoader with maintain_aspect=True for symbol images
                result = self._slot_symbol_image_loader.load_and_cache_image(
                    path, width, height, cache_key, maintain_aspect=True
                )
                if result:
                    return result

        return None

    def _format_symbol_display(self, symbol: str) -> str:
        """Format symbol for display on reels."""
        symbol_map = {
            "BLANK": "",
            "PINBALL": "PINBALL",
            "TOP_DOLLAR": "TOP DOLLAR",
            "DOUBLE_DIAMOND": "DOUBLE\nDIAMOND",
            "SEVEN": "7",
            "RED7": "RED 7",
            "BLUE7": "BLUE 7",
            "BLACK7": "BLACK 7",
            "3BAR": "3-BAR",
            "2BAR": "2-BAR",
            "BAR": "BAR",
            "CHERRY": "CHERRY",
            "LEMON": "LEMON",
            "ORANGE": "ORANGE",
            "PLUM": "PLUM",
            "WILD": "WILD",
            "STALLION": "STALLION",
        }
        display = symbol_map.get(symbol, symbol)
        
        # Handle multi-line display
        if "\n" in display:
            return display.replace("\n", " ")
        return display

    def _render_payline(self, game) -> None:
        """Render winning paylines with blinking animation that cycles through lines."""
        # The 3-reel Pinball game always plays the center row, so keep its
        # selected payline visible even when there is no win.
        num_reels = len(game.reels) if hasattr(game, 'reels') else 3
        if num_reels == 3:
            self._render_3_reel_payline(game, 1, color=(0, 0, 0))

        # Only show paylines if there are winners and game is not animating
        if not hasattr(game, 'winning_lines') or not game.winning_lines:
            self._payline_current_index = 0
            self._payline_display_timer = 0.0
            self._last_winning_lines = []
            return
        
        if game.is_animating():
            return
        
        # Detect if new winning lines (reset animation)
        if game.winning_lines != self._last_winning_lines:
            self._last_winning_lines = game.winning_lines.copy()
            self._payline_current_index = 0
            self._payline_display_timer = 0.0
            self._payline_blink_timer = 0.0
            self._payline_visible = True
        
        # Get current winning line to display
        if self._payline_current_index >= len(game.winning_lines):
            self._payline_current_index = 0
        
        current_line_num = game.winning_lines[self._payline_current_index]
        
        # Update timers (assuming ~60 FPS, so ~0.016s per frame)
        delta = 0.016  # Approximate frame time
        self._payline_blink_timer += delta
        self._payline_display_timer += delta
        
        # Blink effect: toggle visibility every 0.15 seconds
        if self._payline_blink_timer >= 0.15:
            self._payline_visible = not self._payline_visible
            self._payline_blink_timer = 0.0
        
        # Display each line for 1 second before moving to next
        if self._payline_display_timer >= 1.0:
            self._payline_current_index += 1
            self._payline_display_timer = 0.0
            self._payline_blink_timer = 0.0
            self._payline_visible = True
            if self._payline_current_index >= len(game.winning_lines):
                self._payline_current_index = 0
        
        # Only draw if visible (blinking)
        if not self._payline_visible:
            return
        
        if num_reels == 5:
            self._render_5_reel_payline(game, current_line_num)
        else:
            self._render_3_reel_payline(game, current_line_num)
    
    def _render_3_reel_payline(
        self,
        game,
        line_num: int,
        color: Tuple[int, int, int] = (255, 215, 0),
    ) -> None:
        """Render payline for 3-reel slot (single center line)."""
        # For 3-reel slots, just draw the center horizontal line
        payline_y = 400  # Center of middle row
        pygame.draw.line(
            self.screen, 
            color,
            (self.width // 2 - 520, payline_y), 
            (self.width // 2 + 520, payline_y), 
            6
        )
    
    def _render_5_reel_payline(self, game, line_num: int) -> None:
        """Render payline for 5-reel slot using the specific payline pattern."""
        if not hasattr(game, 'PAYLINES') or line_num not in game.PAYLINES:
            return
        
        # Get payline pattern
        payline_positions = game.PAYLINES[line_num]
        
        # Calculate reel positions (matching _render_5_reels layout)
        reel_width = 220
        symbol_height = 180
        gap = 20
        start_x = self.width // 2 - ((reel_width * 5 + gap * 4) // 2)
        top_y = 70 + 50  # frame_rect.y + offset
        
        # Draw line connecting the payline positions
        points = []
        for reel_idx, row in payline_positions:
            center_x = start_x + reel_idx * (reel_width + gap) + reel_width // 2
            center_y = top_y + row * symbol_height + symbol_height // 2
            points.append((center_x, center_y))
        
        # Draw the payline as connected segments
        if len(points) >= 2:
            pygame.draw.lines(self.screen, (255, 215, 0), False, points, 6)
            
            # Draw circles at each position
            for point in points:
                pygame.draw.circle(self.screen, (255, 215, 0), point, 10)
                pygame.draw.circle(self.screen, (255, 140, 0), point, 8)

    def _render_paytable_symbol(self, symbol_spec: any, center_x: int, top_y: int, max_width: int, symbol_size: int = 32) -> int:
        """
        Render slot symbol(s) in paytable using images.
        
        Args:
            symbol_spec: Either a symbol name string (e.g., "SEVEN") or tuple of (text, symbol) for special cases
            center_x: X coordinate for centering
            top_y: Top Y coordinate  
            max_width: Maximum width available
            symbol_size: Size for individual symbol images (responsive)
            
        Returns:
            Height of the rendered symbol area
        """
        gap = max(4, int(symbol_size * 0.15))  # Gap scales with symbol size
        text_size = max(20, int(symbol_size * 0.75))  # Text size scales with symbol size
        font_text = pygame.font.Font(None, text_size)
        
        # Handle tuple format: (text, symbol)
        if isinstance(symbol_spec, tuple):
            text, symbol = symbol_spec
            # Render text on left, symbol image on right
            text_surf = font_text.render(text, True, (20, 20, 80))
            symbol_img = self._load_slot_symbol_image(symbol, symbol_size, symbol_size)
            
            if symbol_img:
                total_width = text_surf.get_width() + gap + symbol_size
                start_x = center_x - total_width // 2
                
                # Draw text
                text_rect = text_surf.get_rect(left=start_x, centery=top_y + symbol_size // 2)
                self.screen.blit(text_surf, text_rect)
                
                # Draw symbol image
                symbol_rect = symbol_img.get_rect(left=start_x + text_surf.get_width() + gap, top=top_y)
                self.screen.blit(symbol_img, symbol_rect)
                
                return symbol_size
            else:
                # Fallback to text only
                text_rect = text_surf.get_rect(centerx=center_x, top=top_y)
                self.screen.blit(text_surf, text_rect)
                return text_surf.get_height()
        
        # Handle regular symbol: show 3 symbols in a row 
        else:
            symbol = symbol_spec
            symbol_img = self._load_slot_symbol_image(symbol, symbol_size, symbol_size)
            
            if symbol_img:
                # Draw 3 symbols horizontally
                total_width = symbol_size * 3 + gap * 2
                start_x = center_x - total_width // 2
                
                for i in range(3):
                    x = start_x + i * (symbol_size + gap)
                    symbol_rect = symbol_img.get_rect(left=x, top=top_y)
                    self.screen.blit(symbol_img, symbol_rect)
                
                return symbol_size
            else:
                # Fallback to text if image not available
                display_text = self._format_symbol_display(symbol)
                text_surf = font_text.render(f"{display_text} {display_text} {display_text}", True, (20, 20, 80))
                text_rect = text_surf.get_rect(centerx=center_x, top=top_y)
                self.screen.blit(text_surf, text_rect)
                return text_surf.get_height()

    def _render_pays_view(self, game) -> None:
        """Render full-screen paytable showing all payout information in professional casino style."""
        if str(getattr(game, "variant", "")).strip().lower() == "black stallion":
            self._render_black_stallion_pays_view(game)
            return
        if str(getattr(game, "variant", "")).strip().lower() == "double top dollar":
            self._render_top_dollar_pays_view(game)
            return

        # Responsive title sizing based on screen
        title_size = int(self.height * 0.08)
        title_font = pygame.font.Font(None, title_size)
        title = title_font.render("PAYTABLE", True, (255, 215, 0))
        title_margin = int(self.height * 0.02)
        title_rect = title.get_rect(centerx=self.width // 2, top=title_margin)
        
        # Title background panel with professional styling
        title_bg = pygame.Rect(title_rect.x - 30, title_rect.y - 8, 
                              title_rect.width + 60, title_rect.height + 16)
        pygame.draw.rect(self.screen, (20, 40, 100), title_bg, border_radius=8)
        pygame.draw.rect(self.screen, (220, 180, 50), title_bg, width=4, border_radius=8)
        self.screen.blit(title, title_rect)
        
        # Subtitle - game name
        subtitle_font = pygame.font.Font(None, int(self.height * 0.05))
        subtitle = subtitle_font.render("PINBALL BONUS", True, (255, 255, 255))
        subtitle_rect = subtitle.get_rect(centerx=self.width // 2, top=title_rect.bottom + 8)
        self.screen.blit(subtitle, subtitle_rect)

        # Three column layout - responsive sizing
        available_width = int(self.width * 0.88)  # Use 88% of screen width
        col_spacing = int(self.width * 0.02)  # 2% spacing between columns
        col_width = (available_width - col_spacing * 2) // 3
        
        # Vertical layout - responsive
        start_y = subtitle_rect.bottom + int(self.height * 0.03)
        info_panel_height = int(self.height * 0.11)  # Space for info panel
        bottom_button_space = self.bottom_bar_height + int(self.height * 0.02)
        col_height = self.height - start_y - bottom_button_space - info_panel_height
        
        start_x = self.width // 2 - (col_width * 3 + col_spacing * 2) // 2
        
        # Professional column color scheme
        col_colors = [
            (170, 230, 240),  # Cyan
            (255, 200, 220),  # Pink
            (210, 190, 240),  # Lavender
        ]
        col_headers = [
            "1ST CREDIT PAYOUT",
            "2ND CREDIT PAYOUT", 
            "3RD CREDIT PAYOUT"
        ]
        
        # Paytable data - (symbol_spec, pay1, pay2, pay3)
        # symbol_spec can be symbol name or tuple of (text, symbol)
        paytable_rows = [
            ("DOUBLE_DIAMOND", "868", "1472", "2600"),
            ("SEVEN", "87", "147", "173"),
            ("3BAR", "27", "74", "87"),
            ("2BAR", "22", "46", "54"),
            ("BAR", "11", "18", "32"),
            ("CHERRY", "11", "18", "32"),
            (("ANY TWO", "CHERRY"), "5", "9", "16"),
            (("ANY ONE", "CHERRY"), "2", "4", "6"),
        ]
        
        # Responsive fonts
        header_size = int(self.height * 0.032)
        header_font = pygame.font.Font(None, max(24, header_size))
        payout_font = pygame.font.Font(None, max(32, int(self.height * 0.045)))
        
        # Calculate responsive spacing
        header_height = int(col_height * 0.12)
        row_spacing = (col_height - header_height) // len(paytable_rows)
        symbol_size = int(min(col_width * 0.14, max(32, row_spacing * 0.45)))
        
        # Render three columns
        for col_idx in range(3):
            col_x = start_x + col_idx * (col_width + col_spacing)
            col_rect = pygame.Rect(col_x, start_y, col_width, col_height)
            
            # Column background with border
            pygame.draw.rect(self.screen, col_colors[col_idx], col_rect, border_radius=8)
            pygame.draw.rect(self.screen, (220, 180, 50), col_rect, width=4, border_radius=8)
            
            # Column header
            header = header_font.render(col_headers[col_idx], True, (20, 20, 100))
            header_rect = header.get_rect(centerx=col_rect.centerx, top=col_rect.top + 10)
            self.screen.blit(header, header_rect)
            
            # Separator line under header
            sep_y = col_rect.top + header_height - 5
            pygame.draw.line(self.screen, (220, 180, 50), 
                           (col_rect.left + 10, sep_y), 
                           (col_rect.right - 10, sep_y), 3)
            
            # Render each payout row
            for row_idx, (symbol_spec, pay1, pay2, pay3) in enumerate(paytable_rows):
                payout_value = [pay1, pay2, pay3][col_idx]
                payout_int = int(payout_value)
                
                # Calculate row Y position
                row_y = col_rect.top + header_height + int(row_idx * row_spacing) + 8
                
                # Render symbol(s) with images
                symbol_height = self._render_paytable_symbol(symbol_spec, col_rect.centerx, 
                                                            row_y, col_rect.width, symbol_size)
                
                # Render payout value - color intensity based on value
                if payout_int >= 1000:
                    payout_color = (255, 215, 0)  # Gold
                elif payout_int >= 500:
                    payout_color = (255, 255, 0)  # Bright yellow
                elif payout_int >= 100:
                    payout_color = (100, 255, 100)  # Green
                elif payout_int >= 10:
                    payout_color = (255, 165, 0)  # Orange
                else:
                    payout_color = (255, 255, 255)  # White
                
                payout = payout_font.render(payout_value, True, payout_color)
                payout_rect = payout.get_rect(centerx=col_rect.centerx, top=row_y + symbol_height + 4)
                self.screen.blit(payout, payout_rect)
        
        # Bottom info panel - game rules and special features
        # Don't render if it would overlap with button bar - buttons will be rendered on top
        info_y = start_y + col_height + int(self.height * 0.025)
        info_panel_bottom = info_y + info_panel_height + 5  # 5px padding
        button_bar_start = self.height - self.bottom_bar_height
        
        # Only render info panel if it doesn't overlap with button bar
        if info_panel_bottom < button_bar_start:
            info_width = int(self.width * 0.86)
            info_height = info_panel_height
            info_panel_rect = pygame.Rect(self.width // 2 - info_width // 2, info_y, 
                                          info_width, info_height)
            
            # Panel styling
            pygame.draw.rect(self.screen, (42, 48, 72), info_panel_rect, border_radius=10)
            pygame.draw.rect(self.screen, (220, 180, 50), info_panel_rect, width=3, border_radius=10)
            
            # Info text - responsive
            info_font_size = int(self.height * 0.024)
            info_font = pygame.font.Font(None, max(18, info_font_size))
            
            info_lines = [
                "DOUBLE DIAMOND - WILD: Substitutes for any symbol for multiplier wins",
                "1 DIAMOND = 2x payout  |  2 DIAMONDS = 4x payout",
                "PINBALL on 3rd reel triggers Bonus Round - Shoot for extra prizes!"
            ]
            
            # Render info lines centered
            line_height = info_height // (len(info_lines) + 1)
            for i, line in enumerate(info_lines):
                info_text = info_font.render(line, True, (255, 230, 150))
                text_rect = info_text.get_rect(centerx=info_panel_rect.centerx, 
                                              top=info_panel_rect.top + 8 + i * line_height)
                self.screen.blit(info_text, text_rect)

    def _render_top_dollar_pays_view(self, game) -> None:
        title = self.font_large.render("DOUBLE TOP DOLLAR PAYTABLE", True, (247, 225, 150))
        self.screen.blit(title, title.get_rect(centerx=self.width // 2, top=28))

        rows = [
            ("3 DOUBLE DIAMOND", 1000),
            ("3 SEVEN", 100),
            ("3 TRIPLE BAR", 40),
            ("3 DOUBLE BAR", 20),
            ("3 BAR", 10),
            ("3 CHERRY", 10),
            ("ANY 3 BARS", 5),
            ("2 CHERRIES", 5),
            ("1 CHERRY", 2),
        ]
        panel_width = min(860, self.width - 40)
        panel = pygame.Rect(
            self.width // 2 - panel_width // 2,
            90,
            panel_width,
            self.height - self.bottom_bar_height - 110,
        )
        pygame.draw.rect(self.screen, (25, 73, 55), panel, border_radius=6)
        pygame.draw.rect(self.screen, (218, 177, 73), panel, width=4, border_radius=6)

        row_height = max(28, (panel.height - 90) // len(rows))
        for index, (label, base_pay) in enumerate(rows):
            y = panel.top + 22 + index * row_height
            self.screen.blit(self.font_small.render(label, True, (245, 242, 221)), (panel.left + 32, y))
            pay_text = f"{base_pay} / {base_pay * 2}"
            pay = self.font_small.render(pay_text, True, (255, 218, 92))
            self.screen.blit(pay, pay.get_rect(right=panel.right - 32, top=y))

        rule = "TOP DOLLAR on reel 3 starts 4 offers | DEAL takes offer | BET ONE tries again"
        rule_surface = self.font_small.render(rule, True, (239, 225, 184))
        self.screen.blit(rule_surface, rule_surface.get_rect(centerx=panel.centerx, bottom=panel.bottom - 18))

    def _render_black_stallion_pays_view(self, game) -> None:
        """Render Black Stallion-specific paytable."""
        title_font = pygame.font.Font(None, int(self.height * 0.08))
        subtitle_font = pygame.font.Font(None, int(self.height * 0.05))
        header_font = pygame.font.Font(None, 34)
        row_font = pygame.font.Font(None, 30)
        value_font = pygame.font.Font(None, 34)
        note_font = pygame.font.Font(None, 26)

        title = title_font.render("PAYTABLE", True, (255, 215, 0))
        title_rect = title.get_rect(centerx=self.width // 2, top=18)
        self.screen.blit(title, title_rect)

        subtitle = subtitle_font.render("BLACK STALLION", True, (255, 255, 255))
        subtitle_rect = subtitle.get_rect(centerx=self.width // 2, top=title_rect.bottom + 6)
        self.screen.blit(subtitle, subtitle_rect)

        panel = pygame.Rect(70, subtitle_rect.bottom + 12, self.width - 140, self.height - self.bottom_bar_height - subtitle_rect.bottom - 28)
        pygame.draw.rect(self.screen, (24, 34, 76), panel, border_radius=12)
        pygame.draw.rect(self.screen, (220, 180, 50), panel, width=3, border_radius=12)

        # Headers
        left_x = panel.left + 26
        mid_x = panel.centerx - 40
        right_x = panel.right - 210
        header_y = panel.top + 14
        self.screen.blit(header_font.render("COMBINATION", True, (255, 230, 170)), (left_x, header_y))
        self.screen.blit(header_font.render("BASE PAY", True, (255, 230, 170)), (mid_x, header_y))
        self.screen.blit(header_font.render("NOTES", True, (255, 230, 170)), (right_x, header_y))
        pygame.draw.line(self.screen, (220, 180, 50), (panel.left + 14, header_y + 34), (panel.right - 14, header_y + 34), 2)

        rows = [
            ("MAX BET TOP AWARD", "100000", "Any 7 on reels 1/5 + STALLION on 2/3/4"),
            ("5 ANY 7", "200", "RED7 / BLUE7 / BLACK7 mix allowed"),
            ("5 STALLION", "150", ""),
            ("5 WILD", "100", ""),
            ("5 MIXED BAR", "50", "Any BAR / 2BAR / 3BAR"),
            ("4 RED7", "100", ""),
            ("4 BLACK7", "75", ""),
            ("4 BLUE7", "60", ""),
            ("4 ANY 7", "40", ""),
            ("4 STALLION", "40", ""),
            ("4 WILD", "30", ""),
            ("3 RED7", "30", "3 BLACK7 also pays 30"),
            ("3 BLUE7", "20", ""),
            ("3 MIXED BAR", "10", "4 MIXED BAR pays 15"),
            ("3 CHERRY", "10", "3 LEMON/ORANGE/PLUM pays 2"),
        ]

        y = header_y + 44
        available_h = max(120, (panel.bottom - 74) - y)
        row_h = max(22, available_h // len(rows))
        row_font = pygame.font.Font(None, max(22, row_h - 4))
        value_font = pygame.font.Font(None, max(24, row_h))
        note_font = pygame.font.Font(None, max(18, row_h - 8))
        for combo, pay, note in rows:
            if y + row_h > panel.bottom - 74:
                break
            self.screen.blit(row_font.render(combo, True, (240, 240, 240)), (left_x, y))
            self.screen.blit(value_font.render(pay, True, (255, 215, 0)), (mid_x, y))
            if note:
                self.screen.blit(note_font.render(note, True, (190, 220, 255)), (right_x, y + 3))
            y += row_h

        notes = [
            "40 PAYLINES | LINE WINS MULTIPLIED BY BET MULTIPLIER",
            "STALLION is wild for all symbols except WILD",
            "WILD multiplies substituted line pays by 2x per WILD on the line",
            "HINGE WILDS: STALLION next to hinge transforms opposite symbol to STALLION",
        ]
        note_y = panel.bottom - 64
        for line in notes:
            text = note_font.render(line, True, (255, 230, 150))
            self.screen.blit(text, (panel.left + 22, note_y))
            note_y += 20
    
    def _render_help_screen(self, game) -> None:
        """Render comprehensive help screen for slot machine game"""
        from display.help_content import CasinoHelpContent, HelpSection
        
        # Get slot-specific help content
        help_provider = CasinoHelpContent()
        content = help_provider.get_help_content(game)
        
        # Header with game name
        title_y = 20
        title_font = pygame.font.Font(None, 56)
        variant = str(getattr(game, "variant", "SLOTS")).upper()
        title_text = title_font.render(f"HELP: {variant}", True, (255, 215, 0))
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
        
        # Track total content height for scrolling
        total_content_height = 0
        
        # Render sections in order
        section_order = [
            HelpSection.OVERVIEW,
            HelpSection.OBJECTIVE,
            HelpSection.GAMEPLAY,
            HelpSection.BETTING,
            HelpSection.PAYOUTS,
            HelpSection.CONTROLS,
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
            title_surface = section_title_font.render(section_name.upper(), True, (255, 215, 0))
            
            # Check if section is visible
            section_top = current_y - self.help_scroll_offset
            if section_top < self.height - self.bottom_bar_height:
                if section_top + title_surface.get_height() > content_top:
                    self.screen.blit(title_surface, (content_left, max(content_top, section_top)))
            
            current_y += title_surface.get_height() + 10
            
            # Render section content
            for item in section_content:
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
                                text_color = (0, 255, 100)  # Green for bullets
                            elif item.startswith('  '):
                                text_color = (200, 200, 200)  # Gray for indented
                            else:
                                text_color = (255, 255, 255)  # White for normal
                            
                            text_surface = content_font.render(item, True, text_color)
                            self.screen.blit(text_surface, (content_left, text_y))
                        
                        current_y += line_height
            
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
                pygame.draw.rect(self.screen, (255, 215, 0), bar_rect, border_radius=4)
            
            # Scroll hints
            hint_font = pygame.font.Font(None, 20)
            scroll_hint = hint_font.render("USE ARROW KEYS TO SCROLL", True, (150, 150, 150))
            hint_rect = scroll_hint.get_rect(centerx=self.width // 2, bottom=self.height - self.bottom_bar_height - 5)
            self.screen.blit(scroll_hint, hint_rect)
        
        # "Press HELP or BACK to return" instruction
        footer_font = pygame.font.Font(None, 24)
        footer_text = footer_font.render("Press HELP or BACK to return to game", True, (255, 215, 0))
        footer_rect = footer_text.get_rect(centerx=self.width // 2, top=15)
        # Draw subtle background for visibility
        bg_rect = pygame.Rect(footer_rect.left - 10, footer_rect.top - 5, footer_rect.width + 20, footer_rect.height + 10)
        pygame.draw.rect(self.screen, (20, 40, 80), bg_rect, border_radius=5)
        self.screen.blit(footer_text, footer_rect)
    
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

    def _render_bottom_info(self, game) -> None:
        info_y = self.height - self.bottom_bar_height - 95
        side_padding = 24

        # WIN display uses the same credits/cash toggle as CREDITS.
        if self.show_credits_as_dollars:
            win_value = f"${game.last_spin_win * game.denomination:.2f}"
        else:
            win_value = str(game.last_spin_win)

        render_credits_win_display(
            self.screen,
            "WIN",
            win_value,
            side_padding,
            info_y,
            right_align=False,
        )

        # CREDITS display using video poker style
        if self.show_credits_as_dollars:
            credit_value = f"${game.credits * game.denomination:.2f}"
        else:
            credit_value = str(game.credits)

        self.credits_rect = render_credits_win_display(
            self.screen,
            "CREDITS",
            credit_value,
            self.width - side_padding,
            info_y,
            right_align=True,
        )

        # BET display
        bet_text = self.font_medium.render(f"BET {game.current_bet}", True, (230, 230, 230))
        self.screen.blit(bet_text, (side_padding, self.height - 28))

    def _render_bottom_buttons(self, game) -> None:
        bar_y = self.height - self.bottom_bar_height

        pygame.draw.rect(self.screen, (20, 20, 60), (0, bar_y, self.width, self.bottom_bar_height))
        pygame.draw.line(self.screen, (255, 215, 0), (0, bar_y), (self.width, bar_y), 4)

        self._render_denomination_coin(game)

        button_y = self.height - 90
        coin_width = 85
        side_margin = 8
        group_gap = 12
        button_gap = 6 if self.width < 1200 else 10
        right_group_space = self.width // 2 - coin_width // 2 - group_gap - side_margin
        button_width = min(145, max(72, (right_group_space - button_gap * 3) // 4))
        button_height = 60

        deal_label = "DEAL"
        bonus_offer_pending = bool(getattr(game, "bonus_offer_pending", False))
        if bonus_offer_pending:
            deal_label = "TAKE\nOFFER"
        elif bool(getattr(game, "bonus_mode_active", False)):
            deal_label = "SHOOT" if bool(getattr(game, "bonus_waiting_for_shot", False)) else "DEAL"

        # Buttons change to BACK when in their respective views
        pays_label = "BACK" if self.view_mode == "PAYS" else "PAYS"
        help_label = "BACK" if self.view_mode == "HELP" else "HELP"

        left_buttons = [
            {"label": pays_label, "key": "PAYS"},
            {"label": help_label, "key": "HELP"},
            {"label": "MORE\nGAMES", "key": "MORE GAMES"},
        ]
        right_buttons = [
            {"label": "SPEED", "key": "SPEED", "special": "speed"},
            {"label": deal_label, "key": "DEAL DRAW"},
            {"label": "TRY\nAGAIN" if bonus_offer_pending else "BET\nONE", "key": "BET ONE"},
            {"label": "BET\nMAX", "key": "BET MAX"},
        ]

        self.button_rects.clear()
        self.disabled_button_keys.clear()

        center_x = self.width // 2

        left_buttons_width = len(left_buttons) * button_width + (len(left_buttons) - 1) * button_gap
        left_start_x = center_x - coin_width // 2 - group_gap - left_buttons_width
        right_start_x = center_x + coin_width // 2 + group_gap

        for idx, button in enumerate(left_buttons):
            x = left_start_x + idx * (button_width + button_gap)
            button_rect = pygame.Rect(x, button_y, button_width, button_height)
            button["disabled"] = self._is_bottom_button_disabled(game, button["key"])
            self._render_single_button(button_rect, button)

        for idx, button in enumerate(right_buttons):
            x = right_start_x + idx * (button_width + button_gap)
            button_rect = pygame.Rect(x, button_y, button_width, button_height)
            button["disabled"] = self._is_bottom_button_disabled(game, button["key"])
            self._render_single_button(button_rect, button)

    def _render_denomination_coin(self, game) -> None:
        coin_size = 85
        coin_x = (self.width - coin_size) // 2
        coin_y = self.height - self.bottom_bar_height + 25
        coin_center = (coin_x + coin_size // 2, coin_y + coin_size // 2)

        self.coin_rect = pygame.Rect(coin_x, coin_y, coin_size, coin_size)

        denom_str = format_denomination_label(game.denomination)

        mouse_pos = pygame.mouse.get_pos()
        mouse_buttons = pygame.mouse.get_pressed(3)
        hovered = self.coin_rect.collidepoint(mouse_pos)
        selected = hovered and bool(mouse_buttons[0])

        image_drawn = self._draw_coin_with_image(
            coin_center,
            denom_str,
            coin_size,
            hovered=hovered,
            selected=selected,
        )

        if not image_drawn:
            pygame.draw.circle(self.screen, (255, 215, 0), coin_center, coin_size // 2)
            pygame.draw.circle(self.screen, (180, 140, 0), coin_center, coin_size // 2, 3)
            pygame.draw.circle(self.screen, (200, 160, 20), coin_center, coin_size // 2 - 6)

            denom_font = pygame.font.Font(None, 40 if len(denom_str) <= 3 else 34)
            denom_text = denom_font.render(denom_str, True, (0, 0, 0))
            denom_rect = denom_text.get_rect(center=coin_center)
            self.screen.blit(denom_text, denom_rect)

        if self.focused_control_key == "DENOMINATION" and game.state == GameState.IDLE:
            pygame.draw.circle(self.screen, (255, 255, 255), coin_center, coin_size // 2 + 4, 5)

        hint_font = pygame.font.Font(None, 18)
        hint_text = hint_font.render("SELECT TO CHANGE", True, (255, 255, 255))
        hint_rect = hint_text.get_rect(centerx=coin_center[0], top=coin_y + coin_size + 3)
        self.screen.blit(hint_text, hint_rect)

    def _render_single_button(self, button_rect: pygame.Rect, button: dict) -> None:
        button_key = button["key"]
        button_label = button["label"]
        is_disabled = bool(button.get("disabled", False))

        self.button_rects[button_key] = button_rect

        pygame.draw.rect(self.screen, (255, 215, 0), button_rect, border_radius=4)
        highlight_rect = pygame.Rect(button_rect.x + 2, button_rect.y + 2, button_rect.width - 4, 3)
        pygame.draw.rect(self.screen, (255, 255, 200), highlight_rect)
        shadow_rect = pygame.Rect(button_rect.x + 2, button_rect.y + button_rect.height - 5, button_rect.width - 4, 3)
        pygame.draw.rect(self.screen, (200, 160, 0), shadow_rect)
        pygame.draw.rect(self.screen, (0, 0, 0), button_rect, width=2, border_radius=4)

        text_color = (0, 0, 0)
        if is_disabled:
            self.disabled_button_keys.add(button_key)
            gray_surface = pygame.Surface((button_rect.width, button_rect.height))
            gray_surface.set_alpha(180)
            gray_surface.fill((80, 80, 80))
            self.screen.blit(gray_surface, button_rect.topleft)
            text_color = (100, 100, 100)

        if button_key == self.focused_control_key and not is_disabled:
            pygame.draw.rect(self.screen, (255, 255, 255), button_rect.inflate(8, 8), width=5, border_radius=6)

        if button.get("special") == "speed":
            self._render_speed_button(button_rect)
            return

        button_font = self.font_button_bold
        if button_rect.width < 100:
            button_font = pygame.font.Font(None, 24)

        if "\n" in button_label:
            line_one, line_two = button_label.split("\n", 1)
            text_one = button_font.render(line_one, True, text_color)
            text_two = button_font.render(line_two, True, text_color)
            line_gap = max(18, button_font.get_linesize())
            text_top = button_rect.centery - line_gap
            rect_one = text_one.get_rect(centerx=button_rect.centerx, top=text_top)
            rect_two = text_two.get_rect(centerx=button_rect.centerx, top=text_top + line_gap)
            self.screen.blit(text_one, rect_one)
            self.screen.blit(text_two, rect_two)
            return

        text = button_font.render(button_label, True, text_color)
        self.screen.blit(text, text.get_rect(center=button_rect.center))

    def _render_speed_button(self, button_rect: pygame.Rect) -> None:
        font = self.font_button_bold if button_rect.width >= 100 else pygame.font.Font(None, 24)
        text = font.render("SPEED", True, (0, 0, 0))
        self.screen.blit(text, text.get_rect(centerx=button_rect.centerx, top=button_rect.top + 8))

        arrow_color = (255, 20, 20)
        num_arrows = min(self.speed_idx + 1, 3)
        arrow_y = button_rect.top + 36
        arrow_width = 9
        arrow_height = 12
        total_arrow_width = (num_arrows * arrow_width) + ((num_arrows - 1) * 4)
        start_x = button_rect.centerx - (total_arrow_width // 2)

        for i in range(num_arrows):
            arrow_x = start_x + i * (arrow_width + 4)
            arrow_points = [
                (arrow_x, arrow_y),
                (arrow_x, arrow_y + arrow_height),
                (arrow_x + arrow_width, arrow_y + arrow_height // 2),
            ]
            pygame.draw.polygon(self.screen, arrow_color, arrow_points)

    def _is_bottom_button_disabled(self, game, button_key: str) -> bool:
        if button_key == "SPEED":
            # Slots are locked to the slowest speed for consistent bonus pacing.
            return True

        if button_key in ("PAYS", "HELP"):
            return False

        if button_key == "MORE GAMES":
            # In overlay views, force an explicit BACK-to-game flow first.
            return self.view_mode != "GAME"

        in_bonus = bool(getattr(game, "bonus_mode_active", False))
        waiting_for_shot = bool(getattr(game, "bonus_waiting_for_shot", False))
        bonus_entry_pending = bool(getattr(game, "bonus_entry_pending", False))
        bonus_offer_pending = bool(getattr(game, "bonus_offer_pending", False))

        if bonus_offer_pending:
            if button_key == "DEAL DRAW":
                return False
            if button_key == "BET ONE":
                return int(getattr(game, "bonus_offer_number", 0)) >= int(getattr(game, "MAX_BONUS_OFFERS", 4))
            if button_key == "BET MAX":
                return True
            return False

        if bonus_entry_pending:
            if button_key == "DEAL DRAW":
                return False
            if button_key in ("BET ONE", "BET MAX"):
                return True
            return False

        if in_bonus:
            if button_key in ("BET ONE", "BET MAX"):
                return True
            if button_key == "DEAL DRAW":
                return not waiting_for_shot
            return False

        return button_key in ("BET ONE", "BET MAX", "DEAL DRAW") and game.is_animating()

    def get_navigable_controls(self, game) -> List[str]:
        """Return enabled slot controls in their visual left-to-right order."""
        controls = ["PAYS", "HELP", "MORE GAMES"]
        if game.state == GameState.IDLE:
            controls.append("DENOMINATION")
        controls.extend(["SPEED", "DEAL DRAW", "BET ONE", "BET MAX"])
        return [
            control
            for control in controls
            if control == "DENOMINATION" or not self._is_bottom_button_disabled(game, control)
        ]

    def handle_control_navigation(
        self,
        action: str,
        game,
        allowed_controls: Optional[Set[str]] = None,
    ) -> Optional[str]:
        """Move joystick focus across enabled slot controls."""
        controls = self.get_navigable_controls(game)
        if allowed_controls is not None:
            controls = [control for control in controls if control in allowed_controls]
        if not controls:
            return None

        if self.focused_control_key not in controls:
            self.focused_control_key = controls[0]
            return self.focused_control_key

        direction = -1 if action in {"nav_left", "nav_up"} else 1
        current_index = controls.index(self.focused_control_key)
        self.focused_control_key = controls[(current_index + direction) % len(controls)]
        return self.focused_control_key

    def get_focused_control(self, game, allowed_controls: Optional[Set[str]] = None) -> Optional[str]:
        """Return the focused slot control when it is currently actionable."""
        controls = self.get_navigable_controls(game)
        if allowed_controls is not None:
            controls = [control for control in controls if control in allowed_controls]
        if self.focused_control_key in controls:
            return self.focused_control_key
        return None

    def _get_coin_image_path(self, denomination_label: str, state: str = "") -> Optional[str]:
        """Return the coin PNG path if it exists."""
        normalized_id = normalize_denom_id(denomination_label)
        state_suffix = f"_{state}" if state else ""
        filename = f"{normalized_id}{state_suffix}.png"
        path = os.path.join(self.coin_assets_dir, filename)
        return path if os.path.exists(path) else None

    def _load_coin_image(self, denomination_label: str, size: int, state: str = "") -> Optional[pygame.Surface]:
        """Load and scale a coin image from disk with caching."""
        normalized_id = normalize_denom_id(denomination_label)
        cache_key = (normalized_id, size, state)

        path = self._get_coin_image_path(denomination_label, state)
        if not path:
            return None

        return self._coin_image_loader.load_and_cache_image(path, size, size, cache_key)

    def _draw_coin_with_image(
        self,
        coin_center: Tuple[int, int],
        denomination_label: str,
        size: int,
        hovered: bool = False,
        selected: bool = False,
    ) -> bool:
        state = "selected" if selected else ("hover" if hovered else "")
        image = self._load_coin_image(denomination_label, size, state)

        if image is None and state:
            image = self._load_coin_image(denomination_label, size, "")

        if image is None:
            return False

        top_left = (coin_center[0] - size // 2, coin_center[1] - size // 2)
        self.screen.blit(image, top_left)
        return True

