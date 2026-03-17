#!/usr/bin/env python3
"""
Slot Machine RTP Tuning Tool
============================

Measures and calibrates slot game RTP to a target (default 99%) by adjusting
bonus trigger probabilities. Supports any slot variant with configurable shot counts.

Usage:
  python slot_rtp_tuner.py --measure                    # Measure current RTP
  python slot_rtp_tuner.py --suggest                    # Suggest trigger changes for 99% RTP
  python slot_rtp_tuner.py --tune 0.99                  # Auto-tune to 99% RTP
  python slot_rtp_tuner.py --measure --bets 1 2 3       # Measure only bets 1,2,3
  python slot_rtp_tuner.py --verify 0.01509 0.00140 0.00374  # Verify specific triggers
"""

import argparse
import random
import sys
from pathlib import Path
from typing import Dict, List, Tuple

# Add parent directory to path so imports work from tools/
sys.path.insert(0, str(Path(__file__).parent.parent))

from game.slot_machine import SlotMachineGame


class SlotRTPTuner:
    """Calibrate slot machine RTP through trigger probability tuning."""

    def __init__(self, target_rtp: float = 0.98):
        self.target_rtp = target_rtp
        self.g = SlotMachineGame(initial_dollars=1_000_000, denomination=1.0)
        self.max_bet = self.g.paytable.get_max_bet()

    def get_shots_for_bet(self, bet: int) -> int:
        """Return number of bonus shots awarded at this bet level."""
        # Authentic mapping: 1st/2nd/3rd credit gives 1/2/3 shots.
        return max(1, bet)

    def measure_base_rtp(self, bet: int) -> float:
        """Calculate exact base RTP (no bonus) by exhaustive reel enumeration."""
        self.g.BONUS_TRIGGER_CHANCE_BY_BET = {1: 0.0, 2: 0.0, 3: 0.0}
        total = 0
        count = 0
        for s1 in self.g.reel_sets[0]:
            for s2 in self.g.reel_sets[1]:
                for s3 in self.g.reel_sets[2]:
                    self.g.bonus_triggered = False
                    p, _ = self.g._evaluate_payout((s1, s2, s3), bet)
                    total += p
                    count += 1
        return total / count / bet

    def estimate_expected_shot_value(self, samples: int = 1_000_000) -> float:
        """Estimate expected payout per bonus shot via sampling."""
        random.seed(999)
        total = sum(
            self.g.BONUS_POCKETS[self.g._build_bonus_path()[0]]
            for _ in range(samples)
        )
        return total / samples

    def simulate_rtp(
        self, spins: int = 3_000_000, bet: int = 1, seed: int = 42
    ) -> float:
        """Run Monte Carlo to measure RTP at given bet with current trigger chances."""
        random.seed(seed)
        g = SlotMachineGame(initial_dollars=1_000_000, denomination=1.0)
        payout = 0
        for _ in range(spins):
            # Use the game's actual reel selection with virtual weighting
            symbols = tuple(g._roll_reel_symbol(i) for i in range(len(g.reel_sets)))
            g.bonus_triggered = False
            g.current_bet = bet
            p, _ = g._evaluate_payout(symbols, bet)
            # Apply line payout scaling for non-bonus wins
            if p > 0 and not g.bonus_triggered:
                p = g._scale_line_payout(p, bet)
            payout += p
            if g.bonus_triggered:
                shots = self.get_shots_for_bet(bet)
                for _ in range(shots):
                    pocket, _ = g._build_bonus_path()
                    payout += g.BONUS_POCKETS[pocket] * bet
        return payout / (spins * bet)

    def suggest_trigger_chances(self) -> Dict[int, float]:
        """Derive trigger probabilities to hit target RTP based on game math."""
        e_shot = self.estimate_expected_shot_value()
        pinball_prob = self.g.reel_sets[2].count("PINBALL") / len(
            self.g.reel_sets[2]
        )

        suggestions = {}
        for bet in range(1, self.max_bet + 1):
            base = self.measure_base_rtp(bet)
            shots = self.get_shots_for_bet(bet)
            bonus_rtp_needed = self.target_rtp - base
            unit_bonus = pinball_prob * shots * e_shot
            chance = max(0.0, bonus_rtp_needed / unit_bonus)
            suggestions[bet] = chance

        return suggestions

    def measure_all_bets(
        self, spins: int = 3_000_000, seeds: int = 3
    ) -> Dict[int, Dict[str, float]]:
        """Measure RTP for all bet levels with multiple seeds for variance."""
        results = {}
        for bet in range(1, self.max_bet + 1):
            rtps = [self.simulate_rtp(spins=spins, bet=bet, seed=1000 + bet * 100 + i) 
                    for i in range(seeds)]
            results[bet] = {
                "avg": sum(rtps) / len(rtps),
                "min": min(rtps),
                "max": max(rtps),
            }
        return results

    def apply_trigger_chances(self, chances: Dict[int, float]) -> None:
        """Update the game's BONUS_TRIGGER_CHANCE_BY_BET."""
        self.g.BONUS_TRIGGER_CHANCE_BY_BET = dict(chances)

    def print_current_config(self) -> None:
        """Display current trigger chances."""
        print("\n=== CURRENT TRIGGER CONFIGURATION ===")
        for bet in range(1, self.max_bet + 1):
            chance = self.g.BONUS_TRIGGER_CHANCE_BY_BET.get(bet, 0.0)
            shots = self.get_shots_for_bet(bet)
            print(f"Bet {bet} ({shots} shots): {chance:.6f}")

    def print_measurement_results(
        self, results: Dict[int, Dict[str, float]], label: str = "MEASUREMENT"
    ) -> None:
        """Pretty-print RTP measurement results."""
        print(f"\n=== {label} RESULTS ===")
        for bet in range(1, self.max_bet + 1):
            if bet in results:
                r = results[bet]
                print(
                    f"Bet {bet}: avg={r['avg']:.5f} (min={r['min']:.5f}, max={r['max']:.5f})"
                )

    def print_suggestions(self, suggestions: Dict[int, float]) -> None:
        """Display suggested trigger adjustments."""
        print(f"\n=== SUGGESTIONS FOR {self.target_rtp*100:.0f}% RTP ===")
        print("Update BONUS_TRIGGER_CHANCE_BY_BET to:")
        print("{")
        for bet in range(1, self.max_bet + 1):
            if bet in suggestions:
                chance = suggestions[bet]
                print(f"    {bet}: {chance:.6f},")
        print("}")


def main():
    parser = argparse.ArgumentParser(
        description="Tune slot machine RTP via trigger probability adjustment."
    )
    parser.add_argument("--measure", action="store_true", help="Measure current RTP")
    parser.add_argument("--suggest", action="store_true", help="Suggest trigger changes")
    parser.add_argument(
        "--tune", type=float, metavar="RTP", help="Auto-tune to target RTP (e.g., 0.99)"
    )
    parser.add_argument(
        "--verify",
        type=float,
        nargs="+",
        metavar="CHANCE",
        help="Verify specific trigger chances (one per bet)",
    )
    parser.add_argument(
        "--bets", type=int, nargs="+", default=[1, 2, 3], help="Bet levels to test"
    )
    parser.add_argument(
        "--spins",
        type=int,
        default=3_000_000,
        help="Spins per measurement (default 3M)",
    )
    parser.add_argument(
        "--seeds", type=int, default=3, help="Number of seed runs (default 3)"
    )
    parser.add_argument(
        "--target", type=float, default=0.98, help="Target RTP (default 0.98)"
    )

    args = parser.parse_args()

    tuner = SlotRTPTuner(target_rtp=args.target)

    if args.verify:
        print(f"\n=== VERIFYING {len(args.verify)} TRIGGER CHANCE(S) ===")
        for i, chance in enumerate(args.verify, start=1):
            tuner.g.BONUS_TRIGGER_CHANCE_BY_BET[i] = chance
        tuner.print_current_config()
        results = tuner.measure_all_bets(spins=args.spins, seeds=args.seeds)
        tuner.print_measurement_results(results, "VERIFICATION")

    elif args.measure:
        tuner.print_current_config()
        results = tuner.measure_all_bets(spins=args.spins, seeds=args.seeds)
        tuner.print_measurement_results(results, "CURRENT")

    elif args.suggest:
        tuner.print_current_config()
        suggestions = tuner.suggest_trigger_chances()
        tuner.print_suggestions(suggestions)

    elif args.tune:
        tuner.target_rtp = args.tune
        print(f"\nAuto-tuning to {args.tune*100:.0f}% RTP...")
        suggestions = tuner.suggest_trigger_chances()
        tuner.apply_trigger_chances(suggestions)
        tuner.print_suggestions(suggestions)
        print("\nVerifying tuned configuration...")
        results = tuner.measure_all_bets(spins=args.spins, seeds=args.seeds)
        tuner.print_measurement_results(results, "TUNED")

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
