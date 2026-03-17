# Raspberry Pi Deployment

This project is ready to run as a dedicated Raspberry Pi kiosk.

For the first cabinet build, use a USB keyboard encoder. That is the primary supported hardware path. Treat direct GPIO as an advanced follow-up task.

## Recommended Hardware

- Raspberry Pi 4 or Raspberry Pi 5
- 4 GB RAM or more
- USB keyboard encoder for arcade buttons
- HDMI display or touchscreen
- Powered speakers or monitor audio
- Reliable power supply and active cooling

## Input Recommendation

Use a USB keyboard encoder for the cabinet controls.

- Keep `SIMULATION_MODE = True` in [config.py](config.py)
- Map cabinet controls to the kiosk keyboard controls
- Do not switch to direct GPIO unless you intend to finish and test the GPIO backend

Recommended mappings:

- Hold 1-5 -> `1` `2` `3` `4` `5`
- Bet One -> `B`
- Max Bet -> `M`
- Cashout -> `C`
- Up Down Left Right -> arrow keys
- Select -> `Enter`
- Back -> `Esc`

## Initial Pi Setup

1. Update the system:

```bash
sudo apt-get update
sudo apt-get upgrade -y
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
- `SIMULATION_MODE = True` for a USB keyboard encoder
- Leave the Raspberry Pi auto-detection enabled

## Smoke Test

Run the basic setup test before installing the startup service:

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
- Audio plays without distortion
- Cashout files are written into `tickets/`

## Install As a Kiosk Service

1. Make the scripts executable:

```bash
cd /home/pi/Arcade-Kiosk
chmod +x pi/launch_kiosk.sh pi/install_service.sh
```

2. Install the systemd service:

```bash
sudo ./pi/install_service.sh pi
```

3. Start it immediately:

```bash
sudo systemctl start arcade-kiosk.service
```

4. Check logs:

```bash
journalctl -u arcade-kiosk.service -f
```

If you prefer manual installation, use [pi/arcade-kiosk.service](pi/arcade-kiosk.service) as the template and update the `User`, `WorkingDirectory`, `XAUTHORITY`, and `ExecStart` values.

## Prevent Screen Blanking

If you run the Pi desktop, disable blanking for kiosk use.

One simple approach is to add these lines to the desktop autostart file:

```bash
xset s off
xset -dpms
xset s noblank
```

On Raspberry Pi OS, that is commonly:

```bash
~/.config/lxsession/LXDE-pi/autostart
```

## Operating Model

For your cabinet, the kiosk should own boot.

- Power on -> Raspberry Pi boots -> kiosk service starts
- RetroPie remains optional and manual
- Do not configure both RetroPie and the kiosk to autostart at the same time

## Recovery Commands

```bash
sudo systemctl restart arcade-kiosk.service
sudo systemctl status arcade-kiosk.service
journalctl -u arcade-kiosk.service -n 100
```

## Direct GPIO Note

Direct GPIO is still an advanced path. The recommended cabinet build is USB encoder first, GPIO later only if you want it badly enough to own the additional testing and maintenance.