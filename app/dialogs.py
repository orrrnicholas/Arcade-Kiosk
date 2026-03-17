"""UI dialog rendering helpers for the kiosk app."""

from __future__ import annotations

from typing import Dict, Optional, Tuple

import pygame


def render_confirmation_dialog(
    screen: pygame.Surface,
    pending_confirmation: Optional[Dict],
) -> Tuple[Optional[pygame.Rect], Optional[pygame.Rect]]:
    """Render confirmation dialog overlay and return button rectangles."""
    if not pending_confirmation:
        return None, None

    overlay = pygame.Surface((screen.get_width(), screen.get_height()))
    overlay.set_alpha(180)
    overlay.fill((0, 0, 0))
    screen.blit(overlay, (0, 0))

    dialog_width = 500
    dialog_height = 250
    dialog_x = (screen.get_width() - dialog_width) // 2
    dialog_y = (screen.get_height() - dialog_height) // 2

    dialog_rect = pygame.Rect(dialog_x, dialog_y, dialog_width, dialog_height)
    pygame.draw.rect(screen, (30, 60, 130), dialog_rect)
    pygame.draw.rect(screen, (255, 215, 0), dialog_rect, 4)

    font_large = pygame.font.Font(None, 36)
    font_medium = pygame.font.Font(None, 28)
    font_small = pygame.font.Font(None, 24)

    message = pending_confirmation.get("message", "")
    submessage = pending_confirmation.get("submessage", "")
    yes_label = pending_confirmation.get("yes_label", "YES")
    no_label = pending_confirmation.get("no_label", "NO")

    message_text = font_large.render(message, True, (255, 255, 255))
    message_rect = message_text.get_rect(centerx=dialog_x + dialog_width // 2, top=dialog_y + 40)
    screen.blit(message_text, message_rect)

    if submessage:
        sub_text = font_medium.render(submessage, True, (255, 215, 0))
        sub_rect = sub_text.get_rect(centerx=dialog_x + dialog_width // 2, top=message_rect.bottom + 10)
        screen.blit(sub_text, sub_rect)

    button_width = 150
    button_height = 50
    button_y = dialog_y + dialog_height - button_height - 30

    yes_x = dialog_x + (dialog_width // 2) - button_width - 20
    yes_rect = pygame.Rect(yes_x, button_y, button_width, button_height)

    # Draw left button with focus indicator
    yes_focused = pending_confirmation.get("focused_button") == "yes"
    yes_color = (0, 255, 100) if yes_focused else (0, 200, 0)
    pygame.draw.rect(screen, yes_color, yes_rect)
    pygame.draw.rect(screen, (255, 255, 255), yes_rect, 3 if yes_focused else 2)
    yes_text = font_small.render(yes_label, True, (255, 255, 255))
    yes_text_rect = yes_text.get_rect(center=yes_rect.center)
    screen.blit(yes_text, yes_text_rect)

    no_x = dialog_x + (dialog_width // 2) + 20
    no_rect = pygame.Rect(no_x, button_y, button_width, button_height)

    # Draw right button with focus indicator
    no_focused = pending_confirmation.get("focused_button") == "no"
    no_color = (255, 100, 100) if no_focused else (200, 0, 0)
    pygame.draw.rect(screen, no_color, no_rect)
    pygame.draw.rect(screen, (255, 255, 255), no_rect, 3 if no_focused else 2)
    no_text = font_small.render(no_label, True, (255, 255, 255))
    no_text_rect = no_text.get_rect(center=no_rect.center)
    screen.blit(no_text, no_text_rect)

    return yes_rect, no_rect
