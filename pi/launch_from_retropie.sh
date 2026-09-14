#!/bin/bash
set -euo pipefail

SCRIPT_PATH="$(readlink -f "${BASH_SOURCE[0]}")"
PROJECT_ROOT="$(cd "$(dirname "$SCRIPT_PATH")/.." && pwd)"
LOG_DIR="$HOME/.local/state"
LOG_FILE="$LOG_DIR/arcade-kiosk.log"

export ARCADE_KIOSK_RETROPIE_PORT=1
unset SDL_VIDEO_WINDOW_POS SDL_VIDEO_CENTERED
export SDL_VIDEO_FULLSCREEN_DISPLAY=0
mkdir -p "$LOG_DIR"
exec "$PROJECT_ROOT/pi/launch_kiosk.sh" >> "$LOG_FILE" 2>&1