# RetroPie Integration

RetroPie is optional for this cabinet. The kiosk should remain the primary boot target.

## Recommended Model

Use this order of operations:

1. Finish the kiosk install and let it autostart
2. Verify your cabinet controls, display, and audio on real hardware
3. Add RetroPie later as a secondary launcher option

That keeps the main machine purpose stable. It also avoids debugging two startup stacks at the same time.

## Input Strategy

Keep a USB keyboard encoder as the common input layer when possible.

- The kiosk already supports keyboard-style cabinet controls
- RetroPie can also work cleanly with keyboard encoders
- This avoids maintaining both a GPIO stack and an emulator input stack

## Do Not Do This

- Do not make RetroPie and the kiosk both autostart
- Do not remap cabinet controls differently for the kiosk and RetroPie unless you have to
- Do not switch to direct GPIO just to satisfy RetroPie

## Optional: Add the Kiosk as a RetroPie Port

If you want the kiosk to appear inside EmulationStation as a launchable item, add it as a Port.

Example launcher on the Pi:

```bash
mkdir -p ~/RetroPie/roms/ports
cat > ~/RetroPie/roms/ports/Arcade-Kiosk.sh <<'EOF'
#!/bin/bash
cd /home/pi/Arcade-Kiosk
./pi/launch_kiosk.sh
EOF
chmod +x ~/RetroPie/roms/ports/Arcade-Kiosk.sh
```

That gives you a clean manual entry point without changing the primary boot behavior.

## Optional: Launch RetroPie From the Kiosk Machine

If you later decide to expose RetroPie on the same cabinet, keep it manual:

- launch EmulationStation from a shell or admin flow
- exit EmulationStation back to the kiosk environment
- leave the kiosk systemd service as the main boot owner

## Suggested Rollout Order

1. Get the kiosk fully stable on the Pi
2. Burn in the cabinet controls for repeated use
3. Add RetroPie
4. Test emulator hotkeys so they do not conflict with kiosk controls in a confusing way

If RetroPie ever starts making the cabinet less reliable, remove it. The kiosk is the product; RetroPie is a convenience feature.