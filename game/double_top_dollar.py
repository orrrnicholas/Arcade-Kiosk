"""Classic Double Top Dollar three-reel slot game logic."""

from __future__ import annotations

import random
from typing import Dict, List, Tuple

from game.poker_game import GameState
from game.slot_machine import SlotMachineGame, _SlotPayTableInfo


class DoubleTopDollarSlot(SlotMachineGame):
    """Three-reel slot with a four-offer take-or-try-again bonus."""

    BONUS_SYMBOL = "TOP_DOLLAR"
    MAX_BONUS_OFFERS = 4
    REEL3_TOP_DOLLAR_STOP_WEIGHT = 1
    REEL3_NON_BONUS_STOP_WEIGHT = 900
    BLANK_STOPS_PER_REEL = 21

    BONUS_CREDIT_LAMPS: Tuple[int, ...] = (1000, 5, 20, 10, 50, 10, 5, 20, 100, 50)
    BONUS_CREDIT_LAMP_WEIGHTS: Tuple[int, ...] = (1, 18, 13, 18, 6, 18, 18, 13, 3, 6)
    BONUS_CREDIT_COUNT_WEIGHTS: Tuple[int, ...] = (32, 29, 20, 11, 6, 2)
    BONUS_MULTIPLIER_WEIGHTS: Tuple[int, int, int] = (78, 20, 2)
    BONUS_REVEAL_STEP_DURATION = 0.075
    BONUS_MULTIPLIER_REVEAL_DURATION = 0.65

    def __init__(self, initial_dollars: float, denomination: float):
        super().__init__(initial_dollars, denomination)
        self.variant = "Double Top Dollar"
        self.paytable_info = _SlotPayTableInfo(max_bet=2)

        self.reel_sets = [
            [
                "BAR", "CHERRY", "2BAR", "BAR", "SEVEN", "3BAR",
                "DOUBLE_DIAMOND", "BAR", "CHERRY", "2BAR", "3BAR", "BAR",
                "SEVEN", "CHERRY", "BAR", "2BAR",
            ],
            [
                "2BAR", "BAR", "CHERRY", "3BAR", "SEVEN", "BAR",
                "DOUBLE_DIAMOND", "2BAR", "CHERRY", "BAR", "3BAR", "SEVEN",
                "BAR", "CHERRY", "2BAR", "BAR",
            ],
            [
                "3BAR", "BAR", "2BAR", "CHERRY", "TOP_DOLLAR", "SEVEN",
                "BAR", "DOUBLE_DIAMOND", "3BAR", "2BAR", "CHERRY", "BAR",
                "SEVEN", "3BAR", "TOP_DOLLAR", "2BAR",
            ],
        ]
        self.reel_sets = [self._interleave_blank_stops(reel) for reel in self.reel_sets]

        self.payout_table = {
            ("DOUBLE_DIAMOND", "DOUBLE_DIAMOND", "DOUBLE_DIAMOND"): 1000,
            ("SEVEN", "SEVEN", "SEVEN"): 100,
            ("3BAR", "3BAR", "3BAR"): 40,
            ("2BAR", "2BAR", "2BAR"): 20,
            ("BAR", "BAR", "BAR"): 10,
            ("CHERRY", "CHERRY", "CHERRY"): 10,
        }

        self.bonus_offer_pending = False
        self.bonus_offer_number = 0
        self.bonus_base_offer = 0
        self.bonus_current_offer = 0
        self.bonus_offer_history: List[int] = []
        self.bonus_target_credit_mask = 0
        self.bonus_lit_credit_mask = 0
        self.bonus_target_multiplier_mask = 0
        self.bonus_lit_multiplier_mask = 0
        self.bonus_reveal_step = 0
        self.bonus_reveal_steps_total = 20
        self.bonus_credit_reveal_duration = self.BONUS_REVEAL_STEP_DURATION * self.bonus_reveal_steps_total
        self.bonus_offer_reveal_duration = self.bonus_credit_reveal_duration + self.BONUS_MULTIPLIER_REVEAL_DURATION

    def _interleave_blank_stops(self, symbols: List[str]) -> List[str]:
        reel: List[str] = []
        symbol_count = len(symbols)
        for index, symbol in enumerate(symbols):
            reel.append(symbol)
            blanks_before_next = (
                ((index + 1) * self.BLANK_STOPS_PER_REEL) // symbol_count
                - (index * self.BLANK_STOPS_PER_REEL) // symbol_count
            )
            reel.extend(["BLANK"] * blanks_before_next)
        return reel

    def _configure_reel_stop_profile(self) -> None:
        r1, r2, r3 = self.REEL_STOP_OFFSETS_BASE
        if self._final_spin_symbols[2] == "TOP_DOLLAR":
            self._reel3_tease_mode = "bonus"
            r3 += self.REEL3_TEASE_EXTRA_BONUS
        elif random.random() < self.REEL3_NEARMISS_TEASE_CHANCE:
            self._reel3_tease_mode = "near_miss"
            r3 += self.REEL3_TEASE_EXTRA_NEARMISS
        else:
            self._reel3_tease_mode = "none"
        self._reel_stop_offsets = (r1, r2, r3)
        self._spin_duration = r3

    def _roll_reel_symbol(self, reel_index: int) -> str:
        reel = self.reel_sets[reel_index]
        if reel_index != 2:
            position = random.randrange(len(reel))
        else:
            weights = [
                self.REEL3_TOP_DOLLAR_STOP_WEIGHT
                if symbol == "TOP_DOLLAR"
                else self.REEL3_NON_BONUS_STOP_WEIGHT
                for symbol in reel
            ]
            position = random.choices(range(len(reel)), weights=weights, k=1)[0]
        self.reel_positions[reel_index] = position
        return reel[position]

    def _evaluate_payout(self, symbols: Tuple[str, str, str], bet: int) -> Tuple[int, str]:
        if symbols[2] == "TOP_DOLLAR":
            self.bonus_triggered = True
            return 0, "TOP DOLLAR BONUS"

        diamond_count = symbols.count("DOUBLE_DIAMOND")
        if diamond_count == 3:
            return self.payout_table[symbols] * bet, "3 Double Diamonds"

        multiplier = 2 ** diamond_count
        non_wild = [symbol for symbol in symbols if symbol != "DOUBLE_DIAMOND"]
        if non_wild and len(set(non_wild)) == 1:
            symbol = non_wild[0]
            match = (symbol, symbol, symbol)
            if match in self.payout_table:
                payout = self.payout_table[match] * bet * multiplier
                return payout, f"3 {self._format_win_name(symbol)}"

        bar_symbols = {"BAR", "2BAR", "3BAR"}
        if all(symbol in bar_symbols or symbol == "DOUBLE_DIAMOND" for symbol in symbols):
            return 5 * bet * multiplier, "Any 3 BARs"

        cherry_count = sum(symbol == "CHERRY" for symbol in symbols)
        if cherry_count:
            effective_cherries = cherry_count + diamond_count
            if effective_cherries >= 2:
                base = 5 if effective_cherries == 2 else 10
            else:
                base = 2
            return base * bet * multiplier, f"{cherry_count} Cherr{'y' if cherry_count == 1 else 'ies'}"

        return 0, ""

    def _scale_line_payout(self, payout: int, bet: int) -> int:
        return payout

    def _get_bonus_entry_prompt(self) -> str:
        return "DOUBLE TOP DOLLAR BONUS - PRESS DEAL OR TAP TO START"

    def _start_bonus_mode(self) -> None:
        self.bonus_entry_pending = False
        self.bonus_mode_active = True
        self.bonus_waiting_for_shot = False
        self.bonus_offer_pending = False
        self.bonus_offer_number = 0
        self.bonus_base_offer = 0
        self.bonus_current_offer = 0
        self.bonus_offer_history = []
        self.bonus_total_win = 0
        self._begin_next_offer()
        self.state = GameState.DRAWING

    def _begin_next_offer(self) -> None:
        self.bonus_offer_number += 1
        target_indices = self._pick_credit_lamp_indices()
        self.bonus_target_credit_mask = sum(1 << index for index in target_indices)
        self.bonus_target_multiplier_mask = self._pick_multiplier_mask()

        self.bonus_base_offer = sum(self.BONUS_CREDIT_LAMPS[index] for index in target_indices)
        multiplier_count = self.bonus_target_multiplier_mask.bit_count()
        self.bonus_current_offer = self.bonus_base_offer * (2 ** multiplier_count)
        self.bonus_offer_history.append(self.bonus_current_offer)
        self.bonus_offer_pending = False
        self.bonus_waiting_for_shot = False
        self.bonus_lit_credit_mask = 1
        self.bonus_lit_multiplier_mask = 0
        self.bonus_reveal_step = 0
        self.bonus_reveal_steps_total = random.randint(18, 26)
        self.bonus_credit_reveal_duration = self.BONUS_REVEAL_STEP_DURATION * self.bonus_reveal_steps_total
        self.bonus_offer_reveal_duration = self.bonus_credit_reveal_duration + self.BONUS_MULTIPLIER_REVEAL_DURATION
        self._bonus_phase = "credit_reveal"
        self._bonus_phase_elapsed = 0.0
        self.win_name = f"DOUBLE TOP DOLLAR - OFFER {self.bonus_offer_number}"

    def _pick_credit_lamp_indices(self) -> List[int]:
        lamp_count = random.choices(
            tuple(range(1, len(self.BONUS_CREDIT_COUNT_WEIGHTS) + 1)),
            weights=self.BONUS_CREDIT_COUNT_WEIGHTS,
            k=1,
        )[0]
        available = list(range(len(self.BONUS_CREDIT_LAMPS)))
        selected: List[int] = []
        while len(selected) < lamp_count:
            weights = [self.BONUS_CREDIT_LAMP_WEIGHTS[index] for index in available]
            index = random.choices(available, weights=weights, k=1)[0]
            selected.append(index)
            available.remove(index)
        return selected

    def _pick_multiplier_mask(self) -> int:
        multiplier_count = random.choices(
            (0, 1, 2),
            weights=self.BONUS_MULTIPLIER_WEIGHTS,
            k=1,
        )[0]
        if multiplier_count == 1:
            return random.choice((1, 2))
        return 3 if multiplier_count == 2 else 0

    def _update_bonus_mode(self, delta_time: float) -> None:
        if self._bonus_phase not in ("credit_reveal", "multiplier_reveal"):
            return
        self._bonus_phase_elapsed += delta_time

        if self._bonus_phase == "credit_reveal":
            completed_steps = min(
                self.bonus_reveal_steps_total,
                int(self._bonus_phase_elapsed / self.BONUS_REVEAL_STEP_DURATION),
            )
            if completed_steps > self.bonus_reveal_step:
                self.bonus_reveal_step = completed_steps
                self.bonus_lit_credit_mask = 1 << (completed_steps % len(self.BONUS_CREDIT_LAMPS))

            if self._bonus_phase_elapsed < self.bonus_credit_reveal_duration:
                return

            self._bonus_phase_elapsed -= self.bonus_credit_reveal_duration
            self._bonus_phase = "multiplier_reveal"
            self.bonus_lit_credit_mask = self.bonus_target_credit_mask
            self.bonus_lit_multiplier_mask = 0

        if self._bonus_phase_elapsed + 1e-9 < self.BONUS_MULTIPLIER_REVEAL_DURATION:
            multiplier_step = int(self._bonus_phase_elapsed / self.BONUS_REVEAL_STEP_DURATION)
            self.bonus_lit_multiplier_mask = (0, 1, 2, 3)[multiplier_step % 4]
            return

        self._bonus_phase = "await_offer_choice"
        self.bonus_lit_credit_mask = self.bonus_target_credit_mask
        self.bonus_lit_multiplier_mask = self.bonus_target_multiplier_mask
        self.bonus_offer_pending = True
        self.bonus_waiting_for_shot = True
        if self.bonus_offer_number >= self.MAX_BONUS_OFFERS:
            self.win_name = f"FINAL OFFER {self.bonus_current_offer} - TAKE OFFER"
        else:
            self.win_name = f"OFFER {self.bonus_current_offer} - TAKE OR TRY AGAIN"

    def try_again(self) -> bool:
        if not self.bonus_offer_pending or self.bonus_offer_number >= self.MAX_BONUS_OFFERS:
            return False
        self._begin_next_offer()
        return True

    def accept_bonus_offer(self) -> bool:
        if not self.bonus_offer_pending:
            return False
        self.bonus_total_win = self.bonus_current_offer
        self._finish_bonus_mode()
        return True

    def _finish_bonus_mode(self) -> None:
        self.bonus_entry_pending = False
        self.bonus_mode_active = False
        self.bonus_waiting_for_shot = False
        self.bonus_offer_pending = False
        self.last_spin_win = self.bonus_total_win
        self.win_name = f"DOUBLE TOP DOLLAR BONUS {self.bonus_total_win}"
        self._counting_remaining = self.bonus_total_win
        self._countup_fraction = 0.0
        if self.bonus_total_win > 0:
            self.session_stats.record_win(self.bonus_total_win)
        self.session_stats.total_won += self.bonus_total_win
        self.state = GameState.COUNTING_UP if self.bonus_total_win > 0 else GameState.SHOWING_RESULTS

    def _resolve_bonus_immediately(self) -> None:
        if not self.bonus_mode_active:
            return
        self._bonus_phase_elapsed = self.bonus_offer_reveal_duration
        self._update_bonus_mode(0.0)

    def finish_round(self) -> None:
        super().finish_round()
        self._reset_offer_state()

    def reset_game(self, initial_credits: int) -> None:
        super().reset_game(initial_credits)
        self._reset_offer_state()

    def _reset_offer_state(self) -> None:
        self.bonus_offer_pending = False
        self.bonus_offer_number = 0
        self.bonus_base_offer = 0
        self.bonus_current_offer = 0
        self.bonus_offer_history = []
        self.bonus_target_credit_mask = 0
        self.bonus_lit_credit_mask = 0
        self.bonus_target_multiplier_mask = 0
        self.bonus_lit_multiplier_mask = 0
        self.bonus_reveal_step = 0

    def get_session_stats(self) -> Dict[str, object]:
        stats = super().get_session_stats()
        stats["variant"] = self.variant
        return stats
