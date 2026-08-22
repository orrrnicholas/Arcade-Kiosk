# RetroPie Integration

RetroPie is optional for this cabinet. Arcade Kiosk remains the primary boot target and can switch to RetroPie from its main menu.

## Recommended Model

Use this order of operations:

1. Finish the kiosk install and let its systemd service autostart
2. Verify your cabinet controls, display, and audio on real hardware
3. Install RetroPie without enabling EmulationStation autostart
4. Use the RETROPIE button, or press Back/Esc on the kiosk main menu, to switch
5. Exit EmulationStation to let the kiosk service restore Arcade Kiosk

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

## Install RetroPie as the Secondary Application

Stop Arcade Kiosk before running the RetroPie installer:

```bash
sudo systemctl stop arcade-kiosk.service
cd ~
sudo apt install -y git dialog unzip xmlstarlet
git clone --depth=1 https://github.com/RetroPie/RetroPie-Setup.git
cd RetroPie-Setup
sudo ./retropie_setup.sh
```

Choose **Basic install**. Do not configure EmulationStation to start at boot. When installation is complete, confirm that its executable is available:

```bash
command -v emulationstation
```

Then restore the kiosk and keep it as the only boot application:

```bash
sudo systemctl enable arcade-kiosk.service
sudo systemctl start arcade-kiosk.service
```

## Switch From Arcade Kiosk

From the Arcade Kiosk main menu:

- Touch or click the **RETROPIE** button in the bottom bar, or press the cabinet Back/Esc button
- Select **RETROPIE** in the confirmation dialog
- Arcade Kiosk cleans up its display, sound, input, and LED resources before launching EmulationStation
- Exit EmulationStation through its Quit menu to return to Arcade Kiosk

The kiosk process waits while EmulationStation runs. After EmulationStation exits, the systemd service restarts Arcade Kiosk. The service uses `Restart=always`, so no second autostart configuration is needed.

If the menu reports that RetroPie is unavailable, test this from a terminal:

```bash
emulationstation
```

If that command is not found, finish the RetroPie installation or make its launcher available on `PATH`.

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

## Suggested Rollout Order

1. Get the kiosk fully stable on the Pi
2. Burn in the cabinet controls for repeated use
3. Add RetroPie
4. Test emulator hotkeys so they do not conflict with kiosk controls in a confusing way

If RetroPie ever starts making the cabinet less reliable, remove it. The kiosk is the product; RetroPie is a convenience feature.