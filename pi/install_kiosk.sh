#!/bin/bash
set -euo pipefail

if [ "${EUID}" -ne 0 ]; then
    echo "Run with sudo: sudo ./pi/install_kiosk.sh [username]"
    exit 1
fi

INSTALL_USER="${1:-${SUDO_USER:-}}"
if [ -z "$INSTALL_USER" ]; then
    echo "Could not determine the desktop user. Pass it explicitly, for example:"
    echo "  sudo ./pi/install_kiosk.sh pi"
    exit 1
fi

if ! id "$INSTALL_USER" >/dev/null 2>&1; then
    echo "User '$INSTALL_USER' does not exist."
    exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
LAUNCHER="$PROJECT_ROOT/pi/launch_kiosk.sh"
USER_HOME="$(getent passwd "$INSTALL_USER" | cut -d: -f6)"
INSTALL_GROUP="$(id -gn "$INSTALL_USER")"
AUTOSTART_DIR="$USER_HOME/.config/labwc"
AUTOSTART_FILE="$AUTOSTART_DIR/autostart"
LOG_DIR="$USER_HOME/.local/state"
LOG_FILE="$LOG_DIR/arcade-kiosk.log"
SUDOERS_FILE="/etc/sudoers.d/arcade-kiosk-poweroff"
SYSTEMCTL_PATH="/usr/bin/systemctl"
AUTOSTART_MARKER="# Arcade Kiosk autostart"

if [ -z "$USER_HOME" ] || [ ! -d "$USER_HOME" ]; then
    echo "Home directory not found for user '$INSTALL_USER'."
    exit 1
fi

if [ ! -x "$SYSTEMCTL_PATH" ]; then
    echo "Expected systemctl at $SYSTEMCTL_PATH, but it was not found."
    exit 1
fi

chmod +x "$LAUNCHER"
mkdir -p "$AUTOSTART_DIR" "$LOG_DIR"
touch "$AUTOSTART_FILE" "$LOG_FILE"

if ! grep -Fq "$AUTOSTART_MARKER" "$AUTOSTART_FILE"; then
    {
        echo
        echo "$AUTOSTART_MARKER"
        printf '"%s" >> "%s" 2>&1 &\n' "$LAUNCHER" "$LOG_FILE"
    } >> "$AUTOSTART_FILE"
fi

chown -R "$INSTALL_USER:$INSTALL_GROUP" "$AUTOSTART_DIR" "$LOG_DIR"

SUDOERS_TEMP="$(mktemp)"
trap 'rm -f "$SUDOERS_TEMP"' EXIT
printf '%s ALL=(root) NOPASSWD: %s poweroff\n' "$INSTALL_USER" "$SYSTEMCTL_PATH" > "$SUDOERS_TEMP"
chmod 0440 "$SUDOERS_TEMP"
visudo -cf "$SUDOERS_TEMP"
install -o root -g root -m 0440 "$SUDOERS_TEMP" "$SUDOERS_FILE"

if systemctl list-unit-files arcade-kiosk.service >/dev/null 2>&1; then
    systemctl disable --now arcade-kiosk.service || true
fi
rm -f /etc/systemd/system/arcade-kiosk.service
systemctl daemon-reload

echo "Arcade Kiosk will start when '$INSTALL_USER' logs into the labwc desktop."
echo "Reboot to test: sudo reboot"
echo "Runtime log: $LOG_FILE"
echo "Safe shutdown: hold CASHOUT + BACK for 3 seconds."