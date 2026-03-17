"""
Session and career statistics tracking for video poker
Tracks hands played, wins, payouts, and detailed hand history
"""
from typing import Dict, List, Tuple, Optional
from datetime import datetime
import json
import os


class SessionStatistics:
    """Track statistics for a single playing session"""
    
    def __init__(self):
        """Initialize session statistics"""
        self.variant_name = ""
        self.num_hands = 1
        self.starting_credits = 0
        self.ending_credits = 0
        self.denomination = 0.25  # Default denomination in dollars
        
        # Core statistics
        self.hands_played = 0
        self.hands_won = 0
        self.total_wagered = 0
        self.total_won = 0
        
        # Hand tracking
        self.hand_history: List[Tuple[str, int, int]] = []  # (hand_name, bet, payout)
        self.hand_breaks: Dict[str, int] = {}  # Count of each hand type
        self.big_wins: Dict[str, int] = {}  # Count of hands that paid 250+ credits by hand type
        
        # Streak tracking
        self.win_streaks: List[int] = []  # List of streak lengths
        self.current_streak = 0
        self.best_hand_name = ""
        self.best_hand_payout = 0
        
        # Timing
        self.session_start = datetime.now()
        self.session_end: Optional[datetime] = None
    
    def record_hand(self, hand_name: str, bet: int, payout: int):
        """
        Record outcome of one hand
        
        Args:
            hand_name: Name of poker hand dealt (e.g., "Royal Flush", "Nothing")
            bet: Amount wagered (in coins)
            payout: Amount won (in coins, 0 for loss)
        """
        self.hands_played += 1
        self.total_wagered += bet
        self.total_won += payout
        
        # Track hand breakdown
        if hand_name not in self.hand_breaks:
            self.hand_breaks[hand_name] = 0
        self.hand_breaks[hand_name] += 1
        
        # Track big wins (250+ credits)
        if payout >= 250:
            if hand_name not in self.big_wins:
                self.big_wins[hand_name] = 0
            self.big_wins[hand_name] += 1
        
        # Record in history
        self.hand_history.append((hand_name, bet, payout))
        
        # Track streaks
        if payout > 0:
            self.hands_won += 1
            self.current_streak += 1
            
            # Track best hand
            if payout > self.best_hand_payout:
                self.best_hand_payout = payout
                self.best_hand_name = hand_name
        else:
            # End streak if exists
            if self.current_streak > 0:
                self.win_streaks.append(self.current_streak)
            self.current_streak = 0
    
    def end_session(self):
        """Mark session as ended"""
        self.session_end = datetime.now()
        
        # Capture final streak
        if self.current_streak > 0:
            self.win_streaks.append(self.current_streak)
    
    def get_net_result(self) -> int:
        """Return net profit/loss for session"""
        return self.total_won - self.total_wagered
    
    def get_win_rate(self) -> float:
        """Return percentage of hands won"""
        if self.hands_played == 0:
            return 0.0
        return (self.hands_won / self.hands_played) * 100
    
    def get_avg_payout(self) -> float:
        """Return average payout when winning"""
        if self.hands_won == 0:
            return 0.0
        return self.total_won / self.hands_won
    
    def get_longest_win_streak(self) -> int:
        """Return longest streak of consecutive wins"""
        if not self.win_streaks:
            return 0
        return max(self.win_streaks)
    
    def get_big_wins(self) -> Dict[str, int]:
        """Return count of big wins (250+ credits) by hand type"""
        return dict(sorted(self.big_wins.items(), key=lambda x: x[1], reverse=True))
    
    def get_duration_seconds(self) -> float:
        """Return session duration in seconds"""
        end_time = self.session_end or datetime.now()
        elapsed = end_time - self.session_start
        return elapsed.total_seconds()
    
    def get_duration_formatted(self) -> str:
        """Return formatted session duration (e.g., '1h 23m 45s')"""
        total_seconds = self.get_duration_seconds()
        hours = int(total_seconds // 3600)
        minutes = int((total_seconds % 3600) // 60)
        seconds = int(total_seconds % 60)
        
        if hours > 0:
            return f"{hours}h {minutes}m {seconds}s"
        elif minutes > 0:
            return f"{minutes}m {seconds}s"
        else:
            return f"{seconds}s"
    
    def get_summary(self) -> Dict:
        """
        Return formatted summary dictionary for display
        
        Returns:
            Dict with key stats for UI display
        """
        return {
            'variant': self.variant_name,
            'num_hands': self.num_hands,
            'hands_played': self.hands_played,
            'hands_won': self.hands_won,
            'win_rate': f"{self.get_win_rate():.1f}%",
            'total_wagered': self.total_wagered,
            'total_won': self.total_won,
            'net_result': self.get_net_result(),
            'denomination': self.denomination,
            'best_hand': f"{self.best_hand_name} ({self.best_hand_payout})" if self.best_hand_name else "None",
            'longest_streak': self.get_longest_win_streak(),
            'duration': self.get_duration_formatted(),
            'avg_payout': f"{self.get_avg_payout():.1f}" if self.hands_won > 0 else "N/A",
            'big_wins': self.big_wins,
        }
    
    def get_detailed_summary(self) -> Dict:
        """
        Return detailed summary with all statistics
        
        Returns:
            Dict with comprehensive stats including hand breakdown
        """
        summary = self.get_summary()
        
        # Add hand breakdown (sorted by frequency)
        hand_breakdown = {
            hand: count 
            for hand, count in sorted(
                self.hand_breaks.items(),
                key=lambda x: x[1],
                reverse=True
            )
        }
        summary['hand_breakdown'] = hand_breakdown
        
        # Add big wins (250+ credits)
        summary['big_wins'] = self.get_big_wins()
        
        # Add streak info
        summary['streaks'] = {
            'current': self.current_streak,
            'longest': self.get_longest_win_streak(),
            'total_streaks': len(self.win_streaks),
        }
        
        return summary
    
    def save_to_json(self, filepath: str) -> bool:
        """
        Persist session to JSON file
        
        Args:
            filepath: Path to save JSON file
            
        Returns:
            True if successful, False otherwise
        """
        try:
            self.end_session()
            
            data = {
                'timestamp': self.session_start.isoformat(),
                'session_end': self.session_end.isoformat() if self.session_end else None,
                'variant': self.variant_name,
                'num_hands': self.num_hands,
                'denomination': self.denomination,
                'starting_credits': self.starting_credits,
                'ending_credits': self.ending_credits,
                'hands_played': self.hands_played,
                'hands_won': self.hands_won,
                'total_wagered': self.total_wagered,
                'total_won': self.total_won,
                'net_result': self.get_net_result(),
                'win_rate': self.get_win_rate(),
                'best_hand': self.best_hand_name,
                'best_payout': self.best_hand_payout,
                'longest_streak': self.get_longest_win_streak(),
                'big_wins': self.big_wins,
                'duration_seconds': self.get_duration_seconds(),
            }
            
            # Create directory if needed
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            
            # Write file
            with open(filepath, 'w') as f:
                json.dump(data, f, indent=2)
            
            return True
        except Exception as e:
            print(f"Error saving session statistics: {e}")
            return False
    
    def load_from_json(self, filepath: str) -> bool:
        """
        Load session from JSON file
        
        Args:
            filepath: Path to JSON file
            
        Returns:
            True if successful, False otherwise
        """
        try:
            with open(filepath, 'r') as f:
                data = json.load(f)
            
            self.variant_name = data.get('variant', '')
            self.num_hands = data.get('num_hands', 1)
            self.denomination = data.get('denomination', 0.25)
            self.hands_played = data.get('hands_played', 0)
            self.hands_won = data.get('hands_won', 0)
            self.total_wagered = data.get('total_wagered', 0)
            self.total_won = data.get('total_won', 0)
            self.best_hand_name = data.get('best_hand', '')
            self.best_hand_payout = data.get('best_payout', 0)
            self.big_wins = data.get('big_wins', {})
            
            return True
        except Exception as e:
            print(f"Error loading session statistics: {e}")
            return False


class CareerStatistics:
    """Track lifetime statistics across multiple sessions"""
    
    def __init__(self, filepath: str = "./tickets/career_stats.json"):
        """
        Initialize career statistics
        
        Args:
            filepath: Path to career stats file
        """
        self.filepath = filepath
        self.sessions: List[Dict] = []
        self.load_from_file()
    
    def add_session(self, session_summary: Dict) -> bool:
        """
        Add completed session to career stats
        
        Args:
            session_summary: Session summary dict from SessionStatistics.get_summary()
            
        Returns:
            True if successful
        """
        try:
            session_data = {
                'timestamp': datetime.now().isoformat(),
                **session_summary
            }
            self.sessions.append(session_data)
            return self.save_to_file()
        except Exception as e:
            print(f"Error adding session to career stats: {e}")
            return False
    
    def get_lifetime_stats(self) -> Dict:
        """
        Calculate lifetime statistics across all sessions (in dollars)
        
        Returns:
            Dict with aggregate statistics in dollar amounts
        """
        if not self.sessions:
            return {
                'total_sessions': 0,
                'total_hands': 0,
                'total_wagered_dollars': 0.0,
                'total_won_dollars': 0.0,
                'net_result_dollars': 0.0,
                'lifetime_roi': 0.0,
                'best_session_dollars': 0.0,
                'worst_session_dollars': 0.0,
            }
        
        total_hands = sum(s.get('hands_played', 0) for s in self.sessions)
        
        # Convert credits to dollars using each session's denomination
        total_wagered_dollars = sum(
            s.get('total_wagered', s.get('total_bet', 0)) * s.get('denomination', 0.25) 
            for s in self.sessions
        )
        total_won_dollars = sum(
            s.get('total_won', 0) * s.get('denomination', 0.25) 
            for s in self.sessions
        )
        net_result_dollars = total_won_dollars - total_wagered_dollars
        
        # Convert session results to dollars (handle both poker 'net_result' and slots 'net')
        session_results_dollars = [
            (s.get('net_result', s.get('net', 0))) * s.get('denomination', 0.25) 
            for s in self.sessions
        ]
        best_session_dollars = max(session_results_dollars) if session_results_dollars else 0.0
        worst_session_dollars = min(session_results_dollars) if session_results_dollars else 0.0
        
        lifetime_roi = (net_result_dollars / total_wagered_dollars * 100) if total_wagered_dollars > 0 else 0.0
        
        return {
            'total_sessions': len(self.sessions),
            'total_hands': total_hands,
            'total_wagered_dollars': total_wagered_dollars,
            'total_won_dollars': total_won_dollars,
            'net_result_dollars': net_result_dollars,
            'lifetime_roi': lifetime_roi,
            'best_session_dollars': best_session_dollars,
            'worst_session_dollars': worst_session_dollars,
        }
    
    def get_lifetime_big_wins(self) -> Dict[str, int]:
        """
        Get aggregate big wins (250+ credits) across all sessions
        
        Returns:
            Dict mapping hand name to count of big wins
        """
        big_wins_aggregate: Dict[str, int] = {}
        
        for session in self.sessions:
            # Get big_wins from session (may be in summary or as separate key)
            session_big_wins = session.get('big_wins', {})
            
            for hand_name, count in session_big_wins.items():
                if hand_name not in big_wins_aggregate:
                    big_wins_aggregate[hand_name] = 0
                big_wins_aggregate[hand_name] += count
        
        # Sort by count descending
        return dict(sorted(big_wins_aggregate.items(), key=lambda x: x[1], reverse=True))
    
    def get_stats_by_variant(self) -> Dict[str, Dict]:
        """
        Get statistics broken down by game variant (in dollars)
        
        Returns:
            Dict mapping variant name to stats dict for that variant
        """
        variant_stats: Dict[str, Dict] = {}
        
        for session in self.sessions:
            variant = session.get('variant', 'Unknown')
            denomination = session.get('denomination', 0.25)
            
            if variant not in variant_stats:
                variant_stats[variant] = {
                    'sessions': 0,
                    'hands_played': 0,
                    'total_wagered_dollars': 0.0,
                    'total_won_dollars': 0.0,
                    'net_result_dollars': 0.0,
                    'big_wins': {},
                    # Slots-specific stats
                    'largest_win_dollars': 0.0,
                    'wins_above_25': 0,
                    'wins_above_10': 0,
                    'wins_above_5': 0,
                }
            
            stats = variant_stats[variant]
            stats['sessions'] += 1
            stats['hands_played'] += session.get('hands_played', 0)
            
            # Convert credits to dollars (handle both poker and slots field names)
            total_wagered = session.get('total_wagered', session.get('total_bet', 0))
            total_won = session.get('total_won', 0)
            net_result = session.get('net_result', session.get('net', 0))
            
            stats['total_wagered_dollars'] += total_wagered * denomination
            stats['total_won_dollars'] += total_won * denomination
            stats['net_result_dollars'] += net_result * denomination
            
            # Aggregate big wins for this variant (poker only)
            session_big_wins = session.get('big_wins', {})
            for hand_name, count in session_big_wins.items():
                if hand_name not in stats['big_wins']:
                    stats['big_wins'][hand_name] = 0
                stats['big_wins'][hand_name] += count
            
            # Aggregate slots-specific stats
            session_largest_win = session.get('largest_win_dollars', 0.0)
            if session_largest_win > stats['largest_win_dollars']:
                stats['largest_win_dollars'] = session_largest_win
            
            stats['wins_above_25'] += session.get('wins_above_25', 0)
            stats['wins_above_10'] += session.get('wins_above_10', 0)
            stats['wins_above_5'] += session.get('wins_above_5', 0)
        
        # Calculate ROI for each variant
        for variant, stats in variant_stats.items():
            if stats['total_wagered_dollars'] > 0:
                stats['roi'] = (stats['net_result_dollars'] / stats['total_wagered_dollars'] * 100)
            else:
                stats['roi'] = 0.0
            
            # Sort big wins by count
            stats['big_wins'] = dict(sorted(stats['big_wins'].items(), key=lambda x: x[1], reverse=True))
        
        # Return sorted by sessions played (most popular first)
        return dict(sorted(variant_stats.items(), key=lambda x: x[1]['sessions'], reverse=True))
    
    def save_to_file(self) -> bool:
        """Save career stats to file"""
        try:
            os.makedirs(os.path.dirname(self.filepath), exist_ok=True)
            with open(self.filepath, 'w') as f:
                json.dump(self.sessions, f, indent=2)
            return True
        except Exception as e:
            print(f"Error saving career statistics: {e}")
            return False
    
    def load_from_file(self) -> bool:
        """Load career stats from file"""
        try:
            if os.path.exists(self.filepath):
                with open(self.filepath, 'r') as f:
                    self.sessions = json.load(f)
            return True
        except Exception as e:
            print(f"Error loading career statistics: {e}")
            return False
