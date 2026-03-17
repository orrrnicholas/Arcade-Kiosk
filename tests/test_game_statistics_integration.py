"""
Integration tests for video poker game with statistics
Tests that statistics tracking works correctly during gameplay
"""
import pytest
import tempfile
import os
from game.poker_game import VideoPokerGame, GameState
from game.statistics import SessionStatistics


class TestGameStatisticsIntegration:
    """Test VideoPokerGame integration with statistics system"""
    
    def test_game_initializes_with_statistics(self):
        """Test that game creates statistics tracker on init"""
        game = VideoPokerGame(
            variant="Jacks or Better",
            num_hands=1,
            initial_dollars=25.0
        )
        
        assert game.session_stats is not None
        assert isinstance(game.session_stats, SessionStatistics)
        assert game.session_stats.variant_name == "Jacks or Better"
        assert game.session_stats.starting_credits == 100
        assert game.session_stats.num_hands == 1
    
    def test_statistics_match_game_variant(self):
        """Test that statistics variant matches game variant"""
        for variant in ["Jacks or Better", "Deuces Wild", "Double Bonus"]:
            game = VideoPokerGame(variant=variant, num_hands=3)
            assert game.session_stats.variant_name == variant
    
    def test_get_session_stats_returns_dict(self):
        """Test that get_session_stats returns formatted dict"""
        game = VideoPokerGame(variant="Jacks or Better", num_hands=1)
        
        summary = game.get_session_stats()
        
        assert isinstance(summary, dict)
        assert 'hands_played' in summary
        assert 'variant' in summary
        assert 'win_rate' in summary
    
    def test_save_session_stats_creates_file(self):
        """Test that session stats can be saved to file"""
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = os.path.join(tmpdir, "session.json")
            game = VideoPokerGame(variant="Jacks or Better")
            
            assert game.save_session_stats(filepath)
            assert os.path.exists(filepath)
    
    def test_multihand_game_tracks_all_hands(self):
        """Test that all hands in multihand game are tracked"""
        game = VideoPokerGame(
            variant="Jacks or Better",
            num_hands=5,
            initial_credits=100
        )
        
        # Verify initial state
        assert game.session_stats.hands_played == 0
        
        # Manually set up a hand for testing
        # (In real gameplay, deal() and evaluate() would be called)
        game.session_stats.record_hand("Pair", 1, 2)
        game.session_stats.record_hand("Pair", 1, 2)
        game.session_stats.record_hand("Two Pair", 1, 5)
        game.session_stats.record_hand("Three of a Kind", 1, 15)
        game.session_stats.record_hand("Nothing", 1, 0)
        
        assert game.session_stats.hands_played == 5
        assert game.session_stats.hands_won == 4
        assert game.session_stats.total_wagered == 5
        assert game.session_stats.total_won == 24
        
        summary = game.get_session_stats()
        assert summary['hands_played'] == 5


class TestStatisticsPersistence:
    """Test saving and loading game statistics"""
    
    def test_session_stats_persist_across_games(self):
        """Test that we can save and load session stats"""
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = os.path.join(tmpdir, "session.json")
            
            # Game 1: Play some hands
            game1 = VideoPokerGame(variant="Jacks or Better", initial_dollars=25.0)
            game1.session_stats.record_hand("Royal Flush", 5, 4000)
            game1.session_stats.record_hand("Two Pair", 1, 10)
            game1.save_session_stats(filepath)
            
            # Game 2: Load those stats
            game2 = VideoPokerGame(variant="Jacks or Better")
            game2.session_stats.load_from_json(filepath)
            
            assert game2.session_stats.hands_played == 2
            assert game2.session_stats.total_won == 4010


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
