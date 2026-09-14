#!/bin/bash
set -euo pipefail

if [ "${EUID}" -eq 0 ]; then
    echo "Run this installer as the RetroPie user, without sudo:"
    echo "  bash pi/install_retropie_port.sh"
    exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
PORTS_DIR="$HOME/RetroPie/roms/ports"
PORT_LAUNCHER="$PORTS_DIR/Arcade Kiosk.sh"
KIOSK_LAUNCHER="$PROJECT_ROOT/pi/launch_from_retropie.sh"
SUDOERS_FILE="/etc/sudoers.d/arcade-kiosk-poweroff"
SYSTEMCTL_PATH="$(command -v systemctl)"

if [ ! -d "$HOME/RetroPie" ]; then
    echo "RetroPie home directory not found at $HOME/RetroPie."
    echo "Flash and boot a RetroPie image before running this installer."
    exit 1
fi

echo "Installing Arcade Kiosk runtime packages..."
sudo apt-get update
sudo apt-get install -y python3 python3-numpy python3-pygame python3-venv

python3 - <<'PY'
import sys

if sys.version_info < (3, 7):
    raise SystemExit("Arcade Kiosk requires Python 3.7 or newer")
print("Using Python {}.{}.{}".format(*sys.version_info[:3]))
PY

if [ ! -d "$PROJECT_ROOT/.venv" ]; then
    python3 -m venv --system-site-packages "$PROJECT_ROOT/.venv"
fi

PYTHONPATH="$PROJECT_ROOT" "$PROJECT_ROOT/.venv/bin/python" - <<'PY'
import numpy
import pygame
from app.pygame_compat import enable_legacy_pygame_compatibility

print("Pygame {} and NumPy {} are available".format(pygame.version.ver, numpy.__version__))
enable_legacy_pygame_compatibility()
surface = pygame.Surface((16, 16))
pygame.draw.rect(surface, (255, 255, 255), surface.get_rect(), width=1, border_radius=2)
pygame.draw.line(surface, (255, 255, 255), (0, 0), (15, 15), width=1)
print("Pygame drawing compatibility check passed")
PY

mkdir -p "$PORTS_DIR" "$PROJECT_ROOT/tickets"
chmod +x "$PROJECT_ROOT/pi/launch_kiosk.sh" "$KIOSK_LAUNCHER"
ln -sfn "$KIOSK_LAUNCHER" "$PORT_LAUNCHER"

register_ports_system() {
    local config_file="$1"
    local use_sudo="$2"
    local command=("$PROJECT_ROOT/.venv/bin/python" - "$config_file" "$PORTS_DIR")

    if [ "$use_sudo" = "true" ]; then
        command=(sudo "${command[@]}")
    fi

    "${command[@]}" <<'PY'
import os
import shutil
import sys
import xml.etree.ElementTree as ET

config_file, ports_dir = sys.argv[1:]
tree = ET.parse(config_file)
root = tree.getroot()
if any(system.findtext("name") == "ports" for system in root.findall("system")):
    raise SystemExit()

backup_file = config_file + ".before-arcade-kiosk"
if not os.path.exists(backup_file):
    shutil.copy2(config_file, backup_file)

system = ET.SubElement(root, "system")
for name, value in (
    ("name", "ports"),
    ("fullname", "Ports"),
    ("path", ports_dir),
    ("extension", ".sh .SH"),
    ("command", "bash %ROM%"),
    ("platform", "pc"),
    ("theme", "ports"),
):
    ET.SubElement(system, name).text = value

tree.write(config_file, encoding="unicode")
print("Registered Ports in {}".format(config_file))
PY
}

SYSTEMS_CONFIG="/etc/emulationstation/es_systems.cfg"
if [ -f "$SYSTEMS_CONFIG" ]; then
    register_ports_system "$SYSTEMS_CONFIG" true
fi

for USER_SYSTEMS_CONFIG in \
    "$HOME/.emulationstation/es_systems.cfg" \
    "/opt/retropie/configs/all/emulationstation/es_systems.cfg"; do
    if [ -f "$USER_SYSTEMS_CONFIG" ]; then
        register_ports_system "$USER_SYSTEMS_CONFIG" false
    fi
done

SUDOERS_TEMP="$(mktemp)"
trap 'rm -f "$SUDOERS_TEMP"' EXIT
printf '%s ALL=(root) NOPASSWD: %s poweroff\n' "$USER" "$SYSTEMCTL_PATH" > "$SUDOERS_TEMP"
chmod 0440 "$SUDOERS_TEMP"
sudo visudo -cf "$SUDOERS_TEMP"
sudo install -o root -g root -m 0440 "$SUDOERS_TEMP" "$SUDOERS_FILE"

echo
echo "Arcade Kiosk is installed as a RetroPie Port."
echo "Restart EmulationStation, open PORTS, and select Arcade Kiosk."
echo "Inside Arcade Kiosk, use EXIT or press Back from the main menu to return."
echo "Runtime log: $HOME/.local/state/arcade-kiosk.log"