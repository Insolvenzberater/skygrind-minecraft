"""
============================================================
 SKYGRIND  -  hier stehen deine Minecraft-Makros
============================================================

Ein Makro besteht aus zwei Teilen:

  1. Einer FUNKTION, die EINEN Durchlauf beschreibt. Das Programm wiederholt
     sie automatisch, solange das Makro läuft.
  2. Einer ZEILE ganz unten, die die Funktion an eine Taste bindet.

Makros reagieren nur, wenn Minecraft im Vordergrund ist. Wechselst du das
Fenster, stoppt alles von selbst und alle gehaltenen Tasten werden losgelassen.


------------------------------------------------------------
 SCHRITT 1: Funktion schreiben
------------------------------------------------------------

    def right_click_spam():
        \"\"\"Rechtsklick-Spam\"\"\"            <- dieser Text erscheint beim Start in der Liste
        tap("MOUSE_RIGHT", hold=0.001, pause=0.001)

  Befehle, die du in einer Funktion benutzen kannst:

    tap("TASTE")                  Taste einmal drücken und loslassen
    tap("TASTE", hold=0.05, pause=0.05)
                                  hold  = wie lange die Taste gedrückt bleibt (Sekunden)
                                  pause = wie lange danach gewartet wird (Sekunden)
    wait(1.5)                     (optional) zusätzliche Pause, z. B. zwischen zwei Tasten

  Tastennamen:  A bis Z, 0 bis 9, F1 bis F12, SPACE, ENTER, ESC, TAB, UP, DOWN,
                LEFT, RIGHT, LSHIFT, LCTRL, LALT, MOUSE_LEFT, MOUSE_RIGHT,
                MOUSE_MIDDLE, MOUSE4, MOUSE5

  Wie schnell?  Minecraft rechnet 20 Mal pro Sekunde, also alle 50 ms.
                - Klicks (MOUSE_LEFT/RIGHT) zählt Minecraft einzeln, die gehen
                  nicht verloren - auch mehrere Klicks im selben Tick zählen.
                  Darum ist hold=0.001, pause=0.001 ingame spürbar schneller.
                - Gehaltene Tasten (z. B. LSHIFT zum Schleichen) schaut Minecraft
                  nur einmal pro Tick an. hold und pause dafür mindestens 0.06.


------------------------------------------------------------
 SCHRITT 2: An eine Taste binden
------------------------------------------------------------

    register_toggle("F8", right_click_spam)    Taste drücken = an, nochmal drücken = aus
    register_hold("MOUSE4", right_click_spam)  läuft nur, solange die Taste gedrückt ist

  Die Funktion schreibst du OHNE Klammern. Jede Taste kann nur ein Toggle haben.
  Mehrere Makros mit Hold auf derselben Taste sind erlaubt, wenn sie sich
  durch "needs" unterscheiden.

  Welche Taste?  Minecraft bekommt den Auslöser trotzdem mit. Nimm also Tasten,
                 die Minecraft selbst nicht benutzt: F4, F6 bis F10, MOUSE4, MOUSE5.
                 (F5 wechselt z. B. die Kamera, F3 öffnet das Debug-Menü.)
                 Beim Start wird gewarnt, wenn eine Taste doppelt belegt ist.


------------------------------------------------------------
 OPTIONAL: Zusatzfunktionen für die Taste
------------------------------------------------------------

  keep_pressed="LSHIFT"
      Hält diese Taste gedrückt, solange das Makro läuft, und lässt sie beim
      Stoppen von selbst los. Mehrere Tasten: keep_pressed=["LSHIFT", "LCTRL"]

        register_toggle("F7", right_click_spam, keep_pressed="LSHIFT")

  needs="LSHIFT"                                   (nur bei register_hold)
      Das Makro startet nur, wenn du diese Taste zusätzlich gedrückt hältst.
      So kann dieselbe Taste je nach Kombination etwas anderes tun:

        register_hold("MOUSE5", sneak_spam)
        register_hold("MOUSE5", right_click_spam, needs="LSHIFT")


Nach jeder Änderung das Programm neu starten (Tray-Icon -> Beenden, dann neu öffnen).
Fehlermeldungen stehen in /tmp/macros.log.
"""
from virtualkeyboard import tap, wait, register_toggle, register_hold  # noqa: F401


# ============================================================
# MAKROS
# ============================================================

def right_click_spam():
    """Rechtsklick-Spam"""
    tap("MOUSE_RIGHT", hold=0.001, pause=0.001)  # so schnell wie möglich


def sneak_spam():
    """Sneak-Spam"""
    tap("LSHIFT", hold=0.06, pause=0.06)        # gut 8 Mal pro Sekunde


def attack_every_2s():
    """Angriff alle 2 Sekunden"""
    tap("MOUSE_LEFT", hold=0.05, pause=2)


# ============================================================
# BELEGUNGEN
# ============================================================

register_toggle("F8", right_click_spam)
register_toggle("F7", right_click_spam, keep_pressed="LSHIFT")
register_toggle("F6", attack_every_2s, keep_pressed="LSHIFT")

register_hold("MOUSE5", sneak_spam)
register_hold("MOUSE5", right_click_spam, needs="LSHIFT")
