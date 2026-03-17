"""
Strategy advisor for optimal play recommendations
Provides real EV-based recommendations for each game variant
"""
from typing import List, Dict, NamedTuple, Optional, Tuple, Callable
from .deck import Card, Deck
from .hand import HandEvaluator, DeucesWildEvaluator
from collections import Counter
from itertools import combinations
from math import comb
import random
from functools import lru_cache


class EVComputationCancelled(Exception):
    """Raised when an EV computation is cancelled mid-enumeration."""


class StrategyAdvice(NamedTuple):
    """Recommendation for card hold"""
    recommended_hold: List[int]      # Indices 0-4 of cards to hold
    is_optimal: bool                 # Does player match strategy?
    reason: str                      # Why this hold
    ev_difference: float             # Player's EV vs optimal EV


class StrategyAdvisor:
    """
    Provides optimal play recommendations for video poker
    Analyzes current hand and suggests best hold strategy using true EV calculation
    """
    
    def __init__(self, variant: str, game=None):
        """
        Initialize strategy advisor for a variant
        
        Args:
            variant: Game variant name
            game: Reference to VideoPokerGame for paytable access
        """
        self.variant = variant
        self.game = game  # Store reference to game for paytable and evaluator
        self.strategy_matrix = self._load_strategy(variant)
        self.enabled = False
        self.warn_mode = False  # True = warn on error only, False = always show
        self.evaluator = self._get_evaluator()  # Select correct evaluator for variant
        self._rankings_cache = {}  # Cache for get_hold_rankings results

    @staticmethod
    def _seeded_rng() -> random.Random:
        """Return deterministic local RNG without affecting global random state."""
        return random.Random(42)
    
    def _get_evaluator(self):
        """Get the correct hand evaluator for this variant"""
        if self.variant in ["Deuces Wild", "Full-Pay Deuces Wild", "NSUD Deuces Wild"]:
            return DeucesWildEvaluator
        else:
            return HandEvaluator
    
    def clear_cache(self):
        """Clear the rankings cache to free memory"""
        self._rankings_cache.clear()
        # Also clear the evaluator cache if using Deuces Wild
        if self.evaluator == DeucesWildEvaluator:
            DeucesWildEvaluator._eval_cache.clear()
    
    def get_cache_stats(self) -> Dict:
        """Get cache statistics for monitoring"""
        stats = {
            'rankings_cache_size': len(self._rankings_cache),
            'evaluator_cache_size': 0
        }
        if self.evaluator == DeucesWildEvaluator:
            stats['evaluator_cache_size'] = len(DeucesWildEvaluator._eval_cache)
        return stats
    
    def get_recommendation(self, 
                          cards: List[Card],
                          current_holds: List[bool]) -> StrategyAdvice:
        """
        Compare player's hold choice to optimal strategy
        Returns detailed advice with reasoning
        
        Args:
            cards: List of 5 cards in hand
            current_holds: List of 5 booleans (True = hold card)
            
        Returns:
            StrategyAdvice with recommendation and explanation
        """
        card_sig = self._cards_to_signature(cards)
        
        # Try to look up from pre-computed strategy matrix
        if card_sig in self.strategy_matrix:
            optimal_indices = self.strategy_matrix[card_sig]
        else:
            # Fall back to heuristic-based recommendation
            optimal_indices = self.get_heuristic_recommendation(cards)
        
        # Get player's current choice
        player_indices = [i for i, held in enumerate(current_holds) if held]
        
        # Check if optimal
        is_optimal = sorted(optimal_indices) == sorted(player_indices)
        
        # Generate explanation
        reason = self._explain_hold(self.variant, cards, optimal_indices)
        
        # Calculate EV difference
        ev_diff = self._calculate_ev_difference(
            self.variant, cards, player_indices, optimal_indices
        )
        
        return StrategyAdvice(
            recommended_hold=sorted(optimal_indices),
            is_optimal=is_optimal,
            reason=reason,
            ev_difference=ev_diff
        )
    
    def is_strategy_error(self, advice: StrategyAdvice) -> bool:
        """
        Determine if player play is significantly suboptimal
        
        Args:
            advice: StrategyAdvice from get_recommendation
            
        Returns:
            True if play deviates significantly from optimal
        """
        # Suboptimal if not matching and EV difference is significant
        # -0.05 means losing 5% expected value, which is material
        return not advice.is_optimal and advice.ev_difference < -0.05
    
    def get_hold_rankings(
        self,
        cards: List[Card],
        progress_callback: Optional[Callable[[str, int, int], None]] = None,
        should_cancel: Optional[Callable[[], bool]] = None,
    ) -> Dict[str, any]:
        """
        Get rankings of all possible 5-card holds with their TRUE EV values
        Calculates EV by generating all possible final hands and evaluating payouts.
        Includes hand frequency distribution for optimal play only.
        
        OPTIMIZED: Uses caching to avoid recalculation for same hand
        
        Args:
            cards: List of 5 cards in hand
            
        Returns:
            Dict with hold patterns ranked by EV value, optimal hand frequencies, and expected profit
        """
        # Check cache first
        cache_key = self._cards_to_signature(cards)
        if cache_key in self._rankings_cache:
            if progress_callback:
                progress_callback('Using cached EV results', 1, 1)
            return self._rankings_cache[cache_key]
        
        # If no game reference, fall back to quick estimation
        if not self.game or not self.game.paytable:
            return self._get_estimated_rankings(cards)
        
        rankings = []
        bet_amount = self.game.current_bet if hasattr(self.game, 'current_bet') else 1

        # Precompute exact ranking-work size for live progress reporting.
        ranking_total = 0
        for r in range(6):
            num_draw = 5 - r
            ranking_total += comb(5, r) * self._planned_draw_evaluations(num_draw, purpose='ev')
        ranking_progress = {'processed': 0, 'report_interval': 1024}
        if progress_callback:
            progress_callback('Analyzing hold EV', 0, ranking_total)
        
        # Generate all possible holds (2^5 = 32 possibilities)
        for r in range(6):  # 0 to 5 cards held
            for combo in combinations(range(5), r):
                if should_cancel and should_cancel():
                    raise EVComputationCancelled()

                hold_indices = list(combo)
                held_cards = [cards[i] for i in hold_indices]
                
                # Calculate true EV for this hold
                ev = self._calculate_true_ev(
                    cards,
                    hold_indices,
                    bet_amount,
                    progress_callback=progress_callback,
                    progress_phase='Analyzing hold EV',
                    progress_total=ranking_total,
                    progress_state=ranking_progress,
                    should_cancel=should_cancel,
                )
                reason = self._explain_hold(self.variant, cards, hold_indices)
                
                rankings.append({
                    'indices': hold_indices,
                    'num_cards': r,
                    'ev': ev,
                    'reason': reason,
                    'held_cards': held_cards
                })
        
        # Sort by EV descending
        rankings.sort(key=lambda x: x['ev'], reverse=True)
        
        # Calculate hand frequencies only for the best (optimal) hold
        best_hold = rankings[0] if rankings else None
        optimal_hand_frequencies = {}
        optimal_hand_odds = {}  # "1 in X hands" format
        if best_hold:
            if should_cancel and should_cancel():
                raise EVComputationCancelled()

            likely_total = self._planned_draw_evaluations(5 - len(best_hold['indices']), purpose='frequency')
            likely_progress = {'processed': 0, 'report_interval': 1024}
            if progress_callback:
                progress_callback('Analyzing likely outcomes', 0, likely_total)
            optimal_hand_frequencies, optimal_hand_odds = self._get_hand_frequencies(
                cards,
                best_hold['indices'],
                progress_callback=progress_callback,
                progress_phase='Analyzing likely outcomes',
                progress_total=likely_total,
                progress_state=likely_progress,
                should_cancel=should_cancel,
            )
        
        # EV values above are already computed at current bet level.
        best_ev = best_hold['ev'] if best_hold else 0.0
        expected_hand_return = best_ev
        
        result = {
            'all_holds': rankings,
            'top_hold': best_hold,
            'top_5_holds': rankings[:5] if len(rankings) >= 5 else rankings,
            'expected_hand_return': expected_hand_return,
            # Backward-compatibility alias for existing callers.
            'expected_session_profit': expected_hand_return,
            'bet_amount': bet_amount,
            'optimal_hand_frequencies': optimal_hand_frequencies,
            'optimal_hand_odds': optimal_hand_odds
        }
        
        # Cache the result
        self._rankings_cache[cache_key] = result

        if progress_callback:
            progress_callback('Complete', 1, 1)
        
        return result
    
    def _calculate_true_ev(
        self,
        cards: List[Card],
        hold_indices: List[int],
        bet_amount: int = 1,
        progress_callback: Optional[Callable[[str, int, int], None]] = None,
        progress_phase: str = 'Analyzing hold EV',
        progress_total: int = 0,
        progress_state: Optional[Dict[str, int]] = None,
        should_cancel: Optional[Callable[[], bool]] = None,
    ) -> float:
        """
        Calculate true EV for a specific hold pattern by:
        1. Generating all possible final hands from remaining deck
        2. Evaluating each final hand
        3. Getting payout from paytable for each
        4. Averaging payouts
        
        OPTIMIZED: Reduced sampling size for faster calculation
        
        Args:
            cards: List of 5 cards in hand
            hold_indices: Indices of cards to hold
            bet_amount: Bet amount to evaluate EV at (1-5)
            
        Returns:
            Expected value in credits at the specified bet amount
        """
        # If holding all 5 cards, evaluate that hand
        if len(hold_indices) == 5:
            hand_name, hand_details = self.evaluator.evaluate(cards, self.variant)
            payout = self.game.paytable.get_payout(hand_name, bet_amount, hand_details)
            return float(payout)
        
        # Create remaining deck (all cards except those in hand)
        remaining_deck = []
        cards_in_hand = set(cards)
        deck = Deck()
        for card in deck.cards:
            if card not in cards_in_hand:
                remaining_deck.append(card)
        
        # Number of cards to draw
        num_draw = 5 - len(hold_indices)

        # Exhaustive combinatorial EV: evaluate every reachable final hand exactly.
        total_payout = 0
        count = 0
        batch = 0
        for draw_combo in combinations(remaining_deck, num_draw):
            if should_cancel and should_cancel():
                raise EVComputationCancelled()

            final_hand = [cards[i] for i in hold_indices] + list(draw_combo)
            hand_name, hand_details = self.evaluator.evaluate(final_hand, self.variant)
            payout = self.game.paytable.get_payout(hand_name, bet_amount, hand_details)
            total_payout += payout
            count += 1
            batch += 1
            if batch >= 512:
                self._advance_progress(progress_callback, progress_phase, progress_total, progress_state, batch)
                batch = 0
        if batch:
            self._advance_progress(progress_callback, progress_phase, progress_total, progress_state, batch)
        
        # Return average payout
        return total_payout / count if count > 0 else 0.0
    
    def _get_hand_frequencies(
        self,
        cards: List[Card],
        hold_indices: List[int],
        progress_callback: Optional[Callable[[str, int, int], None]] = None,
        progress_phase: str = 'Analyzing likely outcomes',
        progress_total: int = 0,
        progress_state: Optional[Dict[str, int]] = None,
        should_cancel: Optional[Callable[[], bool]] = None,
    ) -> Tuple[Dict, Dict]:
        """
        Calculate the frequency (percentage) of each hand type for a given hold
        
        OPTIMIZED: Reduced sampling size for faster calculation
        
        Args:
            cards: List of 5 cards in hand
            hold_indices: Indices of cards to hold
            
        Returns:
            Tuple of (frequencies dict, occurrence_odds dict)
        """
        bet_amount = self.game.current_bet if self.game and hasattr(self.game, 'current_bet') else 1

        # If holding all 5 cards, return 100% for that hand
        if len(hold_indices) == 5:
            hand_name, hand_details = self.evaluator.evaluate(cards, self.variant)
            outcome_name = self._get_outcome_name(hand_name, hand_details)
            if self._is_paying_outcome(hand_name, hand_details, bet_amount):
                return {outcome_name: 100.0}, {outcome_name: 1}
            return {}, {}
        
        # Create remaining deck
        remaining_deck = []
        cards_in_hand = set(cards)
        deck = Deck()
        for card in deck.cards:
            if card not in cards_in_hand:
                remaining_deck.append(card)
        
        # Number of cards to draw
        num_draw = 5 - len(hold_indices)
        hand_counts = Counter()
        total_combinations = 0
        
        is_deuces_variant = self.evaluator == DeucesWildEvaluator
        use_exhaustive = self._use_exhaustive_evaluation(num_draw, is_deuces_variant)

        if use_exhaustive:
            batch = 0
            for draw_combo in combinations(remaining_deck, num_draw):
                if should_cancel and should_cancel():
                    raise EVComputationCancelled()

                final_hand = [cards[i] for i in hold_indices] + list(draw_combo)
                hand_name, hand_details = self.evaluator.evaluate(final_hand, self.variant)
                total_combinations += 1
                if self._is_paying_outcome(hand_name, hand_details, bet_amount):
                    outcome_name = self._get_outcome_name(hand_name, hand_details)
                    hand_counts[outcome_name] += 1
                batch += 1
                if batch >= 512:
                    self._advance_progress(progress_callback, progress_phase, progress_total, progress_state, batch)
                    batch = 0
            if batch:
                self._advance_progress(progress_callback, progress_phase, progress_total, progress_state, batch)
        else:
            sample_size = self._sample_size_for(num_draw, purpose='frequency')

            rng = self._seeded_rng()
            batch = 0
            for _ in range(sample_size):
                draw_combo_indices = tuple(sorted(rng.sample(range(len(remaining_deck)), num_draw)))
                draw_combo = [remaining_deck[i] for i in draw_combo_indices]
                final_hand = [cards[i] for i in hold_indices] + draw_combo
                hand_name, hand_details = self.evaluator.evaluate(final_hand, self.variant)
                total_combinations += 1
                if self._is_paying_outcome(hand_name, hand_details, bet_amount):
                    outcome_name = self._get_outcome_name(hand_name, hand_details)
                    hand_counts[outcome_name] += 1
                batch += 1
                if batch >= 512:
                    self._advance_progress(progress_callback, progress_phase, progress_total, progress_state, batch)
                    batch = 0
            if batch:
                self._advance_progress(progress_callback, progress_phase, progress_total, progress_state, batch)
        
        # Convert counts to percentages and calculate "1 in X" odds
        frequencies = {}
        occurrence_odds = {}  # "1 in X hands" format
        
        if total_combinations > 0:
            for hand_name, count in hand_counts.items():
                percentage = (count / total_combinations) * 100.0
                frequencies[hand_name] = percentage
                
                # Calculate "1 in X hands" - if frequency is X%, then 1 in (100/X)
                if percentage > 0:
                    occurrence_odds[hand_name] = round(100.0 / percentage)
        
        return frequencies, occurrence_odds

    def _use_exhaustive_evaluation(self, num_draw: int, is_deuces_variant: bool) -> bool:
        """Use exact enumeration for all variants and draw sizes."""
        return True

    def _sample_size_for(self, num_draw: int, purpose: str) -> int:
        """Sampling is disabled because EV and frequencies are fully exhaustive."""
        return 0

    def _planned_draw_evaluations(self, num_draw: int, purpose: str) -> int:
        """Return exact planned evaluator calls for one hold in the current variant/path."""
        is_deuces_variant = self.evaluator == DeucesWildEvaluator
        if self._use_exhaustive_evaluation(num_draw, is_deuces_variant):
            return comb(47, num_draw)
        return self._sample_size_for(num_draw, purpose)

    def _advance_progress(
        self,
        progress_callback: Optional[Callable[[str, int, int], None]],
        phase: str,
        total: int,
        state: Optional[Dict[str, int]],
        increment: int,
    ) -> None:
        """Batch and report progress updates to avoid heavy callback overhead."""
        if not progress_callback or not state:
            return

        processed = state.get('processed', 0) + increment
        state['processed'] = processed

        report_interval = state.get('report_interval', 1024)
        last_reported = state.get('last_reported', 0)
        if processed >= total or (processed - last_reported) >= report_interval:
            state['last_reported'] = processed
            progress_callback(phase, min(processed, total), max(total, 1))

    def _is_paying_outcome(self, hand_name: str, hand_details: Optional[Dict], bet_amount: int) -> bool:
        """Return True only when the current paytable pays for this evaluated hand."""
        if not self.game or not getattr(self.game, 'paytable', None):
            return True

        return self.game.paytable.get_payout(hand_name, bet_amount, hand_details) > 0

    def _get_outcome_name(self, hand_name: str, hand_details: Optional[Dict]) -> str:
        """
        Convert evaluator output into an outcome label that matches payout-relevant buckets.

        This keeps likely-outcome distribution aligned with variant-specific paytable outcomes
        (for example, Double Double Bonus four-of-a-kind kicker categories).
        """
        if self.game and getattr(self.game, 'paytable', None):
            return self.game.paytable.get_outcome_name(hand_name, hand_details)

        return hand_name
    
    def _calculate_expected_hand_return(self, cards: List[Card], bet_amount: int = 1) -> float:
        """
        Calculate expected hand return using the best hold
        
        Args:
            cards: List of 5 cards in hand
            bet_amount: Current bet amount (default 1)
            
        Returns:
            Expected hand return in credits
        """
        rankings = self.get_hold_rankings(cards)
        best_hold = rankings.get('top_hold')
        
        if not best_hold:
            return 0.0
        
        # EV is per 1 credit, multiply by bet amount
        return best_hold['ev'] * bet_amount
    
    def _get_estimated_rankings(self, cards: List[Card]) -> Dict[str, any]:
        """
        Fallback: Get estimated rankings using heuristics when game reference not available
        """
        rankings = []
        
        for r in range(6):
            for combo in combinations(range(5), r):
                hold_indices = list(combo)
                ev = self._estimate_hold_ev(cards, hold_indices)
                reason = self._explain_hold(self.variant, cards, hold_indices)
                
                rankings.append({
                    'indices': hold_indices,
                    'num_cards': r,
                    'ev': ev,
                    'reason': reason,
                    'held_cards': [cards[i] for i in hold_indices]
                })
        
        rankings.sort(key=lambda x: x['ev'], reverse=True)
        
        return {
            'all_holds': rankings,
            'top_hold': rankings[0] if rankings else None,
            'top_5_holds': rankings[:5] if len(rankings) >= 5 else rankings
        }
    
    def _estimate_hold_ev(self, cards: List[Card], hold_indices: List[int]) -> float:
        """
        Estimate EV for a specific hold pattern (fallback heuristic)
        
        Args:
            cards: List of 5 cards
            hold_indices: Indices of cards to hold
            
        Returns:
            Estimated EV value (0.0 to 1.0+)
        """
        # Base score on number of cards held
        if len(hold_indices) == 5:
            # Evaluate current hand
            return self._evaluate_hand_strength(cards)
        
        # Score based on draw potential
        num_draw = 5 - len(hold_indices)
        
        # Penalize for drawing from weak position
        base_ev = 0.1 * (5 - num_draw)  # Base for kept cards
        draw_ev = self._estimate_draw_ev(cards, hold_indices)
        
        return base_ev + (draw_ev * 0.8)
    
    def _evaluate_hand_strength(self, cards: List[Card]) -> float:
        """
        Evaluate strength of a 5-card hand
        
        Returns:
            Score from 0 (high card) to 8+ (royal flush)
        """
        ranks = [card.rank for card in cards]
        suits = [card.suit for card in cards]
        
        rank_values = [self._rank_to_value(r) for r in ranks]
        rank_counts = Counter(ranks)
        suit_counts = Counter(suits)
        
        # Check hand rankings (poker hand evaluation)
        # Royal flush = 9
        if self._is_royal_flush(cards): return 9.0
        # Straight flush = 8
        if self._is_straight_flush(cards): return 8.0
        # Four of a kind = 7
        if any(count == 4 for count in rank_counts.values()): return 7.0
        # Full house = 6
        if sorted(rank_counts.values()) == [2, 3]: return 6.0
        # Flush = 5
        if any(count == 5 for count in suit_counts.values()): return 5.0
        # Straight = 4
        if self._is_straight(cards): return 4.0
        # Three of a kind = 3
        if any(count == 3 for count in rank_counts.values()): return 3.0
        # Two pair = 2
        pair_count = sum(1 for count in rank_counts.values() if count == 2)
        if pair_count == 2: return 2.0
        # One pair = 1
        if pair_count == 1:
            # Check if pair is high (J+)
            for rank, count in rank_counts.items():
                if count == 2 and self._rank_to_value(rank) >= 11:
                    return 1.5
            return 1.0
        # High card = 0
        return 0.0
    
    def _is_royal_flush(self, cards: List[Card]) -> bool:
        """Check for royal flush"""
        if not self._is_flush(cards):
            return False
        ranks = [self._rank_to_value(card.rank) for card in cards]
        return set(ranks) == {10, 11, 12, 13, 14}  # T, J, Q, K, A
    
    def _is_straight_flush(self, cards: List[Card]) -> bool:
        """Check for straight flush"""
        return self._is_flush(cards) and self._is_straight(cards)
    
    def _is_flush(self, cards: List[Card]) -> bool:
        """Check for flush"""
        suits = [card.suit for card in cards]
        return len(set(suits)) == 1
    
    def _is_straight(self, cards: List[Card]) -> bool:
        """Check for straight (including wheel A-2-3-4-5)"""
        ranks = sorted([self._rank_to_value(card.rank) for card in cards])
        
        # Regular straight
        if ranks[-1] - ranks[0] == 4 and len(set(ranks)) == 5:
            return True
        
        # Wheel (A-2-3-4-5)
        if ranks == [2, 3, 4, 5, 14]:
            return True
        
        return False
    
    def _estimate_draw_ev(self, cards: List[Card], hold_indices: List[int]) -> float:
        """
        Estimate EV of drawing new cards
        
        Args:
            cards: All 5 cards
            hold_indices: Indices of cards being held
            
        Returns:
            Estimated draw strength 0.0-1.0
        """
        held_cards = [cards[i] for i in hold_indices]
        
        # Check for strong draw patterns
        held_ranks = [card.rank for card in held_cards]
        held_suits = [card.suit for card in held_cards]
        
        rank_counts = Counter(held_ranks)
        suit_counts = Counter(held_suits)
        
        ev = 0.0
        
        # Three of a kind - very strong (will become full house or quads)
        if any(count == 3 for count in rank_counts.values()):
            ev += 0.4
        
        # Pair - moderate strength
        if any(count == 2 for count in rank_counts.values()):
            ev += 0.2
        
        # Four to a flush
        if any(count == 4 for count in suit_counts.values()):
            ev += 0.25
        
        # Four to a straight
        if self._has_four_card_straight_potential(held_cards):
            ev += 0.20
        
        # High cards
        high_count = sum(1 for rank in held_ranks if self._rank_to_value(rank) >= 10)
        if high_count >= 2:
            ev += 0.10
        
        return min(ev, 1.0)  # Cap at 1.0
    
    def _has_four_card_straight_potential(self, cards: List[Card]) -> bool:
        """Check if cards have potential for straight"""
        if len(cards) < 3:
            return False
        
        ranks = sorted([self._rank_to_value(card.rank) for card in cards])
        
        # Check for consecutive sequences
        for i in range(len(ranks) - 2):
            if ranks[i+1] - ranks[i] == 1 and ranks[i+2] - ranks[i+1] == 1:
                return True
        
        return False
    
    def _cards_to_signature(self, cards: List[Card]) -> str:
        """
        Create lookup key from cards for strategy matrix
        Signature format: "RANK1SUIT1,RANK2SUIT2,..."
        
        Example: "AS,KH,QD,JC,TH"
        """
        try:
            parts = []
            for card in cards:
                # Card.rank is string ('A', 'K', 'Q', 'J', '10', '9', etc.)
                # Card.suit is string ('Spades', 'Hearts', 'Diamonds', 'Clubs')
                
                rank_str = card.rank if card.rank != '10' else 'T'
                suit_char = card.suit[0] if card.suit != 'Joker' else 'X'
                parts.append(f"{rank_str}{suit_char}")
            return ",".join(parts)
        except (AttributeError, IndexError):
            return ""
    
    def _load_strategy(self, variant: str) -> Dict[str, List[int]]:
        """
        Load optimal play strategy for variant
        
        Args:
            variant: Game variant name
            
        Returns:
            Dict mapping hand signature to optimal hold indices
        """
        if variant == "Jacks or Better":
            return self._jacks_or_better_strategy()
        elif "Deuces Wild" in variant:
            return self._deuces_wild_strategy()
        elif variant == "Double Double Bonus":
            return self._double_double_bonus_strategy()
        else:
            # Default: return minimal strategy
            return {}
    
    def get_heuristic_recommendation(self, cards: List[Card]) -> List[int]:
        """
        Get recommendation using hand-detection heuristics
        This provides good (though not necessarily perfect) recommendations
        based on hand strength analysis
        
        Args:
            cards: List of 5 cards
            
        Returns:
            List of indices (0-4) of cards to hold
        """
        # Analyze hand composition
        ranks = [card.rank for card in cards]
        suits = [card.suit for card in cards]
        
        # Count frequencies
        rank_counts = Counter(ranks)
        suit_counts = Counter(suits)
        
        # Check for hand patterns (in priority order)
        
        # 1. Three of a Kind - always hold the trips
        for rank, count in rank_counts.items():
            if count == 3:
                return [i for i, card in enumerate(cards) if card.rank == rank]
        
        # 2. Pair (Jacks or better in Jacks or Better variants)
        min_pair_rank = self._get_min_pair_rank()
        pair_rank = None
        for rank, count in rank_counts.items():
            if count == 2:
                rank_value = self._rank_to_value(rank)
                if rank_value >= self._rank_to_value(min_pair_rank):
                    pair_rank = rank
        
        if pair_rank:
            return [i for i, card in enumerate(cards) if card.rank == pair_rank]
        
        # 3. Four-card straight or flush draw
        straight_indices = self._find_four_card_straight(cards)
        if straight_indices:
            return straight_indices
        
        flush_indices = self._find_four_card_flush(cards)
        if flush_indices:
            return flush_indices
        
        # 4. Three-card straight or flush (open-ended)
        if self.variant == "Jacks or Better":
            # For three-card combinations, usually hold them
            three_to_straight = self._find_three_card_straight(cards)
            if three_to_straight and len(three_to_straight) >= 3:
                return three_to_straight
        
        # 5. Low pair (less than Jacks)
        for rank, count in rank_counts.items():
            if count == 2:
                return [i for i, card in enumerate(cards) if card.rank == rank]
        
        # 6. As a last resort, hold high cards for potential
        high_cards = self._find_high_cards(cards, min_count=2)
        if high_cards:
            return high_cards
        
        # 7. If nothing else, discard all
        return []
    
    def _get_min_pair_rank(self) -> str:
        """Get minimum pair rank that qualifies for this variant"""
        if "Jacks or Better" in self.variant:
            return "J"
        elif "Double" in self.variant:
            return "J"
        else:
            return "2"  # Any pair
    
    def _rank_to_value(self, rank: str) -> int:
        """Convert rank to numeric value for comparison"""
        values = {
            '2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8,
            '9': 9, '10': 10, 'T': 10, 'J': 11, 'Q': 12, 'K': 13, 'A': 14
        }
        return values.get(rank, 0)
    
    def _find_four_card_straight(self, cards: List[Card]) -> List[int]:
        """Find indices for four-card to straight"""
        ranks = [self._rank_to_value(card.rank) for card in cards]
        
        # Check each 4-card combination
        for drop_idx in range(5):
            test_ranks = [ranks[i] for i in range(5) if i != drop_idx]
            
            # Check if this forms a straight draw
            test_ranks_sorted = sorted(test_ranks)
            
            # Does it have 4 consecutive or near-consecutive cards?
            gaps = [test_ranks_sorted[i+1] - test_ranks_sorted[i] for i in range(3)]
            consecutive_gaps = sum(1 for g in gaps if g == 1)
            
            if consecutive_gaps >= 2:  # At least 3 consecutive
                return [i for i in range(5) if i != drop_idx]
        
        return []
    
    def _find_four_card_flush(self, cards: List[Card]) -> List[int]:
        """Find indices for four-card flush draw"""
        suits = [card.suit for card in cards]
        suit_counts = Counter(suits)
        
        for suit, count in suit_counts.items():
            if count == 4:
                return [i for i, card in enumerate(cards) if card.suit == suit]
        
        return []
    
    def _find_three_card_straight(self, cards: List[Card]) -> List[int]:
        """Find indices for three-card straight possibilities"""
        ranks = [self._rank_to_value(card.rank) for card in cards]
        
        # Look for sequences
        for combo_size in range(3, 5):
            from itertools import combinations
            for combo in combinations(range(5), combo_size):
                combo_ranks = sorted([ranks[i] for i in combo])
                
                # Check if this could complete to a straight
                min_rank = combo_ranks[0]
                max_rank = combo_ranks[-1]
                
                if max_rank - min_rank <= 4:  # Could complete a straight
                    return list(combo)
        
        return []
    
    def _find_high_cards(self, cards: List[Card], min_count: int = 2) -> List[int]:
        """Find high cards (J+)"""
        high_indices = []
        for i, card in enumerate(cards):
            if self._rank_to_value(card.rank) >= 11:  # J or higher
                high_indices.append(i)
        
        return high_indices if len(high_indices) >= min_count else []
    
    def _load_strategy(self, variant: str) -> Dict[str, List[int]]:
        """
        Load optimal play strategy for variant
        
        Args:
            variant: Game variant name
            
        Returns:
            Dict mapping hand signature to optimal hold indices
        """
        if variant == "Jacks or Better":
            return self._jacks_or_better_strategy()
        elif "Deuces Wild" in variant:
            return self._deuces_wild_strategy()
        elif variant == "Double Double Bonus":
            return self._double_double_bonus_strategy()
        else:
            # Default: return minimal strategy
            return {}
    
    def _jacks_or_better_strategy(self) -> Dict[str, List[int]]:
        """
        Simplified optimal strategy for Jacks or Better
        Returns highest-value holds for each hand type
        
        This is a simplified version using hand-recognition patterns.
        Full optimal strategy would have ~500+ entries.
        """
        strategy = {}
        
        # Strategy priority order (approximate):
        # 1. Royal flush (4-card) → hold all 4
        # 2. Straight flush (4-card) → hold all 4
        # 3. Three of a kind → hold trips
        # 4. Four-card straight → hold 4
        # 5. Pair (J+) → hold pair
        # 6. Four-card flush → hold 4
        # 7. Low pair → hold pair
        # 8. Etc.
        
        # Note: In production, this would be a complete decision matrix
        # For MVP, we provide pattern-based recommendations
        
        return strategy
    
    def _deuces_wild_strategy(self) -> Dict[str, List[int]]:
        """
        Optimal strategy for Deuces Wild
        Wild card (2) dramatically changes optimal play
        """
        strategy = {}
        
        # In Deuces Wild:
        # - 2s (deuces) are wild
        # - Dramatically different priorities than Jacks or Better
        # - Emphasis on four-of-a-kind (especially with deuces)
        
        return strategy
    
    def _double_double_bonus_strategy(self) -> Dict[str, List[int]]:
        """
        Optimal strategy for Double Double Bonus Poker
        Most complex paytable structure
        """
        strategy = {}
        
        return strategy
    
    def _explain_hold(self, variant: str, cards: List[Card], 
                      hold_indices: List[int]) -> str:
        """
        Generate human-readable explanation of why hold pattern recommended
        
        Args:
            variant: Game variant
            cards: List of 5 cards
            hold_indices: Recommended hold indices
            
        Returns:
            String explanation
        """
        if not hold_indices:
            return "Break all cards for better draw odds"
        
        if len(hold_indices) == 5:
            return "Hold all - strong hand already!"
        
        if len(hold_indices) == 4:
            return "Hold 4 cards - one more for the win"
        
        # Analyze which cards to hold
        held_cards = [cards[i] for i in hold_indices]
        
        # Check for patterns
        ranks = [card.rank for card in held_cards]  # card.rank is already a string
        
        # Check if all held cards have same rank
        if len(set(ranks)) == 1:
            num_cards = len(held_cards)
            if num_cards == 2:
                return f"Hold the pair of {ranks[0]}s"
            elif num_cards == 3:
                return f"Hold the three {ranks[0]}s"
            else:
                return f"Hold {num_cards} {ranks[0]}s"
        
        if len(set(ranks)) == len(held_cards):
            # All different ranks
            return "Hold for potential straight or flush draw"
        
        if len(held_cards) == 2:
            return "Hold two cards - draw three new cards"
        
        if len(held_cards) == 3:
            return "Hold three cards - draw two new cards"
        
        return f"Hold {len(held_cards)} card{'s' if len(held_cards) != 1 else ''}"
    
    def _calculate_ev_difference(self, variant: str, cards: List[Card],
                                 player_indices: List[int], 
                                 optimal_indices: List[int]) -> float:
        """
        Calculate expected value impact of player's hold vs optimal
        
        Args:
            variant: Game variant
            cards: List of 5 cards
            player_indices: Cards player chose to hold
            optimal_indices: Cards strategy recommends holding
            
        Returns:
            EV difference (negative = player is losing value)
        """
        if sorted(player_indices) == sorted(optimal_indices):
            return 0.0

        # If paytable context is unavailable, keep heuristic fallback behavior.
        if not self.game or not getattr(self.game, 'paytable', None):
            player_ev = self._estimate_hold_ev(cards, player_indices)
            optimal_ev = self._estimate_hold_ev(cards, optimal_indices)
            return player_ev - optimal_ev

        bet_amount = self.game.current_bet if hasattr(self.game, 'current_bet') else 1
        player_ev = self._calculate_true_ev(cards, player_indices, bet_amount)
        optimal_ev = self._calculate_true_ev(cards, optimal_indices, bet_amount)
        return player_ev - optimal_ev
    
    def set_enabled(self, enabled: bool):
        """Enable/disable advisor"""
        self.enabled = enabled
    
    def clear_cache(self):
        """Clear the hold rankings cache (useful if paytable changes)"""
        self._rankings_cache.clear()
    
    def set_warn_mode(self, warn_mode: bool):
        """
        Set advisor mode
        
        Args:
            warn_mode: True = show only on errors, False = always show
        """
        self.warn_mode = warn_mode
    
    def should_show_advice(self, advice: StrategyAdvice) -> bool:
        """
        Determine if advice should be displayed
        
        Args:
            advice: StrategyAdvice from get_recommendation
            
        Returns:
            True if advice should be shown
        """
        if not self.enabled:
            return False
        
        if self.warn_mode:
            # Only show if error
            return self.is_strategy_error(advice)
        else:
            # Always show
            return True
