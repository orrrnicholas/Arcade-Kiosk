"""
Unit tests for strategy advisor system
"""
import pytest
import random
from game.strategy_advisor import StrategyAdvisor, StrategyAdvice
from game.deck import Card
from game.paytables import get_paytable


class _MockGame:
    """Minimal game stub for strategy advisor EV tests."""

    def __init__(self, variant: str):
        self.variant = variant
        self.paytable = get_paytable(variant)
        self.current_bet = 1


class TestStrategyAdvisor:
    """Test StrategyAdvisor class"""
    
    def test_initialization(self):
        """Test advisor initializes correctly"""
        advisor = StrategyAdvisor("Jacks or Better")
        
        assert advisor.variant == "Jacks or Better"
        assert advisor.enabled == False
        assert advisor.warn_mode == False
    
    def test_different_variants(self):
        """Test advisor loads for different variants"""
        variants = [
            "Jacks or Better",
            "Deuces Wild",
            "Full-Pay Deuces Wild",
            "Double Bonus",
            "Double Double Bonus"
        ]
        
        for variant in variants:
            advisor = StrategyAdvisor(variant)
            assert advisor.variant == variant
            assert advisor.strategy_matrix is not None
    
    def test_cards_to_signature(self):
        """Test card-to-signature conversion"""
        advisor = StrategyAdvisor("Jacks or Better")
        
        cards = [
            Card('A', 'Spades'),
            Card('K', 'Hearts'),
            Card('Q', 'Diamonds'),
            Card('J', 'Clubs'),
            Card('10', 'Spades'),
        ]
        
        sig = advisor._cards_to_signature(cards)
        
        # Format should be "AS,KH,QD,JC,TS"
        assert "AS" in sig
        assert "KH" in sig
        assert "QD" in sig
        assert "JC" in sig
        assert "TS" in sig
        assert "," in sig
    
    def test_get_recommendation_returns_advice(self):
        """Test that get_recommendation returns StrategyAdvice"""
        advisor = StrategyAdvisor("Jacks or Better")
        advisor.enabled = True
        
        cards = [
            Card('A', 'Spades'),
            Card('A', 'Hearts'),
            Card('K', 'Diamonds'),
            Card('Q', 'Clubs'),
            Card('J', 'Spades'),
        ]
        
        holds = [True, True, False, False, False]  # Hold pair of aces
        
        advice = advisor.get_recommendation(cards, holds)
        
        assert isinstance(advice, StrategyAdvice)
        assert isinstance(advice.recommended_hold, list)
        assert isinstance(advice.is_optimal, bool)
        assert isinstance(advice.reason, str)
        assert isinstance(advice.ev_difference, float)
    
    def test_explain_hold(self):
        """Test explanation generation"""
        advisor = StrategyAdvisor("Jacks or Better")
        
        # Test case 1: Royal straight (holding all 5)
        cards = [
            Card('A', 'Spades'),
            Card('K', 'Hearts'),
            Card('Q', 'Diamonds'),
            Card('J', 'Clubs'),
            Card('10', 'Spades'),
        ]
        
        reason = advisor._explain_hold("Jacks or Better", cards, [0, 1, 2, 3, 4])
        assert "all" in reason.lower() or "strong" in reason.lower()
        
        # Test case 2: Pair (holding two of same rank)
        cards = [
            Card('A', 'Spades'),
            Card('A', 'Hearts'),
            Card('K', 'Diamonds'),
            Card('Q', 'Clubs'),
            Card('J', 'Spades'),
        ]
        
        reason = advisor._explain_hold("Jacks or Better", cards, [0, 1])
        assert "pair" in reason.lower() or "two" in reason.lower()
        
        # Test case 3: Different ranks (draw cards for potential straight/flush)
        cards = [
            Card('A', 'Spades'),
            Card('K', 'Hearts'),
            Card('Q', 'Diamonds'),
            Card('J', 'Clubs'),
            Card('9', 'Spades'),
        ]
        
        reason = advisor._explain_hold("Jacks or Better", cards, [])
        assert "break" in reason.lower() or "all" in reason.lower()
    
    def test_set_enabled(self):
        """Test enabling/disabling advisor"""
        advisor = StrategyAdvisor("Jacks or Better")
        
        assert advisor.enabled == False
        
        advisor.set_enabled(True)
        assert advisor.enabled == True
        
        advisor.set_enabled(False)
        assert advisor.enabled == False
    
    def test_set_warn_mode(self):
        """Test setting warn mode"""
        advisor = StrategyAdvisor("Jacks or Better")
        
        advisor.set_warn_mode(False)
        assert advisor.warn_mode == False
        
        advisor.set_warn_mode(True)
        assert advisor.warn_mode == True
    
    def test_is_strategy_error_perfect_play(self):
        """Test error detection for perfect play"""
        advisor = StrategyAdvisor("Jacks or Better")
        
        advice = StrategyAdvice(
            recommended_hold=[0, 1],
            is_optimal=True,
            reason="Test",
            ev_difference=0.0
        )
        
        assert advisor.is_strategy_error(advice) == False
    
    def test_is_strategy_error_minor_deviation(self):
        """Test error detection for minor deviation"""
        advisor = StrategyAdvisor("Jacks or Better")
        
        advice = StrategyAdvice(
            recommended_hold=[0, 1, 2],
            is_optimal=False,
            reason="Test",
            ev_difference=-0.02  # Minor deviation
        )
        
        assert advisor.is_strategy_error(advice) == False
    
    def test_is_strategy_error_major_deviation(self):
        """Test error detection for major deviation"""
        advisor = StrategyAdvisor("Jacks or Better")
        
        advice = StrategyAdvice(
            recommended_hold=[0, 1, 2],
            is_optimal=False,
            reason="Test",
            ev_difference=-0.50  # Major deviation
        )
        
        assert advisor.is_strategy_error(advice) == True
    
    def test_should_show_advice_disabled(self):
        """Test advice visibility when disabled"""
        advisor = StrategyAdvisor("Jacks or Better")
        advisor.enabled = False
        
        advice = StrategyAdvice(
            recommended_hold=[0, 1],
            is_optimal=True,
            reason="Test",
            ev_difference=0.0
        )
        
        assert advisor.should_show_advice(advice) == False
    
    def test_should_show_advice_always_mode(self):
        """Test advice visibility in 'always show' mode"""
        advisor = StrategyAdvisor("Jacks or Better")
        advisor.enabled = True
        advisor.warn_mode = False  # Always show mode
        
        advice = StrategyAdvice(
            recommended_hold=[0, 1],
            is_optimal=True,
            reason="Test",
            ev_difference=0.0
        )
        
        assert advisor.should_show_advice(advice) == True
    
    def test_should_show_advice_warn_mode_no_error(self):
        """Test advice visibility in warn mode (no error)"""
        advisor = StrategyAdvisor("Jacks or Better")
        advisor.enabled = True
        advisor.warn_mode = True  # Warn mode - only show on error
        
        advice = StrategyAdvice(
            recommended_hold=[0, 1],
            is_optimal=True,
            reason="Test",
            ev_difference=0.0  # No error
        )
        
        assert advisor.should_show_advice(advice) == False
    
    def test_should_show_advice_warn_mode_with_error(self):
        """Test advice visibility in warn mode (with error)"""
        advisor = StrategyAdvisor("Jacks or Better")
        advisor.enabled = True
        advisor.warn_mode = True  # Warn mode - only show on error
        
        advice = StrategyAdvice(
            recommended_hold=[0, 1, 2],
            is_optimal=False,
            reason="Test",
            ev_difference=-0.50  # Error
        )
        
        assert advisor.should_show_advice(advice) == True

    def test_true_ev_uses_kicker_specific_ddb_payout(self):
        """Double Double Bonus EV should use detailed hand payout buckets."""
        advisor = StrategyAdvisor("Double Double Bonus", game=_MockGame("Double Double Bonus"))

        premium_quads = [
            Card('A', 'Spades'),
            Card('A', 'Hearts'),
            Card('A', 'Diamonds'),
            Card('A', 'Clubs'),
            Card('2', 'Spades'),
        ]
        regular_aces = [
            Card('A', 'Spades'),
            Card('A', 'Hearts'),
            Card('A', 'Diamonds'),
            Card('A', 'Clubs'),
            Card('5', 'Spades'),
        ]

        premium_ev = advisor._calculate_true_ev(premium_quads, [0, 1, 2, 3, 4])
        regular_ev = advisor._calculate_true_ev(regular_aces, [0, 1, 2, 3, 4])

        assert premium_ev == 400.0
        assert regular_ev == 160.0

    def test_likely_outcomes_expand_ddb_quad_variants(self):
        """Likely outcomes should show the exact DDB quad subtype, not generic quads."""
        advisor = StrategyAdvisor("Double Double Bonus", game=_MockGame("Double Double Bonus"))
        cards = [
            Card('A', 'Spades'),
            Card('A', 'Hearts'),
            Card('A', 'Diamonds'),
            Card('A', 'Clubs'),
            Card('2', 'Spades'),
        ]

        frequencies, odds = advisor._get_hand_frequencies(cards, [0, 1, 2, 3, 4])

        assert 'Four Aces with 2-4 Kicker' in frequencies
        assert frequencies['Four Aces with 2-4 Kicker'] == 100.0
        assert odds['Four Aces with 2-4 Kicker'] == 1
        assert 'Four of a Kind' not in frequencies

    def test_likely_outcomes_include_only_paying_results(self):
        """Likely outcomes should exclude non-paying outcomes for the current paytable."""
        advisor = StrategyAdvisor("Jacks or Better", game=_MockGame("Jacks or Better"))

        # Pat high-card hand (non-paying in JoB).
        high_card = [
            Card('A', 'Spades'),
            Card('K', 'Hearts'),
            Card('9', 'Diamonds'),
            Card('7', 'Clubs'),
            Card('4', 'Spades'),
        ]
        frequencies, odds = advisor._get_hand_frequencies(high_card, [0, 1, 2, 3, 4])
        assert frequencies == {}
        assert odds == {}

        # Pat pair of jacks should be normalized to the paying JoB row.
        paying_pair = [
            Card('J', 'Spades'),
            Card('J', 'Hearts'),
            Card('9', 'Diamonds'),
            Card('7', 'Clubs'),
            Card('4', 'Spades'),
        ]
        frequencies, odds = advisor._get_hand_frequencies(paying_pair, [0, 1, 2, 3, 4])
        assert frequencies == {'Jacks or Better': 100.0}
        assert odds == {'Jacks or Better': 1}

    def test_likely_outcomes_use_all_draws_as_denominator(self):
        """Odds should be against all final hands, not only paying outcomes."""
        advisor = StrategyAdvisor("Jacks or Better", game=_MockGame("Jacks or Better"))

        # Hold four low hearts; only flush is a paying outcome and it should not be shown as certain.
        cards = [
            Card('2', 'Hearts'),
            Card('4', 'Hearts'),
            Card('6', 'Hearts'),
            Card('8', 'Hearts'),
            Card('10', 'Clubs'),
        ]
        frequencies, odds = advisor._get_hand_frequencies(cards, [0, 1, 2, 3])

        assert 'Flush' in frequencies
        assert 18.0 <= frequencies['Flush'] <= 20.0  # 9/47 ~= 19.15%
        assert odds['Flush'] == 5

    def test_session_expected_return_respects_current_bet(self):
        """Session expected return should be computed at actual coins bet."""
        game = _MockGame("Jacks or Better")
        game.current_bet = 5
        advisor = StrategyAdvisor("Jacks or Better", game=game)

        # Pat royal: at 5 coins this should return 4000, not linearly scaled from 1-coin EV.
        cards = [
            Card('A', 'Spades'),
            Card('K', 'Spades'),
            Card('Q', 'Spades'),
            Card('J', 'Spades'),
            Card('10', 'Spades'),
        ]

        rankings = advisor.get_hold_rankings(cards)

        assert rankings['bet_amount'] == 5
        assert rankings['top_hold'] is not None
        assert rankings['top_hold']['ev'] == 4000.0
        assert rankings['expected_hand_return'] == 4000.0

    def test_ev_sampling_does_not_mutate_global_rng_state(self):
        """EV sampling should not reset Python's global random state used by deck shuffle."""
        advisor = StrategyAdvisor("Jacks or Better", game=_MockGame("Jacks or Better"))
        cards = [
            Card('2', 'Hearts'),
            Card('5', 'Clubs'),
            Card('8', 'Diamonds'),
            Card('J', 'Spades'),
            Card('K', 'Hearts'),
        ]

        random.seed(98765)
        _ = random.random()
        expected_next = random.random()

        random.seed(98765)
        _ = random.random()
        advisor._calculate_true_ev(cards, [])  # num_draw=5 exercises sampled path
        actual_next = random.random()

        assert actual_next == expected_next

    def test_ev_difference_uses_true_ev_when_paytable_available(self, monkeypatch):
        """EV difference should use true combinatorial EV, not heuristic estimates."""
        advisor = StrategyAdvisor("Jacks or Better", game=_MockGame("Jacks or Better"))
        cards = [
            Card('A', 'Spades'),
            Card('K', 'Spades'),
            Card('Q', 'Spades'),
            Card('J', 'Spades'),
            Card('2', 'Clubs'),
        ]

        # If heuristic path is used, this test should fail immediately.
        def _forbidden_estimate(_cards, _hold_indices):
            raise AssertionError("heuristic EV path should not be used")

        monkeypatch.setattr(advisor, '_estimate_hold_ev', _forbidden_estimate)

        player_indices = [0, 1, 2, 4]   # Break royal draw
        optimal_indices = [0, 1, 2, 3]  # Keep four to royal
        ev_diff = advisor._calculate_ev_difference(
            advisor.variant,
            cards,
            player_indices,
            optimal_indices,
        )

        assert isinstance(ev_diff, float)
        assert ev_diff < 0.0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
