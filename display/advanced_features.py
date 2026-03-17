"""Phase 5 advanced features overlay: career stats and history."""

import pygame
from enum import Enum
from typing import List, Optional, Tuple

from game.statistics import CareerStatistics


class AdvancedViewMode(Enum):
    CAREER = "CAREER"
    HISTORY = "HISTORY"


class AdvancedFeaturesRenderer:
    def __init__(self, screen: pygame.Surface, career_stats: CareerStatistics):
        self.screen = screen
        self.width = screen.get_width()
        self.height = screen.get_height()
        self.career_stats = career_stats
        self.mode = AdvancedViewMode.CAREER
        self.history_offset = 0
        self.back_button_rect: Optional[pygame.Rect] = None

        pygame.font.init()
        self.font_title = pygame.font.Font(None, 56)
        self.font_header = pygame.font.Font(None, 38)
        self.font_body = pygame.font.Font(None, 28)
        self.font_small = pygame.font.Font(None, 24)

        # Professional casino color scheme
        self.bg_dark = (15, 35, 80)  # Deep navy blue
        self.bg_panel = (20, 45, 110)  # Slightly lighter navy
        self.bg_accent = (35, 60, 140)  # Accent blue for highlights
        self.text_white = (255, 255, 255)
        self.text_yellow = (255, 230, 100)  # Casino gold yellow
        self.text_gold = (255, 200, 50)  # Bright casino gold
        self.text_green = (100, 255, 150)  # Win green
        self.text_red = (255, 100, 100)  # Loss red
        self.text_cyan = (100, 200, 255)  # Highlight cyan
        self.border_gold = (220, 160, 30)  # Darker gold for borders

    def set_mode(self, mode: AdvancedViewMode):
        self.mode = mode

    def next_mode(self):
        modes = list(AdvancedViewMode)
        current = modes.index(self.mode)
        self.mode = modes[(current + 1) % len(modes)]

    def prev_mode(self):
        modes = list(AdvancedViewMode)
        current = modes.index(self.mode)
        self.mode = modes[(current - 1) % len(modes)]

    def scroll_history_up(self):
        self.history_offset = max(0, self.history_offset - 1)

    def scroll_history_down(self):
        total = len(self.career_stats.sessions)
        max_offset = max(0, total - 8)
        self.history_offset = min(max_offset, self.history_offset + 1)

    def render(self):
        self.screen.fill(self.bg_dark)
        self._render_header()

        if self.mode == AdvancedViewMode.CAREER:
            self._render_career_stats()
        else:
            self._render_history()

        self._render_footer()

    def _render_header(self):
        header_rect = pygame.Rect(0, 0, self.width, 84)
        pygame.draw.rect(self.screen, self.bg_panel, header_rect)
        pygame.draw.line(self.screen, self.text_gold, (0, 84), (self.width, 84), 4)
        
        # Add subtle shadow decoration
        pygame.draw.line(self.screen, (10, 30, 70), (0, 85), (self.width, 85), 1)

        # Main title with enhanced styling
        title = self.font_title.render("▸ ADVANCED STATS ◂", True, self.text_yellow)
        title_rect = title.get_rect(left=24, centery=42)
        
        # Add subtle background highlight for title
        highlight_bg = pygame.Rect(title_rect.x - 8, title_rect.y - 4, title_rect.width + 16, title_rect.height + 8)
        pygame.draw.rect(self.screen, (50, 80, 150), highlight_bg, border_radius=4)
        self.screen.blit(title, title_rect)

        mode = self.font_header.render(self.mode.value, True, self.text_gold)
        mode_rect = mode.get_rect(right=self.width - 200, centery=42)
        self.screen.blit(mode, mode_rect)
        
        # Back button in top right with enhanced arcade styling
        button_width = 140
        button_height = 60
        button_x = self.width - button_width - 20
        button_y = 12
        self.back_button_rect = pygame.Rect(button_x, button_y, button_width, button_height)
        
        # Draw back button with arcade-style border
        pygame.draw.rect(self.screen, (255, 215, 0), self.back_button_rect, border_radius=6)
        pygame.draw.rect(self.screen, (200, 170, 0), self.back_button_rect, width=3, border_radius=6)
        pygame.draw.line(self.screen, (255, 255, 150), (button_x + 2, button_y + 2), (button_x + button_width - 2, button_y + 2), 2)
        
        back_text = self.font_body.render("BACK", True, (20, 20, 20))
        back_text_rect = back_text.get_rect(center=self.back_button_rect.center)
        self.screen.blit(back_text, back_text_rect)

    def _render_career_stats(self):
        stats = self.career_stats.get_lifetime_stats()
        variant_stats = self.career_stats.get_stats_by_variant()
        
        # Calculate layout
        left_margin = 40
        right_margin = 40
        start_y = 110
        section_spacing = 20
        
        # === OVERALL COMBINED STATS (Top Section) ===
        header = self.font_header.render("⬤ ALL GAMES COMBINED ⬤", True, self.text_gold)
        header_rect = header.get_rect(left=left_margin, top=start_y)
        
        # Background panel for combined stats
        combined_bg = pygame.Rect(left_margin - 15, start_y - 8, self.width - left_margin - right_margin - 15 + 30, 100)
        pygame.draw.rect(self.screen, self.bg_panel, combined_bg, border_radius=6)
        pygame.draw.rect(self.screen, self.border_gold, combined_bg, width=2, border_radius=6)
        
        self.screen.blit(header, header_rect)
        
        y = start_y + 45
        
        # Create a compact overview row with dollar amounts
        overview_items = [
            f"Sessions: {stats.get('total_sessions', 0)}",
            f"Hands: {stats.get('total_hands', 0)}",
            f"Net: ${stats.get('net_result_dollars', 0.0):.2f}",
            f"ROI: {stats.get('lifetime_roi', 0.0):.1f}%"
        ]
        
        overview_text = "  |  ".join(overview_items)
        overview_render = self.font_body.render(overview_text, True, self.text_white)
        self.screen.blit(overview_render, (left_margin + 10, y))
        y = combined_bg.bottom + section_spacing
        
        # Divider line
        pygame.draw.line(self.screen, self.text_gold, 
                        (left_margin, y), (self.width - right_margin, y), 3)
        y += section_spacing + 10
        
        # === PER-GAME SECTIONS ===
        if not variant_stats:
            no_data = self.font_body.render("No game data yet. Play some hands to see stats!", True, self.text_white)
            self.screen.blit(no_data, (left_margin, y))
            return
        
        # Calculate column positions for 2-column layout
        col1_x = left_margin
        col2_x = self.width // 2 + 20
        col_width = self.width // 2 - left_margin - 30
        
        # Render each game variant in sections
        current_col = 0
        col_y = [y, y]  # Track y position for each column
        
        for variant_name, vstats in variant_stats.items():
            # Choose column (alternate between left and right)
            if current_col == 0:
                x = col1_x
                col_idx = 0
            else:
                x = col2_x
                col_idx = 1
            
            render_y = col_y[col_idx]
            
            # Check if we have space in this column (leave room for footer)
            if render_y > self.height - 240:
                # Switch to next column or stop if both full
                if current_col == 0:
                    current_col = 1
                    continue
                else:
                    break
            
            # Detect game type from variant name to show appropriate stats
            is_slots = "pinball" in variant_name.lower() or "slots" in variant_name.lower()
            
            # Stats for this variant (compact) - show dollar amounts
            net_dollars = vstats['net_result_dollars']
            net_color = self.text_green if net_dollars >= 0 else self.text_red
            
            if is_slots:
                # Display slots-specific stats with professional casino styling
                stat_lines = [
                    f"Spins: {vstats['hands_played']}  Sessions: {vstats['sessions']}",
                    f"Net: ${net_dollars:.2f}  ROI: {vstats['roi']:.1f}%"
                ]
                # Calculate space for slots bonus stats
                slots_bonus_height = 60  # Space for largest win and wins above threshold
            else:
                # Display poker-specific stats
                stat_lines = [
                    f"Sessions: {vstats['sessions']}  Hands: {vstats['hands_played']}",
                    f"Net: ${net_dollars:.2f}  ROI: {vstats['roi']:.1f}%"
                ]
                slots_bonus_height = 0
            
            # Calculate space needed for this section
            section_height = 45 + (len(stat_lines) * 26) + (50 if vstats['big_wins'] else 0) + slots_bonus_height
            
            # Panel background for this game section
            panel_bg = pygame.Rect(x - 10, render_y - 5, col_width + 20, section_height + 30)
            pygame.draw.rect(self.screen, self.bg_accent, panel_bg, border_radius=6)
            pygame.draw.rect(self.screen, self.text_cyan, panel_bg, width=2, border_radius=6)
            
            # Game variant header with casino styling
            variant_header = self.font_body.render(f"★ {variant_name} ★", True, self.text_yellow)
            self.screen.blit(variant_header, (x, render_y))
            render_y += 40
            
            for i, line in enumerate(stat_lines):
                # Use net_color for the line with Net value
                color = net_color if i == 1 else self.text_white
                line_text = self.font_small.render(line, True, color)
                self.screen.blit(line_text, (x + 10, render_y))
                render_y += 26
            
            # Slots-specific bonus stats (largest win, wins above thresholds)
            if is_slots:
                render_y += 4
                
                # Largest win display with prominent styling
                largest_win = vstats.get('largest_win_dollars', 0.0)
                largest_color = self.text_cyan if largest_win >= 25 else self.text_white
                largest_text = self.font_small.render(f"⬆ Largest Win: ${largest_win:.2f}", True, largest_color)
                self.screen.blit(largest_text, (x + 10, render_y))
                render_y += 24
                
                # Count of significant wins
                wins_25_plus = vstats.get('wins_above_25', 0)
                wins_10_plus = vstats.get('wins_above_10', 0)
                wins_color = self.text_green if wins_25_plus > 0 else self.text_white
                wins_text = self.font_small.render(f"Wins $25+: {wins_25_plus}  |  Wins $10+: {wins_10_plus}", True, wins_color)
                self.screen.blit(wins_text, (x + 10, render_y))
                render_y += 22
            
            # Big wins for poker variants
            if not is_slots and vstats['big_wins']:
                render_y += 4
                big_wins_label = self.font_small.render("Big Wins (250\u00a2+):", True, self.text_gold)
                self.screen.blit(big_wins_label, (x + 10, render_y))
                render_y += 24
                
                # Show top 3 big wins for this variant
                for hand_name, count in list(vstats['big_wins'].items())[:3]:
                    # Truncate long hand names to fit
                    display_name = hand_name[:20] + "..." if len(hand_name) > 20 else hand_name
                    win_text = self.font_small.render(f"  {display_name}: {count}", True, self.text_green)
                    self.screen.blit(win_text, (x + 15, render_y))
                    render_y += 22
            
            render_y += section_spacing
            col_y[col_idx] = render_y
            
            # Move to next column
            current_col = (current_col + 1) % 2

    def _render_history(self):
        sessions = list(reversed(self.career_stats.sessions))
        header = self.font_body.render("◆ Recent Sessions ◆", True, self.text_gold)
        self.screen.blit(header, (80, 120))

        if not sessions:
            msg = self.font_body.render("No completed sessions yet.", True, self.text_white)
            self.screen.blit(msg, (80, 170))
            return

        visible = sessions[self.history_offset:self.history_offset + 8]
        y = 170
        for session in visible:
            variant = session.get("variant", "Unknown")
            denomination = session.get("denomination", 0.25)
            net_dollars = session.get("net", session.get("net_result", 0)) * denomination
            timestamp = session.get("timestamp", "")[:19].replace("T", " ")

            color = self.text_green if net_dollars >= 0 else self.text_red
            
            # Detect game type and format appropriately
            is_slots = "pinball" in variant.lower() or "slots" in variant.lower()
            
            if is_slots:
                # For slots: show spins, largest win, and significant wins
                spins = session.get("hands_played", 0)
                largest_win = session.get("largest_win_dollars", 0)
                wins_above_25 = session.get("wins_above_25", 0)
                wins_above_10 = session.get("wins_above_10", 0)
                
                # Highlight largest win in cyan if it's significant
                largest_win_color = self.text_cyan if largest_win >= 25 else self.text_white
                largest_text = f"${largest_win:.2f}"
                
                # Format: Timestamp | Variant | Spins | Largest Win | Wins $25+ | Wins $10+ | Net
                line = f"{timestamp} | {variant:10} | {spins:3d} spins | Lg: {largest_text:>8} | $25+: {wins_above_25:2d} | $10+: {wins_above_10:2d} | Net: ${net_dollars:>7.2f}"
            else:
                # For poker: show hands, win rate, and net
                hands = session.get("hands_played", 0)
                win_rate = session.get("win_rate", "0.0%")
                
                line = f"{timestamp} | {variant:15} | {hands:4d} hands | WinRate: {win_rate:>6} | Net: ${net_dollars:>7.2f}"
            
            text = self.font_small.render(line, True, color)
            self.screen.blit(text, (40, y))
            y += 42

    def _render_footer(self):
        """Render professional bottom bar matching menu layout"""
        # Bottom bar styling - matches menu bar
        bar_height = 100
        bar_y = self.height - bar_height
        bar_x = 0
        bar_width = self.width
        
        # Background - darker panel
        bar_rect = pygame.Rect(bar_x, bar_y, bar_width, bar_height)
        pygame.draw.rect(self.screen, (20, 20, 60), bar_rect)
        
        # Top border line (matching menu)
        pygame.draw.line(self.screen, (255, 215, 0), (bar_x, bar_y), 
                        (bar_x + bar_width, bar_y), width=4)
        
        # Add subtle shadow decoration
        pygame.draw.line(self.screen, (10, 30, 70), (bar_x, bar_y + 1), 
                        (bar_x + bar_width, bar_y + 1), 1)
        
        # Navigation instructions with arcade styling
        instruction_y = bar_y + 20
        nav_text = "◄ LEFT/RIGHT: Switch Modes  UP/DOWN: Scroll  ESC/BACK: Return to Menu ►"
        nav_render = self.font_small.render(nav_text, True, self.text_yellow)
        nav_rect = nav_render.get_rect(centerx=self.width // 2, top=instruction_y)
        self.screen.blit(nav_render, nav_rect)
        
        # Mode indicator with decorative styling
        mode_text = f"[ {self.mode.value} ]"
        mode_render = self.font_body.render(mode_text, True, self.text_gold)
        mode_rect = mode_render.get_rect(centerx=self.width // 2, top=instruction_y + 40)
        
        # Add subtle background highlight for mode
        highlight_bg = pygame.Rect(mode_rect.x - 12, mode_rect.y - 5, mode_rect.width + 24, mode_rect.height + 10)
        pygame.draw.rect(self.screen, (40, 70, 140), highlight_bg, border_radius=4)
        pygame.draw.rect(self.screen, self.text_gold, highlight_bg, width=1, border_radius=4)
        
        self.screen.blit(mode_render, mode_rect)


class AdvancedFeaturesViewer:
    def __init__(self, screen: pygame.Surface, career_stats: CareerStatistics):
        self.renderer = AdvancedFeaturesRenderer(screen, career_stats)
        self.visible = False

    def show(self):
        self.visible = True

    def hide(self):
        self.visible = False

    def toggle(self):
        self.visible = not self.visible

    def handle_input(self, key: int):
        if key == pygame.K_RIGHT:
            self.renderer.next_mode()
        elif key == pygame.K_LEFT:
            self.renderer.prev_mode()
        elif key == pygame.K_UP:
            self.renderer.scroll_history_up()
        elif key == pygame.K_DOWN:
            self.renderer.scroll_history_down()
    
    def handle_click(self, pos: Tuple[int, int]) -> bool:
        """Handle mouse click. Returns True if back button was clicked."""
        if self.renderer.back_button_rect and self.renderer.back_button_rect.collidepoint(pos):
            return True
        return False

    def render(self):
        if self.visible:
            self.renderer.render()
