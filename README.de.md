# ⛏️ SkyGrind – Minecraft-Makros für Skyblock & Modpacks

🇬🇧 [English](README.md) · 🇩🇪 **Deutsch**

Schluss mit tausend Klicks für ein paar Pebbles. SkyGrind übernimmt das
stumpfe Grinden in Minecraft (Java Edition) unter Linux mit KDE Plasma:
Rechtsklick-Spam, Sneak-Spam, Angriff im Takt und alles, was du dir selbst baust.
Jedes Makro liegt auf einer Taste: entweder **an/aus** (Toggle) oder **solange
gedrückt** (Hold).

- Die Makros laufen **nur, solange Minecraft im Vordergrund ist**. Beim
  Fensterwechsel stoppt alles von selbst, und alle gehaltenen Tasten werden losgelassen.
- Ein Symbol in der Taskleiste zeigt den Status und alle Belegungen.
- Eigene Makros schreibst du in wenigen Zeilen in [`minecraft.py`](minecraft.py).
- Funktioniert mit jedem Modpack und jedem Mod-Loader (Vanilla, Fabric, Forge,
  NeoForge), denn SkyGrind drückt nur Tasten wie du – es ist keine Mod.

## Wofür?

| Einsatz                          | Beispiel                                                        | Makro                     |
|----------------------------------|-----------------------------------------------------------------|---------------------------|
| **Pebbles sammeln**              | Skyblock-Start in **ATM10: To The Sky**                         | Rechtsklick-Spam          |
| **Sieben**                       | Siebe im Ex-Nihilo-Stil in Skyblock-Packs                       | Rechtsklick-Spam          |
| **Bäume & Pflanzen wachsen lassen** | Packs und Mods, bei denen Schleichen („Twerken“) das Wachstum beschleunigt | Sneak-Spam             |
| **AFK-Mobfarm**                  | Schlag mit vollem Schwert-Cooldown, geduckt, damit du nicht runterfällst | Angriff alle 2 s + LSHIFT |
| **Dauer-Benutzen**               | Items platzieren, Maschinen per Hand befüllen, Knochenmehl      | Rechtsklick-Spam (+ LSHIFT) |

Typische Packs: **ATM10: To The Sky**, andere Skyblock- und Stoneblock-Packs,
SkyFactory-artige Packs – und natürlich Vanilla-Farmen.

## Voraussetzungen

- Linux mit **KDE Plasma 6** (KWin meldet, welches Fenster vorne ist; Wayland und X11)
- Arch / CachyOS (das Setup-Script benutzt `pacman`)
- Python 3

## Einrichten

```bash
./SETUP.sh
```

Das installiert die Pakete, legt die virtuelle Umgebung `.venv` an und nimmt
dich in die Gruppe `input` auf. Danach **einmal neu starten**.

## Starten

```bash
./start_macro.sh
```

Läuft schon eine Instanz, passiert nichts. Ausgaben und Fehler stehen in
`/tmp/macros.log`. Beenden über das Tray-Icon → *Beenden*.

Automatisch beim Login: *Systemeinstellungen → Autostart → Hinzufügen →
Login-Skript hinzufügen* und `start_macro.sh` auswählen.

## Standard-Belegung

| Taste            | Makro                                     | Art              |
|------------------|-------------------------------------------|------------------|
| F8               | Rechtsklick-Spam                          | an/aus           |
| F7               | Rechtsklick-Spam, hält dabei LSHIFT       | an/aus           |
| F6               | Angriff alle 2 Sekunden, hält dabei LSHIFT| an/aus           |
| MOUSE5           | Sneak-Spam                                | gedrückt halten  |
| LSHIFT + MOUSE5  | Rechtsklick-Spam                          | gedrückt halten  |

Ändern oder neue Makros anlegen: siehe Anleitung oben in [`minecraft.py`](minecraft.py).
Nach jeder Änderung das Programm neu starten.

**Tipp:** Das Programm liest Tasten nur mit, es fängt sie nicht ab – Minecraft
bekommt jeden Auslöser trotzdem. Nimm deshalb Tasten, die Minecraft selbst nicht
benutzt (F4, F6–F10, MOUSE4, MOUSE5). Beim Start wird gewarnt, wenn eine Taste
schon von Minecraft belegt ist.

## Gut zu wissen

- **Server:** Auf den meisten Servern sind Makros verboten, und schnelles
  Klicken erkennt der Anti-Cheat. Erst die Regeln lesen.
- **Gruppe `input`:** Damit das Programm Tastatur und Maus lesen kann, ist dein
  Benutzer in der Gruppe `input`. Das heißt aber auch: *jedes* Programm, das
  unter deinem Benutzer läuft, könnte Tastatureingaben mitlesen. Wer das nicht
  will, nimmt sich mit `sudo gpasswd -d $USER input` wieder heraus (dann gehen
  die Makros nicht mehr).

## Dateien

| Datei                | Inhalt                                                  |
|----------------------|---------------------------------------------------------|
| `minecraft.py`       | deine Makros und Tastenbelegungen                        |
| `virtualkeyboard.py` | die Technik: Tasten senden, Fenster erkennen, Hauptschleife |
| `tray_runner.py`     | Tray-Icon und Programmstart                              |
| `start_macro.sh`     | startet das Ganze (nur einmal gleichzeitig)              |
| `SETUP.sh`           | einmalige Einrichtung                                    |
| `icon.png`           | Symbol für die Taskleiste                                |
