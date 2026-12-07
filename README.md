# ⛏️ SkyGrind – Minecraft macros for Skyblock & modpacks

🇬🇧 **English** · 🇩🇪 [Deutsch](README.de.md)

No more clicking a thousand times for a handful of pebbles. SkyGrind takes over
the boring grind in Minecraft (Java Edition) on Linux with KDE Plasma:
right-click spam, sneak spam, timed attacks and anything else you build yourself.
Every macro sits on a key: either **on/off** (toggle) or **while held** (hold).

- Macros run **only while Minecraft is the focused window**. Switch windows and
  everything stops on its own, and every held key is released.
- A tray icon shows the current status and all key bindings.
- You write your own macros in a few lines in [`minecraft.py`](minecraft.py).
- Works with any modpack and any mod loader (Vanilla, Fabric, Forge, NeoForge),
  because SkyGrind only presses keys like you do – it is not a mod.

## What for?

| Use                              | Example                                                          | Macro                      |
|----------------------------------|------------------------------------------------------------------|----------------------------|
| **Collecting pebbles**           | Skyblock start in **ATM10: To The Sky**                          | Right-click spam           |
| **Sieving**                      | Ex Nihilo-style sieves in Skyblock packs                         | Right-click spam           |
| **Growing trees & crops**        | Packs and mods where sneaking ("twerking") speeds up growth      | Sneak spam                 |
| **AFK mob farm**                 | Hit with full sword cooldown, sneaking so you don't fall off     | Attack every 2 s + LSHIFT  |
| **Continuous use**               | Placing items, filling machines by hand, bone meal               | Right-click spam (+ LSHIFT) |

Typical packs: **ATM10: To The Sky**, other Skyblock and Stoneblock packs,
SkyFactory-style packs – and of course vanilla farms.

## Requirements

- Linux with **KDE Plasma 6** (KWin reports which window is focused; Wayland and X11)
- Arch / CachyOS (the setup script uses `pacman`)
- Python 3

## Setup

```bash
./SETUP.sh
```

This installs the packages, creates the virtual environment `.venv` and adds
your user to the `input` group. **Reboot once** afterwards.

## Start

```bash
./start_macro.sh
```

If an instance is already running, nothing happens. Output and errors go to
`/tmp/macros.log`. Quit via the tray icon → *Beenden* (quit).

Start automatically on login: *System Settings → Autostart → Add →
Add Login Script* and pick `start_macro.sh`.

## Default bindings

| Key              | Macro                                     | Type          |
|------------------|-------------------------------------------|---------------|
| F8               | Right-click spam                          | on/off        |
| F7               | Right-click spam while holding LSHIFT     | on/off        |
| F6               | Attack every 2 seconds, holding LSHIFT    | on/off        |
| MOUSE5           | Sneak spam                                | hold          |
| LSHIFT + MOUSE5  | Right-click spam                          | hold          |

To change them or add new macros, see the guide at the top of
[`minecraft.py`](minecraft.py) (written in German, but the examples speak for
themselves). Restart the program after every change.

### Writing a macro in 10 seconds

```python
def right_click_spam():
    """Right-click spam"""                          # shown in the tray menu
    tap("MOUSE_RIGHT", hold=0.001, pause=0.001)     # one run, repeated automatically

register_toggle("F8", right_click_spam)             # press = on, press again = off
register_hold("MOUSE4", right_click_spam)           # runs while the key is held
register_toggle("F7", right_click_spam, keep_pressed="LSHIFT")   # also holds shift
register_hold("MOUSE5", right_click_spam, needs="LSHIFT")        # only with shift held
```

**Tip:** SkyGrind only listens to your keys, it does not intercept them –
Minecraft still receives every trigger key. So use keys Minecraft doesn't use
itself (F4, F6–F10, MOUSE4, MOUSE5). You get a warning at startup if a trigger
key is already used by Minecraft.

## Good to know

- **Servers:** Most servers forbid macros, and fast clicking is caught by
  anti-cheat. Read the rules first.
- **`input` group:** To read your keyboard and mouse, your user is in the
  `input` group. That also means *any* program running as your user could read
  keystrokes. If you don't want that, leave the group with
  `sudo gpasswd -d $USER input` (the macros will stop working).

## Files

| File                 | Contents                                                   |
|----------------------|------------------------------------------------------------|
| `minecraft.py`       | your macros and key bindings                               |
| `virtualkeyboard.py` | the engine: sending keys, window detection, main loop      |
| `tray_runner.py`     | tray icon and program start                                |
| `start_macro.sh`     | starts everything (only one instance at a time)            |
| `SETUP.sh`           | one-time setup                                             |
| `icon.png`           | tray icon                                                  |
