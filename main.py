"""Application entrypoint for the Video Poker Arcade Kiosk."""

from __future__ import annotations

import shutil
import subprocess
import sys
import traceback

from app.pygame_compat import enable_legacy_pygame_compatibility

enable_legacy_pygame_compatibility()

from app.kiosk import VideoPokerKiosk  # noqa: E402


def launch_retropie() -> None:
    """Run EmulationStation and wait until the user exits RetroPie."""
    command = shutil.which("emulationstation")
    if command is None:
        print("\nRetroPie is not installed or emulationstation is not on PATH.")
        return

    print("\nLaunching RetroPie...")
    subprocess.run([command], check=False)


def power_off_system() -> None:
    """Request an orderly operating-system shutdown."""
    print("\nPowering off Raspberry Pi...")
    result = subprocess.run(
        ["sudo", "-n", "/usr/bin/systemctl", "poweroff"],
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError("Poweroff command failed; check the kiosk sudoers installation")


def main() -> int:
    """Launch kiosk application."""
    try:
        while True:
            kiosk = VideoPokerKiosk()
            kiosk.run()
            if kiosk.next_application == "retropie":
                launch_retropie()
                continue
            if kiosk.next_application == "shutdown":
                power_off_system()
            return 0
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
        return 0
    except Exception as exc:
        print(f"\n\nError: {exc}")
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
