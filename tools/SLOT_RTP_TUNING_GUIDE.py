#!/usr/bin/env python3
"""
Example: Tuning RTP for a New Slot Variant
===========================================

This shows the workflow for creating a new slot variant and tuning its RTP to 98%.
"""

# STEP 1: Create your new slot variant class in game/slot_machine.py
# (This example assumes you've already done that)

# STEP 2: Measure current RTP
# From workspace root, run:
#   python tools/slot_rtp_tuner.py --measure --spins 2000000 --seeds 3
#
# Example output:
#   === CURRENT TRIGGER CONFIGURATION ===
#   Bet 1 (1 shots): 0.015090
#   Bet 2 (2 shots): 0.001400
#   Bet 3 (5 shots): 0.003740
#
#   === CURRENT MEASUREMENT RESULTS ===
#   Bet 1: avg=0.98005 (min=0.97703, max=0.98320)
#   Bet 2: avg=0.97703 (min=0.96891, max=0.98204)
#   Bet 3: avg=0.97656 (min=0.97214, max=0.98119)

# STEP 3: If RTP is off target, get suggestions
#   python tools/slot_rtp_tuner.py --suggest
#
# Output will show updated trigger chances needed for 99% RTP:
#   === SUGGESTIONS FOR 99% RTP ===
#   Update BONUS_TRIGGER_CHANCE_BY_BET to:
#   {
#       1: 0.012345,
#       2: 0.001234,
#       3: 0.003456,
#   }

# STEP 4: Update your slot variant class with the new values
# In game/slot_machine.py, update BONUS_TRIGGER_CHANCE_BY_BET

# STEP 5: Verify the tuned RTP
#   python tools/slot_rtp_tuner.py --verify 0.012345 0.001234 0.003456 \
#     --spins 3000000 --seeds 3
#
# Output confirms the RTP is now at target:
#   === VERIFICATION RESULTS ===
#   Bet 1: avg=0.98012 (min=0.97799, max=0.98234)
#   Bet 2: avg=0.97998 (min=0.97456, max=0.98543)
#   Bet 3: avg=0.98001 (min=0.97612, max=0.98389)


# WORKFLOW SUMMARY:
# ================
# New Variant Created?
#   1. Adjust BONUS_POCKETS, BONUS_WEIGHTS, reel strips, etc.
#   2. Set BONUS_TRIGGER_CHANCE_BY_BET to all 0.0 initially
#   3. Run: python tools/slot_rtp_tuner.py --suggest
#   4. Copy suggested values into your variant
#   5. Run: python tools/slot_rtp_tuner.py --verify <chances>
#
# Changed Bet-to-Shots Mapping?
#   1. Update _start_bonus_mode() to reflect new shot assignments
#   2. Run: python tools/slot_rtp_tuner.py --measure
#   3. If RTP drifted, run --suggest and apply new triggers
#   4. Verify with --verify
#
# Refined Paytable or Pocket Awards?
#   1. Run: python tools/slot_rtp_tuner.py --suggest
#   2. Apply new BONUS_TRIGGER_CHANCE_BY_BET values
#   3. Verify and commit


if __name__ == "__main__":
    print(__doc__)
