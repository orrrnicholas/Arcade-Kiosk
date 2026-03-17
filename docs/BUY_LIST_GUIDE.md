# Arcade Cabinet Buy List Guide

This guide is a purchase-first checklist for your current program and controls.

## Recommended Build (Best First Purchase)

Use this configuration first:
- `9 buttons + 1 joystick + 1 USB encoder`

Why this is best:
- Covers full kiosk play with a compact control panel.
- Reuses `SELECT` as the in-game `DEAL/DRAW` button.
- Reuses `BACK` as a shared service button that opens `MENU` or `CASH OUT` when the game is idle.
- Keeps panel complexity meaningfully lower than the older 11-button layout.

## Controls Required By This Program

### Core Actions
- `HOLD 1` to `HOLD 5` (5 buttons)
- `BET ONE` (1 button)
- `MAX BET` (1 button)
- `ACTION / SELECT / DEAL-DRAW` (1 button)
- `BACK / SERVICE` (1 button)
- `NAV UP/DOWN/LEFT/RIGHT` (joystick directions)

### Compact Total Count
- With joystick: `9 buttons + 1 joystick`

### Deluxe Total Count
If you want dedicated physical controls instead of shared controls:
- With joystick: `11 buttons + 1 joystick`
- Without joystick: `15 buttons`

## Buy List (Joystick Build)

### Required Parts
- `1x USB arcade encoder` (zero-delay style or known brand encoder)
- `1x Joystick` (ball-top or bat-top; include restrictor gate)
- `9x Arcade pushbuttons, 30mm`
- `1x 5-pin joystick harness` (if joystick supports JST harness)
- `9x 2.8mm quick-disconnect wire pairs` (or full pre-crimp harness)
- `1x USB A-B or USB A-micro cable` (depends on encoder)

### Strongly Recommended Extras
- `2x spare 30mm buttons`
- `4x spare microswitches`
- `1x extra encoder` (optional but useful if cabinet is remote)
- `1x label sheet` or engraved legends

### Nice-to-Have
- `2x 24mm utility buttons` for service/admin (future expansion)
- `LED buttons` only if you want lighting; not required by current code

## Size and Hardware Specs

- Main buttons: `30mm` panel hole
- Utility buttons: `24mm` optional (you can keep all 30mm for simplicity)
- Panel thickness compatibility: check button model (typically up to 4mm metal, thicker with wood adapters)
- Switch type: standard microswitch with `2.8mm` tabs
- Joystick: choose one with common mounting plate and replaceable switches

## Suggested Budget Tiers

### Budget
- Generic zero-delay encoder kit with joystick + 10-12 buttons
- Good for testing and first cabinet

### Mid Tier (Recommended)
- Better encoder + reliable clone buttons + decent joystick
- Best value for long-term home cabinet

### Premium
- iPac-class encoder + Sanwa/Seimitsu/IL/Happ components
- Best feel and durability

## Panel Layout (Joystick + 9 Buttons)

Use this compact layout as the starting point:

```text
Top view (player standing at bottom)

+---------------------------------------------------------------+
|                                                               |
|   [ JOYSTICK ]              [HOLD1] [HOLD2] [HOLD3] [HOLD4] [HOLD5] |
|                                                               |
|                                 [BET1] [MAX] [ACTION]         |
|                                                               |
|                                        [BACK]                 |
|                                                               |
+---------------------------------------------------------------+

Legend:
HOLD1..HOLD5 = card hold buttons
BET1 = bet one
MAX = max bet and auto-deal
ACTION = select in menus and deal/draw in game
BACK = back/cancel, and in idle opens MENU or CASH OUT
```

## Optional Deluxe Layout (Joystick + 11 Buttons)

If you prefer dedicated buttons for everything:

```text
Top view (player standing at bottom)

+----------------------------------------------------------------+
|                                                                |
|   [ JOYSTICK ]                 [HOLD1] [HOLD2] [HOLD3] [HOLD4] [HOLD5] |
|                                                                |
|                             [BET1] [MAX] [DEAL] [CASH]         |
|                                                                |
|                                   [SELECT] [BACK]              |
|                                                                |
+----------------------------------------------------------------+
```

## Alternative Layout (No Joystick, 15 Buttons)

If you prefer only buttons:

```text
+----------------------------------------------------------------+
| [UP]                                                           |
| [LEFT] [DOWN] [RIGHT]         [HOLD1] [HOLD2] [HOLD3] [HOLD4] [HOLD5] |
|                                                                |
|                             [BET1] [MAX] [DEAL] [CASH]         |
|                                                                |
|                                   [SELECT] [BACK]              |
+----------------------------------------------------------------+
```

## Wiring Diagram (Concept)

```text
[Button/Joystick Switch] ---- signal wire ----> [USB Encoder Input Pin]
[Button/Joystick Switch] ---- ground daisy ----> [Encoder GND]

Example mapping to encoder inputs:
- HOLD1  -> K1
- HOLD2  -> K2
- HOLD3  -> K3
- HOLD4  -> K4
- HOLD5  -> K5
- BET1   -> KB
- MAX    -> KM
- ACTION -> Enter
- BACK   -> Esc
- JOY UP/DOWN/LEFT/RIGHT -> Arrow keys
```

## Encoder Key Mapping Recommendation

Map your encoder outputs to these keys so they match your compact cabinet behavior:
- Joystick directions -> `Arrow keys`
- `ACTION` -> `Enter`
- `BACK` -> `Esc`
- `HOLD1..HOLD5` -> `1 2 3 4 5`
- `BET ONE` -> `B`
- `MAX BET` -> `M`

Optional deluxe mappings if you buy more buttons:
- `DEAL/DRAW` -> `D`
- `CASHOUT` -> `C`

## Drill Template Guidance

- Typical center-to-center spacing: `38mm to 45mm`
- Keep at least `20mm` edge margin from panel borders
- Test with a cardboard template before cutting the final panel

## Pre-Purchase Checklist

- Confirm you want the compact joystick build (`9 buttons + joystick`) or the deluxe build (`11 buttons + joystick`).
- Confirm button diameter and panel thickness compatibility.
- Confirm encoder supports keyboard key mapping.
- Confirm you have enough quick-disconnect wires and daisy-chain ground.
- Buy at least 2 spare buttons.

## Final Recommendation

For this project, buy:
- `1 joystick`
- `9 x 30mm buttons`
- `1 USB encoder`
- `wiring harness + 2 spare buttons`

That gives you full kiosk coverage with a compact panel and the easiest first build.
