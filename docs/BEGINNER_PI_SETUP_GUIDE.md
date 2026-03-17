# Beginner Raspberry Pi Setup Guide
### From Zero to Running Arcade Kiosk

This guide assumes you have never used a Raspberry Pi before.  Follow every
step in order and you will have the arcade kiosk booting automatically when
you plug the cabinet in.

---

## Part 1 — What You Are Building

A Raspberry Pi is a small, cheap computer about the size of a credit card.
You will use it as the brain of your arcade cabinet.

```
When you plug in power:
  Raspberry Pi boots
      → Kiosk software starts automatically
          → Your TV / touchscreen shows the game menu
```

No keyboard, no mouse, no Windows — just your arcade buttons and the game.

---

## Part 2 — What to Buy

### The Pi Itself

| Item | Recommended |
|---|---|
| Pi model | **Raspberry Pi 4** (4 GB RAM) or **Raspberry Pi 5** (4 GB RAM) |
| Storage | **16 GB or 32 GB microSD card** (Class 10 / A1 speed rating) |
| Power supply | Official Raspberry Pi USB-C power supply for your model |
| Case | Any case with ventilation holes, or a small fan |
| HDMI cable | Standard full-size HDMI (Pi 4 uses micro-HDMI — buy an adapter or micro-HDMI cable) |

> **Why Pi 4 or Pi 5?**  Earlier models (Pi 3, Pi Zero) do not have enough
> processing power to run this game smoothly.

### Accessories You Need for Initial Setup

You need these only during setup.  You will not need them once the cabinet
is working.

- USB keyboard (any cheap one)
- USB mouse (any)
- Computer monitor with HDMI input, or a TV

### Where to Buy

- Raspberry Pi Foundation official resellers: [raspberrypi.com/products](https://www.raspberrypi.com/products/)
- Amazon, Adafruit, SparkFun, PiShop.us (US), Pimoroni (UK)
- microSD card: any brand (Samsung, SanDisk) at 16 GB or 32 GB

---

## Part 3 — Install the Operating System

The Pi has no built-in storage — you need to write an operating system
onto the microSD card from your Windows PC.

### Step 1 — Download Raspberry Pi Imager

1. Go to: [raspberrypi.com/software](https://www.raspberrypi.com/software/)
2. Click **"Download for Windows"**
3. Install it on your Windows PC

### Step 2 — Insert the microSD card into your PC

Use the card slot on your PC or a cheap USB microSD card reader.

### Step 3 — Flash the OS

1. Open **Raspberry Pi Imager**
2. Click **"Choose Device"** → select your Pi model
3. Click **"Choose OS"**
   - Select **"Raspberry Pi OS (64-bit)"**
   - This is the full desktop version — this is what you want
4. Click **"Choose Storage"** → select your microSD card
5. Click **"Next"**

### Step 4 — Apply Settings (important!)

When it asks *"Would you like to apply OS customisation settings?"* click
**"Edit Settings"** and fill in:

| Setting | What to enter |
|---|---|
| Hostname | `arcade` (or anything you like) |
| Username | `pi` |
| Password | A password you will remember |
| Wi-Fi SSID / Password | Your home Wi-Fi name and password |
| Locale / Timezone | Your country and timezone |

Check **"Enable SSH"** on the Services tab (useful for remote access later).

Click **Save**, then **Yes** to apply, then **Yes** to write.

> ⚠️ This will erase everything on the SD card.

Wait for it to finish writing and verifying (usually 3–5 minutes).

### Step 5 — Boot the Pi

1. Eject the SD card from your PC
2. Insert it into the Raspberry Pi (slot is on the underside)
3. Connect:
   - Monitor via HDMI
   - USB keyboard and mouse
   - Power supply (last)

The Pi will boot to the desktop in about 30 seconds.  Follow any first-run
wizard it shows you (it may ask you to confirm locale and password).

---

## Part 4 — Connect to the Internet and Update

Your Pi needs to be connected to the internet to download the software.

If you set Wi-Fi during the Imager step, it should already be connected.
You can also plug in a network cable (Pi 4/5 have an Ethernet port).

Open a **Terminal** (black screen icon in the taskbar, or press Ctrl+Alt+T).
Type these commands one line at a time, pressing Enter after each:

```bash
sudo apt-get update
sudo apt-get upgrade -y
```

This updates all the built-in software.  It may take 5–15 minutes.

---

## Part 5 — Install Required Packages

Still in the terminal, run:

```bash
sudo apt-get install -y python3-pygame python3-numpy python3-venv git
```

This installs:
- **pygame** — the graphics engine the kiosk uses
- **numpy** — math library the game logic needs
- **python3-venv** — lets you create isolated Python environments
- **git** — lets you copy the project files to the Pi

---

## Part 6 — Copy the Kiosk Software to the Pi

You need to get the project files from your Windows PC onto the Pi.

### Option A — USB Flash Drive (simplest)

1. On your Windows PC, copy the entire `Arcade-Kiosk` folder to a USB drive
2. Plug the USB drive into the Pi
3. The drive appears on the desktop — open it
4. Copy the `Arcade-Kiosk` folder to your home folder:

```bash
cp -r /media/pi/YOUR_DRIVE_NAME/Arcade-Kiosk /home/pi/Arcade-Kiosk
```

Replace `YOUR_DRIVE_NAME` with whatever your USB drive is named.

### Option B — GitHub (if the project is on GitHub)

```bash
cd /home/pi
git clone https://github.com/YOUR_USERNAME/Arcade-Kiosk.git
```

Replace the URL with your actual repository URL.

---

## Part 7 — Set Up Python Environment

In the terminal:

```bash
cd /home/pi/Arcade-Kiosk
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

You will see it download and install packages.  This takes a couple of
minutes.

> **What is a virtual environment?**  It is an isolated copy of Python just
> for this project, so the kiosk's packages do not conflict with anything
> else on the Pi.

---

## Part 8 — Run the Smoke Test

This checks that everything installed correctly:

```bash
cd /home/pi/Arcade-Kiosk
source .venv/bin/activate
python tests/test_setup.py
```

You should see:

```
✓ pygame installed
✓ numpy installed
✓ config module
✓ deck module
✓ hand evaluation module
✓ paytable module
✓ poker game module
✓ input manager module
✓ renderer module
✓ sound manager module
✓ Dealt 5 cards: [...]
✓ ALL TESTS PASSED!
```

If anything shows an ✗ instead of ✓, see the **Troubleshooting** section at
the end of this guide.

---

## Part 9 — Run the Kiosk Manually (First Test)

```bash
cd /home/pi/Arcade-Kiosk
source .venv/bin/activate
python main.py
```

The game menu should appear on your screen.

Try clicking around with the mouse to confirm it works.  Press `Esc` to
return to the menu from inside a game.  Press `Ctrl+C` in the terminal to
stop it.

---

## Part 10 — Connect Your Arcade Controls (USB Encoder)

Your USB keyboard encoder makes your arcade buttons look like a keyboard to
the Pi.  This is intentional — no special driver needed.

1. Plug the USB encoder into any USB port on the Pi
2. Use your encoder's Windows configuration software to map the buttons:

| Button | Key to configure |
|---|---|
| HOLD 1 | `1` |
| HOLD 2 | `2` |
| HOLD 3 | `3` |
| HOLD 4 | `4` |
| HOLD 5 | `5` |
| BET ONE | `B` |
| MAX BET | `M` |
| ACTION / SELECT | `Enter` |
| BACK / SERVICE | `Esc` |
| Joystick UP | Arrow Up |
| Joystick DOWN | Arrow Down |
| Joystick LEFT | Arrow Left |
| Joystick RIGHT | Arrow Right |

Save the configuration to the encoder (usually a "Flash" or "Save" button
in the software).

Once it is saved, the configuration is stored on the encoder — it works on
any computer you plug it into, including the Pi, with no further setup.

### Confirm buttons work

Run the kiosk (`python main.py`) and press each button.  In the menu, the
joystick navigates between game options and `ACTION` selects.  In a game,
`HOLD 1-5` hold cards and `ACTION` deals.

---

## Part 11 — Make the Kiosk Start Automatically at Boot

Right now you have to open a terminal and type commands to start the game.
This step makes it start by itself whenever the Pi turns on.

### Step 1 — Make the scripts executable

```bash
cd /home/pi/Arcade-Kiosk
chmod +x pi/launch_kiosk.sh pi/install_service.sh
```

### Step 2 — Install the service

```bash
sudo bash pi/install_service.sh pi
```

> The `pi` at the end is your username.  If you chose a different username
> during the Imager setup step, use that username here instead.

You should see:

```
Created symlink ... → /etc/systemd/system/arcade-kiosk.service.
```

### Step 3 — Start it now (optional test, without rebooting)

```bash
sudo systemctl start arcade-kiosk.service
```

### Step 4 — Check it is running

```bash
sudo systemctl status arcade-kiosk.service
```

You should see `Active: active (running)`.

### Step 5 — Reboot and confirm

```bash
sudo reboot
```

After the Pi restarts (30 seconds), the kiosk should launch automatically
without you doing anything.

---

## Part 12 — Prevent the Screen from Going to Sleep

Raspberry Pi OS will blank the screen after a few minutes of inactivity.
For a kiosk this is annoying — fix it once:

Open the terminal and run:

```bash
sudo nano /etc/lightdm/lightdm.conf
```

Find the line that says `[Seat:*]` and add this line directly after it:

```
xserver-command=X -s 0 -dpms
```

Press `Ctrl+X`, then `Y`, then `Enter` to save.

Reboot for it to take effect:

```bash
sudo reboot
```

---

## Part 13 — Viewing Logs (When Something Goes Wrong)

If the kiosk does not start after reboot, check the logs:

```bash
journalctl -u arcade-kiosk.service -n 50
```

This shows the last 50 lines of output from the kiosk service.  Look for
any line with the word `Error` or `Traceback`.

To follow logs live:

```bash
journalctl -u arcade-kiosk.service -f
```

Press `Ctrl+C` to stop following.

### Restart the service without rebooting

```bash
sudo systemctl restart arcade-kiosk.service
```

### Stop the service temporarily (to work on the code)

```bash
sudo systemctl stop arcade-kiosk.service
```

---

## Part 14 — LED Button Backlights (Optional)

If you bought LED arcade buttons, the software already supports them.
LED control is enabled in `config.py` (`ENABLE_LED_BACKLIGHT = True`).

For the USB encoder setup (the primary build), the LEDs need to be wired
directly to Raspberry Pi GPIO output pins — the USB encoder only handles the
button switches, not the LEDs.

A full LED wiring walkthrough is beyond a beginner guide.  The short version:

1. Each LED button has a switch wire and an LED wire — they are separate
2. Route switch wires to the USB encoder (as you would for non-LED buttons)
3. Route LED wires to the GPIO output pins listed in `config.LED_GPIO_MAPPINGS`
4. Wire a 330Ω resistor in series with each LED wire
5. Connect the LED ground wires to any GND pin on the Pi

The GPIO implementation guide is at [docs/GPIO_IMPLEMENTATION.md](GPIO_IMPLEMENTATION.md).

The software will automatically light up the correct buttons for each game
state (hold buttons mirror which cards you are holding, etc.) once the GPIO
is wired.

---

## Troubleshooting

### Screen is blank / kiosk does not appear

```bash
sudo systemctl status arcade-kiosk.service
journalctl -u arcade-kiosk.service -n 50
```

Look for an error message.  Common causes:
- Missing display environment — if the Pi boots to desktop, DISPLAY should be `:0`
- Wrong path in service file — the service installer tries to detect this automatically

### "No module named pygame" error

```bash
cd /home/pi/Arcade-Kiosk
source .venv/bin/activate
pip install -r requirements.txt
```

### Buttons do not respond

- Confirm the USB encoder is plugged in
- Run `python main.py` manually from the terminal and test buttons there first
- Open a text editor and press the buttons — confirm they type the right keys
- If nothing types, the encoder is not sending keys; check the encoder configuration

### Game crashes when starting

Run the smoke test:

```bash
cd /home/pi/Arcade-Kiosk
source .venv/bin/activate
python tests/test_setup.py
```

Report any failures.

### "Permission denied" when running install script

Add `sudo` before your command:

```bash
sudo bash pi/install_service.sh pi
```

### Game is slow / choppy

The Pi auto-detection in `config.py` applies performance settings automatically.
If it still feels slow:

- Confirm you have a Pi 4 or Pi 5, not a Pi 3 or Zero
- Make sure the SD card is at least Class 10 / A1 rated
- Check the Pi is not overheating: `vcgencmd measure_temp`
  - Over 80°C means you need better cooling (a heatsink or small fan)

---

## Quick Reference Card

Cut this out and keep it in the cabinet:

```
SSH login (from Windows):
  ssh pi@arcade.local
  (use your username and password)

Start kiosk:
  sudo systemctl start arcade-kiosk.service

Stop kiosk:
  sudo systemctl stop arcade-kiosk.service

Restart kiosk:
  sudo systemctl restart arcade-kiosk.service

View logs:
  journalctl -u arcade-kiosk.service -n 50

Manual run for testing:
  cd /home/pi/Arcade-Kiosk
  source .venv/bin/activate
  python main.py

Smoke test:
  python tests/test_setup.py
```

---

## Related Docs in This Project

| File | What it covers |
|---|---|
| [docs/RASPBERRY_PI_DEPLOYMENT.md](RASPBERRY_PI_DEPLOYMENT.md) | Technical deployment details |
| [docs/BUY_LIST_GUIDE.md](BUY_LIST_GUIDE.md) | What hardware to buy |
| [docs/ARCADE_BUTTON_SETUP.md](../ARCADE_BUTTON_SETUP.md) | Button wiring and panel layout |
| [docs/GPIO_IMPLEMENTATION.md](GPIO_IMPLEMENTATION.md) | Direct GPIO wiring (advanced) |
| [docs/RETROPIE_INTEGRATION.md](RETROPIE_INTEGRATION.md) | Optional RetroPie setup |
