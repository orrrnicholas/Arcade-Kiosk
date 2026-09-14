#!/bin/bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

cd "$PROJECT_ROOT"

export PYTHONUNBUFFERED=1
export PYGAME_HIDE_SUPPORT_PROMPT=1
export SDL_VIDEO_MINIMIZE_ON_FOCUS_LOSS=0
export SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS=1

mkdir -p tickets

if [ -f ".venv/bin/activate" ]; then
    . ".venv/bin/activate"
    PYTHON_BIN="python"
else
    PYTHON_BIN="python3"
fi

if "$PYTHON_BIN" main.py; then
    exit 0
fi

status=$?
echo "Arcade Kiosk exited unexpectedly (status $status)."
echo "Review $HOME/.local/state/arcade-kiosk.log for the error."
exit "$status"