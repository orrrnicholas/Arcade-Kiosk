"""Black Stallion - 5-reel video slot with Hinge Wilds feature."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple, Set
import random

from game.poker_game import GameState
from game.slot_machine import SlotSessionStats, _SlotPayTableInfo


class BlackStallionSlot:
    """
    Black Stallion 5-reel video slot machine with Hinge Wilds feature.
    
        Features:
        - 5 reels x 3 rows
        - 1 cent denomination only
        - Max bet: 400 credits ($4.00)
        - Hinge Wilds: STALLION adjacent to a hinge transforms the opposite symbol.
            The transformed symbol becomes STALLION, except WILD stays WILD.
        - Symbols: Bars, fruits, RED7/BLUE7/BLACK7, STALLION, and WILD multiplier symbol
    """
    
    GAME_TYPE = "SLOTS"
    
    # Symbol definitions
    SYMBOLS = ["BAR", "2BAR", "3BAR", "CHERRY", "LEMON", "ORANGE", "PLUM", "RED7", "BLUE7", "BLACK7", "WILD", "STALLION"]
    BAR_SYMBOLS = {"BAR", "2BAR", "3BAR"}
    SEVEN_SYMBOLS = {"RED7", "BLUE7", "BLACK7"}
    
    # Paylines (line_number: [(reel, row), ...])
    # Row 0 = top, 1 = middle, 2 = bottom
    # 40 total paylines
    PAYLINES = {
        1: [(0, 1), (1, 1), (2, 1), (3, 1), (4, 1)],
        2: [(0, 0), (1, 0), (2, 0), (3, 0), (4, 0)],
        3: [(0, 2), (1, 2), (2, 2), (3, 2), (4, 2)],
        4: [(0, 0), (1, 1), (2, 2), (3, 1), (4, 0)],
        5: [(0, 2), (1, 1), (2, 0), (3, 1), (4, 2)],
        6: [(0, 0), (1, 1), (2, 1), (3, 1), (4, 0)],
        7: [(0, 2), (1, 1), (2, 1), (3, 1), (4, 2)],
        8: [(0, 0), (1, 0), (2, 1), (3, 2), (4, 2)],
        9: [(0, 2), (1, 2), (2, 1), (3, 0), (4, 0)],
        10: [(0, 0), (1, 1), (2, 0), (3, 1), (4, 2)],
        11: [(0, 2), (1, 1), (2, 2), (3, 1), (4, 0)],
        12: [(0, 1), (1, 0), (2, 1), (3, 2), (4, 1)],
        13: [(0, 1), (1, 2), (2, 1), (3, 0), (4, 1)],
        14: [(0, 0), (1, 1), (2, 0), (3, 0), (4, 0)],
        15: [(0, 2), (1, 1), (2, 2), (3, 2), (4, 2)],
        16: [(0, 0), (1, 1), (2, 2), (3, 2), (4, 1)],
        17: [(0, 2), (1, 1), (2, 0), (3, 0), (4, 1)],
        18: [(0, 1), (1, 2), (2, 2), (3, 2), (4, 1)],
        19: [(0, 1), (1, 0), (2, 0), (3, 0), (4, 1)],
        20: [(0, 1), (1, 0), (2, 1), (3, 0), (4, 1)],
        21: [(0, 1), (1, 2), (2, 1), (3, 2), (4, 1)],
        22: [(0, 0), (1, 0), (2, 1), (3, 0), (4, 0)],
        23: [(0, 2), (1, 2), (2, 1), (3, 2), (4, 2)],
        24: [(0, 0), (1, 2), (2, 0), (3, 2), (4, 0)],
        25: [(0, 2), (1, 0), (2, 2), (3, 0), (4, 2)],
        26: [(0, 1), (1, 0), (2, 2), (3, 0), (4, 1)],
        27: [(0, 1), (1, 2), (2, 0), (3, 2), (4, 1)],
        28: [(0, 0), (1, 1), (2, 1), (3, 1), (4, 2)],
        29: [(0, 2), (1, 1), (2, 1), (3, 1), (4, 0)],
        30: [(0, 0), (1, 1), (2, 2), (3, 1), (4, 1)],
        31: [(0, 2), (1, 1), (2, 0), (3, 1), (4, 1)],
        32: [(0, 0), (1, 0), (2, 0), (3, 1), (4, 2)],
        33: [(0, 2), (1, 2), (2, 2), (3, 1), (4, 0)],
        34: [(0, 1), (1, 1), (2, 0), (3, 1), (4, 2)],
        35: [(0, 1), (1, 1), (2, 2), (3, 1), (4, 0)],
        36: [(0, 0), (1, 2), (2, 2), (3, 2), (4, 0)],
        37: [(0, 2), (1, 0), (2, 0), (3, 0), (4, 2)],
        38: [(0, 0), (1, 2), (2, 1), (3, 0), (4, 2)],
        39: [(0, 2), (1, 0), (2, 1), (3, 2), (4, 0)],
        40: [(0, 1), (1, 0), (2, 2), (3, 1), (4, 2)],
    }
    
    # Reel stop cadence (sec) - reels stop left to right
    REEL_STOP_OFFSETS = (1.2, 1.8, 2.4, 3.0, 3.6)

    # RTP tuning scalar applied to all line pays.
    # Keeps symbol/wild logic intact while calibrating return percentage.
    LINE_PAYOUT_SCALE = 0.227
    
    def __init__(self, initial_dollars: float, denomination: float = 0.01):
        """
        Initialize Black Stallion slot machine.
        
        Args:
            initial_dollars: Starting dollar amount
            denomination: Coin denomination (fixed at 0.01 for Black Stallion)
        """
        self.game_type = self.GAME_TYPE
        self.variant = "Black Stallion"
        self.num_hands = 1
        self.playable_hands = 1
        self.ultimate_x_enabled = False
        
        # Force 1 cent denomination for Black Stallion
        self.denomination = 0.01
        self.credits = int(initial_dollars / self.denomination)
        self.current_bet = 0  # In credits (1-400)
        self.state = GameState.IDLE
        
        # Reel strips - weighted distribution for RTP
        # More common symbols appear more frequently
        self.reel_sets: List[List[str]] = [
            # Reel 1 (no multiplier wild on outer reels)
            [
                "CHERRY", "BAR", "LEMON", "BAR", "ORANGE", "2BAR", "PLUM",
                "BAR", "CHERRY", "3BAR", "LEMON", "BAR", "ORANGE", "BAR",
                "PLUM", "2BAR", "CHERRY", "BAR", "RED7", "LEMON", "BAR",
                "STALLION", "ORANGE", "BAR", "PLUM", "BAR", "CHERRY", "2BAR",
                "LEMON", "BAR", "STALLION",
            ],
            # Reel 2
            [
                "LEMON", "BAR", "CHERRY", "2BAR", "ORANGE", "BAR", "PLUM",
                "BAR", "CHERRY", "BAR", "LEMON", "3BAR", "ORANGE", "BAR",
                "CHERRY", "BAR", "PLUM", "2BAR", "LEMON", "BAR", "BLACK7",
                "ORANGE", "BAR", "WILD", "PLUM", "BAR", "CHERRY", "BAR",
                "LEMON", "BAR", "STALLION",
            ],
            # Reel 3 (center - slightly higher wild chance)
            [
                "ORANGE", "BAR", "CHERRY", "BAR", "PLUM", "2BAR", "LEMON",
                "BAR", "CHERRY", "BAR", "ORANGE", "BAR", "PLUM", "3BAR",
                "CHERRY", "BAR", "LEMON", "BAR", "ORANGE", "2BAR", "PLUM",
                "BAR", "WILD", "CHERRY", "BAR", "BLUE7", "LEMON", "BAR",
                "WILD", "ORANGE", "STALLION",
            ],
            # Reel 4
            [
                "PLUM", "BAR", "CHERRY", "BAR", "LEMON", "2BAR", "ORANGE",
                "BAR", "PLUM", "BAR", "CHERRY", "3BAR", "LEMON", "BAR",
                "ORANGE", "BAR", "CHERRY", "BAR", "PLUM", "2BAR", "LEMON",
                "BAR", "BLACK7", "ORANGE", "BAR", "WILD", "PLUM", "BAR",
                "CHERRY", "BAR", "STALLION",
            ],
            # Reel 5 (no multiplier wild on outer reels)
            [
                "CHERRY", "BAR", "PLUM", "2BAR", "LEMON", "BAR", "ORANGE",
                "BAR", "CHERRY", "BAR", "PLUM", "BAR", "LEMON", "3BAR",
                "ORANGE", "BAR", "CHERRY", "2BAR", "PLUM", "BAR", "LEMON",
                "BAR", "ORANGE", "BAR", "RED7", "CHERRY", "BAR", "STALLION",
                "PLUM", "BAR", "STALLION",
            ],
        ]
        
        # Current reel positions (indices into reel_sets)
        self.reel_positions: List[int] = [0, 0, 0, 0, 0]
        
        # Current visible symbols (5 reels x 3 rows)
        # reels[reel_index] = [top, middle, bottom]
        self.reels: List[List[str]] = [
            ["BAR", "BAR", "BAR"],
            ["BAR", "BAR", "BAR"],
            ["BAR", "BAR", "BAR"],
            ["BAR", "BAR", "BAR"],
            ["BAR", "BAR", "BAR"],
        ]
        
        # Spin animation state
        self._spinning = False
        self._spin_elapsed = 0.0
        self._spin_duration = 4.0
        self._shuffle_tick = 0.0
        self._reels_stopped: List[bool] = [False, False, False, False, False]
        self._final_spin_symbols: List[List[str]] = [
            ["BAR", "BAR", "BAR"],
            ["BAR", "BAR", "BAR"],
            ["BAR", "BAR", "BAR"],
            ["BAR", "BAR", "BAR"],
            ["BAR", "BAR", "BAR"],
        ]
        
        # Hinge Wilds feature state
        self.active_hinges: Set[Tuple[int, int]] = set()  # (between_reel_index, row)
        # between_reel_index: 0 = between reels 0-1, 1 = between reels 1-2, etc.
        self.hinge_wilds_triggered: List[Tuple[int, int, int, str]] = []  # (from_reel, row, to_reel, symbol)
        
        # Hinge wild animation state
        self._hinge_animation_active = False
        self._hinge_animation_elapsed = 0.0
        self._hinge_animation_duration = 0.8  # Total animation time in seconds
        self._hinge_animation_progress = 0.0  # 0.0 to 1.0
        
        # Win state
        self.win_name: str = ""
        self.last_spin_win: int = 0
        self.winning_lines: List[int] = []  # Line numbers that won
        
        # Paytable (payouts per credit bet, for matching symbols)
        # Format: (symbol, count) -> payout_multiplier
        self.payout_table: Dict[Tuple[str, int], int] = {
            # Seven pays
            ("MIXED_7", 5): 200,
            ("MIXED_7", 4): 40,
            ("RED7", 4): 100,
            ("BLACK7", 4): 75,
            ("BLUE7", 4): 60,
            ("RED7", 3): 30,
            ("BLACK7", 3): 30,
            ("BLUE7", 3): 20,

            # High pays (line pays before multiplier wild boosts)
            ("STALLION", 5): 150,
            ("WILD", 5): 100,
            ("STALLION", 4): 40,
            ("WILD", 4): 30,
            ("STALLION", 3): 10,
            ("WILD", 3): 5,

            # Bars (any combination of BAR/2BAR/3BAR)
            ("MIXED_BAR", 5): 50,
            ("MIXED_BAR", 4): 15,
            ("MIXED_BAR", 3): 10,

            # Fruit pays
            ("ORANGE", 5): 40,
            ("PLUM", 5): 25,
            ("CHERRY", 3): 10,
            ("LEMON", 3): 2,
            ("ORANGE", 3): 2,
            ("PLUM", 3): 2,
        }
        
        # Max bet: 40 lines × 10x multiplier per line = 400 credits ($4.00)
        self.paytable_info = _SlotPayTableInfo(max_bet=400)
        
        # Bet structure: lines active (1-40) × bet multiplier (1-10)
        self.lines_bet = 1  # Number of lines active (1-40)
        self.bet_multiplier = 1  # Bet multiplier per line (1-10)
        
        # Session stats
        self.session_stats = SlotSessionStats()
        
        # Count-up animation
        self._counting_remaining = 0
        self._countup_fraction = 0.0
        self._countup_rate = 50.0
    
    @property
    def paytable(self):
        return self.paytable_info
    
    def set_strategy_advisor_enabled(self, _enabled: bool) -> None:
        """No-op compatibility method."""
    
    def set_strategy_advisor_warn_mode(self, _warn_mode: bool) -> None:
        """No-op compatibility method."""
    
    def is_animating(self) -> bool:
        """Check if any animation is playing."""
        return self._spinning or self._hinge_animation_active or self.state == GameState.COUNTING_UP
    
    def skip_animations(self) -> None:
        """Skip current animations."""
        if self._spinning:
            self._spin_elapsed = self._spin_duration
            self._resolve_spin()
            return
        
        if self._hinge_animation_active:
            self._hinge_animation_elapsed = self._hinge_animation_duration
            self._complete_hinge_animation()
            return
        
        if self.state == GameState.COUNTING_UP and self._counting_remaining > 0:
            self.credits += self._counting_remaining
            self._counting_remaining = 0
            self.state = GameState.SHOWING_RESULTS
    
    def can_bet(self, bet_amount: int) -> bool:
        """Check if player can afford this bet."""
        return bet_amount > 0 and self.credits >= bet_amount
    
    def get_bet_cost_per_hand(self) -> int:
        """Get cost per hand (for slots, this is the total bet)."""
        return self.current_bet
    
    def get_total_bet_cost(self) -> int:
        """Get total bet cost."""
        return self.current_bet
    
    def bet_one(self) -> bool:
        """Increase bet by one credit (cycles through lines first, then multiplier)."""
        if self.state not in (GameState.IDLE, GameState.BETTING):
            return False
        
        # Cycle through betting: increment lines until 40, then increase multiplier
        if self.lines_bet < 40:
            self.lines_bet += 1
        elif self.bet_multiplier < 10:
            self.bet_multiplier += 1
            self.lines_bet = 1
        else:
            # Reset to minimum bet
            self.lines_bet = 1
            self.bet_multiplier = 1
        
        next_bet = self.lines_bet * self.bet_multiplier
        
        if self.credits < next_bet:
            # Revert if can't afford
            self.lines_bet = self.current_bet if self.current_bet > 0 else 1
            self.bet_multiplier = 1
            return False
        
        self.current_bet = next_bet
        self.state = GameState.BETTING
        return True
    
    def max_bet(self) -> bool:
        """Set bet to maximum (40 lines × 10x = 400 credits)."""
        if self.state not in (GameState.IDLE, GameState.BETTING, GameState.SHOWING_RESULTS):
            return False
        
        max_bet = 400  # 40 lines × 10x multiplier
        if self.credits < max_bet:
            return False
        
        self.lines_bet = 40
        self.bet_multiplier = 10
        self.current_bet = max_bet
        self.state = GameState.BETTING
        return True
    
    def place_bet(self, bet: int) -> bool:
        """Place specific bet amount."""
        if self.state not in (GameState.IDLE, GameState.BETTING, GameState.SHOWING_RESULTS):
            return False
        if not self.can_bet(bet):
            return False
        
        # Calculate lines and multiplier from bet amount
        # Prioritize full lines: bet of 40 = 40 lines @1x, bet of 80 = 40 lines @2x
        if bet <= 40:
            self.lines_bet = bet
            self.bet_multiplier = 1
        else:
            self.bet_multiplier = min(10, bet // 40)
            self.lines_bet = min(40, bet // self.bet_multiplier)
        
        self.current_bet = bet
        self.state = GameState.BETTING
        return True
    
    def deal_initial(self) -> bool:
        """Start a spin."""
        if self.state != GameState.BETTING:
            return False
        if self.current_bet <= 0 or self.credits < self.current_bet:
            return False
        
        # Deduct bet
        self.credits -= self.current_bet
        self.session_stats.hands_played += 1
        self.session_stats.total_wagered += self.current_bet
        
        # Reset state
        self._spinning = True
        self._spin_elapsed = 0.0
        self._shuffle_tick = 0.0
        self._reels_stopped = [False, False, False, False, False]
        self.win_name = ""
        self.last_spin_win = 0
        self.winning_lines = []
        self.active_hinges = set()
        self.hinge_wilds_triggered = []
        self._hinge_animation_active = False
        self._hinge_animation_elapsed = 0.0
        
        # Generate random hinges (20% chance per position)
        for between_reel in range(4):  # 4 gaps between 5 reels
            for row in range(3):
                if random.random() < 0.20:  # 20% chance of hinge
                    self.active_hinges.add((between_reel, row))
        
        # Generate final symbols
        self._final_spin_symbols = self._generate_final_symbols()
        
        self.state = GameState.INITIAL_DEAL
        return True

    def debug_trigger_hinge_spin(self) -> bool:
        """Simulation helper: force a spin that guarantees a hinge copy animation."""
        if self._hinge_animation_active or self._spinning:
            return False

        if self.state == GameState.SHOWING_RESULTS:
            self.finish_round()

        if self.state == GameState.IDLE:
            if self.current_bet <= 0:
                self.current_bet = 40
                self.lines_bet = 40
                self.bet_multiplier = 1
            self.state = GameState.BETTING
        elif self.state != GameState.BETTING:
            return False

        if self.current_bet <= 0:
            self.current_bet = 1
            self.lines_bet = 1
            self.bet_multiplier = 1

        if not self.deal_initial():
            return False

        # Start from the already-random spin outcome produced by deal_initial.
        forced = [reel_rows.copy() for reel_rows in self._final_spin_symbols]

        # Spawn hinges randomly across the grid for realistic debug behavior.
        random_hinges: Set[Tuple[int, int]] = set()
        for between_reel in range(4):
            for row in range(3):
                if random.random() < 0.25:
                    random_hinges.add((between_reel, row))

        # Guarantee at least one hinge and one guaranteed copy trigger.
        guaranteed_between = random.randint(0, 3)
        guaranteed_row = random.randint(0, 2)
        random_hinges.add((guaranteed_between, guaranteed_row))

        # Randomize copy direction for the guaranteed trigger.
        copy_from_right = random.choice((True, False))
        if copy_from_right:
            source_reel = guaranteed_between + 1
            target_reel = guaranteed_between
        else:
            source_reel = guaranteed_between
            target_reel = guaranteed_between + 1

        # Force STALLION next to the guaranteed hinge and a non-copy symbol opposite.
        forced[source_reel][guaranteed_row] = "STALLION"
        forced[target_reel][guaranteed_row] = random.choice(("BAR", "2BAR", "3BAR", "CHERRY", "LEMON", "ORANGE", "PLUM", "RED7", "BLUE7", "BLACK7"))

        self.active_hinges = random_hinges
        self._final_spin_symbols = forced
        return True
    
    def _generate_final_symbols(self) -> List[List[str]]:
        """Generate random final symbols for each reel."""
        result = []
        for reel_idx in range(5):
            reel = self.reel_sets[reel_idx]
            pos = random.randint(0, len(reel) - 1)
            self.reel_positions[reel_idx] = pos
            
            # Get 3 consecutive symbols (top, middle, bottom)
            symbols = [
                reel[pos],
                reel[(pos + 1) % len(reel)],
                reel[(pos + 2) % len(reel)],
            ]
            result.append(symbols)
        
        return result
    
    def draw(self) -> bool:
        """Slots do not have a draw stage."""
        return False
    
    def finish_round(self) -> None:
        """Finish the current round and return to idle."""
        self.state = GameState.IDLE
        self.current_bet = 0
        self.lines_bet = 1
        self.bet_multiplier = 1
        self.win_name = ""
        self.last_spin_win = 0
        self.winning_lines = []
        self.active_hinges = set()
        self.hinge_wilds_triggered = []
        self._hinge_animation_active = False
        self._hinge_animation_elapsed = 0.0
    
    def cycle_denomination(self) -> None:
        """Black Stallion is 1-cent only, so this does nothing."""
        pass
    
    def cashout(self) -> int:
        """Cash out current credits."""
        amount = self.credits
        self.credits = 0
        self.state = GameState.IDLE
        self.current_bet = 0
        self.lines_bet = 1
        self.bet_multiplier = 1
        self._hinge_animation_active = False
        self._hinge_animation_elapsed = 0.0
        return amount
    
    def reset_game(self, initial_credits: int) -> None:
        """Reset game to initial state."""
        self.credits = initial_credits
        self.current_bet = 0
        self.lines_bet = 1
        self.bet_multiplier = 1
        self.state = GameState.IDLE
        self.win_name = ""
        self.last_spin_win = 0
        self.winning_lines = []
        self.active_hinges = set()
        self.hinge_wilds_triggered = []
        self._counting_remaining = 0
        self._spinning = False
        self._reels_stopped = [False, False, False, False, False]
        self._hinge_animation_active = False
        self._hinge_animation_elapsed = 0.0
    
    def get_total_payout(self) -> int:
        """Get total payout from last spin."""
        return self.last_spin_win
    
    def get_winning_hands(self) -> List:
        """Get list of winning hands (not used for slots)."""
        return []
    
    def change_variant(self, _new_variant: str) -> None:
        """No-op compatibility method."""
    
    def change_num_hands(self, _new_hands: int) -> None:
        """No-op compatibility method."""
    
    def get_session_stats(self) -> Dict[str, object]:
        """Get session statistics."""
        threshold_5 = int(5 / self.denomination)
        threshold_10 = int(10 / self.denomination)
        threshold_25 = int(25 / self.denomination)
        
        return {
            "hands_played": self.session_stats.hands_played,
            "total_bet": self.session_stats.total_wagered,
            "total_won": self.session_stats.total_won,
            "net": self.session_stats.total_won - self.session_stats.total_wagered,
            "ending_credits": self.credits,
            "ending_dollars": round(self.credits * self.denomination, 2),
            "variant": "Black Stallion",
            "num_hands": 1,
            "denomination": self.denomination,
            "largest_win": self.session_stats.largest_win,
            "largest_win_dollars": round(self.session_stats.largest_win * self.denomination, 2),
            "win_count": len(self.session_stats.wins_list),
            "wins_above_5": self.session_stats.get_wins_above_threshold(threshold_5),
            "wins_above_10": self.session_stats.get_wins_above_threshold(threshold_10),
            "wins_above_25": self.session_stats.get_wins_above_threshold(threshold_25),
            "wins_list": self.session_stats.wins_list,
        }
    
    def update(self, delta_time: float) -> Dict[str, bool]:
        """
        Update game state and animations.
        
        Returns:
            Dictionary of sound triggers
        """
        sounds = {
            "credit_tick": False,
            "slot_spin": False,
            "slot_stop": False,
            "slot_stop_count": 0,
            "slot_win": False,
            "hinge_wild": False,  # New sound for hinge wild animation
        }
        
        if self._spinning:
            sounds["slot_spin"] = True
            self._spin_elapsed += delta_time
            self._shuffle_tick += delta_time
            
            # Shuffle animation
            while self._shuffle_tick >= 0.12:
                for reel_idx in range(5):
                    if not self._reels_stopped[reel_idx]:
                        # Show random symbols while spinning
                        reel = self.reel_sets[reel_idx]
                        self.reels[reel_idx] = [
                            random.choice(reel),
                            random.choice(reel),
                            random.choice(reel),
                        ]
                self._shuffle_tick -= 0.12
            
            # Check for reels stopping
            stop_count = 0
            for reel_idx, stop_at in enumerate(self.REEL_STOP_OFFSETS):
                if not self._reels_stopped[reel_idx] and self._spin_elapsed >= stop_at:
                    self._reels_stopped[reel_idx] = True
                    self.reels[reel_idx] = self._final_spin_symbols[reel_idx].copy()
                    stop_count += 1
            
            if stop_count > 0:
                sounds["slot_stop"] = True
                sounds["slot_stop_count"] = stop_count
            
            # All reels stopped
            if all(self._reels_stopped):
                self._resolve_spin()
        
        elif self._hinge_animation_active:
            # Update hinge wild animation
            self._hinge_animation_elapsed += delta_time
            self._hinge_animation_progress = min(1.0, self._hinge_animation_elapsed / self._hinge_animation_duration)
            
            # Trigger sound at start of animation
            if self._hinge_animation_elapsed < delta_time * 1.5:  # First frame
                sounds["hinge_wild"] = True
            
            if self._hinge_animation_progress >= 1.0:
                self._complete_hinge_animation()
        
        elif self.state == GameState.COUNTING_UP and self._counting_remaining > 0:
            self._countup_fraction += self._countup_rate * delta_time
            ticks = int(self._countup_fraction)
            if ticks > 0:
                self._countup_fraction -= ticks
                applied = min(ticks, self._counting_remaining)
                self.credits += applied
                self._counting_remaining -= applied
                sounds["credit_tick"] = True
            
            if self._counting_remaining <= 0:
                self.state = GameState.SHOWING_RESULTS
                sounds["slot_win"] = self.last_spin_win > 0
        
        return sounds
    
    def _resolve_spin(self) -> None:
        """Resolve the spin and calculate winnings."""
        self._spinning = False
        
        # Check if any hinge wilds will trigger
        self._detect_hinge_wilds()
        
        if self.hinge_wilds_triggered:
            # Start hinge wild animation
            self._hinge_animation_active = True
            self._hinge_animation_elapsed = 0.0
            self._hinge_animation_progress = 0.0
            trigger_count = max(1, len(self.hinge_wilds_triggered))
            self._hinge_animation_duration = min(2.8, max(0.8, 0.45 * trigger_count))
            return
        
        # No hinge wilds, proceed to evaluate wins
        self._evaluate_wins()
    
    def _complete_hinge_animation(self) -> None:
        """Complete hinge wild animation and apply hinge transformations."""
        self._hinge_animation_active = False
        original_reels = [reel.copy() for reel in self.reels]
        self._apply_hinge_wilds()
        self._evaluate_wins(original_reels=original_reels)
    
    def _evaluate_wins(self, original_reels: Optional[List[List[str]]] = None) -> None:
        """Evaluate paylines and calculate total winnings."""

        # Evaluate paylines
        total_win = 0
        self.winning_lines = []
        win_details = []

        # Check active paylines based on lines_bet
        lines_to_check = min(self.lines_bet, len(self.PAYLINES))

        for line_num in range(1, lines_to_check + 1):
            line_win, win_symbol, win_count = self._evaluate_payline(line_num)

            # Real-machine rule: if hinge transforms do not increase a line, pay original line.
            if original_reels is not None:
                original_win, original_symbol, original_count = self._evaluate_payline(line_num, reels_snapshot=original_reels)
                if original_win > line_win:
                    line_win, win_symbol, win_count = original_win, original_symbol, original_count

            if line_win > 0:
                # Apply bet multiplier to line win
                line_win *= self.bet_multiplier
                total_win += line_win
                self.winning_lines.append(line_num)
                win_details.append(f"Line {line_num}: {win_count} {win_symbol}")

        top_award_hit = self._check_max_bet_top_award()

        # Real-machine top award: max-bet pattern pays fixed award not multiplied.
        if top_award_hit:
            total_win += 100_000
            win_details.append("MAX BET TOP AWARD: 100000")
        
        self.last_spin_win = total_win

        # Generate win message
        if total_win > 0:
            self.session_stats.record_win(total_win)
            self.session_stats.total_won += total_win

            if top_award_hit:
                self.win_name = f"TOP AWARD! {total_win} CREDITS"
            elif len(self.winning_lines) == 1:
                self.win_name = win_details[0]
            else:
                self.win_name = f"{len(self.winning_lines)} LINES WIN! {total_win} CREDITS"

            self._counting_remaining = total_win
            self._countup_fraction = 0.0
            self.state = GameState.COUNTING_UP
        else:
            self.win_name = ""
            self.state = GameState.SHOWING_RESULTS

    def _check_max_bet_top_award(self) -> bool:
        """Check Black Stallion fixed top award condition from game rules."""
        if self.lines_bet != 40 or self.bet_multiplier != 10:
            return False

        reel1_has_seven = any(sym in self.SEVEN_SYMBOLS for sym in self.reels[0])
        reel5_has_seven = any(sym in self.SEVEN_SYMBOLS for sym in self.reels[4])
        reels_2_4_stallion = all(any(sym == "STALLION" for sym in self.reels[idx]) for idx in (1, 2, 3))
        return reel1_has_seven and reel5_has_seven and reels_2_4_stallion
    
    def _detect_hinge_wilds(self) -> None:
        """Detect hinge transformations, including cascading chained hinge behavior."""
        self.hinge_wilds_triggered = []

        # Group hinges by row so compounding stays on the same row lane.
        hinges_by_row: Dict[int, List[int]] = {0: [], 1: [], 2: []}
        for between_reel, row in self.active_hinges:
            hinges_by_row[row].append(between_reel)

        trigger_symbol = "STALLION"

        for row, hinge_positions in hinges_by_row.items():
            if not hinge_positions:
                continue

            # Work on a temporary row so newly copied symbols can continue propagating
            # through additional hinges in this same row.
            row_symbols = [self.reels[reel_idx][row] for reel_idx in range(5)]
            changed = True

            # Re-scan until stable so chains like reel2->reel3->reel4 can occur.
            while changed:
                changed = False
                for between_reel in sorted(hinge_positions):
                    left_reel = between_reel
                    right_reel = between_reel + 1

                    left_symbol = row_symbols[left_reel]
                    right_symbol = row_symbols[right_reel]

                    # Real-machine behavior: only STALLION triggers hinge transform;
                    # target becomes STALLION, except WILD remains WILD.
                    if left_symbol == trigger_symbol:
                        transformed = "WILD" if right_symbol == "WILD" else "STALLION"
                        if row_symbols[right_reel] != transformed:
                            row_symbols[right_reel] = transformed
                            self.hinge_wilds_triggered.append((left_reel, row, right_reel, transformed))
                            changed = True
                    elif right_symbol == trigger_symbol:
                        transformed = "WILD" if left_symbol == "WILD" else "STALLION"
                        if row_symbols[left_reel] != transformed:
                            row_symbols[left_reel] = transformed
                            self.hinge_wilds_triggered.append((right_reel, row, left_reel, transformed))
                            changed = True
    
    def _apply_hinge_wilds(self) -> None:
        """Apply queued Hinge Wilds transformations to the reel grid."""
        # Apply queued transforms captured in _detect_hinge_wilds.
        for (_from_reel, row, to_reel, symbol) in self.hinge_wilds_triggered:
            self.reels[to_reel][row] = symbol
    
    def _evaluate_payline(self, line_num: int, reels_snapshot: Optional[List[List[str]]] = None) -> Tuple[int, str, int]:
        """
        Evaluate a single payline for wins.
        
        Returns:
            (payout, winning_symbol, count)
        """
        if line_num not in self.PAYLINES:
            return 0, "", 0
        
        positions = self.PAYLINES[line_num]
        source_reels = reels_snapshot if reels_snapshot is not None else self.reels
        symbols = [source_reels[reel][row] for reel, row in positions]

        candidates = [
            ("MIXED_7", 4),
            ("RED7", 3),
            ("BLACK7", 3),
            ("BLUE7", 3),
            ("STALLION", 3),
            ("WILD", 3),
            ("MIXED_BAR", 3),
            ("ORANGE", 3),
            ("PLUM", 3),
            ("CHERRY", 3),
            ("LEMON", 3),
        ]

        best_win = 0
        best_label = ""
        best_count = 0

        for target, min_count in candidates:
            match_count = self._count_left_to_right_matches(symbols, target)
            if match_count < min_count:
                continue

            base_pay = self.payout_table.get((target, match_count), 0)
            if base_pay <= 0:
                continue

            # Wild horse multiplies only when substituting in a non-WILD win.
            matched_segment = symbols[:match_count]
            wild_sub_count = 0
            if target != "WILD":
                wild_sub_count = sum(1 for sym in matched_segment if sym == "WILD")

            line_pay = int(round(base_pay * (2 ** wild_sub_count) * self.LINE_PAYOUT_SCALE))
            if line_pay > best_win:
                best_win = line_pay
                best_label = target
                best_count = match_count

        if best_win > 0:
            return best_win, best_label, best_count

        return 0, "", 0

    def _count_left_to_right_matches(self, symbols: List[str], target: str) -> int:
        """Count contiguous left-to-right matches for a target pay symbol."""
        count = 0
        for sym in symbols:
            if self._symbol_matches_target(sym, target):
                count += 1
            else:
                break
        return count

    def _symbol_matches_target(self, symbol: str, target: str) -> bool:
        """Return True if symbol can contribute to the requested pay target."""
        if target == "MIXED_7":
            return symbol in self.SEVEN_SYMBOLS or symbol in {"WILD", "STALLION"}
        if target == "MIXED_BAR":
            return symbol in self.BAR_SYMBOLS or symbol in {"WILD", "STALLION"}
        if target == "WILD":
            return symbol == "WILD"
        if symbol == target:
            return True
        if symbol == "WILD":
            return True
        if symbol == "STALLION" and target != "WILD":
            return True
        return False
    
    def is_reel_stopped(self, reel_index: int) -> bool:
        """Check if a specific reel has stopped."""
        if not self._spinning:
            return True
        return self._reels_stopped[reel_index]
    
    def get_reel_symbol_at_row(self, reel_index: int, row: int) -> str:
        """
        Get symbol at specific reel and row.
        
        Args:
            reel_index: 0-4
            row: 0=top, 1=middle, 2=bottom
        """
        return self.reels[reel_index][row]
