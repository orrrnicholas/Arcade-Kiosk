"""
Unit tests for session and career statistics
"""
import pytest
import os
import tempfile
import json
from datetime import datetime
from game.statistics import SessionStatistics, CareerStatistics


class TestSessionStatistics:
    """Test SessionStatistics class"""
    
    def test_initialization(self):
        """Test session initializes with correct defaults"""
        stats = SessionStatistics()
        
        assert stats.hands_played == 0
        assert stats.hands_won == 0
        assert stats.total_wagered == 0
        assert stats.total_won == 0
        assert stats.best_hand_name == ""
        assert stats.best_hand_payout == 0
        assert stats.current_streak == 0
    
    def test_record_single_win(self):
        """Test recording a single winning hand"""
        stats = SessionStatistics()
        stats.variant_name = "Jacks or Better"
        stats.starting_credits = 100
        
        stats.record_hand("Royal Flush", 5, 4000)
        
        assert stats.hands_played == 1
        assert stats.hands_won == 1
        assert stats.total_wagered == 5
        assert stats.total_won == 4000
        assert stats.best_hand_name == "Royal Flush"
        assert stats.best_hand_payout == 4000
        assert stats.current_streak == 1
    
    def test_record_single_loss(self):
        """Test recording a losing hand"""
        stats = SessionStatistics()
        
        stats.record_hand("Nothing", 1, 0)
        
        assert stats.hands_played == 1
        assert stats.hands_won == 0
        assert stats.total_wagered == 1
        assert stats.total_won == 0
        assert stats.current_streak == 0
    
    def test_win_streak_tracking(self):
        """Test tracking consecutive wins"""
        stats = SessionStatistics()
        
        # Win 3 in a row
        stats.record_hand("Pair", 1, 2)
        stats.record_hand("Two Pair", 1, 5)
        stats.record_hand("Three of a Kind", 1, 15)
        
        assert stats.current_streak == 3
        assert stats.hands_won == 3
        
        # Loss breaks streak
        stats.record_hand("Nothing", 1, 0)
        
        assert stats.current_streak == 0
        assert len(stats.win_streaks) == 1
        assert stats.win_streaks[0] == 3
    
    def test_multiple_streaks(self):
        """Test tracking multiple separate streaks"""
        stats = SessionStatistics()
        
        # Streak 1: 2 wins
        stats.record_hand("Pair", 1, 2)
        stats.record_hand("Pair", 1, 2)
        stats.record_hand("Nothing", 1, 0)  # Break
        
        # Streak 2: 4 wins
        stats.record_hand("Pair", 1, 2)
        stats.record_hand("Two Pair", 1, 5)
        stats.record_hand("Flush", 1, 50)
        stats.record_hand("Straight", 1, 40)
        stats.record_hand("Nothing", 1, 0)  # Break
        
        assert len(stats.win_streaks) == 2
        assert stats.win_streaks == [2, 4]
        assert stats.get_longest_win_streak() == 4
    
    def test_best_hand_tracking(self):
        """Test tracking the best hand in session"""
        stats = SessionStatistics()
        
        stats.record_hand("Two Pair", 1, 10)
        stats.record_hand("Straight", 1, 40)
        stats.record_hand("Flush", 1, 50)
        stats.record_hand("Royal Flush", 5, 4000)
        stats.record_hand("Straight Flush", 3, 450)
        
        assert stats.best_hand_name == "Royal Flush"
        assert stats.best_hand_payout == 4000
    
    def test_hand_breakdown(self):
        """Test tracking count of each hand type"""
        stats = SessionStatistics()
        
        stats.record_hand("Pair", 1, 2)
        stats.record_hand("Pair", 1, 2)
        stats.record_hand("Two Pair", 1, 5)
        stats.record_hand("Nothing", 1, 0)
        stats.record_hand("Nothing", 1, 0)
        stats.record_hand("Nothing", 1, 0)
        
        assert stats.hand_breaks["Pair"] == 2
        assert stats.hand_breaks["Two Pair"] == 1
        assert stats.hand_breaks["Nothing"] == 3
    
    def test_get_net_result(self):
        """Test calculating net profit/loss"""
        stats = SessionStatistics()
        
        stats.total_wagered = 100
        stats.total_won = 75
        
        assert stats.get_net_result() == -25
    
    def test_get_win_rate(self):
        """Test calculating win rate percentage"""
        stats = SessionStatistics()
        
        stats.hands_played = 50
        stats.hands_won = 15
        
        assert stats.get_win_rate() == 30.0
    
    def test_get_win_rate_zero(self):
        """Test win rate when no hands played"""
        stats = SessionStatistics()
        
        assert stats.get_win_rate() == 0.0
    
    def test_get_avg_payout(self):
        """Test calculating average payout per win"""
        stats = SessionStatistics()
        
        stats.hands_won = 5
        stats.total_won = 250
        
        assert stats.get_avg_payout() == 50.0
    
    def test_get_summary(self):
        """Test getting formatted summary"""
        stats = SessionStatistics()
        stats.variant_name = "Jacks or Better"
        stats.starting_credits = 100
        stats.num_hands = 1
        
        stats.record_hand("Royal Flush", 5, 4000)
        stats.record_hand("Two Pair", 1, 5)
        stats.record_hand("Nothing", 1, 0)
        
        summary = stats.get_summary()
        
        assert summary['variant'] == "Jacks or Better"
        assert summary['hands_played'] == 3
        assert summary['hands_won'] == 2
        assert summary['total_wagered'] == 7
        assert summary['total_won'] == 4005
        assert summary['net_result'] == 3998
        assert summary['best_hand'] == "Royal Flush (4000)"
    
    def test_duration_formatting(self):
        """Test formatting of duration"""
        stats = SessionStatistics()
        
        # Mock the duration by creating at past time
        duration_str = stats.get_duration_formatted()
        
        # Should be at least "0s" format
        assert duration_str is not None
        assert ('s' in duration_str or 'm' in duration_str or 'h' in duration_str)
    
    def test_save_and_load_json(self):
        """Test saving and loading session from JSON"""
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = os.path.join(tmpdir, "test_session.json")
            
            # Create and save session
            stats = SessionStatistics()
            stats.variant_name = "Jacks or Better"
            stats.starting_credits = 100
            stats.num_hands = 1
            
            stats.record_hand("Royal Flush", 5, 4000)
            stats.record_hand("Two Pair", 1, 5)
            
            assert stats.save_to_json(filepath)
            assert os.path.exists(filepath)
            
            # Load and verify
            loaded_stats = SessionStatistics()
            assert loaded_stats.load_from_json(filepath)
            
            assert loaded_stats.variant_name == "Jacks or Better"
            assert loaded_stats.hands_played == 2
            assert loaded_stats.total_won == 4005


class TestCareerStatistics:
    """Test CareerStatistics class"""
    
    def test_initialization(self):
        """Test career stats initializes empty"""
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = os.path.join(tmpdir, "career.json")
            career = CareerStatistics(filepath)
            
            assert career.sessions == []
    
    def test_add_single_session(self):
        """Test adding a session to career stats"""
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = os.path.join(tmpdir, "career.json")
            career = CareerStatistics(filepath)
            
            session_summary = {
                'variant': 'Jacks or Better',
                'hands_played': 50,
                'hands_won': 15,
                'total_wagered': 50,
                'total_won': 120,
                'net_result': 70,
            }
            
            assert career.add_session(session_summary)
            assert len(career.sessions) == 1
            assert career.sessions[0]['variant'] == 'Jacks or Better'
    
    def test_get_lifetime_stats_empty(self):
        """Test lifetime stats with no sessions"""
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = os.path.join(tmpdir, "career.json")
            career = CareerStatistics(filepath)
            
            stats = career.get_lifetime_stats()
            
            assert stats['total_sessions'] == 0
            assert stats['total_hands'] == 0
            assert stats['total_wagered'] == 0
    
    def test_get_lifetime_stats_aggregation(self):
        """Test aggregating stats across multiple sessions"""
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = os.path.join(tmpdir, "career.json")
            career = CareerStatistics(filepath)
            
            # Add session 1
            career.add_session({
                'variant': 'Jacks or Better',
                'hands_played': 50,
                'total_wagered': 50,
                'total_won': 120,
                'net_result': 70,
            })
            
            # Add session 2
            career.add_session({
                'variant': 'Deuces Wild',
                'hands_played': 30,
                'total_wagered': 30,
                'total_won': 50,
                'net_result': 20,
            })
            
            stats = career.get_lifetime_stats()
            
            assert stats['total_sessions'] == 2
            assert stats['total_hands'] == 80
            assert stats['total_wagered'] == 80
            assert stats['total_won'] == 170
            assert stats['net_result'] == 90
    
    def test_save_and_load_career(self):
        """Test saving and loading career statistics"""
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = os.path.join(tmpdir, "career.json")
            
            # Create and add sessions
            career1 = CareerStatistics(filepath)
            career1.add_session({
                'variant': 'Jacks or Better',
                'hands_played': 100,
                'total_wagered': 100,
                'total_won': 150,
                'net_result': 50,
            })
            
            # Load in new instance
            career2 = CareerStatistics(filepath)
            
            assert len(career2.sessions) == 1
            assert career2.sessions[0]['variant'] == 'Jacks or Better'


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
