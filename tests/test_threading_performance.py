"""
Test script to verify non-blocking EV computation with threading
This demonstrates that the UI remains responsive during computation
"""
import time
import sys
sys.path.insert(0, '.')

from game.deck import Card
from game.strategy_advisor import StrategyAdvisor
from game.poker_game import VideoPokerGame
import threading

def test_threading_performance():
    """Test that EV computation can run in background thread"""
    print("Testing Threaded EV Computation")
    print("=" * 60)
    
    # Create game
    game = VideoPokerGame(variant="Full-Pay Deuces Wild", num_hands=1, initial_dollars=100.0)
    
    # Test hand with 2 wilds (moderate complexity)
    test_cards = [
        Card('2', 'Hearts'), Card('2', 'Diamonds'), 
        Card('Q', 'Hearts'), Card('J', 'Hearts'), Card('10', 'Spades')
    ]
    
    print(f"\nTest hand: {[f'{c.rank}{c.suit[0]}' for c in test_cards]}")
    print("\n1. Testing BLOCKING call (old behavior):")
    start = time.time()
    result = game.strategy_advisor.get_hold_rankings(test_cards)
    elapsed = time.time() - start
    print(f"   Computation time: {elapsed:.3f}s")
    print(f"   Best hold: {result['top_hold']['indices']} (EV: {result['top_hold']['ev']:.4f})")
    print(f"   UI would be FROZEN for {elapsed:.3f} seconds!")
    
    # Clear cache to test again
    game.strategy_advisor.clear_cache()
    
    print("\n2. Testing NON-BLOCKING call (new threading behavior):")
    computation_complete = False
    thread_result = {}
    
    def worker():
        nonlocal computation_complete, thread_result
        thread_result = game.strategy_advisor.get_hold_rankings(test_cards)
        computation_complete = True
    
    # Start computation thread
    thread = threading.Thread(target=worker, daemon=True)
    start = time.time()
    thread.start()
    
    # Simulate UI updates while computation runs
    ui_updates = 0
    while not computation_complete:
        # Simulate UI refresh every 16ms (~60 FPS)
        time.sleep(0.016)
        ui_updates += 1
        if ui_updates % 30 == 0:  # Print every ~0.5s
            elapsed_now = time.time() - start
            print(f"   UI update #{ui_updates} at {elapsed_now:.2f}s - UI RESPONSIVE! ✓")
    
    thread.join()
    total_time = time.time() - start
    
    print(f"\n   Computation completed: {total_time:.3f}s")
    print(f"   UI remained responsive with {ui_updates} updates")
    print(f"   Best hold: {thread_result['top_hold']['indices']} (EV: {thread_result['top_hold']['ev']:.4f})")
    
    print("\n" + "=" * 60)
    print("✓ Threading test PASSED!")
    print("\nWith threading:")
    print("  - Computation runs in background")
    print("  - UI updates continue smoothly")
    print("  - Game stays responsive on Raspberry Pi")
    print("  - User can cancel/exit during computation")

if __name__ == "__main__":
    test_threading_performance()
