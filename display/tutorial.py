"""
Tutorial System - Interactive player education for video poker

Features:
- Multi-page walkthrough
- Topics: Welcome, Betting, Holding, Drawing, Winning, Strategy
- Keyboard navigation
- Clear examples and explanations
"""

import pygame
from enum import Enum
from typing import Optional, Tuple, List


class TutorialPage(Enum):
    """Tutorial pages in sequence"""
    WELCOME = 0
    OBJECTIVE = 1
    BETTING = 2
    DEALING = 3
    HOLDING = 4
    DRAWING = 5
    WINNING = 6
    STRATEGY = 7
    PAYTABLE = 8
    TIPS = 9


class TutorialRenderer:
    """
    Renders interactive tutorial pages
    
    Displays educational content with examples and navigation
    """
    
    def __init__(self, screen: pygame.Surface):
        """
        Initialize tutorial renderer
        
        Args:
            screen: Pygame surface to render to
        """
        self.screen = screen
        self.width = screen.get_width()
        self.height = screen.get_height()
        
        # Current page
        self.current_page = TutorialPage.WELCOME
        
        # Initialize fonts
        pygame.font.init()
        self.font_title = pygame.font.Font(None, 56)
        self.font_header = pygame.font.Font(None, 40)
        self.font_body = pygame.font.Font(None, 28)
        self.font_small = pygame.font.Font(None, 24)
        
        # Colors
        self.bg_dark = (30, 60, 130)
        self.bg_panel = (20, 40, 100)
        self.text_white = (255, 255, 255)
        self.text_yellow = (255, 215, 0)
        self.text_gold = (218, 165, 32)
        self.text_green = (0, 255, 100)
        self.text_orange = (255, 165, 0)
        
        # Tutorial content
        self.pages = {
            TutorialPage.WELCOME: {
                'title': 'WELCOME TO VIDEO POKER',
                'content': [
                    "Video Poker combines the simplicity of slots with the strategy of poker.",
                    "",
                    "Your goal: Make the best 5-card poker hand to win credits.",
                    "",
                    "This game uses authentic poker hand rankings and payouts.",
                    "",
                    "You can play single hand or multiple hands simultaneously.",
                ],
                'tip': '👉 NEXT: Learn the objective',
            },
            TutorialPage.OBJECTIVE: {
                'title': 'GAME OBJECTIVE',
                'content': [
                    "Each round, you receive 5 cards.",
                    "",
                    "You must decide which cards to HOLD and which to DISCARD.",
                    "",
                    "After you draw, your hand is evaluated against the paytable.",
                    "",
                    "Higher poker hands (Flush, Straight, etc.) pay more credits.",
                    "",
                    "Try to form the highest-ranking hand possible!",
                ],
                'tip': '👉 NEXT: Learn how to place bets',
            },
            TutorialPage.BETTING: {
                'title': 'HOW TO BET',
                'content': [
                    "BETTING PHASE: Before any cards are dealt",
                    "",
                    "Buttons:",
                    "  • BET ONE - Increase bet by 1 credit (minimum 1, max 5)",
                    "  • MAX BET - Automatically bet 5 credits (best for Royal Flush)",
                    "",
                    "Bet Amount Affects: ROI on wins (5-coin bets pay bonus on Royal)",
                    "",
                    "Minimum bet: 1 credit per hand",
                ],
                'tip': '💡 TIP: Max bet is usually optimal (5 credits gives Royal bonus)',
            },
            TutorialPage.DEALING: {
                'title': 'INITIAL DEAL',
                'content': [
                    "After placing your bet, press DEAL.",
                    "",
                    "You receive 5 cards for each hand in your game.",
                    "",
                    "In Multihand games (3, 5, 10 hands):",
                    "  • All hands start with the SAME initial 5 cards",
                    "  • Each hand can HOLD different cards",
                    "  • Each hand draws from its own 47-card deck",
                    "",
                    "This creates unique opportunities on each hand!",
                ],
                'tip': '👉 NEXT: Learn the HOLDING phase',
            },
            TutorialPage.HOLDING: {
                'title': 'DECISION: HOLD OR DISCARD',
                'content': [
                    "This is where STRATEGY matters!",
                    "",
                    "For each card, decide: HOLD (keep) or DISCARD (replace)",
                    "",
                    "HOLD BUTTONS (1-5): Click a card or press button to toggle hold.",
                    "  • Button lights up when card is marked HELD",
                    "  • Card shows locked indicator",
                    "",
                    "General tips:",
                    "  • High pairs (J or better) - usually hold the pair",
                    "  • 4-card straights/flushes - draw for the 5th card",
                    "  • Weak hands - sometimes fold everything for new hand",
                ],
                'tip': '💡 TIP: Use STRATEGY ADVISOR to see optimal holds',
            },
            TutorialPage.DRAWING: {
                'title': 'DRAW & REPLACEMENT',
                'content': [
                    "After marking your holds, press DEAL/DRAW.",
                    "",
                    "What happens:",
                    "  • Held cards stay visible",
                    "  • Discarded cards are replaced with new cards",
                    "  • In multihand: each hand gets different replacement cards",
                    "",
                    "Animation shows: Cards reveal one by one for effect.",
                    "",
                    "The moment of truth: Will you make a winning hand?",
                ],
                'tip': '👉 NEXT: Learn the payouts',
            },
            TutorialPage.WINNING: {
                'title': 'PAYOUTS & WINNING',
                'content': [
                    "Your final 5-card hand is scored automatically.",
                    "",
                    "Winning hands (pay credits to you):",
                    "  • Royal Flush: 4000 coins (with 5-coin max bet!)",
                    "  • Straight Flush: 250 coins",
                    "  • Four of a Kind: 125-400 coins",
                    "  • Full House: 45 coins",
                    "  • Flush: 30 coins",
                    "  • Straight: 20 coins",
                    "",
                    "Press VIEW PAYTABLE to see all hand rankings.",
                ],
                'tip': '💡 Each variant has different payouts - check paytable!',
            },
            TutorialPage.STRATEGY: {
                'title': 'BASIC STRATEGY TIPS',
                'content': [
                    "HAND PRIORITY (what to hold):",
                    "",
                    "1. Three of a Kind or better: ALWAYS hold",
                    "2. Two Pair: ALWAYS hold both pairs",
                    "3. Pair of Jacks or higher: Usually hold",
                    "4. 4-Card Straight/Flush: Hold and draw",
                    "5. High Cards (A, K, Q, J): Sometimes hold",
                    "6. 3-Card Straight Flush: Hold and draw",
                    "7. Nothing: Discard all and draw 5 new cards",
                ],
                'tip': '🎯 Perfect strategy requires memorization - use STRATEGY ADVISOR!',
            },
            TutorialPage.PAYTABLE: {
                'title': 'UNDERSTANDING PAYTABLES',
                'content': [
                    "Different game variants have different paytables.",
                    "",
                    "Your current variant affects:",
                    "  • Which hands pay and how much",
                    "  • Return to Player (RTP) percentage",
                    "  • Winning strategy",
                    "",
                    "RTP = Long-term player return (99%+ is excellent)",
                    "",
                    "Always check the paytable before playing a new variant!",
                    "",
                    "View paytable anytime: PAYTABLE button in main menu.",
                ],
                'tip': 'VIEW PAYTABLE now to see all winning hands and payouts!',
            },
            TutorialPage.TIPS: {
                'title': 'FINAL TIPS FOR SUCCESS',
                'content': [
                    "🎯 SMART PLAY:",
                    "  • Always max bet (5 coins) - Royal Flush bonus",
                    "  • Use STRATEGY ADVISOR - highlights optimal holds",
                    "  • Understand your paytable before playing",
                    "",
                    "💰 BANKROLL MANAGEMENT:",
                    "  • Set a loss limit before playing",
                    "  • Don't chase losses",
                    "  • Track your wins and losses via STATISTICS",
                    "",
                    "🎬 HAVE FUN:",
                    "  • Video Poker is entertainment first",
                    "  • Enjoy the experience!",
                ],
                'tip': 'Ready to play? Select a game from the main menu!',
            },
        }
    
    def next_page(self):
        """Go to next page"""
        pages = list(TutorialPage)
        current_idx = pages.index(self.current_page)
        if current_idx < len(pages) - 1:
            self.current_page = pages[current_idx + 1]
    
    def prev_page(self):
        """Go to previous page"""
        pages = list(TutorialPage)
        current_idx = pages.index(self.current_page)
        if current_idx > 0:
            self.current_page = pages[current_idx - 1]
    
    def render(self) -> None:
        """Render current tutorial page"""
        # Background
        self.screen.fill(self.bg_dark)
        
        # Header
        self._render_header()
        
        # Page content
        page_data = self.pages[self.current_page]
        self._render_content(page_data)
        
        # Footer with navigation
        self._render_footer()
    
    def _render_header(self):
        """Render header with page title and progress"""
        header_rect = pygame.Rect(0, 0, self.width, 80)
        pygame.draw.rect(self.screen, self.bg_panel, header_rect)
        pygame.draw.line(self.screen, self.text_gold, (0, 80), (self.width, 80), 3)
        
        # Page number
        pages = list(TutorialPage)
        page_num = pages.index(self.current_page) + 1
        page_total = len(pages)
        
        progress_text = self.font_small.render(
            f"Page {page_num} of {page_total}",
            True, self.text_orange
        )
        self.screen.blit(progress_text, (20, 25))
        
        # Title
        title = self.pages[self.current_page]['title']
        title_text = self.font_title.render(title, True, self.text_yellow)
        title_rect = title_text.get_rect(centerx=self.width // 2, centery=50)
        self.screen.blit(title_text, title_rect)
    
    def _render_content(self, page_data: dict):
        """Render page content"""
        y = 120
        
        # Content lines
        for line in page_data['content']:
            if line == "":
                y += 20  # Extra space for blank lines
                continue
            
            # Wrap long lines
            text_obj = self.font_body.render(line, True, self.text_white)
            self.screen.blit(text_obj, (50, y))
            y += 45
        
        # Tip at bottom
        y = self.height - 200
        pygame.draw.line(self.screen, self.text_gold, (30, y), (self.width - 30, y), 2)
        
        y += 20
        tip_text = self.font_header.render(page_data['tip'], True, self.text_green)
        tip_rect = tip_text.get_rect(centerx=self.width // 2, top=y)
        self.screen.blit(tip_text, tip_rect)
    
    def _render_footer(self):
        """Render navigation footer"""
        footer_height = 80
        footer_rect = pygame.Rect(0, self.height - footer_height, self.width, footer_height)
        pygame.draw.rect(self.screen, self.bg_panel, footer_rect)
        pygame.draw.line(self.screen, self.text_gold, (0, self.height - footer_height),
                        (self.width, self.height - footer_height), 3)
        
        pages = list(TutorialPage)
        current_idx = pages.index(self.current_page)
        
        # Previous button
        if current_idx > 0:
            prev_text = self.font_body.render("◀  PREVIOUS", True, self.text_white)
            self.screen.blit(prev_text, (30, self.height - 60))
        
        # Next button
        if current_idx < len(pages) - 1:
            next_text = self.font_body.render("NEXT  ▶", True, self.text_white)
            next_rect = next_text.get_rect(right=self.width - 30, top=self.height - 60)
            self.screen.blit(next_text, next_rect)
        else:
            done_text = self.font_body.render("DONE! Press D", True, self.text_green)
            done_rect = done_text.get_rect(right=self.width - 30, top=self.height - 60)
            self.screen.blit(done_text, done_rect)
        
        # Shortcut help
        help_text = self.font_small.render("Use ← → Arrow Keys to navigate | Press D to close", True, self.text_orange)
        help_rect = help_text.get_rect(centerx=self.width // 2, top=self.height - 35)
        self.screen.blit(help_text, help_rect)


class Tutorial:
    """
    Main tutorial interface
    
    Handles:
    - Visibility
    - Navigation
    - Input processing
    """
    
    def __init__(self, screen: pygame.Surface):
        """
        Initialize tutorial
        
        Args:
            screen: Pygame surface
        """
        self.renderer = TutorialRenderer(screen)
        self.visible = False
    
    def show(self):
        """Show tutorial"""
        self.visible = True
        self.renderer.current_page = TutorialPage.WELCOME
    
    def hide(self):
        """Hide tutorial"""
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
            # Next page
            self.renderer.next_page()
        
        elif key == pg.K_LEFT:
            # Previous page
            self.renderer.prev_page()
        
        elif key == pg.K_d:
            # D key - close tutorial
            self.hide()
    
    def render(self):
        """Render tutorial if visible"""
        if self.visible:
            self.renderer.render()
