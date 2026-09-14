# Complete Beginner Raspberry Pi Installation Guide
### One SD Card for RetroPie and Arcade Kiosk

This guide starts with a blank microSD card. RetroPie is the operating system
image and EmulationStation is the screen shown at boot. Arcade Kiosk is added
to EmulationStation as a Port. Do not install RetroPie from GitHub and do not
install Raspberry Pi OS on a second card.

---

## Part 1 - What You Are Building

```text
Power on
  -> RetroPie starts
    -> EmulationStation opens
      -> PORTS
        -> Arcade Kiosk
          -> EXIT returns to EmulationStation
```

RetroPie, legal ROM files, and Arcade Kiosk all live on one microSD card. Keep
a USB keyboard nearby until the final test is complete.

---

## Part 2 - What You Need

| Item | Recommended |
|---|---|
| Raspberry Pi | Pi 4B with 4 GB RAM |
| Storage | 64 GB or 128 GB Class 10, A1/A2 microSD card |
| Power | Official Pi 4 USB-C power supply |
| Cooling | Ventilated case, heatsinks, and fan |
| Display | 1920x1080 HDMI display or touchscreen |
| Controls | USB arcade encoder, joystick, 10 installed buttons, and 1 optional utility button |
| Setup input | USB keyboard and mouse |
| File transfer | USB flash drive formatted as FAT32 |

Connect HDMI, touchscreen USB, keyboard, and arcade encoder before connecting
the Pi power supply. Never remove power while the Pi is running.

---

## Part 3 - Flash RetroPie to the SD Card

### Step 1 - Download the correct RetroPie image

1. On the Windows PC, open [retropie.org.uk/download](https://retropie.org.uk/download/).
2. Download the pre-made image for **Raspberry Pi 4/400**.
3. Do not download `RetroPie-Setup` from GitHub.
4. Keep the downloaded `.gz` image file. Raspberry Pi Imager can open it
   without manually extracting it.

The Pi 4/400 image is for the Pi 4 recommended by this guide. If your hardware
is different, stop and choose the image specifically listed for that model.

### Step 2 - Write the image

1. Install [Raspberry Pi Imager](https://www.raspberrypi.com/software/) on Windows.
2. Insert the microSD card into the Windows PC.
3. Open Raspberry Pi Imager and select your Pi model.
4. Choose **Use custom** in the operating-system list.
5. Select the downloaded RetroPie `.gz` image.
6. Select the microSD card as storage.
7. Start writing and confirm the erase warning.
8. Wait for both writing and verification to finish.
9. Safely eject the card and insert it into the powered-off Pi.

This card now contains the operating system. Do not flash Raspberry Pi OS over
it later.

---

## Part 4 - First RetroPie Boot

1. Connect the display, keyboard, arcade encoder, network cable if available,
   and power supply.
2. Wait while RetroPie expands the filesystem and starts EmulationStation.
   The first boot can take several minutes.
3. When controller configuration appears, hold the cabinet `ACTION` button to
   begin. A keyboard can also be configured temporarily.

Use this suggested cabinet mapping:

| EmulationStation action | Cabinet control |
|---|---|
| D-pad | Joystick |
| A | DRAW / DEAL-DRAW |
| B | BACK |
| X | BET ONE |
| Y | MAX BET |
| Start | SELECT / START (top-right button) |
| Select and Hotkey Enable, for now | HOLD 5 |
| Shoulders and triggers | HOLD 1-4 |

Hold any already-mapped button to skip controls the cabinet does not have.
With the current ten buttons, `HOLD 5 + SELECT/START` exits an emulator game. When
the optional utility button is installed, map it to both Select and Hotkey
Enable, then use `utility + SELECT/START`. Do not use `CASHOUT + BACK` as an emulator
shortcut; Arcade Kiosk reserves that pair for safe shutdown.

### Connect to the internet

Ethernet is simplest: connect a network cable before booting. For Wi-Fi:

1. Open **RETROPIE** in EmulationStation.
2. Open **WiFi**.
3. Choose **Connect to WiFi network**.
4. Select the network and enter its password with the keyboard.
5. Note the displayed IP address for later troubleshooting.

---

## Part 5 - Open the Linux Command Line

Press `F4` on the keyboard to close EmulationStation. A text prompt appears.
If asked to log in, the standard pre-made RetroPie image uses:

```text
username: pi
password: raspberry
```

Change the default password before putting the cabinet on a network:

```bash
passwd
```

Enter the old password, then enter the new password twice. Password characters
do not appear while typing; that is normal.

Check the installed Python version:

```bash
python3 --version
```

Arcade Kiosk supports Python 3.7 or newer on RetroPie. The installer stops with
a clear message if the image is too old.

---

## Part 6 - Copy Arcade Kiosk to the Pi

The final project path should be `$HOME/Arcade-Kiosk`. Choose one method.

### Option A - USB flash drive

1. On Windows, copy the entire `Arcade-Kiosk` folder to a FAT32 USB drive.
2. Omit `.venv`, `.pytest_cache`, and all `__pycache__` folders.
3. Safely eject the USB drive and connect it to the running Pi.
4. At the Pi command line, locate the project folder:

```bash
find /media -maxdepth 3 -type d -name 'Arcade-Kiosk' 2>/dev/null
```

The command should print a path such as `/media/usb0/Arcade-Kiosk` or
`/media/pi/DRIVE_NAME/Arcade-Kiosk`. Copy using the exact path it prints. For
example, if it prints `/media/usb0/Arcade-Kiosk`, run:

```bash
cp -a /media/usb0/Arcade-Kiosk "$HOME/"
test -f "$HOME/Arcade-Kiosk/main.py" && echo "Copy successful"
cd "$HOME/Arcade-Kiosk"
ls
```

You should see `main.py`, `config.py`, `requirements.txt`, and the `app`,
`display`, `game`, and `pi` folders. If `find` prints nothing, check the drive
with `ls /media` and confirm on Windows that the USB contains a folder named
exactly `Arcade-Kiosk` (capitalization matters on Linux).

### Option B - Clone Arcade Kiosk from GitHub

This downloads Arcade Kiosk, not RetroPie. Use it only when the latest project
changes have been pushed to the repository:

```bash
sudo apt-get update
sudo apt-get install -y git
cd "$HOME"
git clone https://github.com/orrrnicholas/Arcade-Kiosk.git
cd "$HOME/Arcade-Kiosk"
```

### Delete the old installation and install a fresh USB copy

Use these steps each time you want a completely fresh copy during testing.
This deletes the entire old project, including `.venv`, tickets, statistics,
cached files, and any other files inside `$HOME/Arcade-Kiosk`. It also removes
the old Ports launcher and kiosk log. Nothing from the old installation is
preserved.

1. Exit Arcade Kiosk so it is not running, return to EmulationStation, and
  press `F4` to open the command line.
2. On Windows, replace the `Arcade-Kiosk` folder on the FAT32 USB drive with a
  complete copy of the newly changed project. Do not include `.venv`,
  `.pytest_cache`, or any `__pycache__` folders.
3. Safely eject the USB drive from Windows and connect it to the Pi.
4. Find the current location of the project on the USB drive:

```bash
find /media -maxdepth 3 -type d -name 'Arcade-Kiosk' 2>/dev/null
```

5. Read the path printed by `find`. It might be
  `/media/usb0/Arcade-Kiosk`, `/media/usb1/Arcade-Kiosk`, or
  `/media/pi/DRIVE_NAME/Arcade-Kiosk`. The USB number can change whenever the
  drive is reconnected.
6. Verify that the USB copy contains `main.py`. Replace the example path with
  the exact path printed in step 4:

```bash
test -f /media/usb0/Arcade-Kiosk/main.py && echo "USB copy is ready"
```

Do not continue unless this prints `USB copy is ready`.

7. Move to the home directory, then permanently delete the old project,
  launcher, log, shutdown permission, and any old update backups:

```bash
cd "$HOME"
rm -rf -- "$HOME/Arcade-Kiosk"
rm -rf -- "$HOME"/Arcade-Kiosk-update-backup-*
rm -f -- "$HOME/RetroPie/roms/ports/Arcade Kiosk.sh"
rm -f -- "$HOME/.local/state/arcade-kiosk.log"
sudo rm -f -- /etc/sudoers.d/arcade-kiosk-poweroff
```

These commands cannot be undone. The quotes and full `$HOME` paths are
intentional; type them exactly as shown. They do not uninstall shared RetroPie
or Python system packages. The fresh installer checks and updates those
packages as needed.

8. Copy the complete project from the USB drive as a new installation. Use the
  same USB path that you verified in step 6:

```bash
cp -a /media/usb0/Arcade-Kiosk "$HOME/Arcade-Kiosk"
```

9. Confirm that the fresh main program exists, then run the installer. It
  creates a new `.venv`, tickets folder, and Ports launcher:

```bash
test -f "$HOME/Arcade-Kiosk/main.py" && echo "Fresh copy installed"
cd "$HOME/Arcade-Kiosk"
bash pi/install_retropie_port.sh
```

10. Run the smoke test before returning to EmulationStation:

```bash
source .venv/bin/activate
python tests/test_setup.py
deactivate
```

Continue only when the test ends with `ALL TESTS PASSED`. Then run
`emulationstation` and start Arcade Kiosk from **PORTS**. Repeat this section
whenever you want to discard the installed copy and start fresh.

---

## Part 7 - Install Arcade Kiosk in EmulationStation

Run the included installer as the normal `pi` user. Do not put `sudo` before
the script command; it asks for the password only for the package and
permission steps that need it.

```bash
cd "$HOME/Arcade-Kiosk"
bash pi/install_retropie_port.sh
```

The installer:

- installs Python, Pygame, NumPy, and virtual-environment packages
- creates `.venv` using RetroPie's system Python packages
- verifies that Pygame and NumPy import correctly
- verifies drawing compatibility with RetroPie's older Pygame package
- registers PORTS in EmulationStation if the image does not already define it
- creates `$HOME/RetroPie/roms/ports/Arcade Kiosk.sh`
- grants only the permission needed for the cabinet's safe shutdown chord
- preserves the existing project and saved ticket/stat files

The final message should say **Arcade Kiosk is installed as a RetroPie Port**.
The installer is safe to run again after replacing or updating the project.

### If the installer reports a Buster repository error

The pre-made RetroPie image for Pi 4 uses Raspbian Buster. If the output says
all of the following, its original Raspbian package address has been retired:

```text
raspbian.raspberrypi.org/raspbian buster
404 Not Found
The repository no longer has a Release file
```

Stay at the command prompt. First confirm which file contains that exact old
address:

```bash
grep -Rns 'raspbian.raspberrypi.org' /etc/apt/sources.list /etc/apt/sources.list.d
```

For a standard RetroPie image, the result begins with `/etc/apt/sources.list`.
If it names a different file, stop and use that filename instead in the next
two commands. Back up the file before changing it:

```bash
sudo cp /etc/apt/sources.list /etc/apt/sources.list.before-buster-fix
```

Replace only the retired server address with the signed legacy Raspbian
server. Keep the distribution name `buster` unchanged:

```bash
sudo sed -i 's|http://raspbian.raspberrypi.org/raspbian|https://legacy.raspbian.org/raspbian|g' /etc/apt/sources.list
```

Check the result:

```bash
cat /etc/apt/sources.list
```

The Raspbian line should now look similar to this:

```text
deb https://legacy.raspbian.org/raspbian/ buster main contrib non-free rpi
```

Download the package lists again. The option approves the official
repository's one-time change from the old `oldstable` Suite label:

```bash
sudo apt-get update --allow-releaseinfo-change-suite
```

Continue only when that command finishes without an `E:` error. Then run the
Arcade Kiosk installer again:

```bash
cd "$HOME/Arcade-Kiosk"
bash pi/install_retropie_port.sh
```

Do not type `pi/install_retropie_port.sh` by itself; that can report
`Permission denied`. Do not disable Apt security checks, and do not replace
`buster` with another Debian release name.

---

## Part 8 - Run the Smoke Test

```bash
cd "$HOME/Arcade-Kiosk"
source .venv/bin/activate
python tests/test_setup.py
```

Confirm that the last result says `ALL TESTS PASSED`. Then leave the virtual
environment:

```bash
deactivate
```

If the test reports a missing module, rerun Part 7 before troubleshooting
anything else.

If the test says `cannot import name 'comb' from 'math'`, the project files on
the Pi are an older copy that is not compatible with RetroPie's Python 3.7.
Refresh the complete project by following **Replace old files with USB updates
during testing** in Part 6, then run this smoke test again.

---

## Part 9 - Start Arcade Kiosk from EmulationStation

Return to EmulationStation:

```bash
emulationstation
```

If the **PORTS** system does not appear immediately, open the EmulationStation
main menu and choose **Quit**, then **Restart EmulationStation**.

1. Open **PORTS**.
2. Select **Arcade Kiosk**.
3. Wait for the full-screen game menu.
4. On the kiosk main menu, choose **EXIT**, or press the cabinet `BACK` button.
5. Confirm **EXIT** and verify that EmulationStation returns.

Do not start `emulationstation` from inside Arcade Kiosk. The EXIT action closes
the kiosk and returns control to the EmulationStation process that launched it.

---

## Part 10 - Test Arcade Controls in the Kiosk

If the buttons do not match their labels, exit to EmulationStation, press `F4`,
and run the controller probe:

```bash
cd "$HOME/Arcade-Kiosk"
source .venv/bin/activate
python tools/controller_probe.py
```

Press every button and move the joystick in all directions. Compare the
reported values with `USB_CONTROLLER_BUTTON_MAPPINGS` in `config.py`.

| Kiosk button | Expected controller number |
|---|---|
| HOLD 1-5 | `0` through `4` |
| BET ONE | `5` |
| MAX BET | `6` |
| DRAW / A | `7` |
| SELECT / START | `8` |
| BACK / SERVICE | `9` |
| Optional CASHOUT / HOTKEY utility | `10` |

The optional button may be absent. Arcade Kiosk ignores button `10` on a
ten-button controller. When installed, it is Cashout inside the kiosk and is
configured separately as Select/Hotkey in EmulationStation.

Keep `SIMULATION_MODE = True` for a USB game-controller encoder. Set it to
`False` only for a separately implemented direct-GPIO control system.

---

## Part 11 - Add Games You Legally Own

RetroPie does not include commercial games. Add only ROM and BIOS files you
are legally permitted to use. Typical folders are:

```text
$HOME/RetroPie/roms/nes
$HOME/RetroPie/roms/snes
$HOME/RetroPie/roms/arcade
```

Copy files from a USB drive at the command line, or use RetroPie's documented
USB ROM-transfer or network-share method. Each system appears only when its ROM
folder contains a recognized file. Some systems require separately obtained
BIOS files with exact names and checksums.

Restart EmulationStation after adding games. With the current panel, test that
`HOLD 5 + SELECT/START` returns from an emulator game to EmulationStation. After
the utility button is added, test `utility + SELECT/START` instead.

---

## Part 12 - Display, Audio, and Screen Blanking

Test these before mounting the Pi inside the cabinet:

- the kiosk fills the 1920x1080 display
- touch reaches all four corners and the center
- sound comes from the intended HDMI output
- the image is not rotated or cut off

RetroPie image settings are available from **RetroPie > raspi-config**. Use its
display options to disable screen blanking. Use RetroPie audio settings to
select HDMI when sound uses the wrong output.

Do not configure a Raspberry Pi desktop, labwc autostart, or
`pi/install_kiosk.sh` for this setup. EmulationStation owns boot and the Ports
entry owns kiosk launch.

---

## Part 13 - Safe Shutdown

After the optional Cashout button is installed, hold **CASHOUT + BACK** together
for three seconds from Arcade Kiosk. The app
requests an orderly Linux shutdown using the restricted permission installed
in Part 7.

Until then, exit to EmulationStation and use **Main Menu > Quit > Shutdown
System**. Do not substitute another kiosk button for Cashout in the shutdown chord.

1. Release the buttons when the display closes or shutdown begins.
2. Wait until the Pi's green activity LED finishes flashing and remains off.
3. Wait another 10 seconds.
4. Only then turn off the cabinet master power switch.

From EmulationStation, use **Main Menu > Quit > Shutdown System**. Never cut
power while RetroPie is running; abrupt power loss can corrupt the one SD card.

---

## Part 14 - Final Acceptance Test

- [ ] Power-on reaches EmulationStation without a second SD card.
- [ ] PORTS contains Arcade Kiosk.
- [ ] Arcade Kiosk starts full-screen from PORTS.
- [ ] EXIT returns directly to EmulationStation.
- [ ] Touch works in all four corners and the center.
- [ ] HDMI sound works without distortion.
- [ ] All ten cabinet buttons perform the intended kiosk action.
- [ ] The joystick moves correctly in both applications.
- [ ] A poker game can bet, deal, hold, draw, win, and cash out.
- [ ] At least one legally installed RetroPie game starts.
- [ ] HOLD 5 + SELECT/START exits an emulator game (current panel).
- [ ] Utility + SELECT/START exits an emulator game (after button 10 is installed).
- [ ] CASHOUT + BACK safely shuts down after button 10 is installed.
- [ ] EmulationStation's Shutdown System command safely shuts down RetroPie.
- [ ] The screen remains awake during a 30-minute test.

---

## Troubleshooting

### PORTS or Arcade Kiosk does not appear

At the command line, verify the launcher:

```bash
ls -l "$HOME/RetroPie/roms/ports/Arcade Kiosk.sh"
```

If it is missing, rerun:

```bash
cd "$HOME/Arcade-Kiosk"
bash pi/install_retropie_port.sh
```

Restart EmulationStation after the installer finishes.

### Arcade Kiosk opens and immediately returns

Press `F4`, then inspect its log:

```bash
tail -n 100 "$HOME/.local/state/arcade-kiosk.log"
```

Run the smoke test from Part 8. Errors mentioning `pygame` or `numpy` normally
mean the Part 7 installer did not finish. The launcher intentionally returns to
EmulationStation after one failed start instead of repeatedly flashing a black
screen. Refresh the complete project from USB as described in Part 8 rather
than copying individual files one error at a time.

### Python is too old

Check it with `python3 --version`. Use the newest official pre-made RetroPie
image for the Pi model and flash the card again. Do not replace RetroPie's
system Python manually.

### USB project drive is not found

```bash
ls /media
ls /media/usb*
```

Try the populated `usb0` through `usb7` directory. Confirm the drive uses a
Linux-readable format such as FAT32.

### Buttons do not respond

Run `tools/controller_probe.py` as shown in Part 10. EmulationStation and Arcade
Kiosk store their mappings separately, so verify both configurations.

### An emulator game will not exit

Confirm that EmulationStation mapped `CASHOUT` as **Hotkey Enable** and
`MAX BET` as **Start**, then press them together.

### Safe shutdown reports a permission error

Rerun `bash pi/install_retropie_port.sh` as the normal user. Do not run that
installer itself with `sudo`.

### Game is slow or choppy

- confirm the image matches the Pi model
- use a Class 10, A1/A2 microSD card
- verify the cooling fan works
- run `vcgencmd measure_temp`; temperatures near 80 C need better cooling

---

## Quick Reference

```text
Start Arcade Kiosk:
  EmulationStation -> PORTS -> Arcade Kiosk

Return to RetroPie:
  Kiosk main menu -> EXIT -> EXIT

Open command line:
  Press F4 in EmulationStation

Return to EmulationStation:
  emulationstation

View kiosk log:
  tail -n 100 "$HOME/.local/state/arcade-kiosk.log"

Reinstall/update the Ports entry:
  cd "$HOME/Arcade-Kiosk"
  bash pi/install_retropie_port.sh

Exit an emulator game:
  Current panel: HOLD 5 + SELECT/START
  After upgrade: CASHOUT/HOTKEY utility + SELECT/START

Safe shutdown from kiosk:
  After utility installation: hold CASHOUT + BACK for 3 seconds
  Before utility installation: exit and use EmulationStation Shutdown System
```

## Related Documentation

| File | Purpose |
|---|---|
| [RETROPIE_INTEGRATION.md](RETROPIE_INTEGRATION.md) | Technical integration model |
| [BUTTON_CONFIGURATION.md](BUTTON_CONFIGURATION.md) | Detailed controller mapping |
| [BUY_LIST_GUIDE.md](BUY_LIST_GUIDE.md) | Cabinet hardware list |
| [GPIO_IMPLEMENTATION.md](GPIO_IMPLEMENTATION.md) | Optional advanced GPIO work |