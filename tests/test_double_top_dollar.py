from unittest.mock import patch

from game.double_top_dollar import DoubleTopDollarSlot
from game.poker_game import GameState


def make_game() -> DoubleTopDollarSlot:
    game = DoubleTopDollarSlot(initial_dollars=100.0, denomination=0.25)
    game.current_bet = 2
    return game


def reveal_offer(game: DoubleTopDollarSlot) -> None:
    game.update(game.bonus_offer_reveal_duration)


def test_top_dollar_only_triggers_on_third_reel():
    game = make_game()

    payout, _ = game._evaluate_payout(("TOP_DOLLAR", "BAR", "BAR"), 2)
    assert payout == 0
    assert not game.bonus_triggered

    payout, name = game._evaluate_payout(("BAR", "BAR", "TOP_DOLLAR"), 2)
    assert payout == 0
    assert name == "TOP DOLLAR BONUS"
    assert game.bonus_triggered


def test_player_can_decline_three_offers_but_not_the_fourth():
    game = make_game()

    with patch.object(game, "_pick_credit_lamp_indices", side_effect=[[1], [2], [4], [8]]), patch.object(
        game, "_pick_multiplier_mask", side_effect=[0, 1, 0, 3]
    ), patch(
        "game.double_top_dollar.random.randint", return_value=20
    ):
        game.bonus_entry_pending = True
        assert game.continue_to_bonus_mode()

        for expected_offer in (5, 40, 50):
            reveal_offer(game)
            assert game.bonus_current_offer == expected_offer
            assert game.try_again()

        reveal_offer(game)

    assert game.bonus_offer_number == 4
    assert game.bonus_current_offer == 400
    assert not game.try_again()
    assert game.bonus_offer_history == [5, 40, 50, 400]


def test_accepting_offer_ends_bonus_and_counts_win():
    game = make_game()

    with patch.object(game, "_pick_credit_lamp_indices", return_value=[3]), patch.object(
        game, "_pick_multiplier_mask", return_value=2
    ), patch("game.double_top_dollar.random.randint", return_value=20):
        game.bonus_entry_pending = True
        game.continue_to_bonus_mode()
        reveal_offer(game)

    assert game.accept_bonus_offer()
    assert game.bonus_base_offer == 10
    assert game.bonus_lit_multiplier_mask == 2
    assert game.last_spin_win == 20
    assert game.session_stats.total_won == 20
    assert game.state == GameState.COUNTING_UP
    assert not game.bonus_mode_active


def test_double_diamond_is_wild_and_multiplies_line_win():
    game = make_game()

    payout, _ = game._evaluate_payout(("DOUBLE_DIAMOND", "SEVEN", "SEVEN"), 2)

    assert payout == 400


def test_reset_clears_offer_state():
    game = make_game()
    game.bonus_offer_pending = True
    game.bonus_offer_number = 3
    game.bonus_base_offer = 40
    game.bonus_current_offer = 80
    game.bonus_offer_history = [20, 40, 80]

    game.reset_game(100)

    assert not game.bonus_offer_pending
    assert game.bonus_offer_number == 0
    assert game.bonus_base_offer == 0
    assert game.bonus_current_offer == 0
    assert game.bonus_offer_history == []


def test_both_multiplier_lamps_quadruple_credit_lamp():
    game = make_game()

    with patch.object(game, "_pick_credit_lamp_indices", return_value=[9]), patch.object(
        game, "_pick_multiplier_mask", return_value=3
    ), patch("game.double_top_dollar.random.randint", return_value=20):
        game.bonus_entry_pending = True
        game.continue_to_bonus_mode()
        reveal_offer(game)

    assert game.bonus_base_offer == 50
    assert game.bonus_lit_multiplier_mask == 3
    assert game.bonus_current_offer == 200


def test_offer_reveal_chases_lamps_before_settling():
    game = make_game()

    with patch.object(game, "_pick_credit_lamp_indices", return_value=[8]), patch.object(
        game, "_pick_multiplier_mask", return_value=3
    ), patch("game.double_top_dollar.random.randint", return_value=20):
        game.bonus_entry_pending = True
        game.continue_to_bonus_mode()

    game.update(game.BONUS_REVEAL_STEP_DURATION * 7)

    assert not game.bonus_offer_pending
    assert game.bonus_lit_credit_mask == 1 << 7
    assert game.bonus_lit_multiplier_mask == 0

    remaining_credit_reveal = game.bonus_credit_reveal_duration - game._bonus_phase_elapsed
    game.update(remaining_credit_reveal)

    assert not game.bonus_offer_pending
    assert game.bonus_lit_credit_mask == 1 << 8
    assert game.bonus_lit_multiplier_mask != 3

    reveal_offer(game)

    assert game.bonus_offer_pending
    assert game.bonus_lit_credit_mask == 1 << 8
    assert game.bonus_lit_multiplier_mask == 3


def test_multiple_credit_lamps_are_summed_before_multiplier():
    game = make_game()

    with patch.object(game, "_pick_credit_lamp_indices", return_value=[1, 2, 4]), patch.object(
        game, "_pick_multiplier_mask", return_value=1
    ), patch("game.double_top_dollar.random.randint", return_value=20):
        game.bonus_entry_pending = True
        game.continue_to_bonus_mode()

    assert game.bonus_base_offer == 75
    assert game.bonus_current_offer == 150

    game.update(game.bonus_credit_reveal_duration)

    assert game._bonus_phase == "multiplier_reveal"
    assert game.bonus_lit_credit_mask == (1 << 1) | (1 << 2) | (1 << 4)
    assert game.bonus_lit_multiplier_mask == 0


def test_weighted_reels_keep_base_game_rtp_in_target_range():
    game = make_game()
    third_weights = [
        game.REEL3_TOP_DOLLAR_STOP_WEIGHT
        if symbol == game.BONUS_SYMBOL
        else game.REEL3_NON_BONUS_STOP_WEIGHT
        for symbol in game.reel_sets[2]
    ]
    third_weight_total = sum(third_weights)
    expected_return = 0.0

    for first in game.reel_sets[0]:
        for second in game.reel_sets[1]:
            for third, third_weight in zip(game.reel_sets[2], third_weights):
                probability = (
                    (1 / len(game.reel_sets[0]))
                    * (1 / len(game.reel_sets[1]))
                    * (third_weight / third_weight_total)
                )
                game.bonus_triggered = False
                payout, _ = game._evaluate_payout((first, second, third), 2)
                expected_return += probability * payout / 2

    assert 0.96 <= expected_return <= 0.98
