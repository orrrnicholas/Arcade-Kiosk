"""
Utility functions for formatting and normalizing display values.
Consolidates duplicated formatting logic from arcade_renderer, slot_renderer, and menu.
"""


def format_denomination_label(denomination: float) -> str:
    """
    Format denomination value as menu-style label (for coin asset lookup).
    
    Args:
        denomination: The denomination value (e.g., 0.05, 0.25, 1.0, 5.0)
    
    Returns:
        Formatted string like "$5", "$1", "25\u00a2", "5\u00a2"
    
    Examples:
        >>> format_denomination_label(5.0)
        '$5'
        >>> format_denomination_label(0.25)
        '25¢'
    """
    if denomination >= 1.0:
        # Denominations are whole dollars in this range
        return f"${int(denomination)}"
    cents = int(round(denomination * 100))
    return f"{cents}\u00a2"


def normalize_denom_id(denomination_label: str) -> str:
    """
    Normalize denomination label to filename format for asset lookup.
    
    Args:
        denomination_label: Label like "5\u00a2", "25\u00a2", "$1", "$5"
    
    Returns:
        Normalized ID like "5cent", "25cent", "1dollar", "5dollar"
    
    Examples:
        >>> normalize_denom_id("5¢")
        '5cent'
        >>> normalize_denom_id("$1")
        '1dollar'
    """
    label = denomination_label.lower().strip()
    
    # Handle cent denominations (supports both ¢ and \u00a2)
    if '\u00a2' in label or '¢' in label:
        number = label.replace('\u00a2', '').replace('¢', '').strip()
        return f'{number}cent'
    
    # Handle dollar denominations
    if '$' in label:
        number = label.replace('$', '').strip()
        return f'{number}dollar'
    
    # Fallback: sanitize to alphanumeric with underscores
    safe = []
    for ch in label:
        safe.append(ch if ch.isalnum() else '_')
    return ''.join(safe).strip('_')
