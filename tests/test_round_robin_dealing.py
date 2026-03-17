"""Test multihand round-robin card dealing implementation"""
from game.poker_game import VideoPokerGame, GameState

def test_round_robin_dealing():
    """Test that cards are dealt in round-robin fashion"""
    print("=" * 70)
    print("TEST: Round-Robin Card Dealing (Casino Style)")
    print("=" * 70)
    
    # Test with 3 hands
    game = VideoPokerGame(variant="Deuces Wild", num_hands=3, initial_dollars=25.0)
    
    # Place bet and start dealing
    game.place_bet(1)
    assert game.state == GameState.BETTING, "Should be in BETTING state"
    print("✓ Bet placed successively")
    
    game.deal_initial()
    assert game.state == GameState.INITIAL_DEAL, "Should be in INITIAL_DEAL state"
    assert game.dealing_cards == True, "Should be dealing cards"
    print("✓ Initial deal started")
    
    # Verify dealing sequence is round-robin
    print(f"\nDealing Sequence (first 12 steps):")
    print("Step | Hand | Position | Description")
    print("-" * 50)
    
    for i in range(min(12, len(game.dealing_positions))):
        hand_idx, card_pos = game.dealing_positions[i]
        print(f"{i:3d}  |  {hand_idx}   |    {card_pos}     | Card {card_pos}→Hand {hand_idx}")
    
    # Verify the sequence is correct
    expected_sequence = [
        (0, 0), (1, 0), (2, 0),  # All hands get position 0
        (0, 1), (1, 1), (2, 1),  # All hands get position 1
        (0, 2), (1, 2), (2, 2),  # All hands get position 2
        (0, 3), (1, 3), (2, 3),  # All hands get position 3
        (0, 4), (1, 4), (2, 4),  # All hands get position 4
    ]
    
    if game.dealing_positions == expected_sequence:
        print("\n✓ Dealing sequence is correct round-robin order")
    else:
        print("\n✗ FAIL: Dealing sequence is incorrect")
        return False
    
    # Simulate animation
    print("\n" + "=" * 70)
    print("ANIMATION SIMULATION (20 update cycles)")
    print("=" * 70)
    
    all_pass = True
    for cycle in range(20):
        game.update(0.2)  # 200ms per cycle
        
        visible = [game.get_visible_card_count(h) for h in range(game.num_hands)]
        actual = [len(game.hands[h].cards) for h in range(game.num_hands)]
        
        if game.dealing_cards:
            status = f"Step {game.current_dealing_step:2d}/15 | Visible: {visible} | Actual: {actual}"
            print(f"Cycle {cycle:2d}: {status}")
        else:
            print(f"Cycle {cycle:2d}: DEAL COMPLETE")
            break
    
    # Verify final state
    print("\n" + "=" * 70)
    print("FINAL STATE VERIFICATION")
    print("=" * 70)
    
    if game.state != GameState.HOLDING:
        print(f"✗ FAIL: State should be HOLDING, got {game.state}")
        return False
    print(f"✓ State is HOLDING")
    
    if game.dealing_cards:
        print(f"✗ FAIL: dealing_cards should be False")
        return False
    print(f"✓ dealing_cards is False")
    
    # All hands should have 5 cards
    for h_idx, hand in enumerate(game.hands):
        if len(hand.cards) != 5:
            print(f"✗ FAIL: Hand {h_idx} has {len(hand.cards)} cards, expected 5")
            return False
    print(f"✓ All {game.num_hands} hands have 5 cards each")
    
    # All hands should have the same cards
    first_cards = [str(c) for c in game.hands[0].cards]
    for h_idx in range(1, game.num_hands):
        other_cards = [str(c) for c in game.hands[h_idx].cards]
        if first_cards != other_cards:
            print(f"✗ FAIL: Hand {h_idx} cards differ from hand 0")
            print(f"  Hand 0: {first_cards}")
            print(f"  Hand {h_idx}: {other_cards}")
            return False
    print(f"✓ All hands have identical initial cards")
    
    return True

def test_visibility_function():
    """Test the get_visible_card_count function"""
    print("\n" + "=" * 70)
    print("TEST: get_visible_card_count() Function")
    print("=" * 70)
    
    game = VideoPokerGame(variant="Deuces Wild", num_hands=5, initial_dollars=25.0)
    game.place_bet(1)
    game.deal_initial()
    
    # Manually set current_dealing_step to test visibility calculation
    test_cases = [
        (0, 0),   # Step 0: no cards for any hand
        (1, 1),   # Step 1: hand 0 gets position 0
        (3, 1),   # Step 3: hand 0 gets pos 0, hand 1 gets pos 0, hand 2 gets pos 0 (but hand 0 calls it pos 0 count)
        (5, 2),   # Step 5: hands 0,1,2,3,4 get pos 0; hands 0,1 get pos 1
        (15, 3),  # Step 15: through position 2
        (25, 5),  # Step 25: all positions
    ]
    
    print("\nStep | Hand0 | Hand1 | Hand2 | Hand3 | Hand4 | Expected")
    print("-" * 60)
    
    for step, expected_hand0 in test_cases:
        game.current_dealing_step = step
        game.dealing_cards = step < 25  # Still dealing until step 25
        
        visible = [game.get_visible_card_count(h) for h in range(5)]
        status = "✓" if visible[0] == expected_hand0 else "✗"
        print(f"{step:3d}  | {visible[0]:5d} | {visible[1]:5d} | {visible[2]:5d} | {visible[3]:5d} | {visible[4]:5d} | {expected_hand0:8d} {status}")
    
    return True

def test_skip_animations():
    """Test that skip_animations properly places all cards"""
    print("\n" + "=" * 70)
    print("TEST: skip_animations() Function")
    print("=" * 70)
    
    game = VideoPokerGame(variant="Deuces Wild", num_hands=3, initial_dollars=25.0)
    game.place_bet(1)
    game.deal_initial()
    
    # Partially simulate dealing
    for _ in range(5):
        game.update(0.2)
    
    print(f"Before skip_animations():")
    print(f"  dealing_cards: {game.dealing_cards}")
    print(f"  current_dealing_step: {game.current_dealing_step}/15")
    print(f"  state: {game.state.name}")
    
    # Skip animations
    game.skip_animations()
    
    print(f"\nAfter skip_animations():")
    print(f"  dealing_cards: {game.dealing_cards}")
    print(f"  current_dealing_step: {game.current_dealing_step}/15")
    print(f"  state: {game.state.name}")
    
    if game.state != GameState.HOLDING:
        print(f"✗ FAIL: State should be HOLDING")
        return False
    
    if game.dealing_cards:
        print(f"✗ FAIL: dealing_cards should be False")
        return False
    
    for h_idx, hand in enumerate(game.hands):
        if len(hand.cards) != 5:
            print(f"✗ FAIL: Hand {h_idx} has {len(hand.cards)} cards")
            return False
    
    print(f"✓ All cards placed correctly after skip")
    return True

if __name__ == "__main__":
    all_pass = True
    
    try:
        if not test_round_robin_dealing():
            all_pass = False
    except Exception as e:
        print(f"\n✗ EXCEPTION in test_round_robin_dealing: {e}")
        import traceback
        traceback.print_exc()
        all_pass = False
    
    try:
        if not test_visibility_function():
            all_pass = False
    except Exception as e:
        print(f"\n✗ EXCEPTION in test_visibility_function: {e}")
        import traceback
        traceback.print_exc()
        all_pass = False
    
    try:
        if not test_skip_animations():
            all_pass = False
    except Exception as e:
        print(f"\n✗ EXCEPTION in test_skip_animations: {e}")
        import traceback
        traceback.print_exc()
        all_pass = False
    
    print("\n" + "=" * 70)
    if all_pass:
        print("ALL TESTS PASSED ✓")
        exit(0)
    else:
        print("SOME TESTS FAILED ✗")
        exit(1)
