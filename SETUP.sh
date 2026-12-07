#!/bin/bash
# Setup fuer frisches CachyOS. Jede Zeile wurde einzeln getestet.
set -e
cd "$(dirname "$(realpath "$0")")"

sudo pacman -S --needed --noconfirm python python-evdev python-pillow python-gobject libayatana-appindicator

python -m venv --system-site-packages .venv
.venv/bin/pip install --quiet pystray

sudo usermod -aG input "$USER"

echo "Fertig. Einmal neustarten"
