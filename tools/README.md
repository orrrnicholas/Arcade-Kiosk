# Slot Machine Tuning Tools

## controller_probe.py

Use this on the Raspberry Pi before enabling kiosk autostart. It shows the raw
button numbers and joystick axis/hat events reported by a USB arcade encoder.

```bash
python tools/controller_probe.py
```

Press every cabinet button and move the joystick in all four directions. Compare
the reported button numbers with `USB_CONTROLLER_BUTTON_MAPPINGS` in `config.py`.

## slot_rtp_tuner.py

Command-line tool to measure and calibrate slot machine RTP via bonus trigger probability tuning.

### Quick Start

```bash
# Measure current RTP with current trigger settings
python tools/slot_rtp_tuner.py --measure

# Get mathematical suggestions for 98% RTP (default)
python tools/slot_rtp_tuner.py --suggest

# Verify a specific set of trigger chances
python tools/slot_rtp_tuner.py --verify 0.015090 0.001400 0.003740 --spins 2000000

# Auto-tune to 98% RTP and measure result
python tools/slot_rtp_tuner.py --tune 0.98 --spins 3000000 --seeds 2
```

### Options

- `--measure`: Run Monte Carlo simulation with current trigger chances
- `--suggest`: Calculate optimal trigger chances for target RTP
- `--verify CHANCE [CHANCE ...]`: Verify specific trigger probabilities (one per bet)
- `--tune RTP`: Auto-suggest and verify for custom target RTP
- `--target RTP`: Override default 0.98 target (default: 0.98)
- `--spins N`: Spins per measurement (default: 3,000,000)
- `--seeds N`: Number of independent seed runs (default: 3)
- `--bets N [N ...]`: Which bet levels to test (default: 1 2 3)

### Workflow for New Variants

See `SLOT_RTP_TUNING_GUIDE.py` for detailed examples and best practices.

### Key Points

- **Base RTP**: Calculated exactly via exhaustive reel enumeration (deterministic)
- **Bonus RTP**: Derived from pinball probability, expected pocket value, and trigger chance
- **Triggers**: Adjusted per-bet to balance player experience and revenue
- **Verification**: Use multiple seeds for robust RTP variance estimation

### Example: Adding a New Slot Game

1. Create variant with placeholder bonus trigger chances (set to 0)
2. Run: `python tools/slot_rtp_tuner.py --suggest`
3. Copy suggested `BONUS_TRIGGER_CHANCE_BY_BET` values into your variant
4. Run: `python tools/slot_rtp_tuner.py --verify <chances>`
5. Done! RTP now targets 98%

