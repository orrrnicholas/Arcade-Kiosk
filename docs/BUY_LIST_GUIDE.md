# Arcade Cabinet Buy List Guide

This guide is a purchase-first checklist for your current program and controls.

## Recommended Build (Best First Purchase)

Use this configuration first:
- `10 installed buttons + 1 joystick + 1 USB game-controller encoder`
- `1 additional utility button` when available

Why this is best:
- Matches the photographed panel: five Hold buttons and five right-side buttons.
- Keeps `DEAL/DRAW` and `SELECT` on separate buttons.
- Gives RetroPie dedicated A, B, X, Y, and Start controls immediately.
- Uses Hold 5 temporarily for RetroPie Select/Hotkey until the utility button is added.

## Controls Required By This Program

### Core Actions
- `HOLD 1` to `HOLD 5` (5 buttons)
- `BET ONE` (1 button)
- `MAX BET` (1 button)
- `DEAL/DRAW / RETROPIE A` (1 button)
- `SELECT / RETROPIE START` (1 button)
- `BACK / SERVICE` (1 button)
- `CASHOUT / RETROPIE HOTKEY` (1 optional button)
- `NAV UP/DOWN/LEFT/RIGHT` (joystick directions)

### Current Total Count
- With joystick: `10 buttons + 1 joystick`

### Finished Total Count
- With the separate Cashout/Hotkey utility button: `11 buttons + 1 joystick`
- The optional button is Cashout in Arcade Kiosk and becomes Select/Hotkey in RetroPie.

## Buy List (Joystick Build)

### Required Parts
- `1x USB arcade encoder` (zero-delay style or known brand encoder)
- `1x Joystick` (ball-top or bat-top; include restrictor gate)
- `10x installed arcade pushbuttons, 30mm`
- `1x additional 24mm or 30mm utility button` when available
- `1x 5-pin joystick harness` (if joystick supports JST harness)
- `11x 2.8mm quick-disconnect wire pairs` (or full pre-crimp harness)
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

## Current Panel Layout (Joystick + 10 Buttons)

Use this compact layout as the starting point:

```text
Top view (player standing at bottom)

+---------------------------------------------------------------+
|                                                               |
| [JOYSTICK]       [H1] [H2] [H3] [H4] [H5]      [BET/X] [MAX/Y] [SELECT/START] |
|                                                               |
|                                                   [BACK/B] [DRAW/A]         |
|                                                               |
+---------------------------------------------------------------+

Legend:
HOLD1..HOLD5 = card hold buttons
BET/X = Bet One in the kiosk, X in RetroPie
MAX/Y = Max Bet in the kiosk, Y in RetroPie
SELECT/START = select focused controls in the kiosk, Start in RetroPie
DRAW/A = deal/draw directly in the kiosk, A in RetroPie
BACK/B = back/service in the kiosk, B in RetroPie
```

## Finished Layout (Joystick + 11 Buttons)

If you prefer dedicated buttons for everything:

```text
Top view (player standing at bottom)

+----------------------------------------------------------------+
|                                                                |
| [JOYSTICK]       [H1] [H2] [H3] [H4] [H5]      [BET/X] [MAX/Y] [SELECT/START] |
|                                                                |
|                                                   [BACK/B] [DRAW/A]         |
|                                                        [CASHOUT/HOTKEY]     |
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
- DRAW -> dedicated controller button 7
- SELECT -> Enter
- CASHOUT -> C
- BACK   -> Esc
- JOY UP/DOWN/LEFT/RIGHT -> Arrow keys
```

## Encoder Key Mapping Recommendation

Map your encoder outputs to these keys so they match your compact cabinet behavior:
- Joystick directions -> `Arrow keys`
- `DRAW` -> the encoder input configured as controller button `7`
- `SELECT` -> `Enter`
- `BACK` -> `Esc`
- `HOLD1..HOLD5` -> `1 2 3 4 5`
- `BET ONE` -> `B`
- `MAX BET` -> `M`
- `CASHOUT` -> `C`

For a game-controller encoder, use controller numbers `0-9` for the current
panel and reserve `10` for the future utility button. Keyboard-style encoder
labels vary, so verify every input with `python tools/controller_probe.py`.

## Drill Template Guidance

- Typical center-to-center spacing: `38mm to 45mm`
- Keep at least `20mm` edge margin from panel borders
- Test with a cardboard template before cutting the final panel

## Pre-Purchase Checklist

- Confirm the current `10 buttons + joystick` and planned `11 buttons + joystick` locations.
- Confirm button diameter and panel thickness compatibility.
- Confirm encoder supports keyboard key mapping.
- Confirm you have enough quick-disconnect wires and daisy-chain ground.
- Buy at least 2 spare buttons.

## Final Recommendation

For this project, buy:
- `1 joystick`
- `10 installed 30mm buttons`
- `1 additional 24mm or 30mm Cashout/Hotkey utility button`
- `1 USB encoder`
- `wiring harness + 2 spare buttons`

The ten installed buttons provide full kiosk coverage now. The additional
utility button completes the conventional RetroPie Start/Select pair without
taking over Hold 5.
