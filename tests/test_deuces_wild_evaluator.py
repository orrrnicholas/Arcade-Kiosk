from game.deck import Card
from game.hand import DeucesWildEvaluator


def test_single_deuce_upgrades_pair_to_three_of_a_kind():
    cards = [
        Card('2', 'Hearts'),
        Card('K', 'Clubs'),
        Card('K', 'Spades'),
        Card('9', 'Diamonds'),
        Card('4', 'Clubs'),
    ]

    hand_name, details = DeucesWildEvaluator.evaluate(cards, variant="Deuces Wild")

    assert hand_name == "Three of a Kind"
    assert details["wild_count"] == 1


def test_single_deuce_can_make_four_of_a_kind_when_better():
    cards = [
        Card('2', 'Hearts'),
        Card('K', 'Clubs'),
        Card('K', 'Spades'),
        Card('K', 'Diamonds'),
        Card('4', 'Clubs'),
    ]

    hand_name, details = DeucesWildEvaluator.evaluate(cards, variant="Deuces Wild")

    assert hand_name == "Four of a Kind"
    assert details["wild_count"] == 1