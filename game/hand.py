"""
Hand evaluation logic for Video Poker
Evaluates poker hands and determines winning combinations
"""
from typing import List, Tuple, Dict, Optional
from collections import Counter
from .deck import Card


class HandEvaluator:
    """Evaluates poker hands and determines their ranking"""
    
    # Hand rankings (higher is better)
    HAND_RANKS = {
        'Royal Flush': 10,
        'Straight Flush': 9,
        'Four of a Kind': 8,
        'Full House': 7,
        'Flush': 6,
        'Straight': 5,
        'Three of a Kind': 4,
        'Two Pair': 3,
        'Pair': 2,
        'High Card': 1
    }
    
    @staticmethod
    def evaluate(cards: List[Card], variant: str = "Jacks or Better") -> Tuple[str, Dict]:
        """
        Evaluate a 5-card poker hand
        
        Args:
            cards: List of 5 Card objects
            variant: Game variant name (for hand name translation)
            
        Returns:
            Tuple of (hand_name, details_dict)
            details_dict contains additional info like kicker ranks
        """
        if len(cards) != 5:
            raise ValueError("Must evaluate exactly 5 cards")
        
        # Sort cards by value for easier evaluation
        sorted_cards = sorted(cards, key=lambda c: c.value, reverse=True)
        
        # Check all hand types from best to worst
        result = HandEvaluator._check_royal_flush(sorted_cards)
        if result:
            return result
        
        result = HandEvaluator._check_straight_flush(sorted_cards)
        if result:
            return result
        
        result = HandEvaluator._check_four_of_kind(sorted_cards)
        if result:
            return result
        
        result = HandEvaluator._check_full_house(sorted_cards)
        if result:
            return result
        
        result = HandEvaluator._check_flush(sorted_cards)
        if result:
            return result
        
        result = HandEvaluator._check_straight(sorted_cards)
        if result:
            return result
        
        result = HandEvaluator._check_three_of_kind(sorted_cards)
        if result:
            return result
        
        result = HandEvaluator._check_two_pair(sorted_cards)
        if result:
            return result
        
        result = HandEvaluator._check_pair(sorted_cards, variant)
        if result:
            return result
        
        return ('High Card', {'high_card': sorted_cards[0].rank})
    
    @staticmethod
    def _check_royal_flush(cards: List[Card]) -> Optional[Tuple[str, Dict]]:
        """Check for Royal Flush (10-J-Q-K-A of same suit)"""
        if not HandEvaluator._is_flush(cards):
            return None
        
        ranks = [c.rank for c in cards]
        if set(ranks) == {'10', 'J', 'Q', 'K', 'A'}:
            return ('Royal Flush', {})
        return None
    
    @staticmethod
    def _check_straight_flush(cards: List[Card]) -> Optional[Tuple[str, Dict]]:
        """Check for Straight Flush"""
        if HandEvaluator._is_flush(cards) and HandEvaluator._is_straight(cards):
            return ('Straight Flush', {'high_card': cards[0].rank})
        return None
    
    @staticmethod
    def _check_four_of_kind(cards: List[Card]) -> Optional[Tuple[str, Dict]]:
        """Check for Four of a Kind"""
        rank_counts = Counter(c.rank for c in cards)
        for rank, count in rank_counts.items():
            if count == 4:
                kicker = [r for r in rank_counts.keys() if r != rank][0]
                return ('Four of a Kind', {'rank': rank, 'kicker': kicker})
        return None
    
    @staticmethod
    def _check_full_house(cards: List[Card]) -> Optional[Tuple[str, Dict]]:
        """Check for Full House (Three of a Kind + Pair)"""
        rank_counts = Counter(c.rank for c in cards)
        
        three_rank = None
        two_rank = None
        
        for rank, count in rank_counts.items():
            if count == 3:
                three_rank = rank
            elif count == 2:
                two_rank = rank
        
        if three_rank and two_rank:
            return ('Full House', {'three': three_rank, 'pair': two_rank})
        return None
    
    @staticmethod
    def _check_flush(cards: List[Card]) -> Optional[Tuple[str, Dict]]:
        """Check for Flush"""
        if HandEvaluator._is_flush(cards):
            return ('Flush', {'high_card': cards[0].rank})
        return None
    
    @staticmethod
    def _check_straight(cards: List[Card]) -> Optional[Tuple[str, Dict]]:
        """Check for Straight"""
        if HandEvaluator._is_straight(cards):
            return ('Straight', {'high_card': cards[0].rank})
        return None
    
    @staticmethod
    def _check_three_of_kind(cards: List[Card]) -> Optional[Tuple[str, Dict]]:
        """Check for Three of a Kind"""
        rank_counts = Counter(c.rank for c in cards)
        for rank, count in rank_counts.items():
            if count == 3:
                kickers = sorted([r for r in rank_counts.keys() if r != rank], 
                               key=lambda r: Card.RANKS.index(r), reverse=True)
                return ('Three of a Kind', {'rank': rank, 'kickers': kickers})
        return None
    
    @staticmethod
    def _check_two_pair(cards: List[Card]) -> Optional[Tuple[str, Dict]]:
        """Check for Two Pair"""
        rank_counts = Counter(c.rank for c in cards)
        pairs = [rank for rank, count in rank_counts.items() if count == 2]
        
        if len(pairs) == 2:
            pairs_sorted = sorted(pairs, key=lambda r: Card.RANKS.index(r), reverse=True)
            kicker = [r for r in rank_counts.keys() if r not in pairs][0]
            return ('Two Pair', {'high_pair': pairs_sorted[0], 'low_pair': pairs_sorted[1], 'kicker': kicker})
        return None
    
    @staticmethod
    def _check_pair(cards: List[Card], variant: str = "Jacks or Better") -> Optional[Tuple[str, Dict]]:
        """Check for Pair"""
        rank_counts = Counter(c.rank for c in cards)
        for rank, count in rank_counts.items():
            if count == 2:
                kickers = sorted([r for r in rank_counts.keys() if r != rank],
                               key=lambda r: Card.RANKS.index(r), reverse=True)
                
                # Translate pair name based on variant and rank
                pair_name = HandEvaluator._get_pair_hand_name(rank, variant)
                
                return (pair_name, {'rank': rank, 'kickers': kickers})
        return None
    
    @staticmethod
    def _get_pair_hand_name(rank: str, variant: str) -> str:
        """
        Get the display name for a pair based on variant and rank
        
        Args:
            rank: Rank of the pair (e.g., 'J', 'Q', 'K', 'A')
            variant: Game variant name
            
        Returns:
            Display name for the pair (e.g., 'Jacks or Better' or 'Pair')
        """
        # Jacks or Better: J, Q, K, A pay
        if variant in ['Jacks or Better', 'Double Double Bonus']:
            if rank in ['J', 'Q', 'K', 'A']:
                return 'Jacks or Better'
        
        # Kings or Better: K, A pay
        elif variant == 'Kings or Better':
            if rank in ['K', 'A']:
                return 'Kings or Better'
        
        # Deuces variants: no pairs pay
        elif variant in ['Deuces Wild', 'Full-Pay Deuces Wild', 'NSUD Deuces Wild']:
            # Pairs don't pay in these variants, return as-is
            pass
        
        # Default: return generic pair name (doesn't pay)
        return 'Pair'
    
    @staticmethod
    def _is_flush(cards: List[Card]) -> bool:
        """Check if all cards are the same suit"""
        return len(set(c.suit for c in cards)) == 1
    
    @staticmethod
    def _is_straight(cards: List[Card]) -> bool:
        """Check if cards form a straight"""
        values = sorted([c.value for c in cards])
        
        # Check for normal straight
        if values == list(range(values[0], values[0] + 5)):
            return True
        
        # Check for A-2-3-4-5 (wheel/bicycle)
        if values == [2, 3, 4, 5, 14]:  # Ace is 14
            return True
        
        return False


class DeucesWildEvaluator(HandEvaluator):
    """Hand evaluator for Deuces Wild variant where 2s are wild"""
    
    # Cache for memoizing wild card evaluations (card signature -> result)
    _eval_cache = {}
    
    @staticmethod
    def evaluate(cards: List[Card], variant: str = "Full-Pay Deuces Wild") -> Tuple[str, Dict]:
        """
        Evaluate hand with deuces (2s) as wild cards
        
        Args:
            cards: List of 5 Card objects
            variant: Game variant name (for hand name translation)
            
        Returns:
            Tuple of (hand_name, details_dict)
        """
        if len(cards) != 5:
            raise ValueError("Must evaluate exactly 5 cards")
        
        # Create cache key from card signatures
        cache_key = tuple(sorted((c.rank, c.suit) for c in cards))
        if cache_key in DeucesWildEvaluator._eval_cache:
            return DeucesWildEvaluator._eval_cache[cache_key]
        
        # Count wild cards (2s)
        wild_count = sum(1 for c in cards if c.rank == '2')
        non_wild = [c for c in cards if c.rank != '2']
        
        # Special hands for Deuces Wild
        if wild_count == 4:
            # Four deuces + any card
            result = ('Four Deuces', {'wild_count': 4})
            if len(DeucesWildEvaluator._eval_cache) < 10000:
                DeucesWildEvaluator._eval_cache[cache_key] = result
            return result

        if wild_count == 0:
            # No wild cards - check for natural royal
            result = DeucesWildEvaluator._check_royal_flush(cards)
            if result:
                natural_result = ('Natural Royal Flush', {})
                if len(DeucesWildEvaluator._eval_cache) < 10000:
                    DeucesWildEvaluator._eval_cache[cache_key] = natural_result
                return natural_result

            # Use base evaluator for non-wild Deuces Wild hands
            non_wild_result = HandEvaluator.evaluate(cards, variant=variant)
            if len(DeucesWildEvaluator._eval_cache) < 10000:
                DeucesWildEvaluator._eval_cache[cache_key] = non_wild_result
            return non_wild_result

        # Fast-path classification for 1-3 wild cards. Brute-forcing replacement cards
        # explodes combinatorially and can stall exhaustive hand analysis.
        hand_name, details = DeucesWildEvaluator._evaluate_with_wilds(non_wild, wild_count)

        result = (hand_name, details)

        # Cache the result (limit cache size to prevent memory issues)
        if len(DeucesWildEvaluator._eval_cache) < 10000:
            DeucesWildEvaluator._eval_cache[cache_key] = result

        return result

    @staticmethod
    def _map_to_deuces_hand(hand_name: str) -> str:
        """Map generic hand names to Deuces Wild hand names."""
        if hand_name == 'Royal Flush':
            return 'Wild Royal Flush'
        return hand_name

    @staticmethod
    def _deuces_hand_rank(hand_name: str) -> int:
        """Ranking for Deuces Wild payout hands."""
        rank_map = {
            'Wild Royal Flush': 10,
            'Five of a Kind': 9,
            'Straight Flush': 8,
            'Four of a Kind': 7,
            'Full House': 6,
            'Flush': 5,
            'Straight': 4,
            'Three of a Kind': 3,
            'Two Pair': 2,
            'Pair': 1,
            'High Card': 0,
        }
        return rank_map.get(hand_name, 0)

    @staticmethod
    def _evaluate_with_wilds(non_wild: List[Card], wild_count: int) -> Tuple[str, Dict]:
        """Fast Deuces Wild evaluator that avoids exponential replacement search."""
        rank_counts = Counter(c.rank for c in non_wild)

        if DeucesWildEvaluator._can_make_wild_royal(non_wild, wild_count):
            return ('Wild Royal Flush', {'wild_count': wild_count})

        five_kind_rank = DeucesWildEvaluator._best_rank_for_n_of_kind(
            rank_counts, wild_count, target_size=5, max_non_target=0
        )
        if five_kind_rank:
            return ('Five of a Kind', {'rank': five_kind_rank, 'wild_count': wild_count})

        if DeucesWildEvaluator._can_make_straight_flush(non_wild, wild_count):
            return ('Straight Flush', {'wild_count': wild_count})

        four_kind_rank = DeucesWildEvaluator._best_rank_for_n_of_kind(
            rank_counts, wild_count, target_size=4, max_non_target=1
        )
        if four_kind_rank:
            return ('Four of a Kind', {'rank': four_kind_rank, 'wild_count': wild_count})

        if DeucesWildEvaluator._can_make_full_house(rank_counts, non_wild, wild_count):
            return ('Full House', {'wild_count': wild_count})

        if DeucesWildEvaluator._can_make_flush(non_wild):
            return ('Flush', {'wild_count': wild_count})

        if DeucesWildEvaluator._can_make_straight(non_wild, wild_count):
            return ('Straight', {'wild_count': wild_count})

        three_kind_rank = DeucesWildEvaluator._best_rank_for_n_of_kind(
            rank_counts, wild_count, target_size=3, max_non_target=2
        )
        if three_kind_rank:
            return ('Three of a Kind', {'rank': three_kind_rank, 'wild_count': wild_count})

        return ('High Card', {'wild_count': wild_count})

    @staticmethod
    def _can_make_wild_royal(non_wild: List[Card], wild_count: int) -> bool:
        """A Wild Royal requires all non-wild cards to be same suit royal ranks."""
        if not non_wild:
            return False

        suits = {c.suit for c in non_wild}
        if len(suits) != 1:
            return False

        royal_ranks = {'10', 'J', 'Q', 'K', 'A'}
        non_wild_ranks = {c.rank for c in non_wild}
        if not non_wild_ranks.issubset(royal_ranks):
            return False

        return len(royal_ranks - non_wild_ranks) <= wild_count

    @staticmethod
    def _best_rank_for_n_of_kind(
        rank_counts: Counter,
        wild_count: int,
        target_size: int,
        max_non_target: int
    ) -> Optional[str]:
        """Return highest rank that can reach target_size-of-a-kind with available wilds."""
        best_rank = None

        for rank in Card.RANKS[:-1]:
            current_count = rank_counts.get(rank, 0)
            non_target_cards = sum(count for r, count in rank_counts.items() if r != rank)
            if non_target_cards > max_non_target:
                continue
            if current_count + wild_count >= target_size:
                if best_rank is None or Card.RANKS.index(rank) > Card.RANKS.index(best_rank):
                    best_rank = rank

        return best_rank

    @staticmethod
    def _can_make_full_house(rank_counts: Counter, non_wild: List[Card], wild_count: int) -> bool:
        """Check if wilds can complete a 3+2 full house from fixed non-wild cards."""
        non_wild_ranks = {c.rank for c in non_wild}

        for triple_rank in Card.RANKS[:-1]:
            for pair_rank in Card.RANKS[:-1]:
                if triple_rank == pair_rank:
                    continue

                allowed_ranks = {triple_rank, pair_rank}
                if not non_wild_ranks.issubset(allowed_ranks):
                    continue

                need_for_triple = max(0, 3 - rank_counts.get(triple_rank, 0))
                need_for_pair = max(0, 2 - rank_counts.get(pair_rank, 0))
                if need_for_triple + need_for_pair <= wild_count:
                    return True

        return False

    @staticmethod
    def _can_make_flush(non_wild: List[Card]) -> bool:
        """Flush is possible when all non-wild cards already share a suit."""
        return len({c.suit for c in non_wild}) <= 1

    @staticmethod
    def _can_make_straight_flush(non_wild: List[Card], wild_count: int) -> bool:
        """Straight flush requires flush possibility plus straight completion."""
        return DeucesWildEvaluator._can_make_flush(non_wild) and DeucesWildEvaluator._can_make_straight(non_wild, wild_count)

    @staticmethod
    def _can_make_straight(non_wild: List[Card], wild_count: int) -> bool:
        """Check if wild cards can complete any 5-rank straight sequence."""
        non_wild_ranks = [c.rank for c in non_wild]

        # Duplicate fixed ranks cannot form a straight.
        if len(non_wild_ranks) != len(set(non_wild_ranks)):
            return False

        rank_set = set(non_wild_ranks)

        straight_sequences = [
            {'A', '2', '3', '4', '5'},
            {'2', '3', '4', '5', '6'},
            {'3', '4', '5', '6', '7'},
            {'4', '5', '6', '7', '8'},
            {'5', '6', '7', '8', '9'},
            {'6', '7', '8', '9', '10'},
            {'7', '8', '9', '10', 'J'},
            {'8', '9', '10', 'J', 'Q'},
            {'9', '10', 'J', 'Q', 'K'},
            {'10', 'J', 'Q', 'K', 'A'},
        ]

        for sequence in straight_sequences:
            if rank_set.issubset(sequence):
                missing = len(sequence - rank_set)
                if missing <= wild_count:
                    return True

        return False
