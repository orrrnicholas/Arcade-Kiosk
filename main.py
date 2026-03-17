"""Application entrypoint for the Video Poker Arcade Kiosk."""

from __future__ import annotations

import sys
import traceback

from app.kiosk import VideoPokerKiosk


def main() -> None:
    """Launch kiosk application."""
    try:
        kiosk = VideoPokerKiosk()
        kiosk.run()
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
    except Exception as exc:
        print(f"\n\nError: {exc}")
        traceback.print_exc()
    finally:
        sys.exit(0)


if __name__ == "__main__":
    main()
