"""
Main video poker game logic
Handles game state, betting, dealing, and multihand gameplay
"""
from typing import List, Dict, Tuple, Optional
from enum import Enum
import copy

from .deck import Deck, Card
from .hand import HandEvaluator, DeucesWildEvaluator
from .paytables import get_paytable, PayTable
from .statistics import SessionStatistics, CareerStatistics
from .strategy_advisor import StrategyAdvisor, StrategyAdvice


class GameState(Enum):
    """Enumeration of possible game states"""
    MENU = "menu"                    # Game selection menu
    IDLE = "idle"                    # Waiting for bet
    BETTING = "betting"              # Player is placing bet
    INITIAL_DEAL = "initial_deal"    # Cards being dealt
    HOLDING = "holding"              # Player selecting cards to hold
    DRAWING = "drawing"              # Replacement cards being dealt
    EVALUATING = "evaluating"        # Evaluating final hands
    COUNTING_UP = "counting_up"      # Counting up credits with audio
    SHOWING_RESULTS = "showing_results"  # Displaying win/loss
    GAME_OVER = "game_over"          # Out of credits


class PokerHand:
    """Represents a single hand in multihand poker"""
    
    def __init__(self, hand_index: int):
        """
        Initialize a poker hand
        
        Args:
            hand_index: Index of this hand (0-based)
        """
        self.hand_index = hand_index
        self.cards: List[Card] = []
        self.held: List[bool] = [False] * 5  # Which cards are held
        self.final_hand_name: str = ""
        self.final_hand_details: Dict = {}
        self.payout: int = 0
    
    def reset(self):
        """Reset hand for new game"""
        self.cards = []
        self.held = [False] * 5
        self.final_hand_name = ""
        self.final_hand_details = {}
        self.payout = 0
    
    def toggle_hold(self, card_index: int):
        """Toggle hold status for a card"""
        if 0 <= card_index < len(self.held):
            self.held[card_index] = not self.held[card_index]
    
    def set_hold(self, card_index: int, hold: bool):
        """Set hold status for a card"""
        if 0 <= card_index < len(self.held):
            self.held[card_index] = hold
    
    def get_held_cards(self) -> List[Card]:
        """Get list of held cards"""
        return [card for i, card in enumerate(self.cards) if self.held[i]]
    
    def get_unheld_indices(self) -> List[int]:
        """Get indices of cards that are not held"""
        return [i for i in range(len(self.held)) if not self.held[i]]


class VideoPokerGame:
    """Main video poker game engine with multihand support"""
    
    @staticmethod
    def _get_hand_dealing_order(num_hands: int) -> List[int]:
        """
        Get the correct dealing order for hands (bottom-left to top-right).
        
        For multi-hand video poker, grid hands are dealt from bottom-left to top-right:
        - Bottom row: left to right
        - Move up one row
        - Next row: left to right
        - Continue until top row
        - Top-right is dealt last
        
        Args:
            num_hands: Total number of hands (including base hand)
            
        Returns:
            List of hand indices in dealing order [0, ...]
        """
        if num_hands == 1:
            return [0]
        
        # Determine grid layout based on number of hands (matching renderer logic)
        num_grid_hands = num_hands - 1  # Exclude base hand
        
        if num_grid_hands <= 2:  # 3 hands total
            cols, rows = 1, 2
        elif num_grid_hands <= 4:  # 5 hands total
            cols, rows = 2, 2
        elif num_grid_hands <= 9:  # 10 hands total
            cols, rows = 3, 3
        else:  # Fallback (max is 10 hands)
            cols, rows = 3, 3
        
        # Build dealing order: base hand first, then grid hands bottom-to-top, left-to-right
        dealing_order = [0]  # Base hand is always first
        
        # Add grid hands in bottom-to-top, left-to-right order
        for row in range(rows - 1, -1, -1):  # Start from bottom row (rows-1) to top row (0)
            for col in range(cols):  # Left to right in each row
                grid_idx = row * cols + col
                if grid_idx < num_grid_hands:  # Don't exceed available grid hands
                    hand_idx = grid_idx + 1  # +1 because hand 0 is the base hand
                    dealing_order.append(hand_idx)
        
        return dealing_order
    
    def __init__(
        self,
        variant: str = "Deuces Wild",
        num_hands: int = 1,
        initial_dollars: float = 100.0,
        denomination: float = 0.25,
        ultimate_x: bool = False,
        super_triple_play: bool = False,
    ):
        """
        Initialize video poker game
        
        Args:
            variant: Game variant name
            num_hands: Number of hands to play (1, 3, 5, or 10)
            initial_dollars: Starting dollar amount (credits will be calculated based on denomination)
            denomination: Credit value in dollars (e.g., 0.25 = 25¢)
            ultimate_x: Whether to enable Ultimate X multiplier mode
            super_triple_play: Whether to enable Super Triple Play mode
        """
        self.variant = variant
        self.num_hands = num_hands
        self.playable_hands = num_hands  # Track how many hands can actually be played (limited by credits)
        self.denomination = denomination  # Credit value in dollars
        self.credits = int(initial_dollars / denomination)  # Calculate credits from dollar amount
        self.current_bet = 0
        
        # Initialize game components
        self.deck = Deck()
        self.super_triple_play = super_triple_play
        self.paytable: PayTable = get_paytable(variant, super_triple_play=super_triple_play)
        
        # Initialize hands
        self.hands: List[PokerHand] = [PokerHand(i) for i in range(num_hands)]
        
        # Initialize Ultimate X engine if enabled
        self.ultimate_x_enabled = ultimate_x
        if ultimate_x:
            from game.ultimate_x import UltimateXEngine
            self.ultimate_x_engine = UltimateXEngine()
            self.ultimate_x_engine.initialize(num_hands, variant)
        else:
            self.ultimate_x_engine = None
        
        # Game state
        self.state = GameState.IDLE
        
        # Credit count-up animation (casino-style)
        self.target_credits = self.credits  # Target credits after payout
        self.count_up_speed = 15  # Credits per second
        self.credit_accumulator = 0.0  # Float accumulator for fractional credits
        self.pending_payout = 0  # Total payout waiting to be counted up
        
        # Animated display values (separate from actual game state)
        self.displayed_win = 0  # Counted-up win amount shown to player
        self.displayed_credits = self.credits  # Counted-up credits shown to player
        self.win_accumulator = 0.0  # Float accumulator for fractional win
        self.credits_accumulator = 0.0  # Float accumulator for fractional credits display
        
        # Card animation state (casino-style card-by-card dealing)
        self.dealing_cards = False  # True when dealing animation is in progress
        self.cards_dealt = 0  # Total cards dealt across all hands
        self.card_deal_timer = 0.0  # Timer for next card
        self.card_deal_delay = 0.15  # Seconds between each card (casino speed)
        self.cards_to_deal = []  # Queue of cards to deal
        self.dealing_positions = []  # Queue of (hand_idx, card_pos) tuples for round-robin dealing
        self.current_dealing_step = 0  # Current index in dealing_positions
        self.animation_cards_queue = {}  # Dict: (hand_idx, card_pos) → Card object
        self.drawing_cards = False  # True when draw animation is in progress
        self.draw_card_timer = 0.0  # Timer for draw animation
        self.cards_to_replace = []  # List of (hand_idx, card_pos, new_card) tuples for draw
        self.animation_draw_queue = {}  # Dict: (hand_idx, card_pos) → Card object for draw
        
        # State transition delays (casino-style pacing)
        self.state_timer = 0.0  # General timer for state delays
        self.state_delay = 0.0  # How long to wait before transitioning
        
        # Statistics tracking (PHASE 1)
        self.session_stats = SessionStatistics()
        self.session_stats.variant_name = variant
        self.session_stats.num_hands = num_hands
        self.session_stats.denomination = denomination
        self.session_stats.starting_credits = self.credits  # Store calculated credits
        
        # Strategy advisor (PHASE 2)
        self.strategy_advisor = StrategyAdvisor(variant, game=self)
        self.strategy_advisor.enabled = False  # Disabled by default
        self.current_advice: Optional[StrategyAdvice] = None
        
        # Statistics (for future expansion)
        self.total_hands_played = 0
        self.total_won = 0
        
    def can_bet(self, amount: int) -> bool:
        """Check if player can place a bet (considering playable_hands)"""
        total_cost = self.get_total_bet_cost(amount, self.playable_hands)
        max_bet = self.paytable.get_max_bet()
        return self.credits >= total_cost and amount >= 1 and amount <= max_bet

    def get_bet_cost_per_hand(self, amount: Optional[int] = None) -> int:
        """Return actual credits charged per hand for a given displayed bet amount.

        Ultimate X charges a premium at max bet: displayed 5 credits costs 10 credits.
        """
        bet_amount = self.current_bet if amount is None else amount
        if bet_amount <= 0:
            return 0

        if self.ultimate_x_enabled and bet_amount == self.paytable.get_max_bet():
            return bet_amount * 2

        return bet_amount

    def get_total_bet_cost(self, amount: Optional[int] = None, hands: Optional[int] = None) -> int:
        """Return total credits charged for the selected bet and hand count."""
        hand_count = self.playable_hands if hands is None else hands
        return self.get_bet_cost_per_hand(amount) * max(0, hand_count)
    
    def place_bet(self, amount: int) -> bool:
        """
        Place a bet for the next hand (credits deducted when deal is pressed)
        
        Args:
            amount: Bet amount per hand (1-5 coins)
            
        Returns:
            True if bet was placed successfully
        """
        if not self.can_bet(amount):
            return False

        max_bet = self.paytable.get_max_bet()
        if self.super_triple_play and amount != max_bet:
            return False
        
        if self.state != GameState.IDLE:
            return False
        
        # Set bet amount (credits will be deducted when deal_initial is called)
        self.current_bet = amount
        self.state = GameState.BETTING
        
        # Calculate how many hands can be played with this bet amount
        cost_per_hand = self.get_bet_cost_per_hand(amount)
        self.playable_hands = min(self.num_hands, self.credits // cost_per_hand)
        
        # Ultimate X requires all hands to be playable (cannot play partial hands)
        if self.ultimate_x_enabled and amount == max_bet and self.playable_hands < self.num_hands:
            # Reset state - cannot place this bet
            self.state = GameState.IDLE
            self.current_bet = 0
            self.playable_hands = self.num_hands
            return False
        
        return True
    
    def bet_one(self) -> bool:
        """Cycle through bet amounts (1 to max, then back to 1)
        
        For Ultimate X and Super Triple Play: Always places maximum bet.
        """
        max_bet = self.paytable.get_max_bet()
        
        # For Ultimate X and Super Triple Play, always use max bet (no cycling)
        if self.ultimate_x_enabled or self.super_triple_play:
            if self.state == GameState.IDLE:
                return self.place_bet(max_bet)
            elif self.state == GameState.BETTING:
                # Already betting, just ensure max bet is set
                self.state = GameState.IDLE
                self.current_bet = 0
                return self.place_bet(max_bet)
            return False
        
        # Regular games: cycle through bet amounts (1 to max, then back to 1)
        if self.state == GameState.IDLE:
            # Start new bet at 1
            return self.place_bet(1)
        elif self.state == GameState.BETTING:
            # Cycle to next bet amount (or wrap back to 1)
            next_bet = self.current_bet + 1 if self.current_bet < max_bet else 1
            
            # Reset to IDLE and place new bet
            self.state = GameState.IDLE
            self.current_bet = 0
            return self.place_bet(next_bet)
        
        return False
    
    def max_bet(self) -> bool:
        """
        Place maximum bet (based on paytable)
        
        For regular games: If the player doesn't have enough credits to play all hands,
        automatically calculate how many hands can be played and set playable_hands accordingly.
        
        For Ultimate X: Requires enough credits to play ALL hands - cannot play partial hands.
        """
        max_bet = self.paytable.get_max_bet()
        
        if self.state in [GameState.IDLE, GameState.BETTING]:
            # Reset to IDLE if already betting
            if self.state == GameState.BETTING:
                self.state = GameState.IDLE
                self.current_bet = 0
            
            # Calculate how many hands can actually be played with current credits at max bet
            cost_per_hand = self.get_bet_cost_per_hand(max_bet)
            self.playable_hands = min(self.num_hands, self.credits // cost_per_hand)
            
            # If we can't afford at least 1 hand, return False
            if self.playable_hands < 1:
                self.playable_hands = self.num_hands  # Reset to full number
                return False
            
            # Ultimate X requires all hands to be playable (cannot play partial hands)
            if self.ultimate_x_enabled and self.playable_hands < self.num_hands:
                self.playable_hands = self.num_hands  # Reset to full number
                return False
            
            return self.place_bet(max_bet)
        
        return False
    
    def deal_initial(self) -> bool:
        """
        Deal initial 5 cards to all hands
        
        Base hand (hand 0): Always dealt card-by-card (casino style animation)
        Grid hands (multi-hand): Rendered face-down instantly without animation
        
        Only deducts credits for playable_hands. Non-playable hands are shown but grayed out.
        
        Returns:
            True if deal was successful
        """
        if self.state != GameState.BETTING:
            return False

        # Ultimate X round transition: apply prior hand's NEXT multipliers to NOW
        # at the start of a new dealt hand (max-bet Ultimate X only).
        if self.is_ultimate_x_active() and self.ultimate_x_engine is not None:
            self.ultimate_x_engine.advance_round()
        
        # Deduct credits for the bet (only for playable hands)
        total_cost = self.get_total_bet_cost(self.current_bet, self.playable_hands)
        self.credits -= total_cost
        
        # Reset deck and shuffle
        self.deck.reset()
        self.deck.shuffle()
        
        # Reset all hands
        for hand in self.hands:
            hand.reset()
        
        # Deal 5 cards from deck (all hands will receive the same initial cards)
        initial_cards = self.deck.deal(5)
        
        # Get proper dealing order (bottom-left to top-right for grid hands)
        hand_order = self._get_hand_dealing_order(self.num_hands)
        
        # Base hand (hand_idx 0) always gets animated card-by-card
        self.dealing_positions = []
        self.animation_cards_queue = {}
        
        for card_pos in range(5):
            self.dealing_positions.append((0, card_pos))
            self.animation_cards_queue[(0, card_pos)] = initial_cards[card_pos]
        
        # Initialize base hand with empty card list
        self.hands[0].cards = []
        
        # Multi-hand mode: Only populate playable grid hands with cards
        # Non-playable hands remain empty (will show as card backs)
        if self.num_hands > 1:
            for hand_idx in hand_order[1:]:  # Skip base hand (index 0)
                # Only deal cards to playable hands
                if hand_idx < self.playable_hands:
                    self.hands[hand_idx].cards = list(initial_cards)
                # Non-playable hands stay empty - they will render as card backs
        
        # Start dealing animation for base hand
        self.state = GameState.INITIAL_DEAL
        self.dealing_cards = True
        self.cards_dealt = 0
        self.card_deal_timer = 0.0
        self.current_dealing_step = 0
        
        return True
    
    def toggle_hold(self, card_index: int) -> bool:
        """
        Toggle hold status for a card in all hands
        
        Args:
            card_index: Index of card to toggle (0-4)
            
        Returns:
            True if hold was toggled (for sound feedback)
        """
        if self.state != GameState.HOLDING:
            return False
        
        # Toggle for all hands simultaneously
        for hand in self.hands:
            hand.toggle_hold(card_index)
        
        return True
    
    def draw(self) -> bool:
        """
        Draw replacement cards for playable hands only (with animation)
        
        Non-playable hands don't receive replacement cards.
        
        Returns:
            True if draw was successful
        """
        if self.state != GameState.HOLDING:
            return False

        self.state = GameState.DRAWING
        self.drawing_cards = True
        self.draw_card_timer = 0.0

        # In true multi-hand video poker, all hands share the same initial 5 cards,
        # then each hand draws from its own independent deck with those 5 cards removed.
        initial_cards = list(self.hands[0].cards) if self.hands else []
        initial_card_set = set(initial_cards)
        
        # Build list of positions needing replacement per hand
        # Format: (hand_idx, card_pos, new_card)
        self.cards_to_replace = []
        
        for hand_idx, hand in enumerate(self.hands):
            # Skip non-playable hands - they don't get replacement cards
            if hand_idx >= self.playable_hands:
                continue
            
            unheld_indices = hand.get_unheld_indices()
            
            if unheld_indices:
                # Build a fresh per-hand draw deck with initial cards removed
                draw_deck = Deck()
                draw_deck.shuffle()
                draw_deck.cards = [card for card in draw_deck.cards if card not in initial_card_set]

                # Deal replacement cards for this hand only
                replacement_cards = draw_deck.deal(len(unheld_indices))
                
                # Queue replacements in card-position order (not by unheld indices order)
                for i, card_pos in enumerate(sorted(unheld_indices)):
                    self.cards_to_replace.append((hand_idx, card_pos, replacement_cards[i]))
        
        # Build animation sequence (hand-by-hand, complete one hand before moving to next)
        # This creates the hand-by-hand animation matching real casino machines
        hand_order = self._get_hand_dealing_order(self.num_hands)
        
        # Get all unique card positions that need replacement
        card_positions_to_replace = sorted(set(p for _, p, _ in self.cards_to_replace))
        
        # Build dealing sequence: for each hand, deal its replacement cards left to right
        self.dealing_positions = []
        for hand_idx in hand_order:
            for card_pos in card_positions_to_replace:
                if (hand_idx, card_pos) in [(h, p) for h, p, _ in self.cards_to_replace]:
                    self.dealing_positions.append((hand_idx, card_pos))
        
        self.current_dealing_step = 0
        self.animation_draw_queue = {(h, p): c for h, p, c in self.cards_to_replace}
        
        # Animation will complete in update(), then evaluate
        return True

    def trigger_bonus_four_of_a_kind(self) -> bool:
        """Start a scripted round that guarantees a Four of a Kind style outcome.

        This is intended for kiosk demo/debug usage and mirrors slot-style bonus triggers.
        """
        if self.state == GameState.SHOWING_RESULTS:
            self.finish_round()

        if self.state not in [GameState.IDLE, GameState.BETTING]:
            return False

        if self.state == GameState.IDLE:
            target_bet = self.paytable.get_max_bet() if (self.ultimate_x_enabled or self.super_triple_play) else 1
            if not self.place_bet(target_bet):
                return False

        if not self.deal_initial():
            return False

        # Skip initial dealing animation so the forced hand appears immediately.
        self.skip_animations()
        if self.state != GameState.HOLDING:
            return False

        forced_cards = [
            Card('9', 'Spades'),
            Card('9', 'Hearts'),
            Card('9', 'Diamonds'),
            Card('9', 'Clubs'),
            Card('K', 'Spades'),
        ]

        for hand_idx in range(self.playable_hands):
            self.hands[hand_idx].cards = list(forced_cards)
            self.hands[hand_idx].held = [True, True, True, True, True]

        return self.draw()
    
    def is_ultimate_x_active(self) -> bool:
        """
        Check if Ultimate X is truly active (selected AND max bet placed)
        
        Returns:
            True if Ultimate X is enabled and max bet is placed, False otherwise
        """
        if not self.ultimate_x_enabled or self.ultimate_x_engine is None:
            return False
        
        max_bet = self.paytable.get_max_bet()
        return self.current_bet == max_bet
    
    def _evaluate_hands(self):
        """Evaluate playable hands and calculate payouts"""
        total_payout = 0
        
        # Choose evaluator based on variant
        if self.variant in ["Deuces Wild", "Full-Pay Deuces Wild", "NSUD Deuces Wild"]:
            evaluator = DeucesWildEvaluator
        else:
            evaluator = HandEvaluator
        
        # Only evaluate playable hands
        for i, hand in enumerate(self.hands):
            if i >= self.playable_hands:
                # Mark non-playable hands as skipped
                hand.final_hand_name = ""
                hand.payout = 0
                continue
            
            # Evaluate hand (evaluator returns variant-specific hand name)
            hand_name, hand_details = evaluator.evaluate(hand.cards, variant=self.variant)
            
            # Calculate payout
            hand.payout = self.paytable.get_payout(hand_name, self.current_bet, hand_details)
            total_payout += hand.payout
            
            # Only display winning hands (payout > 0)
            if hand.payout > 0:
                hand.final_hand_name = hand_name
                hand.final_hand_details = hand_details
            
            # Record in session statistics (PHASE 1) - record all hands evaluated
            self.session_stats.record_hand(hand_name, self.current_bet, hand.payout)
        
        # Apply Ultimate X multipliers only if max bet was placed
        if self.is_ultimate_x_active():
            # Create payouts dict for multiplier engine
            payouts = [hand.payout for hand in self.hands[:self.playable_hands]]
            multiplied_payouts = self.ultimate_x_engine.apply_multipliers(payouts)
            
            # Update hands with multiplied payouts and record next multipliers
            for i, new_payout in enumerate(multiplied_payouts):
                if i < self.playable_hands:
                    self.hands[i].payout = new_payout
            
            total_payout = sum(multiplied_payouts[:self.playable_hands])
            
            # Update next multipliers for all hands (winning hands set multipliers, losing hands reset to 1x)
            hand_results = [self.hands[i].final_hand_name for i in range(self.playable_hands)]
            self.ultimate_x_engine.update_next_multipliers(hand_results)
        
        # Set up credit count-up animation instead of instant add
        self.pending_payout = total_payout
        self.target_credits = self.credits + total_payout
        self.credit_accumulator = 0.0
        
        # Reset animated display values for this win
        self.displayed_win = 0  # Start win counter at 0
        self.displayed_credits = self.credits  # Start credits at current balance before win
        self.win_accumulator = 0.0
        self.credits_accumulator = 0.0
        
        self.total_won += total_payout
    
    def update(self, delta_time: float) -> Dict[str, bool]:
        """Update game state (for animations like credit count-up, card dealing)
        
        Args:
            delta_time: Time elapsed since last frame in seconds
            
        Returns:
            Dictionary with flags for sound triggers:
            - 'credit_tick': Play credit tick sound
            - 'card_deal': Play card dealing sound
            - 'card_draw': Play card draw sound
        """
        sounds = {'credit_tick': False, 'card_deal': False, 'card_draw': False}
        
        # Handle card dealing animation (INITIAL_DEAL state)
        if self.state == GameState.INITIAL_DEAL and self.dealing_cards:
            self.card_deal_timer += delta_time
            
            # Check if it's time to reveal next card
            if self.card_deal_timer >= self.card_deal_delay:
                self.card_deal_timer = 0.0
                
                # Place the next card from the dealing sequence
                if self.current_dealing_step < len(self.dealing_positions):
                    hand_idx, card_pos = self.dealing_positions[self.current_dealing_step]
                    card = self.animation_cards_queue[(hand_idx, card_pos)]
                    
                    # Ensure hand has space for this card position
                    while len(self.hands[hand_idx].cards) <= card_pos:
                        self.hands[hand_idx].cards.append(None)
                    
                    self.hands[hand_idx].cards[card_pos] = card
                    self.current_dealing_step += 1
                    self.cards_dealt += 1
                    sounds['card_deal'] = True
                
                # All cards dealt?
                if self.current_dealing_step >= len(self.dealing_positions):
                    self.dealing_cards = False
                    self.state = GameState.HOLDING
        
        # Handle card draw animation (DRAWING state)
        elif self.state == GameState.DRAWING and self.drawing_cards:
            self.card_deal_timer += delta_time
            
            # Initial delay before cards start being dealt
            if self.draw_card_timer < 0.3:  # 300ms delay to show discard animation
                self.draw_card_timer += delta_time
            # Then deal cards using same animation as initial deal
            elif self.card_deal_timer >= self.card_deal_delay:
                self.card_deal_timer = 0.0
                
                # Place the next replacement card
                if self.current_dealing_step < len(self.dealing_positions):
                    hand_idx, card_pos = self.dealing_positions[self.current_dealing_step]
                    card = self.animation_draw_queue[(hand_idx, card_pos)]
                    
                    # Replace the card
                    if card_pos < len(self.hands[hand_idx].cards):
                        self.hands[hand_idx].cards[card_pos] = card
                    
                    self.current_dealing_step += 1
                    sounds['card_deal'] = True
                
                # All replacement cards dealt?
                if self.current_dealing_step >= len(self.dealing_positions):
                    self.drawing_cards = False
                    sounds['card_draw'] = True
                    
                    # Now evaluate hands
                    self._evaluate_hands()
                    
                    # Start count-up animation if there's a payout
                    if self.pending_payout > 0:
                        self.state = GameState.COUNTING_UP
                    else:
                        self.state = GameState.SHOWING_RESULTS
                    
                    self.total_hands_played += 1
        
        # Handle credit count-up animation (COUNTING_UP state)
        elif self.state == GameState.COUNTING_UP:
            if self.pending_payout <= 0:
                # Count-up complete - ensure actual credits match target
                self.credits = self.target_credits
                self.state = GameState.SHOWING_RESULTS
                return sounds
            
            # Calculate credits to add this frame
            # Speed increases for larger payouts (casino-style)
            base_speed = self.count_up_speed
            if self.pending_payout > 1000:
                base_speed *= 10  # Much faster for big wins
            elif self.pending_payout > 100:
                base_speed *= 4  # Faster for decent wins
            elif self.pending_payout > 50:
                base_speed *= 2  # A bit faster for moderate wins
            
            # Add to both accumulators
            self.credit_accumulator += base_speed * delta_time
            self.win_accumulator += base_speed * delta_time
            self.credits_accumulator += base_speed * delta_time
            
            # Convert whole credits for actual game state
            credits_to_add = int(self.credit_accumulator)
            if credits_to_add > 0:
                # Don't exceed pending payout
                credits_to_add = min(credits_to_add, self.pending_payout)
                
                self.credits += credits_to_add
                self.pending_payout -= credits_to_add
                self.credit_accumulator -= credits_to_add
            
            # Convert whole credits for display values
            win_to_display = int(self.win_accumulator)
            if win_to_display > 0:
                # Get total win amount for this hand
                total_win = sum(h.payout for h in self.hands)
                # Don't exceed total win
                win_to_display = min(win_to_display, total_win)
                
                self.displayed_win = min(self.displayed_win + win_to_display, total_win)
                self.win_accumulator -= win_to_display
            
            credits_to_display = int(self.credits_accumulator)
            if credits_to_display > 0:
                # Get target total for display
                total_win = sum(h.payout for h in self.hands)
                # Don't exceed target
                credits_to_display = min(credits_to_display, total_win)
                
                self.displayed_credits = min(self.displayed_credits + credits_to_display, self.target_credits)
                self.credits_accumulator -= credits_to_display
            
            # Play tick sound when either display is updating
            if credits_to_add > 0:
                sounds['credit_tick'] = True
        
        return sounds
    
    def get_visible_card_count(self, hand_index: int = 0) -> int:
        """
        Get how many cards should be visible for a specific hand.
        
        During INITIAL_DEAL with hand-by-hand animation:
        - Hands are dealt one complete hand at a time (all 5 cards left to right)
        - This returns how many cards this specific hand has received so far
        
        Args:
            hand_index: Which hand to get visible card count for (0-based, defaults to base hand)
            
        Returns:
            Number of cards that should be displayed (0-5)
        """
        if self.state == GameState.INITIAL_DEAL and self.dealing_cards:
            # Count how many cards of this hand have been dealt
            # dealing_positions contains (hand_idx, card_pos) tuples in dealing order
            visible = 0
            for dealt_hand_idx, dealt_card_pos in self.dealing_positions[:self.current_dealing_step]:
                if dealt_hand_idx == hand_index:
                    visible += 1
            return visible
        
        if self.state == GameState.DRAWING and self.drawing_cards:
            # During draw, return current card count (already placed cards stay visible)
            return len(self.hands[hand_index].cards)
        
        # All cards visible in other states
        return 5
    
    def is_animating(self) -> bool:
        """Check if any animation is in progress"""
        return (self.dealing_cards or self.drawing_cards or 
                self.state == GameState.COUNTING_UP)
    
    def skip_animations(self):
        """Skip all current animations (for quick play)"""
        # Skip card dealing
        if self.dealing_cards:
            self.dealing_cards = False
            
            # Ensure all cards are placed on hands
            for hand_idx, card_pos in self.dealing_positions:
                hand = self.hands[hand_idx]
                card = self.animation_cards_queue[(hand_idx, card_pos)]
                
                # Ensure hand has space for this card position
                while len(hand.cards) <= card_pos:
                    hand.cards.append(None)
                
                hand.cards[card_pos] = card
            
            self.current_dealing_step = len(self.dealing_positions)
            self.cards_dealt = self.current_dealing_step
            
            if self.state == GameState.INITIAL_DEAL:
                self.state = GameState.HOLDING
        
        # Skip card drawing
        if self.drawing_cards:
            self.drawing_cards = False
            
            # Place all replacement cards
            for hand_idx, card_pos, card in self.cards_to_replace:
                if card_pos < len(self.hands[hand_idx].cards):
                    self.hands[hand_idx].cards[card_pos] = card
            
            if self.state == GameState.DRAWING:
                # Evaluate immediately
                self._evaluate_hands()
                if self.pending_payout > 0:
                    self.state = GameState.COUNTING_UP
                else:
                    self.state = GameState.SHOWING_RESULTS
                self.total_hands_played += 1
            if self.state == GameState.DRAWING:
                # Evaluate immediately
                self._evaluate_hands()
                if self.pending_payout > 0:
                    self.state = GameState.COUNTING_UP
                else:
                    self.state = GameState.SHOWING_RESULTS
                self.total_hands_played += 1
        
        # Skip credit count-up
        if self.state == GameState.COUNTING_UP:
            self.credits = self.target_credits
            self.pending_payout = 0
            self.credit_accumulator = 0.0
            self.state = GameState.SHOWING_RESULTS
    
    def finish_round(self):
        """Finish current round and return to idle state"""
        # Skip any animations in progress
        if self.is_animating():
            self.skip_animations()
        
        if self.state != GameState.SHOWING_RESULTS:
            return
        
        self.current_bet = 0
        
        # Check if player has credits to continue
        if self.credits <= 0:
            self.state = GameState.GAME_OVER
        else:
            self.state = GameState.IDLE
    
    def get_total_payout(self) -> int:
        """Get total payout for current round"""
        return sum(hand.payout for hand in self.hands)
    
    def get_winning_hands(self) -> List[PokerHand]:
        """Get list of hands that won"""
        return [hand for hand in self.hands if hand.payout > 0]
    
    def change_variant(self, variant: str):
        """Change game variant (must be in IDLE state)"""
        if self.state == GameState.IDLE:
            self.variant = variant
            self.deck = Deck()
            self.paytable = get_paytable(variant, super_triple_play=self.super_triple_play)
    
    def change_num_hands(self, num_hands: int):
        """Change number of hands (must be in IDLE state)"""
        allowed_hands = [3, 5, 10] if self.super_triple_play else [1, 3, 5, 10]
        if self.state == GameState.IDLE and num_hands in allowed_hands:
            self.num_hands = num_hands
            self.hands = [PokerHand(i) for i in range(num_hands)]
    
    def add_credits(self, amount: int):
        """Add credits (for testing or cash-in)"""
        self.credits += amount
    
    def cashout(self) -> int:
        """
        Cash out current credits
        
        Returns:
            Number of credits cashed out
        """
        if self.state != GameState.IDLE:
            return 0
        
        amount = self.credits
        self.credits = 0
        self.state = GameState.GAME_OVER
        
        # Finalize session statistics (PHASE 1)
        self.session_stats.ending_credits = 0
        self.session_stats.end_session()
        
        # TODO: Trigger ticket printer here when hardware is connected
        # printer.print_ticket(amount)
        
        return amount
    
    def get_session_stats(self) -> Dict:
        """
        Get current session statistics summary
        
        Returns:
            Dict with session summary (compatible with UI display)
        """
        return self.session_stats.get_summary()
    
    def get_session_stats_detailed(self) -> Dict:
        """
        Get detailed session statistics including hand breakdown
        
        Returns:
            Dict with comprehensive statistics
        """
        return self.session_stats.get_detailed_summary()
    
    def get_strategy_advice(self) -> Optional[StrategyAdvice]:
        """
        Get current play recommendation during holding phase
        
        Returns:
            StrategyAdvice with recommendation, or None if not available
        """
        if not self.strategy_advisor.enabled:
            return None
        
        if self.state != GameState.HOLDING:
            return None
        
        # Get cards from first hand (all hands start the same)
        if not self.hands or not self.hands[0].cards:
            return None
        
        cards = self.hands[0].cards
        holds = self.hands[0].held
        
        if len(cards) < 5 or len(holds) < 5:
            return None
        
        # Get recommendation
        advice = self.strategy_advisor.get_recommendation(cards, holds)
        self.current_advice = advice
        return advice
    
    def set_strategy_advisor_enabled(self, enabled: bool):
        """
        Enable/disable strategy advisor
        
        Args:
            enabled: True to show recommendations
        """
        self.strategy_advisor.set_enabled(enabled)
    
    def set_strategy_advisor_warn_mode(self, warn_mode: bool):
        """
        Set strategy advisor display mode
        
        Args:
            warn_mode: True = show only on errors, False = always show
        """
        self.strategy_advisor.set_warn_mode(warn_mode)
    
    def save_session_stats(self, filepath: str) -> bool:
        """
        Save session statistics to JSON file
        
        Args:
            filepath: Path to save JSON file
            
        Returns:
            True if successful
        """
        return self.session_stats.save_to_json(filepath)
    
    def reset_game(self, initial_credits: int = 100):
        """Reset game to initial state"""
        self.credits = initial_credits
        self.current_bet = 0
        self.state = GameState.IDLE
        self.total_hands_played = 0
        self.total_won = 0
        
    def cycle_denomination(self):
        """Cycle through available denominations"""
        # Standard arcade denominations
        denominations = [0.05, 0.10, 0.25, 0.50, 1.00]
        
        # Find current denomination in list
        try:
            current_idx = denominations.index(self.denomination)
            # Move to next denomination (wrap around)
            next_idx = (current_idx + 1) % len(denominations)
            self.denomination = denominations[next_idx]
        except ValueError:
            # Current denomination not in list, default to 0.25
            self.denomination = 0.25
        
        print(f"Denomination changed to: ${self.denomination:.2f}")
        return self.denomination
        
        for hand in self.hands:
            hand.reset()
