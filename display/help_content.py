"""
Professional Casino-Authentic Help Content System

Provides detailed game-specific help text, hand rankings, strategy tips,
and image references for all game variants.
"""
from typing import Dict, List, Tuple, Optional
from enum import Enum
from copy import deepcopy


class HelpSection(Enum):
    """Help screen sections"""
    OVERVIEW = "overview"
    OBJECTIVE = "objective"
    GAMEPLAY = "gameplay"
    HAND_RANKINGS = "hand_rankings"
    BETTING = "betting"
    PAYOUTS = "payouts"
    STRATEGY_TIPS = "strategy_tips"
    CONTROLS = "controls"
    SPECIAL_FEATURES = "special_features"


class CasinoHelpContent:
    """Professional casino help content provider"""
    
    # ============================================================================
    # POKER VARIANT HELP CONTENT
    # ============================================================================
    
    POKER_COMMON = {
        HelpSection.OBJECTIVE: [
            "VIDEO POKER combines the excitement of slots with the strategy of poker.",
            "",
            "Your goal: Create the best possible 5-card poker hand.",
            "",
            "• Deal initial 5 cards",
            "• Choose which cards to HOLD",
            "• Draw replacements for discarded cards",
            "• Get paid for winning poker hands",
        ],
        HelpSection.GAMEPLAY: [
            "1. PLACE YOUR BET",
            "   Use BET ONE to increase bet (1-5 credits per hand)",
            "   Or press BET MAX to bet maximum automatically",
            "",
            "2. DEAL INITIAL CARDS",
            "   Press DEAL to receive your 5 cards",
            "",
            "3. SELECT CARDS TO HOLD",
            "   Tap cards or press HOLD buttons (1-5)",
            "   Held cards stay, others are replaced",
            "",
            "4. DRAW NEW CARDS",
            "   Press DEAL/DRAW to replace discarded cards",
            "",
            "5. GET PAID",
            "   Winning hands pay according to paytable",
            "   Credits added automatically",
        ],
        HelpSection.CONTROLS: [
            "HOLD 1-5: Select/deselect cards to hold",
            "BET ONE: Increase bet by 1 credit",
            "BET MAX: Bet maximum and deal",
            "DEAL/DRAW: Deal cards or draw replacements",
            "PAYS: View detailed paytable",
            "HELP: Show this help screen",
            "MORE GAMES: Return to game menu",
        ],
    }
    
    JACKS_OR_BETTER_HELP = {
        HelpSection.OVERVIEW: [
            "JACKS OR BETTER - Classic Video Poker",
            "",
            "The original and most popular video poker variant.",
            "Minimum paying hand: Pair of Jacks or better",
            "",
            "• Simple hand rankings",
            "• Generous paytable",
            "• Best for beginners",
            "• Up to 99.54% RTP with perfect play",
        ],
        HelpSection.HAND_RANKINGS: [
            ("Royal Flush", "A♠ K♠ Q♠ J♠ 10♠", "800:1 (5 coins)"),
            ("Straight Flush", "9♥ 8♥ 7♥ 6♥ 5♥", "50:1"),
            ("Four of a Kind", "7♣ 7♦ 7♥ 7♠ K♣", "25:1"),
            ("Full House", "Q♠ Q♥ Q♦ 3♣ 3♦", "9:1"),
            ("Flush", "J♦ 9♦ 7♦ 4♦ 2♦", "6:1"),
            ("Straight", "10♠ 9♥ 8♣ 7♦ 6♠", "4:1"),
            ("Three of a Kind", "5♥ 5♦ 5♣ K♠ 8♦", "3:1"),
            ("Two Pair", "K♣ K♦ 7♥ 7♠ A♠", "2:1"),
            ("Jacks or Better", "J♠ J♥ 8♣ 5♦ 2♠", "1:1"),
        ],
        HelpSection.STRATEGY_TIPS: [
            "BASIC STRATEGY:",
            "",
            "1. Always hold Royal Flush, Straight Flush, or Four of a Kind",
            "2. Hold Four to a Royal Flush",
            "3. Hold Full House, Flush, or Straight",
            "4. Hold Three of a Kind",
            "5. Hold Four to a Straight Flush",
            "6. Hold Two Pair",
            "7. Hold High Pair (Jacks or better)",
            "8. Hold Three to a Royal Flush",
            "9. Hold Four to a Flush",
            "10. Hold Low Pair (10s or lower)",
            "",
            "MAX BET BONUS: Always bet 5 coins!",
            "Royal Flush pays 800:1 with max bet (4000 coins)",
            "Only 250:1 with less than max bet",
        ],
        HelpSection.PAYOUTS: [
            "FULL-PAY JACKS OR BETTER (9/6)",
            "",
            "Coins Bet:        1    2    3    4    5",
            "Royal Flush:    250  500  750 1000 4000",
            "Straight Flush:  50  100  150  200  250",
            "Four of a Kind:  25   50   75  100  125",
            "Full House:       9   18   27   36   45",
            "Flush:            6   12   18   24   30",
            "Straight:         4    8   12   16   20",
            "Three of a Kind:  3    6    9   12   15",
            "Two Pair:         2    4    6    8   10",
            "Jacks or Better:  1    2    3    4    5",
        ],
    }
    
    DEUCES_WILD_HELP = {
        HelpSection.OVERVIEW: [
            "DEUCES WILD - Wild Card Video Poker",
            "",
            "All 2s (Deuces) are WILD cards!",
            "Substitutes for any card to make winning hands.",
            "",
            "• Four wild cards (2♠ 2♥ 2♦ 2♣)",
            "• Different hand rankings",
            "• Natural Royal Flush vs Wild Royal Flush",
            "• Minimum hand: Three of a Kind",
            "• Up to 100.76% RTP with perfect play",
        ],
        HelpSection.HAND_RANKINGS: [
            ("Natural Royal Flush", "A♠ K♠ Q♠ J♠ 10♠ (no wilds)", "800:1 (5 coins)"),
            ("Four Deuces", "2♠ 2♥ 2♦ 2♣ + any card", "200:1"),
            ("Wild Royal Flush", "A♠ K♠ Q♠ J♠ 2♦ (with wild)", "25:1"),
            ("Five of a Kind", "K♥ K♦ K♣ K♠ 2♠", "15:1"),
            ("Straight Flush", "10♥ 9♥ 8♥ 7♥ 2♣ (with wild)", "9:1"),
            ("Four of a Kind", "8♣ 8♦ 8♥ 8♠ + any", "5:1"),
            ("Full House", "J♠ J♥ J♦ 3♣ 3♦", "3:1"),
            ("Flush", "K♦ 9♦ 7♦ 4♦ 2♦", "2:1"),
            ("Straight", "10♠ 9♥ 8♣ 7♦ 6♠", "2:1"),
            ("Three of a Kind", "5♥ 5♦ 5♣ + any two", "1:1"),
        ],
        HelpSection.STRATEGY_TIPS: [
            "DEUCE STRATEGY:",
            "",
            "WITH NO DEUCES:",
            "• Hold paying hands (3 of a kind or better)",
            "• Hold 4 to Royal Flush",
            "• Hold 3 to Royal Flush",
            "• Hold pairs only if no better draw",
            "",
            "WITH ONE DEUCE:",
            "• Hold 4 to Royal Flush (with deuce)",
            "• Hold paying hands (3 of a kind minimum)",
            "• Hold 4 to Straight Flush",
            "• Keep deuce only if no better options",
            "",
            "WITH TWO DEUCES:",
            "• Hold 4 to Royal Flush",
            "• Hold 4 or 5 of a kind (made)",
            "• Hold both deuces for draw",
            "",
            "WITH THREE OR FOUR DEUCES:",
            "• ALWAYS HOLD ALL DEUCES",
            "• Draw for Royal Flush or Five of a Kind",
        ],
    }
    
    DOUBLE_BONUS_HELP = {
        HelpSection.OVERVIEW: [
            "DOUBLE BONUS POKER",
            "",
            "Enhanced payouts for Four of a Kind!",
            "Bonus payments based on rank of quads.",
            "",
            "• Four Aces: 160:1",
            "• Four 2s, 3s, 4s: 80:1",
            "• Four 5s through Kings: 50:1",
            "• Reduced Full House/Flush payouts",
            "• Higher variance, bigger wins",
        ],
        HelpSection.HAND_RANKINGS: [
            ("Royal Flush", "A♠ K♠ Q♠ J♠ 10♠", "800:1 (5 coins)"),
            ("Straight Flush", "9♥ 8♥ 7♥ 6♥ 5♥", "50:1"),
            ("Four Aces", "A♣ A♦ A♥ A♠ + any", "160:1"),
            ("Four 2-4", "3♣ 3♦ 3♥ 3♠ + any", "80:1"),
            ("Four 5-K", "K♣ K♦ K♥ K♠ + any", "50:1"),
            ("Full House", "Q♠ Q♥ Q♦ 3♣ 3♦", "10:1"),
            ("Flush", "J♦ 9♦ 7♦ 4♦ 2♦", "7:1"),
            ("Straight", "10♠ 9♥ 8♣ 7♦ 6♠", "5:1"),
            ("Three of a Kind", "5♥ 5♦ 5♣ K♠ 8♦", "3:1"),
            ("Two Pair", "K♣ K♦ 7♥ 7♠ A♠", "1:1"),
            ("Jacks or Better", "J♠ J♥ 8♣ 5♦ 2♠", "1:1"),
        ],
        HelpSection.STRATEGY_TIPS: [
            "BONUS HUNTING STRATEGY:",
            "",
            "• Chase Four of a Kind more aggressively",
            "• Hold single high cards more often",
            "• Break up low pairs for 4-card straights",
            "• Prioritize Ace-high draws",
            "• Break Full House to draw for Quads (rare)",
            "",
            "KICKER CONSIDERATIONS:",
            "• Aces are more valuable (160x payout)",
            "• Hold Ace kickers when possible",
            "• 2-4 quads pay well (80x)",
            "",
            "This is a higher variance game - expect",
            "more losing streaks but bigger wins!",
        ],
    }
    
    DOUBLE_DOUBLE_BONUS_HELP = {
        HelpSection.OVERVIEW: [
            "DOUBLE DOUBLE BONUS POKER",
            "",
            "MAXIMUM Four of a Kind payouts!",
            "Kicker cards matter for bonus payouts.",
            "",
            "• Four Aces + 2-4 kicker: 400:1",
            "• Four 2-4 + A-4 kicker: 160:1",
            "• Four Aces (no bonus kicker): 160:1",
            "• Even higher variance",
            "• Massive win potential",
        ],
        HelpSection.HAND_RANKINGS: [
            ("Royal Flush", "A♠ K♠ Q♠ J♠ 10♠", "800:1 (5 coins)"),
            ("Straight Flush", "9♥ 8♥ 7♥ 6♥ 5♥", "50:1"),
            ("Four Aces + 2-4", "A♣ A♦ A♥ A♠ 3♦", "400:1"),
            ("Four 2-4 + A-4", "2♣ 2♦ 2♥ 2♠ A♦", "160:1"),
            ("Four Aces", "A♣ A♦ A♥ A♠ 8♦", "160:1"),
            ("Four 2-4", "3♣ 3♦ 3♥ 3♠ 9♦", "80:1"),
            ("Four 5-K", "K♣ K♦ K♥ K♠ Q♦", "50:1"),
            ("Full House", "Q♠ Q♥ Q♦ 3♣ 3♦", "9:1"),
            ("Flush", "J♦ 9♦ 7♦ 4♦ 2♦", "6:1"),
            ("Straight", "10♠ 9♥ 8♣ 7♦ 6♠", "4:1"),
            ("Three of a Kind", "5♥ 5♦ 5♣ K♠ 8♦", "3:1"),
            ("Two Pair", "K♣ K♦ 7♥ 7♠ A♠", "1:1"),
            ("Jacks or Better", "J♠ J♥ 8♣ 5♦ 2♠", "1:1"),
        ],
        HelpSection.STRATEGY_TIPS: [
            "KICKER STRATEGY:",
            "",
            "ALWAYS CONSIDER THE KICKER!",
            "",
            "• Four Aces with 2, 3, or 4 = 400x",
            "• Four 2-4 with A, 2, 3, or 4 = 160x",
            "• Hold kicker cards (2-4) with pairs",
            "• Aces are premium - hold with pairs",
            "",
            "AGGRESSIVE PLAY:",
            "• Break Two Pair for Aces",
            "• Hold single Aces aggressively",
            "• Don't break made Straights/Flushes",
            "",
            "HIGHEST VARIANCE VIDEO POKER:",
            "Big bankroll swings are normal.",
            "Monster payouts make up for losses!",
        ],
    }
    
    # ============================================================================
    # MULTIHAND HELP CONTENT
    # ============================================================================
    
    MULTIHAND_HELP = {
        HelpSection.SPECIAL_FEATURES: [
            "MULTI-HAND VIDEO POKER",
            "",
            "Play 3, 5, or 10 hands simultaneously!",
            "",
            "HOW IT WORKS:",
            "",
            "1. All hands start with the SAME 5 cards",
            "",
            "2. Select which cards to HOLD",
            "   (same holds apply to all hands)",
            "",
            "3. Each hand draws from its own 47-card deck",
            "   (different replacement cards per hand)",
            "",
            "4. Each hand is evaluated independently",
            "",
            "5. Total win = sum of all hand payouts",
            "",
            "STRATEGY DIFFERENCES:",
            "• More conservative hold strategy",
            "• Focus on expected value across all hands",
            "• Less variance than single hand",
            "• More consistent results",
        ],
    }
    
    # ============================================================================
    # ULTIMATE X HELP CONTENT
    # ============================================================================
    
    ULTIMATE_X_HELP = {
        HelpSection.SPECIAL_FEATURES: [
            "ULTIMATE X® VIDEO POKER",
            "",
            "WIN MULTIPLIERS on your NEXT hand!",
            "",
            "HOW IT WORKS:",
            "",
            "• Costs 2x the normal bet (MUST bet max)",
            "• Win a hand = Get multiplier for NEXT hand",
            "• Multipliers: 2X up to 12X (hand dependent)",
            "• Multipliers carry over to next hand",
            "",
            "PAYS SCREEN:",
            "• Full Ultimate X multiplier table is shown in PAYS",
            "",
            "IMPORTANT:",
            "• Always bet MAXIMUM (only way to activate)",
            "• Multipliers apply to BASE payout",
            "• Must play winning hand to get multiplier",
            "• Multipliers shown NEXT to each hand",
            "",
            "DISPLAY:",
            "• Yellow numbers = Active multipliers",
            "• Gray numbers = Inactive (need max bet)",
            "• \"NEXT 4X\" = Next hand will pay 4X",
        ],
        HelpSection.STRATEGY_TIPS: [
            "ULTIMATE X STRATEGY:",
            "",
            "ALWAYS BET MAXIMUM - It's required!",
            "",
            "• Play more conservatively",
            "• Multipliers increase expected value",
            "• Don't chase multipliers",
            "• Stick to basic strategy",
            "",
            "WITH ACTIVE MULTIPLIERS:",
            "• Even more conservative",
            "• Don't break paying hands",
            "• Take guaranteed pays",
            "",
            "Ultimate X adds about 97% to your action.",
            "Higher cost but huge multiplier potential!",
        ],
    }
    
    # ============================================================================
    # SLOT MACHINE HELP CONTENT
    # ============================================================================
    
    PINBALL_SLOTS_HELP = {
        HelpSection.OVERVIEW: [
            "PINBALL BONUS SLOTS",
            "",
            "Classic 3-reel slot with interactive pinball bonus!",
            "",
            "• 3 reels, single center payline",
            "• Traditional fruit symbols",
            "• Bonus trigger on 3rd reel PINBALL",
            "• Interactive pinball bonus game",
            "• Variable bet: 1, 2, or 3 credits",
        ],
        HelpSection.GAMEPLAY: [
            "REGULAR PLAY:",
            "",
            "1. SELECT YOUR BET",
            "   BET ONE: 1, 2, or 3 credits",
            "   BET MAX: Bet 3 and spin",
            "",
            "2. SPIN THE REELS",
            "   Press DEAL to spin",
            "   Reels stop left to right",
            "",
            "3. LINE PAYS",
            "   Match 3 symbols on center line",
            "   Instant credit award",
            "",
            "4. PINBALL BONUS TRIGGER",
            "   3rd reel PINBALL = Bonus round!",
            "   Guaranteed every spin (when conditions met)",
        ],
        HelpSection.SPECIAL_FEATURES: [
            "PINBALL BONUS ROUND",
            "",
            "When 3rd reel shows PINBALL:",
            "",
            "1. Enter pinball bonus game",
            "",
            "2. Shoot pinball into lit pockets",
            "   • Press DEAL to launch ball",
            "   • Ball lands in random lit pocket",
            "",
            "3. WIN POCKET AWARDS:",
            "   • Credits (C): Instant credit awards",
            "   • Bonus (B): Larger jackpot awards",
            "   • Values from 5 to 1000 credits",
            "",
            "4. Multiple shots based on bet:",
            "   Bet 1: ??? shots",
            "   Bet 2: ??? shots",
            "   Bet 3: ??? shots",
            "",
            "5. Total all pocket wins",
            "",
            "BONUS STRATEGY:",
            "• Higher bets = more shots",
            "• Each shot is independent",
            "• Bigger pockets are rarer",
        ],
        HelpSection.PAYOUTS: [
            "PAYS SCREEN:",
            "• Full paytable with line pays and bonus pocket values",
            "• Use the PAYS button to view detailed payout tables",
        ],
        HelpSection.CONTROLS: [
            "BET ONE: Cycle bet amount (1→2→3→1)",
            "BET MAX: Bet 3 credits and spin",
            "DEAL: Spin reels / Launch pinball",
            "PAYS: View paytable",
            "HELP: Show this screen",
            "MORE GAMES: Return to menu",
        ],
        HelpSection.STRATEGY_TIPS: [
            "SLOT STRATEGY:",
            "",
            "• Slots are pure luck - no skill involved",
            "• Higher bets don't change RTP",
            "• Bonus round is the main feature",
            "",
            "BET SELECTION:",
            "• Bet 3 for maximum bonus shots",
            "• Bet 1 to conserve bankroll",
            "• All bets have similar RTP (~98%)",
            "",
            "BONUS TIPS:",
            "• Take your time - enjoy the bonus",
            "• Each shot is independent",
            "• Rare pockets pay huge but seldom hit",
            "",
            "BANKROLL MANAGEMENT:",
            "• Set a loss limit before playing",
            "• Slots are high variance",
            "• Play for entertainment, not profit",
        ],
    }

    BLACK_STALLION_SLOTS_HELP = {
        HelpSection.OVERVIEW: [
            "BLACK STALLION SLOTS",
            "",
            "5-reel slot with 40 paylines and Hinge Wilds.",
            "",
            "• 5 reels x 3 rows",
            "• 40 paylines",
            "• 1-cent denomination",
            "• Max bet: 400 credits ($4.00)",
            "• Three 7 symbols: RED7, BLUE7, BLACK7",
            "• Hinge Wilds can cascade across chained hinges",
            "• Max-bet top award available on qualifying symbol pattern",
        ],
        HelpSection.GAMEPLAY: [
            "REGULAR PLAY:",
            "",
            "1. SELECT BET",
            "   BET ONE cycles through line/multiplier combinations",
            "   BET MAX sets 40 lines x 10x (400 credits)",
            "",
            "2. SPIN REELS",
            "   Press DEAL to spin",
            "   Reels stop left to right",
            "",
            "3. HINGE WILDS",
            "   Hinges appear between reels on random rows",
            "   STALLION adjacent to hinge triggers a transformation",
            "   Across-hinge symbol becomes STALLION (WILD stays WILD)",
            "   Chained hinges can continue transforming across the row",
            "",
            "4. PAYLINE EVALUATION",
            "   Active lines are evaluated left-to-right",
            "   Line wins are multiplied by your bet multiplier",
            "   Each WILD substituting in a win multiplies that line by 2x",
            "   If hinge transforms do not improve a line, original line pay is used",
        ],
        HelpSection.SPECIAL_FEATURES: [
            "HINGE WILDS FEATURE",
            "",
            "When a hinge appears between two reels:",
            "",
            "• If STALLION is next to hinge, feature triggers",
            "• Opposite symbol becomes STALLION",
            "• Opposite WILD remains WILD",
            "• Multiple hinges on one row can chain for cascading transforms",
            "• WILD does not independently trigger hinge transforms",
            "",
            "ANIMATION NOTES:",
            "• Hinges animate one-by-one in succession",
            "• Brief pause between flips increases suspense",
        ],
        HelpSection.PAYOUTS: [
            "PAYS SCREEN:",
            "• Shows Black Stallion line pays and max-bet top award",
            "• Base line pays are multiplied by your bet multiplier",
            "• 7 pays are differentiated by color and mixed 7 combinations",
            "• STALLION substitutes for all symbols except WILD",
            "• WILD substitutions add 2x each on that winning line",
            "• 40 active lines at max lines setting",
        ],
        HelpSection.CONTROLS: [
            "BET ONE: Increase wager pattern",
            "BET MAX: 40 lines x 10x and spin",
            "DEAL: Spin reels",
            "PAYS: View Black Stallion paytable",
            "HELP: Show this screen",
            "MORE GAMES: Return to menu",
        ],
        HelpSection.STRATEGY_TIPS: [
            "BLACK STALLION TIPS:",
            "",
            "• Hinge Wilds add volatility to outcomes",
            "• More active lines improve hit frequency",
            "• Higher multiplier increases both wins and variance",
            "• Top award requires max bet and exact reel pattern",
            "• Use a bankroll plan for 400-credit max-bet sessions",
        ],
    }
    
    @classmethod
    def get_help_content(cls, game) -> Dict[HelpSection, List]:
        """Get help content for specific game variant"""
        variant = game.variant
        num_hands = game.num_hands
        ultimate_x_enabled = getattr(game, 'ultimate_x_enabled', False)
        game_type = getattr(game, 'GAME_TYPE', 'VIDEO_POKER')
        
        # Start with common sections
        content = {}
        
        # Handle slot machines
        if game_type == 'SLOTS':
            if str(variant).strip().lower() == 'black stallion':
                return deepcopy(cls.BLACK_STALLION_SLOTS_HELP)
            return deepcopy(cls.PINBALL_SLOTS_HELP)
        
        # Video poker variants
        variant_help = deepcopy(cls._get_variant_specific_help(variant))
        content.update(variant_help)
        
        # Add common poker sections
        for section in [HelpSection.OBJECTIVE, HelpSection.GAMEPLAY, HelpSection.CONTROLS]:
            if section not in content:
                content[section] = deepcopy(cls.POKER_COMMON.get(section, []))
        
        # Add multihand content if applicable
        if num_hands > 1:
            content[HelpSection.SPECIAL_FEATURES] = deepcopy(cls.MULTIHAND_HELP[HelpSection.SPECIAL_FEATURES])
        
        # Add Ultimate X content if enabled
        if ultimate_x_enabled:
            # Merge or append Ultimate X features
            ux_features = deepcopy(cls.ULTIMATE_X_HELP[HelpSection.SPECIAL_FEATURES])
            if HelpSection.SPECIAL_FEATURES in content:
                content[HelpSection.SPECIAL_FEATURES] = content[HelpSection.SPECIAL_FEATURES] + ["", ""] + ux_features
            else:
                content[HelpSection.SPECIAL_FEATURES] = ux_features
            
            # Add Ultimate X strategy
            content[HelpSection.STRATEGY_TIPS] = deepcopy(cls.ULTIMATE_X_HELP[HelpSection.STRATEGY_TIPS])
        
        return content
    
    @classmethod
    def _get_variant_specific_help(cls, variant: str) -> Dict:
        """Get variant-specific help content"""
        variant_map = {
            'Jacks or Better': cls.JACKS_OR_BETTER_HELP,
            'Deuces Wild': cls.DEUCES_WILD_HELP,
            'Full-Pay Deuces Wild': cls.DEUCES_WILD_HELP,
            'NSUD Deuces Wild': cls.DEUCES_WILD_HELP,
            'Double Bonus': cls.DOUBLE_BONUS_HELP,
            'Double Double Bonus': cls.DOUBLE_DOUBLE_BONUS_HELP,
        }
        
        return variant_map.get(variant, cls.JACKS_OR_BETTER_HELP)
    
    @classmethod
    def get_help_images_needed(cls, game) -> List[str]:
        """Get list of image filenames needed for help screen"""
        game_type = getattr(game, 'GAME_TYPE', 'VIDEO_POKER')
        
        if game_type == 'SLOTS':
            return [
                'help_slot_reels.png',
                'help_pinball_pockets.png',
                'help_slot_controls.png',
            ]
        
        # Poker help images
        images = [
            'help_hand_rankings.png',
            'help_button_layout.png',
            'help_hold_selection.png',
        ]
        
        # Add multihand image if applicable
        if game.num_hands > 1:
            images.append('help_multihand_layout.png')
        
        # Add Ultimate X image if enabled
        if getattr(game, 'ultimate_x_enabled', False):
            images.append('help_ultimate_x_multipliers.png')
        
        return images
