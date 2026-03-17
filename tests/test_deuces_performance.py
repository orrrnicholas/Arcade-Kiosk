"""
Quick test to verify Deuces Wild EV computation performance improvements
"""
import time
import sys
sys.path.insert(0, '.')

from game.deck import Card, Deck
from game.strategy_advisor import StrategyAdvisor
from game.poker_game import VideoPokerGame

def test_deuces_wild_performance():
    """Test the performance of Deuces Wild EV computation"""
    print("Testing Deuces Wild EV Computation Performance")
    print("=" * 60)
    
    # Create a Deuces Wild game
    game = VideoPokerGame(variant="Full-Pay Deuces Wild", num_hands=1, initial_dollars=100.0)
    
    # Create test hands with different wild card counts
    test_cases = [
        {
            'name': '0 wilds - Natural hand',
            'cards': [
                Card('A', 'Hearts'), Card('K', 'Hearts'), 
                Card('Q', 'Hearts'), Card('J', 'Hearts'), Card('10', 'Spades')
            ]
        },
        {
            'name': '1 wild - Common case',
            'cards': [
                Card('2', 'Hearts'), Card('K', 'Hearts'), 
                Card('Q', 'Hearts'), Card('J', 'Hearts'), Card('10', 'Spades')
            ]
        },
        {
            'name': '2 wilds - Moderate complexity',
            'cards': [
                Card('2', 'Hearts'), Card('2', 'Diamonds'), 
                Card('Q', 'Hearts'), Card('J', 'Hearts'), Card('10', 'Spades')
            ]
        },
        {
            'name': '3 wilds - High complexity',
            'cards': [
                Card('2', 'Hearts'), Card('2', 'Diamonds'), Card('2', 'Clubs'),
                Card('A', 'Hearts'), Card('K', 'Spades')
            ]
        }
    ]
    
    for test_case in test_cases:
        print(f"\nTest: {test_case['name']}")
        print(f"Cards: {[f'{c.rank}{c.suit[0]}' for c in test_case['cards']]}")
        
        # Time the get_hold_rankings call
        start_time = time.time()
        rankings = game.strategy_advisor.get_hold_rankings(test_case['cards'])
        end_time = time.time()
        
        elapsed = end_time - start_time
        print(f"Time: {elapsed:.3f} seconds")
        
        # Show top recommendation
        top_hold = rankings['top_hold']
        if top_hold:
            print(f"Best hold: {top_hold['indices']} (EV: {top_hold['ev']:.4f})")
            print(f"Reason: {top_hold['reason']}")
        
        # Test cache - second call should be instant
        start_time = time.time()
        rankings2 = game.strategy_advisor.get_hold_rankings(test_case['cards'])
        end_time = time.time()
        cached_time = end_time - start_time
        print(f"Cached time: {cached_time:.6f} seconds (speedup: {elapsed/cached_time:.1f}x)")
    
    # Show cache stats
    print("\n" + "=" * 60)
    print("Cache Statistics:")
    cache_stats = game.strategy_advisor.get_cache_stats()
    for key, value in cache_stats.items():
        print(f"  {key}: {value}")
    
    print("\n✓ Performance test completed!")
    print("\nExpected results:")
    print("  - 0-1 wilds: < 1 second")
    print("  - 2 wilds: 1-3 seconds")
    print("  - 3 wilds: 2-5 seconds")
    print("  - Cached lookups: < 0.001 seconds")

if __name__ == "__main__":
    test_deuces_wild_performance()
