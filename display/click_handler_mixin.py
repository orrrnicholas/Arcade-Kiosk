"""
Mixin class for common click/collision detection functionality.
Consolidates duplicated collision detection logic from arcade_renderer and slot_renderer.
"""
from typing import Tuple, Optional, Dict
import pygame


class ClickHandlerMixin:
    """
    Mixin providing common click detection methods for renderers.
    
    Expects the class to have:
    - self.credits_rect: pygame.Rect or None
    - self.coin_rect: pygame.Rect or None
    - self.button_rects: Dict[str, pygame.Rect]
    - self.disabled_button_keys: set (optional, for arcade_renderer)
    """
    
    def is_credits_display_clicked(self, pos: Tuple[int, int]) -> bool:
        """
        Check if the credits display area was clicked.
        
        Args:
            pos: (x, y) mouse position
        
        Returns:
            True if credits display was clicked, False otherwise
        """
        return bool(
            hasattr(self, 'credits_rect') 
            and self.credits_rect 
            and self.credits_rect.collidepoint(pos)
        )
    
    def toggle_credits_display(self) -> None:
        """Toggle between showing credits and dollar amount."""
        if hasattr(self, 'show_credits_as_dollars'):
            self.show_credits_as_dollars = not self.show_credits_as_dollars
    
    def is_denomination_coin_clicked(self, pos: Tuple[int, int]) -> bool:
        """
        Check if the denomination coin was clicked.
        
        Args:
            pos: (x, y) mouse position
        
        Returns:
            True if denomination coin was clicked, False otherwise
        """
        return bool(
            hasattr(self, 'coin_rect') 
            and self.coin_rect 
            and self.coin_rect.collidepoint(pos)
        )
    
    def get_clicked_button(self, pos: Tuple[int, int]) -> Optional[str]:
        """
        Find which button (if any) was clicked at the given position.
        
        Args:
            pos: (x, y) mouse position
        
        Returns:
            Button name string if a valid button was clicked, None otherwise
        """
        if not hasattr(self, 'button_rects'):
            return None
        
        for button_name, rect in self.button_rects.items():
            if rect.collidepoint(pos):
                # Check if button is disabled (arcade_renderer has this feature)
                if hasattr(self, 'disabled_button_keys') and button_name in self.disabled_button_keys:
                    return None
                return button_name
        
        return None
