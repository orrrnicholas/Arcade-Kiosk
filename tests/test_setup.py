"""
Quick test script to verify all modules are working.

Run this before starting the main game to check your setup.
"""

import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

def test_imports():
    """Test that all required modules can be imported"""
    print("Testing module imports...")
    
    try:
        import pygame
        print("✓ pygame installed")
    except ImportError:
        print("✗ pygame not found - run: pip install pygame")
        return False
    
    try:
        import numpy
        print("✓ numpy installed")
    except ImportError:
        print("✗ numpy not found - run: pip install numpy")
        return False
    
    return True

def test_game_modules():
    """Test that game modules load correctly"""
    print("\nTesting game modules...")
    
    try:
        import config
        print("✓ config module")
        
        from game.deck import Card, Deck
        print("✓ deck module")
        
        from game.hand import HandEvaluator, DeucesWildEvaluator
        print("✓ hand evaluation module")
        
        from game.paytables import get_paytable
        print("✓ paytable module")
        
        from game.poker_game import VideoPokerGame
        print("✓ poker game module")
        
        from hardware.input_manager import InputManager
        print("✓ input manager module")
        
        from display.renderer import Renderer
        print("✓ renderer module")
        
        from audio.sound_manager import SoundManager
        print("✓ sound manager module")
        
        return True
    except Exception as e:
        print(f"✗ Error loading modules: {e}")
        return False

def test_basic_game():
    """Test basic game functionality"""
    print("\nTesting basic game functionality...")
    
    try:
        from game.deck import Deck
        from game.poker_game import VideoPokerGame
        from game.hand import HandEvaluator
        
        # Test deck
        deck = Deck()
        deck.shuffle()
        cards = deck.deal(5)
        print(f"✓ Dealt 5 cards: {[str(c) for c in cards]}")
        
        # Test hand evaluation
        hand_name, details = HandEvaluator.evaluate(cards, variant="Jacks or Better")
        print(f"✓ Hand evaluated: {hand_name}")
        
        # Test game creation
        game = VideoPokerGame(variant="Deuces Wild", num_hands=1, initial_dollars=25.0)
        print(f"✓ Game created: {game.variant}, {game.credits} credits")
        
        # Test betting
        if game.place_bet(5):
            print(f"✓ Placed bet: {game.current_bet} credits")
        
        # Test dealing
        if game.deal_initial():
            print(f"✓ Dealt initial hand")
        
        return True
    except Exception as e:
        print(f"✗ Error testing game: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run all tests"""
    print("=" * 60)
    print("Video Poker Arcade Kiosk - System Test")
    print("=" * 60)
    
    all_passed = True
    
    if not test_imports():
        all_passed = False
        print("\n⚠ Please install missing packages and try again")
    
    if all_passed and not test_game_modules():
        all_passed = False
    
    if all_passed and not test_basic_game():
        all_passed = False
    
    print("\n" + "=" * 60)
    if all_passed:
        print("✓ ALL TESTS PASSED!")
        print("\nYou're ready to run the game:")
        print("  python main.py")
    else:
        print("✗ SOME TESTS FAILED")
        print("\nPlease fix the errors above before running the game.")
    print("=" * 60)

if __name__ == "__main__":
    main()
