"""Unit tests for Super Triple Play mode."""

import sys
import unittest
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from game.paytables import get_paytable
from game.poker_game import VideoPokerGame, GameState


class TestSuperTriplePlay(unittest.TestCase):
    """Validate Super Triple Play paytable and game rules."""

    def test_super_paytables_use_six_coin_max_bet(self):
        """Super Triple Play variants should expose max bet = 6."""
        for variant in ["Jacks or Better", "Deuces Wild", "Double Double Bonus"]:
            paytable = get_paytable(variant, super_triple_play=True)
            self.assertEqual(paytable.get_max_bet(), 6)

    def test_super_jacks_or_better_boosted_rows(self):
        """Super Triple Play JoB should include boosted payouts at 6 coins."""
        paytable = get_paytable("Jacks or Better", super_triple_play=True)

        self.assertEqual(paytable.get_payout("Straight Flush", 6), 300)
        self.assertEqual(paytable.get_payout("Four of a Kind", 6), 500)
        self.assertEqual(paytable.get_payout("Full House", 6), 55)
        self.assertEqual(paytable.get_payout("Straight Flush", 5), 0)

        self.assertTrue(paytable.is_super_row("Straight Flush"))
        self.assertTrue(paytable.is_super_row("Four of a Kind"))

    def test_super_triple_play_requires_max_bet(self):
        """Super Triple Play should reject non-max bet amounts."""
        game = VideoPokerGame(
            variant="Jacks or Better",
            num_hands=3,
            initial_dollars=100.0,
            denomination=0.25,
            super_triple_play=True,
        )

        self.assertEqual(game.paytable.get_max_bet(), 6)
        self.assertFalse(game.place_bet(5))
        self.assertEqual(game.state, GameState.IDLE)

        self.assertTrue(game.place_bet(6))
        self.assertEqual(game.current_bet, 6)

    def test_super_triple_play_hand_counts_exclude_single_play(self):
        """In Super Triple Play, change_num_hands should only allow 3/5/10."""
        game = VideoPokerGame(
            variant="Double Double Bonus",
            num_hands=3,
            initial_dollars=100.0,
            denomination=0.25,
            super_triple_play=True,
        )

        game.change_num_hands(1)
        self.assertEqual(game.num_hands, 3)

        game.change_num_hands(5)
        self.assertEqual(game.num_hands, 5)


if __name__ == "__main__":
    unittest.main()
