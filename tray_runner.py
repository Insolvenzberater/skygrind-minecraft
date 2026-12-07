"""
tray_runner.py - startet SkyGrind mit einem Symbol in der Taskleiste.

Starten:  ./start_macro.sh   (oder: .venv/bin/python tray_runner.py)
Beenden:  Tray-Icon -> Beenden
"""
import os
import threading
import time

import pystray
from PIL import Image
from pystray import MenuItem as item

import minecraft  # noqa: F401  (meldet beim Import die Makros an)
import virtualkeyboard

ICON_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icon.png")


def build_menu():
    entries = [
        item(lambda _: f"Status: {virtualkeyboard.status()}", None, enabled=False),
        pystray.Menu.SEPARATOR,
    ]
    for combo, text in virtualkeyboard.bindings():
        entries.append(item(f"{combo}: {text}", None, enabled=False))
    entries += [pystray.Menu.SEPARATOR, item("Beenden", on_quit)]
    return pystray.Menu(*entries)


def refresh_status(icon):
    """Aktualisiert den Status im Menü, sobald er sich ändert."""
    last = None
    while True:
        current = virtualkeyboard.status()
        if current != last:
            last = current
            icon.update_menu()
        time.sleep(1)


def on_quit(icon, _item):
    virtualkeyboard.shutdown()
    icon.stop()
    os._exit(0)


if __name__ == "__main__":
    threading.Thread(target=virtualkeyboard.start_listener, daemon=True).start()

    icon = pystray.Icon("SkyGrind", icon=Image.open(ICON_PATH), title="SkyGrind")
    icon.menu = build_menu()
    threading.Thread(target=refresh_status, args=(icon,), daemon=True).start()
    icon.run()
