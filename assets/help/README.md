# Help Screen Image Assets Guide

## Overview

This guide documents the image assets needed for the professional casino-authentic help screens in the Arcade Kiosk system.

## Directory Structure

```
assets/
└── help/
    ├── poker/
    │   ├── hand_rankings.png
    │   ├── button_layout.png
    │   ├── hold_selection.png
    │   ├── multihand_layout.png
    │   └── ultimate_x_multipliers.png
    ├── slots/
    │   ├── slot_reels.png
    │   ├── pinball_pockets.png
    │   └── slot_controls.png
    └── README.md (this file)
```

## Image Specifications

### General Requirements
- **Format**: PNG with transparency support
- **Color Space**: RGB/RGBA
- **Style**: Casino-authentic, professional arcade cabinet aesthetic
- **Colors**: Match existing arcade color scheme (blue panels #1E2864, yellow highlights #FFD700)

---

## Video Poker Help Images

### 1. hand_rankings.png
**Size**: 800x600 pixels  
**Purpose**: Show poker hand rankings with example cards

**Content**:
- Visual examples of each poker hand (Royal Flush through lowest paying hand)
- Use actual card graphics from `assets/cards/`
- Show 5 cards for each hand type
- Include hand name and payout multiplier
- Arrange vertically from best to worst hand

**Design Notes**:
- Use semi-transparent blue panel background (#1E28648C)
- White text for hand names
- Yellow text for payouts
- Show 5-6 most important hands (Royal through Three of a Kind)

**Example Layout**:
```
┌─────────────────────────────────┐
│  HAND RANKINGS                  │
├─────────────────────────────────┤
│  Royal Flush         800:1      │
│  [A♠][K♠][Q♠][J♠][10♠]         │
│                                 │
│  Straight Flush       50:1      │
│  [9♥][8♥][7♥][6♥][5♥]          │
│                                 │
│  Four of a Kind       25:1      │
│  [7♣][7♦][7♥][7♠][K♣]          │
│  ...                            │
└─────────────────────────────────┘
```

---

### 2. button_layout.png
**Size**: 1000x300 pixels  
**Purpose**: Show button functions during gameplay

**Content**:
- Visual representation of bottom button bar
- Labels for each button
- Brief description of button function
- Color-coded for different button types

**Design Notes**:
- Match actual button styling (#FFD700 background, black text, 3D bevel)
- Show all 8 buttons: PAYS, HELP, EV, MORE GAMES, SPEED, DEAL/DRAW, BET ONE, BET MAX
- Include denomination coin in center
- Add brief one-line description under each button

---

### 3. hold_selection.png
**Size**: 900x400 pixels  
**Purpose**: Demonstrate how to select cards to hold

**Content**:
- Example of 5 cards dealt
- Show 2-3 cards marked as "HELD" with yellow border
- Arrow indicators pointing to held cards
- Text: "Tap cards or use HOLD 1-5 buttons"

**Design Notes**:
- Use actual card graphics
- Show yellow glow/border for held cards
- Add "HELD" label under held cards
- Include animated arrow or highlight effect (static image with arrows)

---

### 4. multihand_layout.png
**Size**: 800x600 pixels  
**Purpose**: Explain multi-hand gameplay

**Content**:
- Visual showing 3-5 hands in grid layout
- Base hand at bottom (highlighted)
- Grid hands above
- Arrows showing "Same initial cards" → "Different draws"
- Labels indicating "Base Hand" and "Grid Hands"

**Design Notes**:
- Use small card representations
- Show card backs for unrevealed positions
- Highlight that all hands start with same 5 cards
- Show different final results for each hand

**Example Layout**:
```
┌────────────────────────────────┐
│  MULTI-HAND VIDEO POKER        │
├────────────────────────────────┤
│  Grid Hand 1: [cards...]  WIN  │
│  Grid Hand 2: [cards...]  WIN  │
│  Grid Hand 3: [cards...]  ---  │
│           ↑                     │
│  All start with same cards      │
│           ↓                     │
│  Base Hand: [cards...] HOLDING │
│  (Select holds - apply to all) │
└────────────────────────────────┘
```

---

### 5. ultimate_x_multipliers.png
**Size**: 800x500 pixels  
**Purpose**: Explain Ultimate X multiplier system

**Content**:
- Example hands with multiplier indicators
- "NEXT 4X" label examples
- Current vs Next multiplier display
- Multiplier table showing hand types and their multipliers

**Design Notes**:
- Yellow text for active multipliers
- Gray text for inactive multipliers
- Purple accents for Ultimate X branding
- Show multiplier progression: Win hand → Get multiplier for next hand

**Example Layout**:
```
┌─────────────────────────────────┐
│  ULTIMATE X MULTIPLIERS         │
├─────────────────────────────────┤
│  Win This Hand    →   Next Hand │
│  Three of a Kind  →   3X        │
│  Full House       →   8X        │
│  Four of a Kind   →   12X       │
│                                 │
│  Multipliers shown as:          │
│  [NEXT 4X] = Next hand pays 4X  │
│  [8X] = Current active mult.    │
└─────────────────────────────────┘
```

---

## Slot Machine Help Images

### 6. slot_reels.png
**Size**: 800x400 pixels  
**Purpose**: Show slot machine reel symbols

**Content**:
- 3 reels with various symbols
- Center payline indicator
- Symbol key/legend
- Paytable preview

**Design Notes**:
- Show cherry, BAR, 7, PINBALL symbols
- Bright, colorful slot aesthetic
- Center line highlighted in yellow/gold
- Include symbol values

---

### 7. pinball_pockets.png
**Size**: 900x600 pixels  
**Purpose**: Explain pinball bonus game

**Content**:
- Pinball pocket layout
- Each pocket labeled with value (C5, C10, B100, B1000, etc.)
- Visual showing pinball trajectory
- Pocket glow effects (lit vs unlit)

**Design Notes**:
- Authentic pinball aesthetic
- Glowing pockets (yellow/orange for lit)
- Values clearly labeled
- Show range from smallest (C5) to jackpot (B1000)

---

### 8. slot_controls.png
**Size**: 800x250 pixels  
**Purpose**: Show slot control buttons

**Content**:
- BET ONE, BET MAX, DEAL buttons
- Brief function description
- Visual match to actual button style

**Design Notes**:
- Match arcade button styling
- Simple, clear layout
- Focus on the 3 main slot buttons

---

## Creating the Images

### Tools Recommended:
1. **GIMP** (Free, open source)
2. **Photoshop** (Professional)
3. **Figma** (Web-based, good for UI)
4. **Aseprite** (Pixel art, arcade aesthetic)

### Process:
1. Use existing card images from `assets/cards/`
2. Use existing button styles as reference
3. Create transparent PNG backgrounds
4. Export at recommended sizes
5. Test in-game at various screen resolutions

### Color Palette (Match Arcade Theme):
- **Background Blue**: #1E2864
- **Panel Blue**: #14286432
- **Accent Gold**: #FFD700
- **Text White**: #FFFFFF
- **Text Yellow**: #FFD700
- **Text Red**: #FF1414
- **Win Green**: #00FF64

---

## Implementation Notes

- Images are loaded dynamically based on game type and variant
- All images are optional - help screen falls back to text-only if images missing
- Images should be optimized for file size (use PNG compression)
- Consider creating @2x versions for high-DPI displays
- Images are cached for performance

---

## Future Enhancements

- Animated GIFs for demonstrations
- Video clips for bonus rounds
- Interactive tutorials
- Localization (multiple language versions)

---

## Testing

After creating images, verify:
1. Images load correctly in help screen
2. Images scale properly on different screen sizes
3. Colors match arcade theme
4. Text is readable
5. File sizes are reasonable (<500KB each)

---

## Contact

For questions about image specifications or help implementing:
- Check `display/help_content.py` for image loading logic
- Check `display/arcade_renderer.py` and `display/slot_renderer.py` for rendering implementation

---

**Last Updated**: March 2026  
**Version**: 1.0
