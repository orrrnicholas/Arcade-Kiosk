"""Monte Carlo RTP validation for Black Stallion."""

from __future__ import annotations

import random
import time
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.black_stallion import BlackStallionSlot


def simulate(spins: int, lines: int, multiplier: int) -> tuple[float, int]:
    bet = lines * multiplier
    game = BlackStallionSlot(0.0)
    game.lines_bet = lines
    game.bet_multiplier = multiplier
    game.current_bet = bet

    total_wagered = 0
    total_won = 0
    top_awards = 0

    for _ in range(spins):
        total_wagered += bet
        game.active_hinges = {
            (between_reel, row)
            for between_reel in range(4)
            for row in range(3)
            if random.random() < 0.20
        }
        game.reels = [symbols.copy() for symbols in game._generate_final_symbols()]
        game.last_spin_win = 0
        game.winning_lines = []
        game.hinge_wilds_triggered = []

        game._detect_hinge_wilds()
        if game.hinge_wilds_triggered:
            original_reels = [reel.copy() for reel in game.reels]
            game._apply_hinge_wilds()
            game._evaluate_wins(original_reels=original_reels)
        else:
            game._evaluate_wins()

        total_won += game.last_spin_win
        if game.last_spin_win >= 100_000:
            top_awards += 1

    return (total_won / total_wagered * 100.0, top_awards)


def main() -> None:
    spins = 120_000
    print(f"Black Stallion RTP validation ({spins:,} spins per config)")
    print(f"LINE_PAYOUT_SCALE = {BlackStallionSlot.LINE_PAYOUT_SCALE}")
    print()

    start = time.time()
    for lines, mult, label in [
        (1, 1, "1x1"),
        (40, 1, "40x1"),
        (40, 10, "40x10"),
    ]:
        rtp, top_awards = simulate(spins, lines, mult)
        print(f"{label:<5} RTP={rtp:7.3f}%   top_awards={top_awards}")

    print()
    print(f"elapsed_sec={time.time() - start:.1f}")


if __name__ == "__main__":
    main()
