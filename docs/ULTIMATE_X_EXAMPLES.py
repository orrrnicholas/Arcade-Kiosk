"""
Ultimate X Video Poker - Example Usage and Integration Guide
=============================================================

This document demonstrates how to use the UltimateXEngine class to implement
Ultimate X multiplier functionality in your video poker game.
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from game.ultimate_x import UltimateXEngine


# =============================================================================
# EXAMPLE 1: Basic Setup and Initialization
# =============================================================================

def example_basic_setup():
    """Initialize Ultimate X for a game session"""
    
    # Create engine instance
    ux_engine = UltimateXEngine()
    
    # Initialize for 5-play Jacks or Better
    ux_engine.initialize(play_count=5, variant="Jacks or Better")
    
    print(f"Ultimate X enabled: {ux_engine.is_enabled()}")
    print(f"Current multipliers: {ux_engine.get_current_multipliers()}")
    # Output: [1, 1, 1, 1, 1]


# =============================================================================
# EXAMPLE 2: Complete Game Round with Ultimate X
# =============================================================================

def example_complete_round():
    """Simulate a complete game round with Ultimate X"""
    
    # Setup
    ux_engine = UltimateXEngine()
    ux_engine.initialize(5, "Jacks or Better")
    
    # STEP 1: Apply current multipliers to payouts
    # Assume hands won: 5, 0, 9, 0, 6 credits (base payouts)
    base_payouts = [5, 0, 9, 0, 6]
    final_payouts = ux_engine.apply_multipliers(base_payouts)
    
    print("Base payouts:", base_payouts)
    print("Final payouts:", final_payouts)
    # On first round with 1x multipliers: [5, 0, 9, 0, 6]
    
    # STEP 2: Update next round's multipliers based on hand results
    hand_results = [
        "Jacks or Better",  # Winning hand - gets 2x
        "High Card",        # Losing hand - stays 1x
        "Full House",       # Winning hand - gets 12x
        "Pair",             # Losing hand (not Jacks+) - stays 1x
        "Flush"             # Winning hand - gets 11x
    ]
    ux_engine.update_next_multipliers(hand_results)
    
    print("Next multipliers:", ux_engine.get_next_multipliers())
    # Output: [2, 1, 12, 1, 11]
    
    # STEP 3: Advance to next round
    ux_engine.advance_round()
    
    print("Current multipliers (after advance):", ux_engine.get_current_multipliers())
    # Output: [2, 1, 12, 1, 11]
    
    # STEP 4: Next round payouts will be multiplied
    next_base_payouts = [5, 5, 0, 4, 3]
    next_final_payouts = ux_engine.apply_multipliers(next_base_payouts)
    
    print("Next round base:", next_base_payouts)
    print("Next round final:", next_final_payouts)
    # Output: [10, 5, 0, 4, 33] = [5*2, 5*1, 0*12, 4*1, 3*11]


# =============================================================================
# EXAMPLE 3: Integration with VideoPokerGame Class
# =============================================================================

class VideoPokerGameWithUltimateX:
    """
    Example integration showing how to add Ultimate X to existing poker game
    """
    
    def __init__(self, play_count, variant):
        self.play_count = play_count
        self.variant = variant
        self.ultimate_x_enabled = False
        self.bet_multiplier = 1  # 1 = normal bet, 2 = Ultimate X bet
        
        # Create Ultimate X engine
        self.ux_engine = UltimateXEngine()
        self.ux_engine.initialize(play_count, variant)
        
        # Your existing game components
        self.credits = 1000
        self.bet_amount = 5  # Base bet (not including UX multiplier)
    
    def place_bet(self, base_bet_amount, enable_ultimate_x=False):
        """
        Place bet with optional Ultimate X activation
        
        Args:
            base_bet_amount: Base bet (1-5 credits per hand)
            enable_ultimate_x: If True, doubles the bet to activate Ultimate X
        """
        self.bet_amount = base_bet_amount
        self.ultimate_x_enabled = enable_ultimate_x
        
        if enable_ultimate_x:
            # Ultimate X costs double
            total_bet = base_bet_amount * self.play_count * 2
            self.ux_engine.set_enabled(True)
        else:
            total_bet = base_bet_amount * self.play_count
            self.ux_engine.set_enabled(False)
        
        self.credits -= total_bet
        return total_bet
    
    def evaluate_hands(self, hands_data):
        """
        Evaluate hands and calculate payouts with Ultimate X
        
        Args:
            hands_data: List of (hand_name, hand_details) tuples
            
        Returns:
            List of final payouts for each hand
        """
        # Calculate base payouts (from paytable)
        base_payouts = []
        hand_names = []
        
        for hand_name, hand_details in hands_data:
            # Get base payout from paytable
            base_payout = self._get_base_payout(hand_name, hand_details)
            base_payouts.append(base_payout)
            hand_names.append(hand_name)
        
        # Apply Ultimate X multipliers
        final_payouts = self.ux_engine.apply_multipliers(base_payouts)
        
        # Update multipliers for next round
        self.ux_engine.update_next_multipliers(hand_names)
        
        # Award credits
        total_win = sum(final_payouts)
        self.credits += total_win
        
        return final_payouts
    
    def start_new_round(self):
        """Start a new round - advance Ultimate X multipliers"""
        self.ux_engine.advance_round()
    
    def _get_base_payout(self, hand_name, hand_details):
        """Stub - get payout from paytable"""
        # This would use your existing paytable logic
        return 5  # Placeholder
    
    def get_current_multipliers_display(self):
        """Get multipliers to display to player"""
        if self.ultimate_x_enabled:
            return self.ux_engine.get_current_multipliers()
        else:
            return [1] * self.play_count


# =============================================================================
# EXAMPLE 4: Multi-Round Sequence
# =============================================================================

def example_multi_round_sequence():
    """Demonstrate multiplier memory across multiple rounds"""
    
    ux_engine = UltimateXEngine()
    ux_engine.initialize(3, "Double Double Bonus")
    
    print("=== ROUND 1 ===")
    print(f"Current multipliers: {ux_engine.get_current_multipliers()}")
    
    # Round 1 results: 2 winners, 1 loser
    ux_engine.update_next_multipliers(["Straight", "High Card", "Flush"])
    print(f"Next multipliers: {ux_engine.get_next_multipliers()}")
    # [8, 1, 10]
    
    ux_engine.advance_round()
    
    print("\n=== ROUND 2 ===")
    print(f"Current multipliers: {ux_engine.get_current_multipliers()}")
    # [8, 1, 10]
    
    base_payouts = [25, 50, 6]
    final_payouts = ux_engine.apply_multipliers(base_payouts)
    print(f"Base payouts: {base_payouts}")
    print(f"Final payouts: {final_payouts}")
    # [200, 50, 60]
    
    # Round 2 results: all lose
    ux_engine.update_next_multipliers(["High Card", "Pair", "High Card"])
    print(f"Next multipliers: {ux_engine.get_next_multipliers()}")
    # [1, 1, 1] - all multipliers consumed
    
    ux_engine.advance_round()
    
    print("\n=== ROUND 3 ===")
    print(f"Current multipliers: {ux_engine.get_current_multipliers()}")
    # [1, 1, 1]


# =============================================================================
# EXAMPLE 5: Variant-Specific Features
# =============================================================================

def example_variant_differences():
    """Show differences between variants"""
    
    # Jacks or Better - moderate multipliers
    jb_engine = UltimateXEngine()
    jb_engine.initialize(5, "Jacks or Better")
    print("Jacks or Better Full House multiplier:", 
          jb_engine.get_multiplier_table()["Full House"])  # 12x
    
    # Double Double Bonus - higher multipliers on some hands
    ddb_engine = UltimateXEngine()
    ddb_engine.initialize(5, "Double Double Bonus")
    print("Double Double Bonus Four Aces multiplier:", 
          ddb_engine.get_multiplier_table()["Four Aces"])  # 2x
    
    # Deuces Wild - same across all play counts
    dw_engine = UltimateXEngine()
    dw_engine.initialize(3, "Deuces Wild")
    print("Deuces Wild (3-play) Straight Flush multiplier:", 
          dw_engine.get_multiplier_table()["Straight Flush"])  # 12x
    
    dw_engine.initialize(10, "Deuces Wild")
    print("Deuces Wild (10-play) Straight Flush multiplier:", 
          dw_engine.get_multiplier_table()["Straight Flush"])  # 12x (same)


# =============================================================================
# EXAMPLE 6: Adding Custom Variants
# =============================================================================

def example_add_custom_variant():
    """Add a new poker variant to Ultimate X"""
    
    # Define multiplier tables for new variant
    bonus_poker_multipliers = {
        3: {
            "Royal Flush": 2,
            "Straight Flush": 2,
            "Four Aces": 4,
            "Four 2-4": 3,
            "Four 5-K": 2,
            "Full House": 12,
            "Flush": 10,
            "Straight": 7,
            "Three of a Kind": 4,
            "Two Pair": 3,
            "Jacks or Better": 2,
        },
        5: {
            "Royal Flush": 3,
            "Straight Flush": 3,
            "Four Aces": 5,
            "Four 2-4": 4,
            "Four 5-K": 3,
            "Full House": 12,
            "Flush": 10,
            "Straight": 7,
            "Three of a Kind": 4,
            "Two Pair": 3,
            "Jacks or Better": 2,
        },
        10: {
            "Royal Flush": 7,
            "Straight Flush": 7,
            "Four Aces": 8,
            "Four 2-4": 6,
            "Four 5-K": 4,
            "Full House": 12,
            "Flush": 10,
            "Straight": 7,
            "Three of a Kind": 4,
            "Two Pair": 3,
            "Jacks or Better": 2,
        },
    }
    
    # Add variant to engine
    UltimateXEngine.add_variant("Bonus Poker", bonus_poker_multipliers)
    
    # Now it can be used
    engine = UltimateXEngine()
    engine.initialize(5, "Bonus Poker")
    
    print(f"Bonus Poker supported: {UltimateXEngine.is_variant_supported('Bonus Poker')}")
    print(f"Available variants: {UltimateXEngine.get_supported_variants()}")


# =============================================================================
# EXAMPLE 7: Display Multipliers to Player
# =============================================================================

def example_display_multipliers():
    """Show how to display multiplier information to player"""
    
    ux_engine = UltimateXEngine()
    ux_engine.initialize(5, "Jacks or Better")
    
    # Set some multipliers (from previous round)
    ux_engine.current_multipliers = [2, 1, 12, 7, 1]
    
    # Display current multipliers
    print("Hand Multipliers:")
    for hand_num, mult in enumerate(ux_engine.get_current_multipliers(), 1):
        print(f"  Hand {hand_num}: {mult}x")
    
    # Show multiplier table for reference
    print("\nMultiplier Awards:")
    for hand_name, mult in sorted(ux_engine.get_multiplier_table().items(), 
                                   key=lambda x: x[1], reverse=True):
        print(f"  {hand_name}: {mult}x")


# =============================================================================
# EXAMPLE 8: Error Handling
# =============================================================================

def example_error_handling():
    """Demonstrate proper error handling"""
    
    ux_engine = UltimateXEngine()
    
    # Invalid play count
    try:
        ux_engine.initialize(7, "Jacks or Better")
    except ValueError as e:
        print(f"Error: {e}")
    
    # Invalid variant
    try:
        ux_engine.initialize(5, "Unknown Variant")
    except ValueError as e:
        print(f"Error: {e}")
    
    # Check variant support before initializing
    variant = "Triple Double Bonus"
    if UltimateXEngine.is_variant_supported(variant):
        ux_engine.initialize(5, variant)
    else:
        print(f"Variant '{variant}' not supported")
    
    # Wrong number of payouts
    ux_engine.initialize(5, "Jacks or Better")
    try:
        ux_engine.apply_multipliers([10, 20, 30])  # Only 3 for 5-play
    except ValueError as e:
        print(f"Error: {e}")


# =============================================================================
# Run Examples
# =============================================================================

if __name__ == "__main__":
    print("=" * 70)
    print("ULTIMATE X VIDEO POKER - USAGE EXAMPLES")
    print("=" * 70)
    
    print("\n--- Example 1: Basic Setup ---")
    example_basic_setup()
    
    print("\n--- Example 2: Complete Round ---")
    example_complete_round()
    
    print("\n--- Example 4: Multi-Round Sequence ---")
    example_multi_round_sequence()
    
    print("\n--- Example 5: Variant Differences ---")
    example_variant_differences()
    
    print("\n--- Example 7: Display Multipliers ---")
    example_display_multipliers()
    
    print("\n--- Example 8: Error Handling ---")
    example_error_handling()
    
    print("\n" + "=" * 70)
    print("All examples completed successfully!")
    print("=" * 70)
