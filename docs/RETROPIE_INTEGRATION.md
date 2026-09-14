# RetroPie Integration

The supported combined-cabinet model uses one SD card with a pre-made RetroPie
image. EmulationStation owns boot, and Arcade Kiosk is a launchable Port.

```text
RetroPie boot -> EmulationStation -> PORTS -> Arcade Kiosk
                                      ^             |
                                      +---- EXIT ---+
```

Do not clone `RetroPie-Setup` from GitHub for this model. Flash the image for
the exact Raspberry Pi model by following
[BEGINNER_PI_SETUP_GUIDE.md](BEGINNER_PI_SETUP_GUIDE.md).

## Install the Port

Copy this repository to `~/Arcade-Kiosk` on the flashed RetroPie card, exit
EmulationStation with `F4`, and run as the normal RetroPie user:

```bash
cd ~/Arcade-Kiosk
bash pi/install_retropie_port.sh
```

The installer uses RetroPie's distro-provided Pygame and NumPy packages,
creates a virtual environment with access to them, and links this launcher:

```text
~/RetroPie/roms/ports/Arcade Kiosk.sh
  -> ~/Arcade-Kiosk/pi/launch_from_retropie.sh
```

It also installs the restricted `systemctl poweroff` permission used by the
cabinet shutdown chord. It does not replace EmulationStation autostart.

## Runtime Behavior

`launch_from_retropie.sh` sets `ARCADE_KIOSK_RETROPIE_PORT=1` before starting
the normal kiosk launcher. It also clears EmulationStation's inherited SDL
window-position hints and selects display 0 so fullscreen rendering and
touchscreen coordinates use the same physical display. In this mode:

- the bottom menu button reads **EXIT** instead of **RETROPIE**
- Back/Esc from the main menu opens a return confirmation
- confirming EXIT closes Arcade Kiosk
- RetroPie's parent process restores EmulationStation
- output is written to `~/.local/state/arcade-kiosk.log`

Without that environment variable, the existing Raspberry Pi OS behavior is
unchanged: the RETROPIE button can launch an installed `emulationstation`
executable as a child process.

## Controller Mapping

Use the same USB game-controller encoder in both applications. Each application
stores its own mapping.

| EmulationStation | Cabinet control |
|---|---|
| D-pad | Joystick |
| A | Draw / Deal-Draw |
| B | Back |
| X | Bet One |
| Y | Max Bet |
| Start | Select / Start (top-right button) |
| Select and Hotkey Enable, for now | Hold 5 |
| Left/right shoulders and triggers | Hold 1-4 |

Until the optional utility button is installed, use `Hold 5 + Select/Start` to exit
an emulator game. After installing it, map the new button to both **Select** and
**Hotkey Enable**; the normal exit chord then becomes `new utility + Select/Start`.

EmulationStation and Arcade Kiosk store independent mappings. In Arcade Kiosk,
button `8` is Select, and optional controller button `10` is Cashout. After the
optional button is installed, `Cashout + Back` is the kiosk's three-second safe
shutdown chord.

## Updating Arcade Kiosk

Replace or update the files in `~/Arcade-Kiosk`, then rerun:

```bash
cd ~/Arcade-Kiosk
bash pi/install_retropie_port.sh
```

The command refreshes dependencies, executable permissions, the Ports link,
and the safe-shutdown permission without erasing tickets or statistics.

## Diagnostics

```bash
ls -l ~/RetroPie/roms/ports/Arcade\ Kiosk.sh
tail -n 100 ~/.local/state/arcade-kiosk.log
cd ~/Arcade-Kiosk
source .venv/bin/activate
python tests/test_setup.py
```

The log includes the selected display mode and size. A normal cabinet launch
should report `Display mode: fullscreen` with the touchscreen's native
resolution. Rerun the port installer after updating the project, then restart
EmulationStation before testing display or touch changes.

Restart EmulationStation after installing the Port so it rescans launchable
entries.