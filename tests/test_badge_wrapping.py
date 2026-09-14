"""Test badge text wrapping for various hand names"""
if __name__ != "__main__":
    import pytest

    pytest.skip("manual badge wrapping demo", allow_module_level=True)

from typing import List

def test_badge_wrapping(hand_name: str, name_char_limit: int) -> List[str]:
    """Simulate the badge wrapping algorithm"""
    words = hand_name.split()
    lines: List[str] = []
    current_line = ""
    for word in words:
        trial = f"{current_line} {word}".strip()
        if len(trial) <= name_char_limit or not current_line:
            current_line = trial
        else:
            lines.append(current_line)
            current_line = word
        if len(lines) == 2:
            break
    if current_line and len(lines) < 2:
        lines.append(current_line)
    if not lines:
        lines = [hand_name]
    return lines


# Test cases
hands = [
    "Jacks or Better",
    "Three of a Kind",
    "Straight Flush",
    "Four of a Kind",
    "Royal Flush",
    "Full House",
    "Flush",
    "Straight",
    "Two Pair",
    "Four Aces with 2-4 Kicker",
    "Four 2-4 with A-4 Kicker",
    "Natural Royal Flush",
]

print("GRID BADGE WRAPPING (char_limit = 14):")
print("=" * 60)
for hand in hands:
    lines = test_badge_wrapping(hand, 14)
    print(f"{hand:30} -> {lines}")

print("\nBASE BADGE WRAPPING (char_limit = 18):")
print("=" * 60)
for hand in hands:
    lines = test_badge_wrapping(hand, 18)
    print(f"{hand:30} -> {lines}")

print("\nPAYTABLE DISPLAY (char_limit = 25):")
print("=" * 60)
for hand in hands:
    wrapped = hand[:25]
    print(f"{hand:30} -> {wrapped}")
