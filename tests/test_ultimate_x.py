"""
Unit tests for Ultimate X video poker feature
Tests multiplier logic, hand tracking, and variant support
"""
import unittest
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from game.ultimate_x import UltimateXEngine


class TestUltimateXEngine(unittest.TestCase):
    """Test cases for UltimateXEngine"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.engine = UltimateXEngine()
    
    def test_initialization_valid_configs(self):
        """Test initialization with valid configurations"""
        # Test 5-play Jacks or Better
        self.engine.initialize(5, "Jacks or Better")
        self.assertEqual(self.engine.play_count, 5)
        self.assertEqual(self.engine.variant, "Jacks or Better")
        self.assertTrue(self.engine.is_enabled())
        self.assertEqual(len(self.engine.current_multipliers), 5)
        self.assertEqual(self.engine.current_multipliers, [1, 1, 1, 1, 1])
        
        # Test 3-play Double Double Bonus
        self.engine.initialize(3, "Double Double Bonus")
        self.assertEqual(self.engine.play_count, 3)
        self.assertEqual(self.engine.variant, "Double Double Bonus")
        self.assertTrue(self.engine.is_enabled())
        self.assertEqual(len(self.engine.current_multipliers), 3)
        
        # Test 10-play Deuces Wild
        self.engine.initialize(10, "Deuces Wild")
        self.assertEqual(self.engine.play_count, 10)
        self.assertEqual(self.engine.variant, "Deuces Wild")
        self.assertTrue(self.engine.is_enabled())
        self.assertEqual(len(self.engine.current_multipliers), 10)
    
    def test_initialization_single_play_disables(self):
        """Test that single play disables Ultimate X"""
        self.engine.initialize(1, "Jacks or Better")
        self.assertFalse(self.engine.is_enabled())
        self.assertEqual(self.engine.play_count, 1)
        self.assertEqual(self.engine.current_multipliers, [1])
    
    def test_initialization_invalid_play_count(self):
        """Test initialization with invalid play count"""
        with self.assertRaises(ValueError):
            self.engine.initialize(7, "Jacks or Better")
        
        with self.assertRaises(ValueError):
            self.engine.initialize(0, "Jacks or Better")
    
    def test_initialization_invalid_variant(self):
        """Test initialization with unsupported variant"""
        with self.assertRaises(ValueError):
            self.engine.initialize(5, "Unknown Variant")
    
    def test_reset_multipliers(self):
        """Test resetting multipliers to base values"""
        self.engine.initialize(5, "Jacks or Better")
        
        # Manually set some multipliers
        self.engine.current_multipliers = [2, 3, 12, 1, 7]
        self.engine.next_multipliers = [4, 1, 1, 11, 1]
        
        # Reset should bring everything back to 1x
        self.engine.reset_multipliers()
        self.assertEqual(self.engine.current_multipliers, [1, 1, 1, 1, 1])
        self.assertEqual(self.engine.next_multipliers, [1, 1, 1, 1, 1])
    
    def test_apply_multipliers_basic(self):
        """Test applying multipliers to base payouts"""
        self.engine.initialize(5, "Jacks or Better")
        
        # Set current multipliers
        self.engine.current_multipliers = [2, 3, 1, 12, 7]
        
        # Base payouts
        base_payouts = [5, 10, 0, 9, 4]
        
        # Apply multipliers
        result = self.engine.apply_multipliers(base_payouts)
        
        # Expected: [5*2, 10*3, 0*1, 9*12, 4*7]
        expected = [10, 30, 0, 108, 28]
        self.assertEqual(result, expected)
    
    def test_apply_multipliers_when_disabled(self):
        """Test that multipliers don't apply when disabled"""
        self.engine.initialize(1, "Jacks or Better")  # Single play disables
        
        base_payouts = [25]
        result = self.engine.apply_multipliers(base_payouts)
        
        # Should return unchanged
        self.assertEqual(result, base_payouts)
    
    def test_apply_multipliers_wrong_length(self):
        """Test error handling for mismatched payout list length"""
        self.engine.initialize(5, "Jacks or Better")
        
        with self.assertRaises(ValueError):
            self.engine.apply_multipliers([5, 10, 15])  # Only 3 payouts for 5-play
    
    def test_update_next_multipliers_jacks_or_better(self):
        """Test updating multipliers based on Jacks or Better results"""
        self.engine.initialize(5, "Jacks or Better")
        
        # Simulate hand results: 2 winners, 3 losers
        hand_results = [
            "Full House",      # Should get 12x
            "Two Pair",        # Should get 3x
            "High Card",       # Loser - 1x
            "",                # Loser - 1x
            "Jacks or Better"  # Should get 2x
        ]
        
        self.engine.update_next_multipliers(hand_results)
        
        expected = [12, 3, 1, 1, 2]
        self.assertEqual(self.engine.next_multipliers, expected)
    
    def test_update_next_multipliers_double_double_bonus(self):
        """Test updating multipliers for Double Double Bonus variant"""
        self.engine.initialize(5, "Double Double Bonus")
        
        hand_results = [
            "Four Aces with 2-4 Kicker",  # 2x
            "Four 5-K",                    # 3x (5-play)
            "Straight",                    # 8x
            "High Card",                   # 1x
            "Flush"                        # 10x
        ]
        
        self.engine.update_next_multipliers(hand_results)
        expected = [2, 3, 8, 1, 10]
        self.assertEqual(self.engine.next_multipliers, expected)
    
    def test_update_next_multipliers_deuces_wild(self):
        """Test updating multipliers for Deuces Wild variant"""
        self.engine.initialize(5, "Deuces Wild")
        
        hand_results = [
            "Natural Royal Flush",  # 2x
            "Straight Flush",       # 12x
            "Four of a Kind",       # 7x
            "Full House",           # 6x
            "Pair"                  # Not in table - 1x
        ]
        
        self.engine.update_next_multipliers(hand_results)
        expected = [2, 12, 7, 6, 1]
        self.assertEqual(self.engine.next_multipliers, expected)
    
    def test_advance_round(self):
        """Test advancing to next round"""
        self.engine.initialize(5, "Jacks or Better")
        
        # Set up next multipliers
        self.engine.next_multipliers = [2, 3, 12, 1, 7]
        
        # Advance round
        self.engine.advance_round()
        
        # Next multipliers should become current
        self.assertEqual(self.engine.current_multipliers, [2, 3, 12, 1, 7])
        
        # Next multipliers should reset to 1x
        self.assertEqual(self.engine.next_multipliers, [1, 1, 1, 1, 1])
    
    def test_complete_round_cycle(self):
        """Test a complete round cycle with multiplier carryover"""
        self.engine.initialize(3, "Jacks or Better")
        
        # Round 1: Start with all 1x multipliers
        self.assertEqual(self.engine.current_multipliers, [1, 1, 1])
        
        # Base payouts for Round 1
        round1_payouts = [5, 0, 9]  # Hand 0: pair (5cr), Hand 1: loss, Hand 2: full house (9cr)
        
        # Apply multipliers (all 1x)
        result1 = self.engine.apply_multipliers(round1_payouts)
        self.assertEqual(result1, [5, 0, 9])
        
        # Update next multipliers based on results
        round1_results = ["Jacks or Better", "High Card", "Full House"]
        self.engine.update_next_multipliers(round1_results)
        self.assertEqual(self.engine.next_multipliers, [2, 1, 12])
        
        # Advance to Round 2
        self.engine.advance_round()
        self.assertEqual(self.engine.current_multipliers, [2, 1, 12])
        
        # Round 2: Apply new multipliers
        round2_payouts = [5, 6, 4]  # Hand 0: pair (5cr), Hand 1: flush (6cr), Hand 2: straight (4cr)
        result2 = self.engine.apply_multipliers(round2_payouts)
        self.assertEqual(result2, [10, 6, 48])  # [5*2, 6*1, 4*12]
        
        # Update next multipliers
        round2_results = ["Jacks or Better", "Flush", "Straight"]
        self.engine.update_next_multipliers(round2_results)
        self.assertEqual(self.engine.next_multipliers, [2, 11, 7])
        
        # Advance to Round 3
        self.engine.advance_round()
        self.assertEqual(self.engine.current_multipliers, [2, 11, 7])
    
    def test_multiplier_tables_correct_by_play_count(self):
        """Test that different play counts use correct multiplier tables"""
        # Jacks or Better: Four of a Kind multiplier varies by play count
        
        # 3-play: 2x
        self.engine.initialize(3, "Jacks or Better")
        self.assertEqual(self.engine.multiplier_table["Four of a Kind"], 2)
        
        # 5-play: 3x
        self.engine.initialize(5, "Jacks or Better")
        self.assertEqual(self.engine.multiplier_table["Four of a Kind"], 3)
        
        # 10-play: 3x
        self.engine.initialize(10, "Jacks or Better")
        self.assertEqual(self.engine.multiplier_table["Four of a Kind"], 3)
    
    def test_enable_disable(self):
        """Test enabling and disabling Ultimate X"""
        self.engine.initialize(5, "Jacks or Better")
        
        # Should start enabled
        self.assertTrue(self.engine.is_enabled())
        
        # Set some multipliers
        self.engine.current_multipliers = [2, 3, 12, 1, 7]
        
        # Disable
        self.engine.set_enabled(False)
        self.assertFalse(self.engine.is_enabled())
        
        # Multipliers should be reset
        self.assertEqual(self.engine.current_multipliers, [1, 1, 1, 1, 1])
        
        # Re-enable
        self.engine.set_enabled(True)
        self.assertTrue(self.engine.is_enabled())
    
    def test_get_supported_variants(self):
        """Test getting supported variants"""
        variants = UltimateXEngine.get_supported_variants()
        
        self.assertIn("Jacks or Better", variants)
        self.assertIn("Double Double Bonus", variants)
        self.assertIn("Deuces Wild", variants)
    
    def test_get_supported_play_counts(self):
        """Test getting supported play counts"""
        play_counts = UltimateXEngine.get_supported_play_counts()
        
        self.assertEqual(play_counts, [3, 5, 10])
        self.assertNotIn(1, play_counts)  # 1-play not supported
    
    def test_is_variant_supported(self):
        """Test checking variant support"""
        self.assertTrue(UltimateXEngine.is_variant_supported("Jacks or Better"))
        self.assertTrue(UltimateXEngine.is_variant_supported("Double Double Bonus"))
        self.assertTrue(UltimateXEngine.is_variant_supported("Deuces Wild"))
        self.assertFalse(UltimateXEngine.is_variant_supported("Unknown Variant"))
    
    def test_add_variant(self):
        """Test adding a new variant dynamically"""
        # Add a custom variant
        custom_multipliers = {
            3: {"Royal Flush": 5, "Straight Flush": 4, "Four of a Kind": 3},
            5: {"Royal Flush": 6, "Straight Flush": 5, "Four of a Kind": 4},
            10: {"Royal Flush": 8, "Straight Flush": 6, "Four of a Kind": 5},
        }
        
        UltimateXEngine.add_variant("Bonus Poker", custom_multipliers)
        
        # Verify variant was added
        self.assertTrue(UltimateXEngine.is_variant_supported("Bonus Poker"))
        
        # Test initialization with new variant
        self.engine.initialize(5, "Bonus Poker")
        self.assertEqual(self.engine.variant, "Bonus Poker")
        self.assertEqual(self.engine.multiplier_table["Royal Flush"], 6)
    
    def test_add_variant_invalid_structure(self):
        """Test error handling when adding variant with invalid structure"""
        # Missing play count 10
        invalid_multipliers = {
            3: {"Royal Flush": 5},
            5: {"Royal Flush": 6},
        }
        
        with self.assertRaises(ValueError):
            UltimateXEngine.add_variant("Invalid Variant", invalid_multipliers)
    
    def test_get_multiplier_table(self):
        """Test getting multiplier table"""
        self.engine.initialize(5, "Jacks or Better")
        
        table = self.engine.get_multiplier_table()
        
        self.assertIsInstance(table, dict)
        self.assertIn("Royal Flush", table)
        self.assertEqual(table["Royal Flush"], 2)
        self.assertEqual(table["Four of a Kind"], 3)
    
    def test_repr(self):
        """Test string representation"""
        self.engine.initialize(5, "Jacks or Better")
        
        repr_str = repr(self.engine)
        
        self.assertIn("UltimateXEngine", repr_str)
        self.assertIn("Jacks or Better", repr_str)
        self.assertIn("play_count=5", repr_str)
        self.assertIn("enabled=True", repr_str)
    
    def test_losing_hand_consumes_multiplier(self):
        """Test that losing hands consume their multipliers"""
        self.engine.initialize(5, "Jacks or Better")
        
        # Start with some multipliers from previous round
        self.engine.current_multipliers = [2, 12, 7, 3, 11]
        
        # All hands lose this round
        base_payouts = [0, 0, 0, 0, 0]
        result = self.engine.apply_multipliers(base_payouts)
        
        # Even with multipliers, payout is still 0
        self.assertEqual(result, [0, 0, 0, 0, 0])
        
        # Update next multipliers (all losses)
        losing_results = ["High Card", "", "Pair", "High Card", ""]
        self.engine.update_next_multipliers(losing_results)
        
        # All should reset to 1x
        self.assertEqual(self.engine.next_multipliers, [1, 1, 1, 1, 1])
    
    def test_ten_play_higher_multipliers(self):
        """Test that 10-play has higher multipliers for premium hands"""
        # Jacks or Better 10-play should have Royal Flush = 7x
        self.engine.initialize(10, "Jacks or Better")
        self.assertEqual(self.engine.multiplier_table["Royal Flush"], 7)
        self.assertEqual(self.engine.multiplier_table["Straight Flush"], 7)
        
        # Compare to 5-play
        self.engine.initialize(5, "Jacks or Better")
        self.assertEqual(self.engine.multiplier_table["Royal Flush"], 2)
        self.assertEqual(self.engine.multiplier_table["Straight Flush"], 2)


class TestUltimateXMultiplierAccuracy(unittest.TestCase):
    """Test that multiplier tables match specification exactly"""
    
    def test_jacks_or_better_3play(self):
        """Verify Jacks or Better 3-play multipliers"""
        engine = UltimateXEngine()
        engine.initialize(3, "Jacks or Better")
        
        expected = {
            "Royal Flush": 2,
            "Straight Flush": 2,
            "Four of a Kind": 2,
            "Full House": 12,
            "Flush": 11,
            "Straight": 7,
            "Three of a Kind": 4,
            "Two Pair": 3,
            "Jacks or Better": 2,
        }
        
        self.assertEqual(engine.multiplier_table, expected)
    
    def test_jacks_or_better_5play(self):
        """Verify Jacks or Better 5-play multipliers"""
        engine = UltimateXEngine()
        engine.initialize(5, "Jacks or Better")
        
        expected = {
            "Royal Flush": 2,
            "Straight Flush": 2,
            "Four of a Kind": 3,
            "Full House": 12,
            "Flush": 11,
            "Straight": 7,
            "Three of a Kind": 4,
            "Two Pair": 3,
            "Jacks or Better": 2,
        }
        
        self.assertEqual(engine.multiplier_table, expected)
    
    def test_jacks_or_better_10play(self):
        """Verify Jacks or Better 10-play multipliers"""
        engine = UltimateXEngine()
        engine.initialize(10, "Jacks or Better")
        
        expected = {
            "Royal Flush": 7,
            "Straight Flush": 7,
            "Four of a Kind": 3,
            "Full House": 12,
            "Flush": 11,
            "Straight": 7,
            "Three of a Kind": 4,
            "Two Pair": 3,
            "Jacks or Better": 2,
        }
        
        self.assertEqual(engine.multiplier_table, expected)
    
    def test_double_double_bonus_all_plays(self):
        """Verify Double Double Bonus multipliers for all play counts"""
        engine = UltimateXEngine()
        
        # Test 3-play
        engine.initialize(3, "Double Double Bonus")
        self.assertEqual(engine.multiplier_table["Four 5-K"], 2)
        
        # Test 5-play (Four 5-K changes to 3x)
        engine.initialize(5, "Double Double Bonus")
        self.assertEqual(engine.multiplier_table["Four 5-K"], 3)
        
        # Test 10-play (Royal and quads increase)
        engine.initialize(10, "Double Double Bonus")
        self.assertEqual(engine.multiplier_table["Royal Flush"], 4)
        self.assertEqual(engine.multiplier_table["Four Aces with 2-4 Kicker"], 4)
    
    def test_deuces_wild_same_across_play_counts(self):
        """Verify Deuces Wild uses same table for all play counts"""
        engine = UltimateXEngine()
        
        expected = {
            "Natural Royal Flush": 2,
            "Four Deuces": 2,
            "Wild Royal Flush": 2,
            "Five of a Kind": 2,
            "Straight Flush": 12,
            "Four of a Kind": 7,
            "Full House": 6,
            "Flush": 4,
            "Straight": 3,
            "Three of a Kind": 2,
        }
        
        # Verify same for all play counts
        for play_count in [3, 5, 10]:
            engine.initialize(play_count, "Deuces Wild")
            self.assertEqual(engine.multiplier_table, expected,
                           f"Deuces Wild multipliers differ for {play_count}-play")


if __name__ == '__main__':
    # Run tests with verbose output
    unittest.main(verbosity=2)
