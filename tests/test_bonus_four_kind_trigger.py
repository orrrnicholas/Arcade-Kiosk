"""Tests for the forced Four-of-a-Kind bonus trigger in poker mode."""

from game.poker_game import VideoPokerGame, GameState


def _advance_until_resolved(game: VideoPokerGame, max_steps: int = 40) -> None:
    """Advance game updates until results/count-up state is reached."""
    for _ in range(max_steps):
        game.update(0.2)
        if game.state in [GameState.COUNTING_UP, GameState.SHOWING_RESULTS]:
            return


def test_bonus_four_kind_trigger_standard_game():
    game = VideoPokerGame(
        variant="Jacks or Better",
        num_hands=1,
        initial_dollars=100.0,
        denomination=0.25,
    )

    assert game.state == GameState.IDLE
    assert game.trigger_bonus_four_of_a_kind()
    assert game.state == GameState.DRAWING

    _advance_until_resolved(game)

    assert game.hands[0].payout > 0
    assert "Four" in game.hands[0].final_hand_name


def test_bonus_four_kind_trigger_super_triple_play_uses_max_bet():
    game = VideoPokerGame(
        variant="Jacks or Better",
        num_hands=3,
        initial_dollars=200.0,
        denomination=0.25,
        super_triple_play=True,
    )

    assert game.trigger_bonus_four_of_a_kind()
    assert game.current_bet == game.paytable.get_max_bet()

    _advance_until_resolved(game)

    assert game.hands[0].payout > 0
    assert "Four" in game.hands[0].final_hand_name
