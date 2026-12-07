#!/bin/bash
# Startet SkyGrind mit Tray-Icon. Läuft schon eine Instanz, passiert nichts.
cd "$(dirname "$(realpath "$0")")" || exit 1

# Sperrdatei statt pgrep: pgrep würde auch auf einen Editor mit tray_runner.py anspringen.
exec 9>"${XDG_RUNTIME_DIR:-/tmp}/mcmacros.lock"
flock -n 9 || exit 0

exec .venv/bin/python -u tray_runner.py > /tmp/macros.log 2>&1
