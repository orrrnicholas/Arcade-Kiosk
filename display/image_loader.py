"""
Generic image loading and caching utility.
Consolidates duplicated image loading logic from arcade_renderer, slot_renderer, and menu.
"""
import os
from typing import Optional, Dict, Tuple
import pygame
import config


class ImageLoader:
    """Generic image loader with caching support."""
    
    def __init__(self):
        """Initialize the image loader with an empty cache."""
        self._cache: Dict[Tuple, Optional[pygame.Surface]] = {}
    
    def load_and_cache_image(
        self,
        filepath: str,
        width: int,
        height: int,
        cache_key: Optional[Tuple] = None,
        maintain_aspect: bool = False
    ) -> Optional[pygame.Surface]:
        """
        Load and cache an image with specified dimensions.
        
        Args:
            filepath: Path to the image file
            width: Target width for scaling
            height: Target height for scaling
            cache_key: Optional custom cache key. If None, uses (filepath, width, height)
            maintain_aspect: If True, scale maintaining aspect ratio within bounds
        
        Returns:
            Scaled pygame.Surface or None if loading fails
        """
        if cache_key is None:
            cache_key = (filepath, width, height, maintain_aspect)
        
        # Check cache first
        if cache_key in self._cache:
            return self._cache[cache_key]
        
        # Check if file exists
        if not os.path.exists(filepath):
            self._cache[cache_key] = None
            return None
        
        try:
            # Load image
            image = pygame.image.load(filepath).convert_alpha()
            
            # Calculate target dimensions
            if maintain_aspect:
                image_rect = image.get_rect()
                scale_ratio = min(width / image_rect.width, height / image_rect.height)
                target_w = max(1, int(image_rect.width * scale_ratio))
                target_h = max(1, int(image_rect.height * scale_ratio))
            else:
                target_w = width
                target_h = height
            
            # Scale based on config preference
            if config.CARD_IMAGE_USE_FAST_SCALE:
                scaled = pygame.transform.scale(image, (target_w, target_h))
            else:
                scaled = pygame.transform.smoothscale(image, (target_w, target_h))
            
            self._cache[cache_key] = scaled
            return scaled
            
        except (pygame.error, FileNotFoundError, Exception):
            self._cache[cache_key] = None
            return None
    
    def clear_cache(self):
        """Clear the entire image cache."""
        self._cache.clear()
    
    def get_cache_size(self) -> int:
        """Get the number of cached images."""
        return len(self._cache)
