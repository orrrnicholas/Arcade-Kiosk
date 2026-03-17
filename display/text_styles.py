"""
Shared text rendering utilities for consistent styling across game and menu displays.
Provides cash-style text (gold fill, red outline, blue shadow) for credits/wins.
"""
import pygame
from typing import Tuple


def create_cash_style_text_surface(text: str, font: pygame.font.Font) -> pygame.Surface:
    """
    Create outlined cash-display text that matches arcade value styling.
    
    This produces text with:
    - Gold fill color (255, 215, 0)
    - Red outline (215, 25, 25) 
    - Blue shadow (18, 65, 175)
    
    Args:
        text: The text to render
        font: Pygame font to use for rendering
        
    Returns:
        Pygame surface with the styled text
    """
    fill_color = (255, 215, 0)      # Gold
    outline_color = (215, 25, 25)   # Red
    shadow_color = (18, 65, 175)    # Blue
    outline = 2
    shadow_offset = (2, 2)

    fill_surface = font.render(text, True, fill_color)
    text_w, text_h = fill_surface.get_size()

    surface = pygame.Surface(
        (text_w + (outline * 2) + abs(shadow_offset[0]), text_h + (outline * 2) + abs(shadow_offset[1])),
        pygame.SRCALPHA,
    )

    origin_x = outline
    origin_y = outline
    shadow_x = origin_x + max(0, shadow_offset[0])
    shadow_y = origin_y + max(0, shadow_offset[1])

    # Render shadow first
    shadow_surface = font.render(text, True, shadow_color)
    surface.blit(shadow_surface, (shadow_x, shadow_y))

    # Then outline
    for dx in range(-outline, outline + 1):
        for dy in range(-outline, outline + 1):
            if dx == 0 and dy == 0:
                continue
            outline_surface = font.render(text, True, outline_color)
            surface.blit(outline_surface, (origin_x + dx, origin_y + dy))

    # Finally the fill on top
    surface.blit(fill_surface, (origin_x, origin_y))
    return surface


def render_cash_style_text(screen: pygame.Surface, text: str, font: pygame.font.Font, 
                           x: int, y: int) -> pygame.Rect:
    """
    Render cash-style outlined text to a screen and return its on-screen rect.
    
    Args:
        screen: Pygame surface to render to
        text: The text to render
        font: Pygame font to use
        x: X position
        y: Y position
        
    Returns:
        The rectangle where the text was drawn
    """
    text_surface = create_cash_style_text_surface(text, font)
    rect = text_surface.get_rect(topleft=(x, y))
    screen.blit(text_surface, rect)
    return rect


def render_credits_win_display(screen: pygame.Surface, label: str, value_text: str,
                               x: int, y: int, right_align: bool = False) -> pygame.Rect:
    """
    Render a credits or win display with consistent styling (label + value).
    
    This is the standard format used throughout the arcade kiosk for
    displaying credits and win amounts.
    
    Args:
        screen: Pygame surface to render to
        label: Label text (e.g., "CREDITS", "WIN")
        value_text: Value text (e.g., "1250", "$31.25")
        x: X position
        y: Y position  
        right_align: If True, align to the right side at x position
        
    Returns:
        Combined rectangle covering both label and value
    """
    label_font = pygame.font.Font(None, 42)
    value_font = pygame.font.Font(None, 70)
    
    label_surface = create_cash_style_text_surface(label, label_font)
    value_surface = create_cash_style_text_surface(value_text, value_font)
    
    if right_align:
        label_rect = label_surface.get_rect(right=x, y=y)
        value_rect = value_surface.get_rect(right=x, y=y + 34)
    else:
        label_rect = label_surface.get_rect(x=x, y=y)
        value_rect = value_surface.get_rect(x=x, y=y + 34)
    
    screen.blit(label_surface, label_rect)
    screen.blit(value_surface, value_rect)
    
    return label_rect.union(value_rect)
