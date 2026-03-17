"""
Paytable definitions for different video poker variants
Contains payout multipliers for each hand type per bet level
"""
from typing import Dict, List, Tuple, Optional


class PayTable:
    """Base class for video poker paytables"""
    
    def __init__(self, name: str):
        """
        Initialize paytable
        
        Args:
            name: Name of the poker variant
        """
        self.name = name
        self.payouts: Dict[str, List[int]] = {}  # hand_name -> [1-coin, 2-coin, 3-coin, 4-coin, 5-coin]
        self.super_rows = set()
        self.fixed_max_bet: Optional[int] = None
        self.max_bet_only: bool = False
    
    def get_payout(self, hand_name: str, bet_amount: int, hand_details: Optional[Dict] = None) -> int:
        """
        Get payout for a hand given bet amount
        
        Args:
            hand_name: Name of the poker hand
            bet_amount: Number of coins bet (1-max)
            hand_details: Optional dictionary with hand details (for variants that need it)
            
        Returns:
            Total payout in coins
        """
        max_bet = self.get_max_bet()
        if bet_amount < 1 or bet_amount > max_bet:
            raise ValueError(f"Bet amount must be 1-{max_bet}, got {bet_amount}")
        
        outcome_name = self.get_outcome_name(hand_name, hand_details)

        if outcome_name not in self.payouts:
            return 0  # No payout for this hand
        
        # Most hands pay linearly (bet * multiplier)
        # But some variants have bonus for max bet (royal flush)
        payout_multipliers = self.payouts[outcome_name]
        
        if self.max_bet_only and len(payout_multipliers) == 1:
            return payout_multipliers[0] if bet_amount == max_bet else 0

        if len(payout_multipliers) == 1:
            # Single multiplier - linear payout
            return payout_multipliers[0] * bet_amount
        else:
            # Different multipliers per bet level
            return payout_multipliers[bet_amount - 1]

    def get_outcome_name(self, hand_name: str, hand_details: Optional[Dict] = None) -> str:
        """Resolve evaluator output into a paytable outcome name."""
        return hand_name

    def is_super_row(self, hand_name: str) -> bool:
        """Return True when this row should receive SUPER styling in the UI."""
        return hand_name in self.super_rows
    
    def get_all_payouts(self) -> Dict[str, List[int]]:
        """Get all payouts for display"""
        return self.payouts.copy()
    
    def get_max_bet(self) -> int:
        """Get the maximum number of coins that can be bet based on paytable structure"""
        if self.fixed_max_bet is not None:
            return self.fixed_max_bet

        if not self.payouts:
            return 5  # Default to 5 if no payouts defined
        
        # Find the maximum bet level by checking payout arrays
        max_bet = 5  # Default
        for hand_name, payout_list in self.payouts.items():
            if len(payout_list) > 1:
                # Multi-level payout array indicates specific bet levels
                max_bet = max(max_bet, len(payout_list))
        
        return max_bet
    
    def get_sorted_hands(self) -> List[str]:
        """Get list of hands sorted by payout (highest first)"""
        # Sort by max payout (max-coin bet)
        max_bet = self.get_max_bet()
        return sorted(self.payouts.keys(), 
                     key=lambda h: self.get_payout(h, max_bet), 
                     reverse=True)


class DeucesWildPayTable(PayTable):
    """Paytable for Deuces Wild video poker"""
    
    def __init__(self):
        super().__init__("Deuces Wild")
        
        # Payouts per coin bet (1x to 5x)
        # Full pay Deuces Wild (standard payouts)
        self.payouts = {
            # Special hands (bonus for max bet on royal)
            'Natural Royal Flush': [250, 500, 750, 1000, 4000],  # Bonus on 5th coin
            
            # Linear payouts
            'Four Deuces': [200],           # 200:1
            'Wild Royal Flush': [25],       # 25:1
            'Five of a Kind': [15],         # 15:1
            'Straight Flush': [9],          # 9:1
            'Four of a Kind': [5],          # 5:1
            'Full House': [3],              # 3:1
            'Flush': [2],                   # 2:1
            'Straight': [2],                # 2:1
            'Three of a Kind': [1],         # 1:1 (break even)
            # Note: Pairs don't pay in Deuces Wild
        }
    
    def get_minimum_paying_hand(self) -> str:
        """Get the minimum hand that pays out"""
        return 'Three of a Kind'




class JacksOrBetterPayTable(PayTable):
    """Paytable for 9/6 Jacks or Better"""

    def __init__(self):
        super().__init__("Jacks or Better")

        # 9/6 JoB payouts per coin bet (Royal has 5-coin bonus)
        self.payouts = {
            'Royal Flush': [250, 500, 750, 1000, 4000],
            'Straight Flush': [50],
            'Four of a Kind': [25],
            'Full House': [9],
            'Flush': [6],
            'Straight': [4],
            'Three of a Kind': [3],
            'Two Pair': [2],
            'Jacks or Better': [1],
        }

    def get_minimum_paying_hand(self) -> str:
        """Get the minimum hand that pays out"""
        return 'Jacks or Better'

    def get_outcome_name(self, hand_name: str, hand_details: Optional[Dict] = None) -> str:
        """Map generic pair outcomes to JoB payout rows."""
        if hand_name == 'Pair' and hand_details:
            pair_rank = hand_details.get('rank', '')
            if pair_rank in ['J', 'Q', 'K', 'A']:
                return 'Jacks or Better'
        return hand_name




class DoubleDoubleBonusPayTable(PayTable):
    """Paytable for Double Double Bonus video poker"""

    def __init__(self):
        super().__init__("Double Double Bonus")

        # 9/6 Double Double Bonus style payouts
        self.payouts = {
            'Royal Flush': [250, 500, 750, 1000, 4000],
            'Straight Flush': [50],
            'Four Aces with 2-4 Kicker': [400],
            'Four 2-4 with A-4 Kicker': [160],
            'Four Aces': [160],
            'Four 2-4': [80],
            'Four 5-K': [50],
            'Full House': [9],
            'Flush': [6],
            'Straight': [4],
            'Three of a Kind': [3],
            'Two Pair': [1],
            'Jacks or Better': [1],
        }

    def get_minimum_paying_hand(self) -> str:
        return 'Jacks or Better'

    def get_outcome_name(self, hand_name: str, hand_details: Optional[Dict] = None) -> str:
        """Map evaluator results into Double Double Bonus payout rows."""
        hand_details = hand_details or {}

        if hand_name == 'Four of a Kind' and hand_details:
            four_rank = hand_details.get('rank', '')
            kicker_rank = hand_details.get('kicker', '')

            if four_rank == 'A' and kicker_rank in ['2', '3', '4']:
                return 'Four Aces with 2-4 Kicker'

            if four_rank in ['2', '3', '4'] and kicker_rank in ['A', '2', '3', '4']:
                return 'Four 2-4 with A-4 Kicker'

            if four_rank == 'A':
                return 'Four Aces'

            if four_rank in ['2', '3', '4']:
                return 'Four 2-4'

            if four_rank in ['5', '6', '7', '8', '9', '10', 'J', 'Q', 'K']:
                return 'Four 5-K'

        if hand_name == 'Pair' and hand_details:
            pair_rank = hand_details.get('rank', '')
            if pair_rank in ['J', 'Q', 'K', 'A']:
                return 'Jacks or Better'

        return hand_name


class SuperTriplePlayJacksOrBetterPayTable(JacksOrBetterPayTable):
    """Super Triple Play paytable for Jacks or Better (max bet = 6)."""

    def __init__(self):
        super().__init__()
        self.name = "Super Triple Play - Jacks or Better"
        self.fixed_max_bet = 6
        self.max_bet_only = True
        self.payouts = {
            'Royal Flush': [4000],
            'Straight Flush': [300],
            'Four of a Kind': [500],
            'Full House': [55],
            'Flush': [30],
            'Straight': [20],
            'Three of a Kind': [15],
            'Two Pair': [10],
            'Jacks or Better': [5],
        }
        self.super_rows = {'Straight Flush', 'Four of a Kind', 'Full House'}


class SuperTriplePlayDeucesWildPayTable(DeucesWildPayTable):
    """Super Triple Play paytable for Full-Pay Deuces Wild (max bet = 6)."""

    def __init__(self):
        super().__init__()
        self.name = "Super Triple Play - Full-Pay Deuces Wild"
        self.fixed_max_bet = 6
        self.max_bet_only = True
        self.payouts = {
            'Royal Flush no Deuces': [4000],
            'Four Deuces': [2000],
            'Royal Flush w/ Deuces': [250],
            'Five of a Kind': [160],
            'Straight Flush': [100],
            'Four of a Kind': [20],
            'Full House': [20],
            'Flush': [15],
            'Straight': [10],
            'Three of a Kind': [5],
        }
        self.super_rows = {
            'Four Deuces',
            'Royal Flush w/ Deuces',
            'Five of a Kind',
            'Straight Flush',
        }

    def get_outcome_name(self, hand_name: str, hand_details: Optional[Dict] = None) -> str:
        if hand_name == 'Natural Royal Flush':
            return 'Royal Flush no Deuces'
        if hand_name == 'Wild Royal Flush':
            return 'Royal Flush w/ Deuces'
        return hand_name


class SuperTriplePlayDoubleDoubleBonusPayTable(DoubleDoubleBonusPayTable):
    """Super Triple Play paytable for Double Double Bonus (max bet = 6)."""

    def __init__(self):
        super().__init__()
        self.name = "Super Triple Play - Double Double Bonus"
        self.fixed_max_bet = 6
        self.max_bet_only = True
        self.payouts = {
            'Royal Flush': [4000],
            'Straight Flush': [700],
            'Four Aces with 2-4 Kicker': [4000],
            'Four 2-4 with A-4 Kicker': [1600],
            'Four Aces': [1600],
            'Four 2-4': [800],
            'Four 5-K': [500],
            'Full House': [45],
            'Flush': [30],
            'Straight': [20],
            'Three of a Kind': [15],
            'Two Pair': [5],
            'Jacks or Better': [5],
        }
        self.super_rows = {
            'Straight Flush',
            'Four Aces with 2-4 Kicker',
            'Four 2-4 with A-4 Kicker',
            'Four Aces',
            'Four 2-4',
            'Four 5-K',
        }




# Factory function to get paytable by name
def get_paytable(variant_name: str, super_triple_play: bool = False) -> PayTable:
    """
    Get paytable for a specific game variant
    
    Args:
        variant_name: Name of the poker variant
        
    Returns:
        PayTable instance
    """
    paytables = {
        'Jacks or Better': JacksOrBetterPayTable,
        'Deuces Wild': DeucesWildPayTable,
        'Full-Pay Deuces Wild': DeucesWildPayTable,
        'Double Double Bonus': DoubleDoubleBonusPayTable,
    }

    super_paytables = {
        'Jacks or Better': SuperTriplePlayJacksOrBetterPayTable,
        'Deuces Wild': SuperTriplePlayDeucesWildPayTable,
        'Full-Pay Deuces Wild': SuperTriplePlayDeucesWildPayTable,
        'Double Double Bonus': SuperTriplePlayDoubleDoubleBonusPayTable,
    }

    table_lookup = super_paytables if super_triple_play else paytables
    
    if variant_name not in table_lookup:
        raise ValueError(f"Unknown variant: {variant_name}. Available: {list(table_lookup.keys())}")
    
    return table_lookup[variant_name]()


# Expose available variants
AVAILABLE_VARIANTS = [
    'Jacks or Better',
    'Full-Pay Deuces Wild',
    'Double Double Bonus',
]
