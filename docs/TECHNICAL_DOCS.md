# Technical Documentation

## Architecture Overview
The project follows a modular architecture:
- `main.py`: application lifecycle, event loop, integration
- `game/`: game rules, state machine, evaluation, stats
- `display/`: rendering, overlays, tutorial, paytable, animations
- `audio/`: sound playback and tiered win audio
- `hardware/`: input abstraction and ticket printer simulation

## Core State Flow
Primary round flow:
`IDLE -> BETTING -> INITIAL_DEAL -> HOLDING -> DRAWING -> COUNTING_UP/SHOWING_RESULTS -> IDLE`

### Animation Subsystems
- Card dealing/draw timing in `VideoPokerGame.update()`

## Statistics & Persistence
- Session stats tracked in `SessionStatistics`
- Career aggregate tracked in `CareerStatistics`
- Achievements tracked in `AchievementTracker`

Persisted files:
- `tickets/career_stats.json`
- `tickets/achievements.json`
- ticket JSON artifacts in `tickets/printed` and `tickets/redeemed`

## Phase 5 Components
- `display/advanced_features.py`
  - `AdvancedFeaturesViewer`
  - view modes: CAREER, ACHIEVEMENTS, HISTORY
- `game/achievements.py`
  - unlock evaluation per completed session

## Extending the System
### Add achievement rule
1. Add a new `Achievement` entry in `AchievementTracker.__init__`.
2. Add condition in `evaluate_session`.
3. Add tests in `tests/test_phase5.py`.

### Add overlay view mode
1. Extend `AdvancedViewMode` enum.
2. Add render method and key handling.
3. Add/adjust tests for navigation and rendering.

### Add new game variant
1. Add paytable class in `game/paytables.py`.
2. Update paytable factory mapping.
3. Add variant to `config.GAME_VARIANTS`.
4. Validate tutorial/paytable views for compatibility.

## Testing Strategy
- Unit and integration tests in `tests/`
- Focused suites for major phases (`test_phase3.py`, `test_phase5.py`)
- Full regression via `python -m pytest -q`

## Known Non-Critical Warnings
Current test run may emit `PytestReturnNotNoneWarning` in legacy test files that return bool.
These are warnings, not failures.
