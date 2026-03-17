"""Classic 3-reel single-line slot game logic (Pinball-inspired)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
import math
import random

from game.poker_game import GameState


@dataclass
class SlotSessionStats:
    """Minimal session stats used for kiosk archive/career integration."""

    hands_played: int = 0
    total_wagered: int = 0
    total_won: int = 0
    largest_win: int = 0  # Track largest single win
    wins_list: List[int] = None  # Track all individual wins
    
    def __post_init__(self):
        """Initialize wins_list after dataclass initialization."""
        if self.wins_list is None:
            self.wins_list = []
    
    def record_win(self, amount: int):
        """Record a win and update largest_win if needed."""
        if amount > 0:
            self.wins_list.append(amount)
            if amount > self.largest_win:
                self.largest_win = amount
    
    def get_wins_above_threshold(self, threshold: int) -> int:
        """Count wins above a given threshold in credits."""
        return sum(1 for win in self.wins_list if win >= threshold)


class _SlotPayTableInfo:
    """Compatibility shim for existing handlers that query max bet."""

    def __init__(self, max_bet: int = 5):
        self._max_bet = max_bet

    def get_max_bet(self) -> int:
        return self._max_bet


class SlotMachineGame:
    """Classic casino 3-wheel slot with a single center payline."""

    GAME_TYPE = "SLOTS"

    BONUS_POCKETS: Dict[str, int] = {
        "C15": 15,
        "C25": 25,
        "C40": 40,
        "C60": 60,
        "C80": 80,
        "C100": 100,
        "C5": 5,
        "C10": 10,
        "B25": 25,
        "B50": 50,
        "B100": 100,
        "B500": 500,
        "B1000": 1000,
    }

    BONUS_WEIGHTS: Dict[str, int] = {
        "C5": 18,
        "C10": 16,
        "C15": 14,
        "C25": 12,
        "C40": 10,
        "C60": 8,
        "C80": 6,
        "C100": 5,
        "B25": 5,
        "B50": 4,
        "B100": 3,
        "B500": 1,
        "B1000": 1,
    }

    # RTP tuning: keep pocket awards intact and tune via virtual reel weighting + line pays.
    # Reel 3 PINBALL is guaranteed to trigger bonus when it lands on the final stop.
    REEL3_NON_PINBALL_STOP_WEIGHT: int = 1200
    REEL3_PINBALL_STOP_WEIGHT: int = 1

    # Line pay scale by bet level, calibrated for a ~98% total RTP target.
    LINE_PAYOUT_MULTIPLIER_BY_BET: Dict[int, float] = {
        1: 1.085,
        2: 0.920,
        3: 1.08328,
    }

    # Compatibility field for tooling; trigger is guaranteed in _evaluate_payout.
    BONUS_TRIGGER_CHANCE_BY_BET: Dict[int, float] = {
        1: 1.0,
        2: 1.0,
        3: 1.0,
    }

    # Reel stop cadence: slower, more suspenseful left-to-right stop with optional reel-3 tease.
    REEL_STOP_OFFSETS_BASE: Tuple[float, float, float] = (1.4, 2.4, 3.6)
    REEL3_TEASE_EXTRA_BONUS: float = 1.2
    REEL3_TEASE_EXTRA_NEARMISS: float = 0.7
    REEL3_NEARMISS_TEASE_CHANCE: float = 0.28

    def __init__(self, initial_dollars: float, denomination: float):
        self.game_type = self.GAME_TYPE
        self.variant = "Pinball"
        self.num_hands = 1
        self.playable_hands = 1
        self.ultimate_x_enabled = False

        self.denomination = float(denomination)
        self.credits = int(initial_dollars / self.denomination)
        self.current_bet = 0
        self.state = GameState.IDLE

        # IGT Pinball reel strips with CHERRY and SEVEN - PINBALL only appears on reel 3!
        self.reel_sets: List[List[str]] = [
            # Reel 1: No PINBALL
            [
                "BAR", "CHERRY", "BAR", "3BAR",
                "SEVEN", "BAR", "2BAR", "DOUBLE_DIAMOND",
                "CHERRY", "3BAR", "2BAR", "BAR",
                "3BAR", "CHERRY", "2BAR", "3BAR",
            ],
            # Reel 2: No PINBALL
            [
                "2BAR", "BAR", "CHERRY", "BAR",
                "SEVEN", "2BAR", "BAR", "3BAR",
                "DOUBLE_DIAMOND", "CHERRY", "2BAR", "3BAR",
                "BAR", "2BAR", "CHERRY", "BAR",
            ],
            # Reel 3: PINBALL appears here (triggers bonus)
            [
                "3BAR", "BAR", "2BAR", "CHERRY",
                "PINBALL", "3BAR", "SEVEN", "2BAR",
                "BAR", "DOUBLE_DIAMOND", "3BAR", "2BAR",
                "CHERRY", "3BAR", "PINBALL", "2BAR",
            ],
        ]

        self.reels: List[str] = ["BAR", "BAR", "BAR"]
        self.reel_positions: List[int] = [0, 0, 0]  # Current index in each reel strip
        self.spin_buffer: List[str] = self.reels.copy()
        self.spin_buffer_above: List[str] = self.reels.copy()  # Top row animation
        self.spin_buffer_below: List[str] = self.reels.copy()  # Bottom row animation
        self.win_name: str = ""
        self.last_spin_win: int = 0
        self.last_spin_symbols: Tuple[str, str, str] = (self.reels[0], self.reels[1], self.reels[2])
        self.winning_lines: List[int] = []  # For renderer compatibility (3-reel has line 1 or none)
        self.bonus_triggered: bool = False
        self.bonus_entry_pending: bool = False
        self.bonus_mode_active: bool = False
        self.bonus_waiting_for_shot: bool = False
        self.bonus_shots_total: int = 0
        self.bonus_shots_left: int = 0
        self.bonus_total_win: int = 0
        self.bonus_last_award: int = 0
        self.bonus_last_pocket: str = ""
        self.bonus_ball_position: Optional[Tuple[float, float]] = None

        self._bonus_phase: str = "idle"
        self._bonus_phase_elapsed: float = 0.0
        self._bonus_orbit_duration: float = 1.6
        self._bonus_drop_duration: float = 0.9
        self._bonus_target_pocket: str = ""
        self._bonus_path_points: List[Tuple[float, float]] = []
        # Tuned to the custom Phase 1 playfield art geometry.
        self._bonus_spring_pos: Tuple[float, float] = (0.895, 0.97)
        # Ball starts near middle of plunger
        self._bonus_ball_start_pos: Tuple[float, float] = (0.895, 0.85)
        self._bonus_orbit_start: Tuple[float, float] = (0.79, 0.31)
        self._bonus_orbit_center: Tuple[float, float] = (0.53, 0.47)

        self._bonus_pocket_positions: Dict[str, Tuple[float, float]] = {
            "C15": (0.44, 0.24),
            "C25": (0.66, 0.24),
            "C40": (0.36, 0.40),
            "C80": (0.57, 0.40),
            "C60": (0.74, 0.40),
            "C100": (0.40, 0.56),
            "C5": (0.58, 0.56),
            "C10": (0.74, 0.56),
            "B25": (0.39, 0.76),
            "B50": (0.46, 0.83),
            "B100": (0.56, 0.84),
            "B500": (0.67, 0.82),
            "B1000": (0.75, 0.76),
        }

        # IGT Pinball paytable (base payouts for 1 credit)
        self.payout_table: Dict[Tuple[str, ...], int] = {
            ("DOUBLE_DIAMOND", "DOUBLE_DIAMOND", "DOUBLE_DIAMOND"): 800,
            ("SEVEN", "SEVEN", "SEVEN"): 80,
            ("3BAR", "3BAR", "3BAR"): 25,
            ("2BAR", "2BAR", "2BAR"): 20,
            ("BAR", "BAR", "BAR"): 10,
            ("CHERRY", "CHERRY", "CHERRY"): 10,
        }
        
        # IGT Pinball uses 3-credit max bet (1 Shot / 2 Shots / 3 Shots)
        self.paytable_info = _SlotPayTableInfo(max_bet=3)

        self.session_stats = SlotSessionStats()

        self._spinning = False
        self._spin_elapsed = 0.0
        self._spin_duration = 4.0
        self._shuffle_tick = 0.0
        self._reel_stop_offsets = self.REEL_STOP_OFFSETS_BASE
        self._reels_stopped: List[bool] = [False, False, False]
        self._final_spin_symbols: Tuple[str, str, str] = ("BAR", "BAR", "BAR")
        self._reel3_tease_mode: str = "none"
        self._bonus_reveal_sfx_pending: bool = False
        self._bonus_launch_sfx_pending: bool = False
        self._bonus_bounce_sfx_pending: int = 0
        self._bonus_bounce_tick_elapsed: float = 0.0

        self._counting_remaining = 0
        self._countup_fraction = 0.0
        self._countup_rate = 45.0

    def _configure_reel_stop_profile(self) -> None:
        """Set per-spin stop timing and optional reel-3 tease behavior."""
        r1, r2, r3 = self.REEL_STOP_OFFSETS_BASE
        reel3_symbol = self._final_spin_symbols[2]

        if reel3_symbol == "PINBALL":
            # Real hit: extend reel-3 for dramatic bonus anticipation.
            self._reel3_tease_mode = "bonus"
            r3 += self.REEL3_TEASE_EXTRA_BONUS
        elif random.random() < self.REEL3_NEARMISS_TEASE_CHANCE:
            # Near-miss: occasionally tease reel-3 before a non-bonus result.
            self._reel3_tease_mode = "near_miss"
            r3 += self.REEL3_TEASE_EXTRA_NEARMISS
        else:
            self._reel3_tease_mode = "none"

        self._reel_stop_offsets = (r1, r2, r3)
        self._spin_duration = r3

    @property
    def paytable(self):
        return self.paytable_info

    def set_strategy_advisor_enabled(self, _enabled: bool) -> None:
        """No-op compatibility method."""

    def set_strategy_advisor_warn_mode(self, _warn_mode: bool) -> None:
        """No-op compatibility method."""

    def is_animating(self) -> bool:
        bonus_animating = self.bonus_mode_active and not self.bonus_waiting_for_shot
        return self._spinning or bonus_animating or self.state == GameState.COUNTING_UP

    def skip_animations(self) -> None:
        if self._spinning:
            self._spin_elapsed = self._spin_duration
            self._resolve_spin()
            return

        if self.bonus_mode_active and not self.bonus_waiting_for_shot:
            self._resolve_bonus_immediately()
            return

        if self.state == GameState.COUNTING_UP and self._counting_remaining > 0:
            self.credits += self._counting_remaining
            self._counting_remaining = 0
            self.state = GameState.SHOWING_RESULTS

    def can_bet(self, bet_amount: int) -> bool:
        return bet_amount > 0 and self.credits >= bet_amount

    def get_bet_cost_per_hand(self) -> int:
        return self.current_bet

    def get_total_bet_cost(self) -> int:
        return self.current_bet

    def bet_one(self) -> bool:
        if self.state not in (GameState.IDLE, GameState.BETTING):
            return False

        next_bet = self.current_bet + 1
        max_bet = self.paytable.get_max_bet()
        if next_bet > max_bet:
            next_bet = 1

        if self.credits < next_bet:
            return False

        self.current_bet = next_bet
        self.state = GameState.BETTING
        return True

    def max_bet(self) -> bool:
        if self.state not in (GameState.IDLE, GameState.BETTING, GameState.SHOWING_RESULTS):
            return False

        max_bet = self.paytable.get_max_bet()
        if self.credits < max_bet:
            return False

        self.current_bet = max_bet
        self.state = GameState.BETTING
        return True

    def place_bet(self, bet: int) -> bool:
        if self.state not in (GameState.IDLE, GameState.BETTING, GameState.SHOWING_RESULTS):
            return False
        if not self.can_bet(bet):
            return False
        self.current_bet = bet
        self.state = GameState.BETTING
        return True

    def deal_initial(self) -> bool:
        """Compatibility with deal/draw flow: this starts a slot spin."""
        if self.state != GameState.BETTING:
            return False
        if self.current_bet <= 0 or self.credits < self.current_bet:
            return False

        self.credits -= self.current_bet
        self.session_stats.hands_played += 1
        self.session_stats.total_wagered += self.current_bet

        self._spinning = True
        self._spin_elapsed = 0.0
        self._shuffle_tick = 0.0
        self._reels_stopped = [False, False, False]
        self._final_spin_symbols = tuple(self._roll_reel_symbol(i) for i in range(len(self.reel_sets)))
        self.spin_buffer = list(self._final_spin_symbols)  # Start with finals, will be randomized during animation
        self.spin_buffer_above = list(self._final_spin_symbols)
        self.spin_buffer_below = list(self._final_spin_symbols)
        self._configure_reel_stop_profile()
        self.win_name = ""
        self.last_spin_win = 0
        self.bonus_triggered = False
        self.bonus_entry_pending = False
        self.winning_lines = []
        self.bonus_mode_active = False
        self.bonus_waiting_for_shot = False
        self.bonus_shots_total = 0
        self.bonus_shots_left = 0
        self.bonus_total_win = 0
        self.bonus_last_award = 0
        self.bonus_last_pocket = ""
        self.bonus_ball_position = None
        self._bonus_phase = "idle"
        self._bonus_reveal_sfx_pending = False
        self._bonus_launch_sfx_pending = False
        self._bonus_bounce_sfx_pending = 0
        self._bonus_bounce_tick_elapsed = 0.0
        self.state = GameState.INITIAL_DEAL
        return True

    def debug_trigger_bonus_spin(self) -> bool:
        """Simulation-mode helper: run a normal spin that guarantees bonus on reel 3."""
        if self.bonus_mode_active or self._spinning:
            return False

        if self.state == GameState.SHOWING_RESULTS:
            self.finish_round()

        if self.state == GameState.IDLE:
            if self.current_bet <= 0:
                self.current_bet = 1
            self.state = GameState.BETTING
        elif self.state != GameState.BETTING:
            return False

        if self.current_bet <= 0:
            self.current_bet = 1

        if not self.deal_initial():
            return False

        # Preserve full animation flow but force a bonus-landing final reel.
        self._final_spin_symbols = (
            self._roll_reel_symbol(0),
            self._roll_reel_symbol(1),
            "PINBALL",
        )
        self._configure_reel_stop_profile()
        return True

    def draw(self) -> bool:
        """Slots do not have a draw stage."""
        return False

    def finish_round(self) -> None:
        self.state = GameState.IDLE
        self.current_bet = 0
        self.win_name = ""
        self.last_spin_win = 0
        self.bonus_triggered = False
        self.bonus_entry_pending = False
        self.winning_lines = []
        self.bonus_mode_active = False
        self.bonus_waiting_for_shot = False
        self.bonus_shots_total = 0
        self.bonus_shots_left = 0
        self.bonus_total_win = 0
        self.bonus_last_award = 0
        self.bonus_last_pocket = ""
        self.bonus_ball_position = None
        self._bonus_phase = "idle"
        self._bonus_launch_sfx_pending = False
        self._bonus_bounce_sfx_pending = 0
        self._bonus_bounce_tick_elapsed = 0.0
        self._bonus_reveal_sfx_pending = False

    def cycle_denomination(self) -> None:
        options = [0.05, 0.10, 0.25, 0.50, 1.00]
        try:
            idx = options.index(round(self.denomination, 2))
        except ValueError:
            idx = 2

        next_idx = (idx + 1) % len(options)
        old_cash = self.credits * self.denomination
        self.denomination = options[next_idx]
        self.credits = int(round(old_cash / self.denomination))

    def cashout(self) -> int:
        amount = self.credits
        self.credits = 0
        self.state = GameState.IDLE
        self.current_bet = 0
        return amount

    def reset_game(self, initial_credits: int) -> None:
        self.credits = initial_credits
        self.current_bet = 0
        self.state = GameState.IDLE
        self.win_name = ""
        self.last_spin_win = 0
        self.bonus_triggered = False
        self.winning_lines = []
        self.bonus_entry_pending = False
        self.bonus_mode_active = False
        self.bonus_waiting_for_shot = False
        self.bonus_shots_total = 0
        self.bonus_shots_left = 0
        self.bonus_total_win = 0
        self.bonus_last_award = 0
        self.bonus_last_pocket = ""
        self.bonus_ball_position = None
        self._bonus_phase = "idle"
        self._counting_remaining = 0
        self._spinning = False
        self._reels_stopped = [False, False, False]
        self._final_spin_symbols = ("BLANK", "BLANK", "BLANK")
        self._reel3_tease_mode = "none"
        self._bonus_reveal_sfx_pending = False
        self._bonus_launch_sfx_pending = False
        self._bonus_bounce_sfx_pending = 0
        self._bonus_bounce_tick_elapsed = 0.0

    def get_total_payout(self) -> int:
        return self.last_spin_win

    def get_winning_hands(self) -> List:
        return []

    def change_variant(self, _new_variant: str) -> None:
        """No-op compatibility method."""

    def change_num_hands(self, _new_hands: int) -> None:
        """No-op compatibility method."""

    def get_session_stats(self) -> Dict[str, object]:
        # Calculate win thresholds based on denomination
        # $5 = 20 credits, $10 = 40 credits, $25 = 100 credits at $0.25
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
            "variant": "Pinball",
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
        sounds = {
            "credit_tick": False,
            "slot_spin": False,
            "slot_stop": False,
            "slot_stop_count": 0,
            "slot_win": False,
            "slot_double_diamond": False,
            "slot_bonus_reveal": False,
            "bonus_plunger": False,
            "bonus_bounce": False,
            "bonus_bounce_count": 0,
        }

        if self._spinning:
            sounds["slot_spin"] = True
            self._spin_elapsed += delta_time
            self._shuffle_tick += delta_time

            while self._shuffle_tick >= 0.18:
                for idx in range(len(self.reel_sets)):
                    if self._reels_stopped[idx]:
                        self.spin_buffer[idx] = self._final_spin_symbols[idx]
                    else:
                        # Get random symbols for all 3 rows at the same time
                        self.spin_buffer_above[idx] = self._get_random_symbol_for_animation(idx)
                        self.spin_buffer[idx] = self._get_random_symbol_for_animation(idx)
                        self.spin_buffer_below[idx] = self._get_random_symbol_for_animation(idx)

                # In near-miss mode, flash PINBALL on reel 3 during the tease window.
                if self._reel3_tease_mode == "near_miss" and not self._reels_stopped[2]:
                    tease_start = self._reel_stop_offsets[2] - self.REEL3_TEASE_EXTRA_NEARMISS
                    if self._spin_elapsed >= tease_start:
                        pulse = int((self._spin_elapsed - tease_start) / 0.18)
                        if pulse % 2 == 0:
                            self.spin_buffer[2] = "PINBALL"
                self._shuffle_tick -= 0.18

            stop_count = 0
            for idx, stop_at in enumerate(self._reel_stop_offsets):
                if not self._reels_stopped[idx] and self._spin_elapsed >= stop_at:
                    self._reels_stopped[idx] = True
                    self.spin_buffer[idx] = self._final_spin_symbols[idx]
                    # Lock the reel position for this reel
                    reel = self.reel_sets[idx]
                    symbol = self._final_spin_symbols[idx]
                    try:
                        self.reel_positions[idx] = reel.index(symbol)
                    except ValueError:
                        self.reel_positions[idx] = 0
                    # Update top and bottom row buffers with actual reel strip symbols
                    self.spin_buffer_above[idx] = self.get_reel_symbol_at_offset(idx, -1)
                    self.spin_buffer_below[idx] = self.get_reel_symbol_at_offset(idx, 1)
                    stop_count += 1

            if stop_count > 0:
                sounds["slot_stop"] = True
                sounds["slot_stop_count"] = stop_count

            if all(self._reels_stopped):
                self._resolve_spin()
                sounds["slot_double_diamond"] = "DOUBLE_DIAMOND" in self.last_spin_symbols
                if self._bonus_reveal_sfx_pending:
                    sounds["slot_bonus_reveal"] = True
                    self._bonus_reveal_sfx_pending = False

        elif self.bonus_mode_active:
            self._update_bonus_mode(delta_time)
            if self._bonus_launch_sfx_pending:
                sounds["bonus_plunger"] = True
                self._bonus_launch_sfx_pending = False
            if self._bonus_bounce_sfx_pending > 0:
                sounds["bonus_bounce"] = True
                sounds["bonus_bounce_count"] = self._bonus_bounce_sfx_pending
                self._bonus_bounce_sfx_pending = 0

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
        self._spinning = False
        self.reels = list(self._final_spin_symbols)
        self.spin_buffer = self.reels.copy()
        self.last_spin_symbols = (self.reels[0], self.reels[1], self.reels[2])

        # Update reel positions to match final symbols
        for idx in range(len(self.reel_sets)):
            reel = self.reel_sets[idx]
            symbol = self._final_spin_symbols[idx]
            # Find the position of this symbol in the reel
            try:
                self.reel_positions[idx] = reel.index(symbol)
            except ValueError:
                # If symbol not found (shouldn't happen), use 0
                self.reel_positions[idx] = 0
            # Update all row buffers with final positions
            self.spin_buffer_above[idx] = self.get_reel_symbol_at_offset(idx, -1)
            self.spin_buffer_below[idx] = self.get_reel_symbol_at_offset(idx, 1)

        payout, win_name = self._evaluate_payout(self.last_spin_symbols, self.current_bet)
        if payout > 0 and not self.bonus_triggered:
            payout = self._scale_line_payout(payout, self.current_bet)
        self.last_spin_win = payout
        self.win_name = win_name
        
        # Set winning_lines for renderer (3-reel has single payline)
        self.winning_lines = [1] if payout > 0 and not self.bonus_triggered else []

        if self.bonus_triggered:
            self.bonus_entry_pending = True
            self.bonus_triggered = False
            self._bonus_reveal_sfx_pending = True
            self.state = GameState.SHOWING_RESULTS
            self.win_name = "PINBALL BONUS - PRESS DEAL OR TAP TO START"
            return

        if payout > 0:
            self.session_stats.record_win(payout)
            self.session_stats.total_won += payout
            self._counting_remaining = payout
            self._countup_fraction = 0.0
            self.state = GameState.COUNTING_UP
        else:
            self._counting_remaining = 0
            self.state = GameState.SHOWING_RESULTS

    def _evaluate_payout(self, symbols: Tuple[str, str, str], bet: int) -> Tuple[int, str]:
        """Evaluate payout using IGT Pinball rules with DOUBLE_DIAMOND as wild multiplier and cherry special cases."""

        # Real Pinball behavior: PINBALL on reel 3 always starts the bonus.
        if symbols[2] == "PINBALL":
            self.bonus_triggered = True
            return 0, f"PINBALL BONUS - {bet} SHOT{'S' if bet != 1 else ''}"
        
        # Count DOUBLE_DIAMONDs for multiplier logic
        dd_count = sum(1 for sym in symbols if sym == "DOUBLE_DIAMOND")
        cherry_count = sum(1 for sym in symbols if sym == "CHERRY")
        
        # Three DOUBLE_DIAMONDs = jackpot (special scaling: 800, 1600, 2400)
        if dd_count == 3:
            return 800 * bet, "3 Double Diamonds"
        
        # Determine multiplier: 1 DD = 2x, 2 DDs = 4x
        multiplier = [1, 2, 4][dd_count]
        
        # Cherry special cases (without DOUBLE_DIAMOND involved)
        if dd_count == 0 and cherry_count > 0:
            if cherry_count == 3:
                return 10 * bet, "3 Cherries"
            elif cherry_count == 2:
                return 5 * bet, "2 Cherries"
            elif cherry_count == 1:
                return 2 * bet, "1 Cherry"
        
        # Cherry with DOUBLE_DIAMOND multiplier
        if dd_count > 0 and cherry_count > 0:
            # Count effective cherries (DD acts as wild cherry)
            effective_cherries = cherry_count + dd_count
            if effective_cherries >= 3:
                return 10 * bet * multiplier, f"3 Cherries (DD x{multiplier})"
            elif cherry_count == 2:  # 2 real cherries + DD
                return 5 * bet * multiplier, f"2 Cherries (DD x{multiplier})"
            elif cherry_count == 1:  # 1 real cherry + DD(s)
                return 2 * bet * multiplier, f"1 Cherry (DD x{multiplier})"
        
        # If no DOUBLE_DIAMONDs, use standard matching
        if dd_count == 0:
            # Exact 3-of-a-kind matches from paytable
            if symbols in self.payout_table:
                base = self.payout_table[symbols]
                # Apply bet-specific scaling for certain symbols
                if bet >= 2:
                    if symbols == ("3BAR", "3BAR", "3BAR"):
                        payout = 80  # Special 2+ credit payout
                    elif symbols == ("2BAR", "2BAR", "2BAR"):
                        payout = 50  # Special 2+ credit payout
                    elif symbols == ("SEVEN", "SEVEN", "SEVEN"):
                        payout = 160  # Special 2+ credit payout
                    else:
                        payout = base * bet
                else:
                    payout = base * bet
                win_label = self._format_win_name(symbols[0])
                return payout, f"3 {win_label}"
            
            return 0, ""
        
        # DOUBLE_DIAMOND acts as wild - check what the non-DD symbols are
        non_dd_symbols = [sym for sym in symbols if sym != "DOUBLE_DIAMOND"]
        
        # If all non-DD symbols are the same, we have a 3-of-a-kind with multiplier
        if len(set(non_dd_symbols)) == 1:
            target_symbol = non_dd_symbols[0]
            match_key = (target_symbol, target_symbol, target_symbol)
            if match_key in self.payout_table:
                base = self.payout_table[match_key]
                # Apply bet-specific scaling for certain symbols
                if bet >= 2:
                    if target_symbol == "3BAR":
                        payout = 80 * multiplier
                    elif target_symbol == "2BAR":
                        payout = 50 * multiplier
                    elif target_symbol == "SEVEN":
                        payout = 160 * multiplier
                    else:
                        payout = base * bet * multiplier
                else:
                    payout = base * bet * multiplier
                win_label = self._format_win_name(target_symbol)
                return payout, f"3 {win_label} (DD x{multiplier})"
        
        # No win
        return 0, ""

    def _start_bonus_mode(self) -> None:
        self.bonus_entry_pending = False
        self.bonus_mode_active = True
        self.bonus_waiting_for_shot = True
        # Authentic mapping: 1st/2nd/3rd credit gives 1/2/3 shots.
        self.bonus_shots_total = max(1, self.current_bet)
        self.bonus_shots_left = self.bonus_shots_total
        self.bonus_total_win = 0
        self.bonus_last_award = 0
        self.bonus_last_pocket = ""
        self.bonus_ball_position = self._bonus_ball_start_pos
        self._bonus_phase = "await_shot"
        self._bonus_phase_elapsed = 0.0
        self._bonus_orbit_duration = 0.0
        self._bonus_target_pocket = ""
        self.win_name = f"PINBALL BONUS - PRESS DEAL ({self.bonus_shots_left})"
        self.state = GameState.DRAWING

    def continue_to_bonus_mode(self) -> bool:
        """Enter bonus mode after the player confirms the prompt."""
        if not self.bonus_entry_pending or self.bonus_mode_active:
            return False

        self._start_bonus_mode()
        return True

    def launch_bonus_shot(self) -> bool:
        """Launch one bonus shot when the player presses DEAL."""
        if not self.bonus_mode_active or not self.bonus_waiting_for_shot or self.bonus_shots_left <= 0:
            return False

        self.bonus_waiting_for_shot = False
        self._bonus_phase = "launch"
        self._bonus_phase_elapsed = 0.0
        self._bonus_launch_sfx_pending = True
        self._bonus_bounce_sfx_pending = 0
        self._bonus_bounce_tick_elapsed = 0.0
        self._bonus_orbit_duration = random.uniform(1.25, 2.0)
        self._bonus_target_pocket, self._bonus_path_points = self._build_bonus_path()
        self._bonus_drop_duration = 0.48 + 0.24 * len(self._bonus_path_points)
        self.bonus_ball_position = self._bonus_ball_start_pos
        self.win_name = f"PINBALL BONUS - SHOT IN PLAY ({self.bonus_shots_left} LEFT)"
        return True

    def _pick_bonus_pocket(self, allowed_pockets: Optional[List[str]] = None) -> str:
        pockets = allowed_pockets or list(self.BONUS_WEIGHTS.keys())
        weights = [self.BONUS_WEIGHTS[pocket] for pocket in pockets]
        return random.choices(pockets, weights=weights, k=1)[0]

    def _build_bonus_path(self) -> Tuple[str, List[Tuple[float, float]]]:
        """Build random pocket waypoints; once path enters bottom pockets it stays there."""
        all_pockets = list(self.BONUS_WEIGHTS.keys())
        bottom_pockets = [p for p in all_pockets if p.startswith("B")]

        hops = random.randint(5, 10)
        visited_pockets: List[str] = []
        in_bottom_zone = False

        for _ in range(hops):
            pool = bottom_pockets if in_bottom_zone else all_pockets
            pocket = self._pick_bonus_pocket(pool)
            visited_pockets.append(pocket)
            if pocket.startswith("B"):
                in_bottom_zone = True

        final_pool = bottom_pockets if in_bottom_zone else all_pockets
        final_pocket = self._pick_bonus_pocket(final_pool)
        visited_pockets.append(final_pocket)

        path_points = [self._bonus_pocket_positions.get(pocket, (0.5, 0.5)) for pocket in visited_pockets]
        return final_pocket, path_points

    def _update_bonus_mode(self, delta_time: float) -> None:
        if self._bonus_phase == "await_shot":
            self.bonus_ball_position = self._bonus_ball_start_pos
            self.win_name = f"PINBALL BONUS - PRESS DEAL ({self.bonus_shots_left} LEFT)"
            return

        self._bonus_phase_elapsed += delta_time

        if self._bonus_phase == "launch":
            launch_duration = 0.36
            t = min(1.0, self._bonus_phase_elapsed / launch_duration)
            self.bonus_ball_position = self._lerp_pos(self._bonus_ball_start_pos, self._bonus_orbit_start, t)
            if t >= 1.0:
                self._bonus_phase = "orbit"
                self._bonus_phase_elapsed = 0.0
            return

        if self._bonus_phase == "orbit":
            t = min(1.0, self._bonus_phase_elapsed / self._bonus_orbit_duration)
            self.bonus_ball_position = self._orbit_spiral_position(t)
            if t >= 1.0:
                self._bonus_phase = "drop"
                self._bonus_phase_elapsed = 0.0
            return

        if self._bonus_phase == "drop":
            drop_duration = self._bonus_drop_duration
            t = min(1.0, self._bonus_phase_elapsed / drop_duration)
            start_pos = self._orbit_spiral_position(1.0)
            self.bonus_ball_position = self._path_position(start_pos, self._bonus_path_points, t)

            # Emit rhythmic bounce ticks while the ball travels pocket lanes.
            self._bonus_bounce_tick_elapsed += delta_time
            while self._bonus_bounce_tick_elapsed >= 0.11:
                self._bonus_bounce_tick_elapsed -= 0.11
                self._bonus_bounce_sfx_pending += 1

            if t >= 1.0:
                self._award_bonus_shot()
                self._bonus_bounce_sfx_pending += 1
                self._bonus_phase = "settle"
                self._bonus_phase_elapsed = 0.0
            return

        if self._bonus_phase == "settle":
            settle_duration = 0.52
            self.bonus_ball_position = self._bonus_pocket_positions.get(self._bonus_target_pocket, (0.5, 0.5))
            if self._bonus_phase_elapsed >= settle_duration:
                self.bonus_shots_left -= 1
                if self.bonus_shots_left > 0:
                    self.bonus_waiting_for_shot = True
                    self._bonus_phase = "await_shot"
                    self._bonus_phase_elapsed = 0.0
                    self.bonus_ball_position = self._bonus_ball_start_pos
                    self.win_name = f"PINBALL BONUS - PRESS DEAL ({self.bonus_shots_left} LEFT)"
                else:
                    self._finish_bonus_mode()

    def _award_bonus_shot(self) -> None:
        award_base = self.BONUS_POCKETS.get(self._bonus_target_pocket, 5)
        award = award_base * max(1, self.current_bet)
        self.bonus_last_award = award
        self.bonus_last_pocket = self._bonus_target_pocket
        self.bonus_total_win += award

    def _roll_reel_symbol(self, reel_index: int) -> str:
        """Roll one symbol for final result; reel 3 uses virtual-stop weighting for RTP tuning."""
        reel = self.reel_sets[reel_index]
        if reel_index != 2:
            pos = random.randint(0, len(reel) - 1)
            self.reel_positions[reel_index] = pos
            return reel[pos]

        # For reel 3, use weighted selection but track the actual position
        weights = [
            self.REEL3_PINBALL_STOP_WEIGHT if symbol == "PINBALL" else self.REEL3_NON_PINBALL_STOP_WEIGHT
            for symbol in reel
        ]
        pos = random.choices(range(len(reel)), weights=weights, k=1)[0]
        self.reel_positions[reel_index] = pos
        return reel[pos]

    def _get_random_symbol_for_animation(self, reel_index: int) -> str:
        """Get a random symbol for animation display without updating reel positions."""
        reel = self.reel_sets[reel_index]
        return random.choice(reel)

    def get_reel_symbol_at_offset(self, reel_index: int, offset: int) -> str:
        """Get symbol at offset from current reel position (-1=above, 0=current, +1=below)."""
        reel = self.reel_sets[reel_index]
        pos = (self.reel_positions[reel_index] + offset) % len(reel)
        return reel[pos]

    def is_reel_stopped(self, reel_index: int) -> bool:
        """Check if a specific reel has stopped during animation."""
        if not self._spinning:
            return True
        return self._reels_stopped[reel_index]

    def get_spin_symbol_at_row(self, reel_index: int, row_offset: int) -> str:
        """Get the symbol for display at a specific row during/after spinning.
        row_offset: -1=above, 0=center, +1=below
        """
        if row_offset == -1:
            return self.spin_buffer_above[reel_index]
        elif row_offset == 1:
            return self.spin_buffer_below[reel_index]
        else:
            return self.spin_buffer[reel_index]

    def _scale_line_payout(self, payout: int, bet: int) -> int:
        scale = self.LINE_PAYOUT_MULTIPLIER_BY_BET.get(bet, 1.0)
        return int(round(payout * scale))

    def _finish_bonus_mode(self) -> None:
        self.bonus_entry_pending = False
        self.bonus_mode_active = False
        self.bonus_waiting_for_shot = False
        self.last_spin_win = self.bonus_total_win
        self.win_name = f"PINBALL BONUS {self.bonus_total_win}"
        self._counting_remaining = self.bonus_total_win
        self._countup_fraction = 0.0
        if self.bonus_total_win > 0:
            self.session_stats.record_win(self.bonus_total_win)
        self.session_stats.total_won += self.bonus_total_win
        self.state = GameState.COUNTING_UP if self.bonus_total_win > 0 else GameState.SHOWING_RESULTS

    def _resolve_bonus_immediately(self) -> None:
        if not self.bonus_mode_active:
            return

        while self.bonus_shots_left > 0:
            pocket = self._pick_bonus_pocket()
            self._bonus_target_pocket = pocket
            self._award_bonus_shot()
            self.bonus_shots_left -= 1
        self.bonus_ball_position = self._bonus_pocket_positions.get(self._bonus_target_pocket, (0.5, 0.5))
        self._finish_bonus_mode()

    def _lerp_pos(self, a: Tuple[float, float], b: Tuple[float, float], t: float) -> Tuple[float, float]:
        return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)

    def _path_position(
        self,
        start: Tuple[float, float],
        waypoints: List[Tuple[float, float]],
        t: float,
    ) -> Tuple[float, float]:
        if not waypoints:
            return start

        clamped_t = max(0.0, min(1.0, t))
        points = [start, *waypoints]
        segments = len(points) - 1

        if segments <= 0:
            return points[0]
        if clamped_t >= 1.0:
            return points[-1]

        segment_progress = clamped_t * segments
        segment_idx = min(segments - 1, int(segment_progress))
        local_t = segment_progress - segment_idx
        return self._lerp_pos(points[segment_idx], points[segment_idx + 1], local_t)

    def _orbit_spiral_position(self, t: float) -> Tuple[float, float]:
        turns = 2.4
        theta = (-0.35 + turns * t) * 6.283185307
        radius_start = 0.37
        radius_end = 0.18
        radius = radius_start + (radius_end - radius_start) * t
        x = self._bonus_orbit_center[0] + radius * 0.94 * math.cos(theta)
        y = self._bonus_orbit_center[1] + radius * math.sin(theta)
        return (x, y)

    def _format_win_name(self, symbol: str) -> str:
        """Format symbol name for display."""
        name_map = {
            "PINBALL": "Pinballs",
            "DOUBLE_DIAMOND": "Double Diamonds",
            "SEVEN": "Sevens",
            "3BAR": "Triple BARs",
            "2BAR": "Double BARs",
            "BAR": "BARs",
            "CHERRY": "Cherries",
        }
        return name_map.get(symbol, symbol)
