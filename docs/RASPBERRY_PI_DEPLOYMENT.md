# Raspberry Pi Deployment

> This document describes a Raspberry Pi OS installation where Arcade Kiosk
> owns boot. For the recommended one-card RetroPie cabinet, flash RetroPie and
> install Arcade Kiosk as an EmulationStation Port using
> [BEGINNER_PI_SETUP_GUIDE.md](BEGINNER_PI_SETUP_GUIDE.md). Do not combine the
> autostart steps in this document with that setup.

This project is ready to run as a dedicated Raspberry Pi kiosk.

This cabinet uses Raspberry Pi OS 64-bit Desktop, a USB game-controller encoder,
and a 1920x1080 HDMI+USB touchscreen in normal landscape orientation. Direct
GPIO button input is not implemented and must remain disabled.

## Recommended Hardware

- Raspberry Pi 4 or Raspberry Pi 5
- 4 GB RAM or more
- USB game-controller encoder for arcade buttons and joystick
- HDMI display or touchscreen
- Powered speakers or monitor audio
- Reliable power supply and active cooling

## Input Recommendation

Use the USB game-controller encoder for all cabinet controls.

- Keep `SIMULATION_MODE = True` in [config.py](config.py)
- Keep `ENABLE_LED_BACKLIGHT = False`; this cabinet's LEDs are powered by the encoder
- Do not switch to direct GPIO; its button-input backend is not implemented

The intended mapping supports the ten installed buttons plus one future utility
button:

- Buttons 0-4 -> Hold 1-5
- Button 5 -> Bet One
- Button 6 -> Max Bet
- Button 7 -> Deal-Draw / RetroPie A
- Button 8 -> Select / RetroPie Start
- Button 9 -> Back / Service
- Optional button 10 -> Cashout in Arcade Kiosk; Select / Hotkey in RetroPie
- Joystick -> navigation

Button 10 may be absent. The kiosk safely ignores it until connected.

Encoder numbering varies. Verify it before installation:

```bash
python tools/controller_probe.py
```

Press every button and move the joystick in all four directions. If the reported
numbers differ, edit `USB_CONTROLLER_BUTTON_MAPPINGS` in [config.py](config.py).

## Initial Pi Setup

1. Update the system:

```bash
sudo apt-get update
sudo apt-get full-upgrade -y
```

2. Install runtime packages:

```bash
sudo apt-get install -y python3-pygame python3-numpy python3-venv
```

3. Copy the project to the Pi, then create a virtual environment:

```bash
cd /home/pi/Arcade-Kiosk
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
```

4. Confirm kiosk settings in [config.py](config.py):

- `FULLSCREEN = True`
- `TEST_MODE = False`
- `SIMULATION_MODE = True` for the USB game-controller encoder
- `ENABLE_LED_BACKLIGHT = False` for encoder-powered LEDs
- Leave the Raspberry Pi auto-detection enabled

## Smoke Test

Run the basic setup test before installing autostart:

```bash
cd /home/pi/Arcade-Kiosk
. .venv/bin/activate
python tests/test_setup.py
```

Then run the kiosk directly:

```bash
python main.py
```

Verify these before you mount hardware permanently:

- The app reaches the menu without crashing
- The display fills the screen correctly
- The cursor is hidden
- Every cabinet button works more than once
- Touch input reaches every corner of the screen
- Audio plays without distortion
- Cashout returns credits to the kiosk balance
- After optional button 10 is installed, holding Cashout + Back for less than 3 seconds does not shut down

For a combined RetroPie cabinet, stop here and use the one-card process in
[RETROPIE_INTEGRATION.md](RETROPIE_INTEGRATION.md). The remaining autostart
steps are only for a Raspberry Pi OS kiosk-only installation.

## Install Kiosk Autostart

Raspberry Pi OS uses the labwc Wayland desktop. The installer adds the kiosk to
labwc's per-user autostart file so display, touch, controller, and audio session
variables are available.

1. Make the scripts executable:

```bash
cd /home/pi/Arcade-Kiosk
chmod +x pi/launch_kiosk.sh pi/install_kiosk.sh
```

2. Install autostart and the restricted safe-poweroff permission. Replace `pi`
	if you chose a different desktop username:

```bash
sudo ./pi/install_kiosk.sh pi
```

3. Ensure Raspberry Pi OS is configured to boot to the desktop with desktop
	auto-login, then reboot:

```bash
sudo raspi-config
sudo reboot
```

4. If startup fails, inspect the log:

```bash
tail -n 100 ~/.local/state/arcade-kiosk.log
```

## Prevent Screen Blanking

Use Raspberry Pi OS's supported configuration screen:

```bash
sudo raspi-config
```

Open `Display Options`, choose `Screen Blanking`, and disable it.

## Safe Cabinet Power-Off

After optional button 10 is installed, hold **Cashout + Back** together for 3
seconds. The kiosk closes its resources
and asks Linux to power off. Wait until the green activity LED finishes its
shutdown flashes before cutting the cabinet master switch. Never cut power while
the Pi is running.

The installer grants the desktop user permission for exactly this command:

```bash
sudo -n /usr/bin/systemctl poweroff
```

## Operating Model

For your cabinet, the kiosk should own boot.

- Power on -> Raspberry Pi desktop auto-login -> kiosk starts
- RetroPie remains optional and manual
- Do not configure both RetroPie and the kiosk to autostart at the same time
- Exiting or crashing EmulationStation returns to a fresh kiosk instance

## Recovery Commands

Use `tail -n 100 ~/.local/state/arcade-kiosk.log` for startup diagnostics. Reboot
to restart the kiosk after intentionally closing it.

## Direct GPIO Note

Direct GPIO button input is a future path. Keep `SIMULATION_MODE = True` for this
USB encoder build.