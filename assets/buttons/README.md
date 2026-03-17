# Button Art Template

This folder is ready for your custom button artwork for the main menu interface.

## Directory Structure
```
assets/buttons/
├── sidebar/          # Sidebar navigation buttons (play types)
├── grid/            # Center grid tiles (games)
├── bottom/          # Bottom bar buttons (back, cashout, etc.)
└── README.md
```

## Button Types and Specifications

### 1. Sidebar Buttons (Play Type Selection)
**Location**: `assets/buttons/sidebar/`

**Dimensions** (Desktop 800x480):
- Width: 166 pixels
- Height: 50-80 pixels (recommend designing at 70px for best results)

**Required Files**:
- `single_play.png` / `single_play_hover.png` / `single_play_disabled.png`
- `triple_play.png` / `triple_play_hover.png` / `triple_play_disabled.png`
- `five_play.png` / `five_play_hover.png` / `five_play_disabled.png`
- `ten_play.png` / `ten_play_hover.png` / `ten_play_disabled.png`

### 2. Grid Tiles (Game Selection)
**Location**: `assets/buttons/grid/`

**Dimensions** (Desktop 800x480):
- Width: 166 pixels (3-column layout) or 121 pixels (4-column layout)
- Height: 100 pixels
- *Recommend designing at 166x100 for best compatibility*

**Required Files** (Poker Games):
- `jacks_or_better.png` / `jacks_or_better_hover.png`
- `double_double_bonus.png` / `double_double_bonus_hover.png`
- `deuces_wild.png` / `deuces_wild_hover.png`
- `joker_poker.png` / `joker_poker_hover.png` / `joker_poker_disabled.png`

### 3. Bottom Bar Buttons
**Location**: `assets/buttons/bottom/`

**Dimensions** (Desktop 800x480):
- Width: 140 pixels
- Height: 60 pixels

**Required Files**:
- `back.png` - Yellow back button
- `back_hover.png` - Hover state for back button
- `cashout.png` - Red cashout button
- `cashout_hover.png` - Hover state for cashout button
- `cashout_disabled.png` - Disabled state (no credits)

## File Format Specifications

### Format
- **File Type**: PNG with alpha transparency
- **Color Mode**: RGBA
- **Bit Depth**: 32-bit (8 bits per channel)

### Design Guidelines
- **Border Radius**: 4 pixels recommended (matches current UI)
- **Resolution**: Design at 2x or 3x resolution for crisp rendering
  - Example: 320x140 @ 2x for sidebar buttons
  - Example: 332x140 @ 2x for sidebar buttons
  - Example: 332x200 @ 2x for grid tiles
  - Example: 280x120 @ 2x for bottom buttons
- **States**: Normal, hover, and disabled (where applicable)
- **Style**: Arcade aesthetic (bright colors, bold text, high contrast)

### Current Default Styling (for reference)
- **Yellow Buttons**: RGB(255, 215, 0) with black text and 3D effects
- **Red Button (Cashout)**: RGB(220, 20, 20) with white text
- **Disabled Buttons**: Grayscale RGB(80, 80, 80) with gray text

## Fallback Behavior
If custom button images are not found, the system will automatically fall back to the programmatically-drawn buttons (current yellow arcade style with 3D effects).

## Loading Priority
1. Check `assets/buttons/<type>/<filename>.png`
2. If not found, use programmatically-drawn default buttons

## Naming Convention
- Use lowercase with underscores for spaces
- Include state suffix: `_hover`, `_disabled`
- Example: `jacks_or_better_hover.png`

## Raspberry Pi Considerations
- Keep file sizes reasonable (< 100KB per image recommended)
- System uses fast scaling on Pi for performance
- Design with high contrast for various lighting conditions

## Testing Your Artwork
1. Place button images in appropriate subdirectories
2. Run the arcade kiosk: `python main.py`
3. Navigate the menu to see your custom buttons
4. Missing images will automatically use default programmatic rendering

## Tips
- Maintain consistent visual style across all buttons
- Ensure text is large and readable from a distance
- Use high contrast for arcade cabinet environments
- Test hover states are visually distinct
- Consider adding subtle animations in the future
