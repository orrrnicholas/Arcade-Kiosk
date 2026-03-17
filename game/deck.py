"""
Card and Deck classes for Video Poker
Handles card representation and deck operations
"""
import random
from typing import List, Tuple


class Card:
    """Represents a single playing card"""
    
    RANKS = ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K', 'A', 'Joker']
    SUITS = ['Hearts', 'Diamonds', 'Clubs', 'Spades', 'Joker']
    
    # Unicode symbols for suits (for display)
    SUIT_SYMBOLS = {
        'Hearts': '♥',
        'Diamonds': '♦',
        'Clubs': '♣',
        'Spades': '♠',
        'Joker': '🃏'
    }
    
    # Suit colors for display
    SUIT_COLORS = {
        'Hearts': (255, 0, 0),
        'Diamonds': (255, 0, 0),
        'Clubs': (0, 0, 0),
        'Spades': (0, 0, 0),
        'Joker': (0, 0, 0)
    }
    
    def __init__(self, rank: str, suit: str):
        """
        Initialize a card
        
        Args:
            rank: Card rank (2-10, J, Q, K, A)
            suit: Card suit (Hearts, Diamonds, Clubs, Spades)
        """
        if rank not in self.RANKS:
            raise ValueError(f"Invalid rank: {rank}")
        if suit not in self.SUITS:
            raise ValueError(f"Invalid suit: {suit}")
            
        self.rank = rank
        self.suit = suit
        
    @property
    def value(self) -> int:
        """Get numerical value of card (for comparison)"""
        if self.rank == 'Joker':
            return 0
        return self.RANKS.index(self.rank) + 2
    
    @property
    def symbol(self) -> str:
        """Get suit symbol for display"""
        return self.SUIT_SYMBOLS[self.suit]
    
    @property
    def color(self) -> Tuple[int, int, int]:
        """Get RGB color for the suit"""
        return self.SUIT_COLORS[self.suit]
    
    def __str__(self) -> str:
        return f"{self.rank}{self.symbol}"
    
    def __repr__(self) -> str:
        return f"Card({self.rank}, {self.suit})"
    
    def __eq__(self, other) -> bool:
        if not isinstance(other, Card):
            return False
        return self.rank == other.rank and self.suit == other.suit
    
    def __hash__(self):
        return hash((self.rank, self.suit))


class Deck:
    """Represents a deck of 52 playing cards"""
    
    def __init__(self, include_joker: bool = False):
        """Initialize a deck (52 cards by default, 53 with optional Joker)"""
        self.cards: List[Card] = []
        self.include_joker = include_joker
        self.reset()
    
    def reset(self):
        """Create a fresh deck with all 52 cards"""
        self.cards = [
            Card(rank, suit) 
            for suit in ['Hearts', 'Diamonds', 'Clubs', 'Spades']
            for rank in Card.RANKS[:-1]
        ]

        if self.include_joker:
            self.cards.append(Card('Joker', 'Joker'))
        
    def shuffle(self):
        """Shuffle the deck"""
        random.shuffle(self.cards)
    
    def deal(self, count: int = 1) -> List[Card]:
        """
        Deal cards from the deck
        
        Args:
            count: Number of cards to deal
            
        Returns:
            List of dealt cards
        """
        if count > len(self.cards):
            raise ValueError(f"Not enough cards in deck. Requested {count}, have {len(self.cards)}")
        
        dealt_cards = self.cards[:count]
        self.cards = self.cards[count:]
        return dealt_cards
    
    def cards_remaining(self) -> int:
        """Get number of cards remaining in deck"""
        return len(self.cards)
    
    def __len__(self) -> int:
        return len(self.cards)
    
    def __str__(self) -> str:
        return f"Deck({len(self.cards)} cards remaining)"
