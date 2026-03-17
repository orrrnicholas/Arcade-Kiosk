"""
Ultimate X Video Poker Feature Implementation
Manages multipliers that apply to the next hand in multi-hand video poker

Ultimate X awards multipliers based on winning hands that apply to the NEXT round.
Each hand maintains its own multiplier memory across rounds.
"""
from typing import Dict, List, Optional
from copy import deepcopy


class UltimateXEngine:
    """
    Ultimate X multiplier engine for video poker
    
    Manages per-hand multipliers that carry over to the next round.
    Supports multiple play counts (3, 5, 10) and variants (Jacks or Better,
    Double Double Bonus, Deuces Wild).
    
    Game Flow:
    1. Hands are evaluated and paid with current_multipliers
    2. Winning hands set next_multipliers based on multiplier tables
    3. advance_round() moves next_multipliers to current_multipliers
    4. Losing hands consume their multiplier (reset to 1x)
    """
    
    # Multiplier tables for each variant and play count
    # Format: variant -> play_count -> hand_name -> multiplier
    MULTIPLIER_TABLES = {
        "Jacks or Better": {
            3: {
                "Royal Flush": 2,
                "Straight Flush": 2,
                "Four of a Kind": 2,
                "Full House": 12,
                "Flush": 11,
                "Straight": 7,
                "Three of a Kind": 4,
                "Two Pair": 3,
                "Jacks or Better": 2,
            },
            5: {
                "Royal Flush": 2,
                "Straight Flush": 2,
                "Four of a Kind": 3,
                "Full House": 12,
                "Flush": 11,
                "Straight": 7,
                "Three of a Kind": 4,
                "Two Pair": 3,
                "Jacks or Better": 2,
            },
            10: {
                "Royal Flush": 7,
                "Straight Flush": 7,
                "Four of a Kind": 3,
                "Full House": 12,
                "Flush": 11,
                "Straight": 7,
                "Three of a Kind": 4,
                "Two Pair": 3,
                "Jacks or Better": 2,
            },
        },
        "Double Double Bonus": {
            3: {
                "Royal Flush": 2,
                "Straight Flush": 2,
                "Four Aces with 2-4 Kicker": 2,
                "Four 2-4 with A-4 Kicker": 2,
                "Four Aces": 2,
                "Four 2-4": 2,
                "Four 5-K": 2,
                "Full House": 12,
                "Flush": 10,
                "Straight": 8,
                "Three of a Kind": 4,
                "Two Pair": 3,
                "Jacks or Better": 2,
            },
            5: {
                "Royal Flush": 2,
                "Straight Flush": 2,
                "Four Aces with 2-4 Kicker": 2,
                "Four 2-4 with A-4 Kicker": 2,
                "Four Aces": 2,
                "Four 2-4": 2,
                "Four 5-K": 3,
                "Full House": 12,
                "Flush": 10,
                "Straight": 8,
                "Three of a Kind": 4,
                "Two Pair": 3,
                "Jacks or Better": 2,
            },
            10: {
                "Royal Flush": 4,
                "Straight Flush": 4,
                "Four Aces with 2-4 Kicker": 4,
                "Four 2-4 with A-4 Kicker": 4,
                "Four Aces": 4,
                "Four 2-4": 4,
                "Four 5-K": 3,
                "Full House": 12,
                "Flush": 10,
                "Straight": 8,
                "Three of a Kind": 4,
                "Two Pair": 3,
                "Jacks or Better": 2,
            },
        },
        "Deuces Wild": {
            # All play counts use the same table for Deuces Wild
            3: {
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
            },
            5: {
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
            },
            10: {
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
            },
        },
    }
    
    def __init__(self):
        """Initialize Ultimate X engine with default state"""
        self.play_count: int = 1
        self.variant: str = ""
        self.current_multipliers: List[int] = []
        self.next_multipliers: List[int] = []
        self.multiplier_table: Dict[str, int] = {}
        self.enabled: bool = False
    
    def initialize(self, play_count: int, variant: str) -> None:
        """
        Initialize Ultimate X for a specific play count and variant
        
        Args:
            play_count: Number of hands (1, 3, 5, or 10)
            variant: Poker variant name (e.g., "Jacks or Better")
            
        Raises:
            ValueError: If play_count or variant is not supported
        """
        # Validate play count
        if play_count not in [1, 3, 5, 10]:
            raise ValueError(f"Play count must be 1, 3, 5, or 10. Got: {play_count}")
        
        # Validate variant
        if variant not in self.MULTIPLIER_TABLES:
            raise ValueError(
                f"Variant '{variant}' not supported for Ultimate X. "
                f"Supported variants: {list(self.MULTIPLIER_TABLES.keys())}"
            )
        
        # Ultimate X requires multi-hand play (3, 5, or 10 hands)
        if play_count == 1:
            self.enabled = False
            self.play_count = 1
            self.variant = variant
            self.current_multipliers = [1]
            self.next_multipliers = [1]
            self.multiplier_table = {}
            return
        
        # Store configuration
        self.play_count = play_count
        self.variant = variant
        self.enabled = True
        
        # Get appropriate multiplier table
        self.multiplier_table = self.MULTIPLIER_TABLES[variant][play_count]
        
        # Initialize all hands with 1x multiplier
        self.reset_multipliers()
    
    def reset_multipliers(self) -> None:
        """Reset all multipliers to 1x (base multiplier)"""
        self.current_multipliers = [1] * self.play_count
        self.next_multipliers = [1] * self.play_count
    
    def apply_multipliers(self, payouts: List[int]) -> List[int]:
        """
        Apply current multipliers to base payouts
        
        Args:
            payouts: List of base payouts for each hand (before multipliers)
            
        Returns:
            List of final payouts (base_payout * multiplier)
            
        Raises:
            ValueError: If payouts list length doesn't match play_count
        """
        if len(payouts) != self.play_count:
            raise ValueError(
                f"Payouts list length ({len(payouts)}) doesn't match "
                f"play count ({self.play_count})"
            )
        
        if not self.enabled:
            # Ultimate X not active, return payouts unchanged
            return payouts.copy()
        
        # Apply current multipliers to each hand
        multiplied_payouts = [
            payout * multiplier
            for payout, multiplier in zip(payouts, self.current_multipliers)
        ]
        
        return multiplied_payouts
    
    def update_next_multipliers(self, hand_results: List[str]) -> None:
        """
        Update next round's multipliers based on current hand results
        
        Winning hands set multipliers for the next round.
        Losing hands reset to 1x (multiplier consumed).
        
        Args:
            hand_results: List of hand result names for each hand
                         (e.g., "Royal Flush", "Three of a Kind", etc.)
                         Use empty string "" or "High Card" for losing hands
            
        Raises:
            ValueError: If hand_results list length doesn't match play_count
        """
        if len(hand_results) != self.play_count:
            raise ValueError(
                f"Hand results list length ({len(hand_results)}) doesn't match "
                f"play count ({self.play_count})"
            )
        
        if not self.enabled:
            # Ultimate X not active, do nothing
            return
        
        # Update multipliers for next round
        for i, hand_result in enumerate(hand_results):
            # Check if hand is a winner
            if hand_result in self.multiplier_table:
                # Winning hand - set multiplier for next round
                self.next_multipliers[i] = self.multiplier_table[hand_result]
            else:
                # Losing hand - multiplier consumed, reset to 1x
                self.next_multipliers[i] = 1
    
    def advance_round(self) -> None:
        """
        Advance to next round by moving next_multipliers to current_multipliers
        
        Call this at the start of a new round, after payouts have been awarded
        and new multipliers have been determined.
        """
        if not self.enabled:
            return
        
        # Move next round's multipliers to current
        self.current_multipliers = self.next_multipliers.copy()
        
        # Next round starts fresh (will be updated after hands are evaluated)
        self.next_multipliers = [1] * self.play_count
    
    def get_current_multipliers(self) -> List[int]:
        """
        Get current multipliers for display
        
        Returns:
            List of current multipliers for each hand
        """
        return self.current_multipliers.copy()
    
    def get_next_multipliers(self) -> List[int]:
        """
        Get next round's multipliers for display
        
        Returns:
            List of next round's multipliers for each hand
        """
        return self.next_multipliers.copy()
    
    def is_enabled(self) -> bool:
        """
        Check if Ultimate X is currently enabled
        
        Returns:
            True if Ultimate X is active, False otherwise
        """
        return self.enabled
    
    def set_enabled(self, enabled: bool) -> None:
        """
        Enable or disable Ultimate X
        
        Args:
            enabled: True to enable, False to disable
        """
        self.enabled = enabled
        if not enabled:
            self.reset_multipliers()
    
    def get_multiplier_table(self) -> Dict[str, int]:
        """
        Get the current multiplier table for reference
        
        Returns:
            Dictionary mapping hand names to multipliers
        """
        return self.multiplier_table.copy()
    
    @classmethod
    def get_supported_variants(cls) -> List[str]:
        """
        Get list of supported poker variants for Ultimate X
        
        Returns:
            List of variant names
        """
        return list(cls.MULTIPLIER_TABLES.keys())
    
    @classmethod
    def get_supported_play_counts(cls) -> List[int]:
        """
        Get list of supported play counts for Ultimate X
        
        Returns:
            List of play counts (excluding 1, which disables Ultimate X)
        """
        return [3, 5, 10]
    
    @classmethod
    def is_variant_supported(cls, variant: str) -> bool:
        """
        Check if a variant is supported for Ultimate X
        
        Args:
            variant: Variant name to check
            
        Returns:
            True if variant is supported, False otherwise
        """
        return variant in cls.MULTIPLIER_TABLES
    
    @classmethod
    def add_variant(cls, variant: str, multiplier_tables: Dict[int, Dict[str, int]]) -> None:
        """
        Add a new variant with its multiplier tables
        
        This allows extending Ultimate X to support additional poker variants.
        
        Args:
            variant: Name of the variant (e.g., "Bonus Poker")
            multiplier_tables: Dictionary mapping play counts to multiplier tables
                              Format: {3: {hand: mult, ...}, 5: {...}, 10: {...}}
        
        Example:
            UltimateXEngine.add_variant("Bonus Poker", {
                3: {"Royal Flush": 2, "Four of a Kind": 3, ...},
                5: {"Royal Flush": 2, "Four of a Kind": 3, ...},
                10: {"Royal Flush": 4, "Four of a Kind": 3, ...}
            })
        """
        # Validate multiplier tables structure
        for play_count in [3, 5, 10]:
            if play_count not in multiplier_tables:
                raise ValueError(
                    f"Multiplier tables must include entries for play counts 3, 5, and 10. "
                    f"Missing: {play_count}"
                )
        
        # Add variant to the tables
        cls.MULTIPLIER_TABLES[variant] = multiplier_tables
    
    def __repr__(self) -> str:
        """String representation for debugging"""
        return (
            f"UltimateXEngine("
            f"variant='{self.variant}', "
            f"play_count={self.play_count}, "
            f"enabled={self.enabled}, "
            f"current_mults={self.current_multipliers}, "
            f"next_mults={self.next_multipliers})"
        )
