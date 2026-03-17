#!/bin/bash
set -euo pipefail

if [ "${EUID}" -ne 0 ]; then
    echo "Run with sudo: sudo ./pi/install_service.sh [username]"
    exit 1
fi

INSTALL_USER="${1:-${SUDO_USER:-}}"
if [ -z "$INSTALL_USER" ]; then
    echo "Could not determine install user. Pass it explicitly, for example:"
    echo "  sudo ./pi/install_service.sh pi"
    exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
LAUNCHER="$PROJECT_ROOT/pi/launch_kiosk.sh"
SERVICE_PATH="/etc/systemd/system/arcade-kiosk.service"
USER_HOME="$(getent passwd "$INSTALL_USER" | cut -d: -f6)"

if [ ! -x "$LAUNCHER" ]; then
    chmod +x "$LAUNCHER"
fi

cat > "$SERVICE_PATH" <<EOF
[Unit]
Description=Arcade Kiosk
After=graphical.target sound.target
Wants=graphical.target

[Service]
Type=simple
User=$INSTALL_USER
WorkingDirectory=$PROJECT_ROOT
Environment=DISPLAY=:0
Environment=XAUTHORITY=$USER_HOME/.Xauthority
ExecStart=$LAUNCHER
Restart=always
RestartSec=3

[Install]
WantedBy=graphical.target
EOF

systemctl daemon-reload
systemctl enable arcade-kiosk.service

echo "Installed arcade-kiosk.service for user '$INSTALL_USER'."
echo "Start now with: sudo systemctl start arcade-kiosk.service"
echo "Check logs with: journalctl -u arcade-kiosk.service -f"