"""Application entrypoint for the Video Poker Arcade Kiosk."""

from __future__ import annotations

import shutil
import subprocess
import sys
import traceback

from app.kiosk import VideoPokerKiosk


def launch_retropie() -> None:
    """Run EmulationStation and wait until the user exits RetroPie."""
    command = shutil.which("emulationstation")
    if command is None:
        print("\nRetroPie is not installed or emulationstation is not on PATH.")
        return

    print("\nLaunching RetroPie...")
    subprocess.run([command], check=False)


def main() -> None:
    """Launch kiosk application."""
    try:
        kiosk = VideoPokerKiosk()
        kiosk.run()
        if kiosk.next_application == "retropie":
            launch_retropie()
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
    except Exception as exc:
        print(f"\n\nError: {exc}")
        traceback.print_exc()
    finally:
        sys.exit(0)


if __name__ == "__main__":
    main()
