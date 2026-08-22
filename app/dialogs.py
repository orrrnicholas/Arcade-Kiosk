"""UI dialog rendering helpers for the kiosk app."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import pygame


def render_atm_dialog(screen: pygame.Surface, pending: Dict) -> Dict[str, Any]:
    """Render the ATM transaction selector and return its clickable controls."""
    overlay = pygame.Surface((screen.get_width(), screen.get_height()), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 190))
    screen.blit(overlay, (0, 0))

    dialog_width = min(760, screen.get_width() - 40)
    dialog_height = 430
    dialog_rect = pygame.Rect(
        (screen.get_width() - dialog_width) // 2,
        (screen.get_height() - dialog_height) // 2,
        dialog_width,
        dialog_height,
    )
    pygame.draw.rect(screen, (24, 48, 105), dialog_rect, border_radius=6)
    pygame.draw.rect(screen, (255, 215, 0), dialog_rect, width=4, border_radius=6)

    data = pending["data"]
    operation = data["operation"]
    selected_amount = data["amount_options_cents"][data["amount_index"]]
    balance_cents = data["balance_cents"]

    title_font = pygame.font.Font(None, 52)
    body_font = pygame.font.Font(None, 32)
    button_font = pygame.font.Font(None, 28)
    amount_font = pygame.font.Font(None, 30)

    title = title_font.render("ATM", True, (255, 255, 255))
    screen.blit(title, title.get_rect(centerx=dialog_rect.centerx, top=dialog_rect.top + 22))
    balance = body_font.render(f"BALANCE  ${balance_cents / 100:.2f}", True, (255, 215, 0))
    screen.blit(balance, balance.get_rect(centerx=dialog_rect.centerx, top=dialog_rect.top + 78))

    operation_rects: Dict[str, pygame.Rect] = {}
    operation_width = 220
    operation_gap = 20
    operation_y = dialog_rect.top + 125
    operation_start_x = dialog_rect.centerx - operation_width - operation_gap // 2
    for index, value in enumerate(("deposit", "withdraw")):
        rect = pygame.Rect(
            operation_start_x + index * (operation_width + operation_gap),
            operation_y,
            operation_width,
            54,
        )
        selected = operation == value
        fill = (20, 155, 90) if selected else (50, 75, 135)
        pygame.draw.rect(screen, fill, rect, border_radius=4)
        pygame.draw.rect(screen, (255, 255, 255), rect, width=3 if selected else 1, border_radius=4)
        label = button_font.render(value.upper(), True, (255, 255, 255))
        screen.blit(label, label.get_rect(center=rect.center))
        operation_rects[value] = rect

    prompt = body_font.render("SELECT AMOUNT", True, (255, 255, 255))
    screen.blit(prompt, prompt.get_rect(centerx=dialog_rect.centerx, top=dialog_rect.top + 205))

    amount_options: List[Tuple[int, pygame.Rect]] = []
    amounts = data["amount_options_cents"]
    amount_gap = 12
    amount_width = min(112, (dialog_width - 80 - amount_gap * (len(amounts) - 1)) // len(amounts))
    amounts_width = len(amounts) * amount_width + (len(amounts) - 1) * amount_gap
    amount_x = dialog_rect.centerx - amounts_width // 2
    amount_y = dialog_rect.top + 250
    for index, amount_cents in enumerate(amounts):
        rect = pygame.Rect(amount_x + index * (amount_width + amount_gap), amount_y, amount_width, 58)
        selected = amount_cents == selected_amount
        fill = (255, 215, 0) if selected else (40, 65, 125)
        text_color = (0, 0, 0) if selected else (255, 255, 255)
        pygame.draw.rect(screen, fill, rect, border_radius=4)
        pygame.draw.rect(screen, (255, 255, 255), rect, width=3 if selected else 1, border_radius=4)
        label = amount_font.render(f"${amount_cents // 100}", True, text_color)
        screen.blit(label, label.get_rect(center=rect.center))
        amount_options.append((amount_cents, rect))

    button_y = dialog_rect.bottom - 82
    confirm_rect = pygame.Rect(dialog_rect.centerx - 230, button_y, 210, 52)
    cancel_rect = pygame.Rect(dialog_rect.centerx + 20, button_y, 210, 52)
    pygame.draw.rect(screen, (20, 155, 90), confirm_rect, border_radius=4)
    pygame.draw.rect(screen, (255, 255, 255), confirm_rect, width=2, border_radius=4)
    pygame.draw.rect(screen, (170, 45, 45), cancel_rect, border_radius=4)
    pygame.draw.rect(screen, (255, 255, 255), cancel_rect, width=2, border_radius=4)
    confirm = button_font.render(operation.upper(), True, (255, 255, 255))
    cancel = button_font.render("CANCEL", True, (255, 255, 255))
    screen.blit(confirm, confirm.get_rect(center=confirm_rect.center))
    screen.blit(cancel, cancel.get_rect(center=cancel_rect.center))

    return {
        "operations": operation_rects,
        "amounts": amount_options,
        "confirm": confirm_rect,
        "cancel": cancel_rect,
    }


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
