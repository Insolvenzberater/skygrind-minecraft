"""
virtualkeyboard.py - die Technik hinter den Makros.

Hier muss normalerweise nichts geändert werden. Eigene Makros kommen in minecraft.py.

Aufbau dieser Datei:
  1. Virtuelles Gerät   Tasten und Mausklicks senden
  2. Fenster-Fokus      erkennt über KWin, ob Minecraft im Vordergrund ist
  3. Makros anmelden    register_toggle() und register_hold()
  4. Hauptschleife      liest Tastatur und Maus und startet die Makros
  5. Status und Beenden für das Tray-Icon
"""
import os
import selectors
import threading
import time

from evdev import InputDevice, UInput, ecodes, list_devices
from gi.repository import Gio, GLib


# ============================================================
# 1. VIRTUELLES GERÄT: Tasten und Mausklicks senden
# ============================================================

_DEVICE_NAME = "virtual-macro-device"

ui = UInput(
    {
        ecodes.EV_KEY: list(ecodes.keys.keys()),
        # Die Maus-Achsen werden nie benutzt, sorgen aber dafür, dass der
        # Desktop das Gerät sicher als Maus erkennt.
        ecodes.EV_REL: [ecodes.REL_X, ecodes.REL_Y, ecodes.REL_WHEEL],
    },
    name=_DEVICE_NAME,
)
time.sleep(0.5)  # dem Desktop kurz Zeit geben, das neue Gerät zu erkennen

_MOUSE = {
    "MOUSE_LEFT": ecodes.BTN_LEFT,     "MOUSE1": ecodes.BTN_LEFT,
    "MOUSE_RIGHT": ecodes.BTN_RIGHT,   "MOUSE2": ecodes.BTN_RIGHT,
    "MOUSE_MIDDLE": ecodes.BTN_MIDDLE, "MOUSE3": ecodes.BTN_MIDDLE,
    "MOUSE4": ecodes.BTN_SIDE,
    "MOUSE5": ecodes.BTN_EXTRA,
}
_MOUSE_NAMES = {
    ecodes.BTN_LEFT: "MOUSE_LEFT",
    ecodes.BTN_RIGHT: "MOUSE_RIGHT",
    ecodes.BTN_MIDDLE: "MOUSE_MIDDLE",
    ecodes.BTN_SIDE: "MOUSE4",
    ecodes.BTN_EXTRA: "MOUSE5",
}


def _resolve(key_name: str) -> int:
    """Tastenname -> Tastencode. Versteht "F8", "SPACE", "LSHIFT", "MOUSE5" ..."""
    k = key_name.upper()
    if k in _MOUSE:
        return _MOUSE[k]
    k = k.removeprefix("KEY_")
    # Kurzformen: "LSHIFT" -> KEY_LEFTSHIFT, "RCTRL" -> KEY_RIGHTCTRL
    for candidate in (k,
                      "LEFT" + k[1:] if k.startswith("L") else None,
                      "RIGHT" + k[1:] if k.startswith("R") else None):
        if candidate and hasattr(ecodes, f"KEY_{candidate}"):
            return getattr(ecodes, f"KEY_{candidate}")
    raise ValueError(f"Unbekannte Taste: {key_name}")


def _name(code: int) -> str:
    """Tastencode -> lesbarer Name (für die Liste beim Start)."""
    if code in _MOUSE_NAMES:
        return _MOUSE_NAMES[code]
    n = ecodes.bytype[ecodes.EV_KEY].get(code, str(code))
    name = n[0] if isinstance(n, list) else str(n)
    return name.removeprefix("KEY_")


# Welche Tasten wir gerade gedrückt halten, und für wen.
# Tastencode -> {Thread-ID: wie oft dieser Thread sie gedrückt hat}
#
# Halten zwei Makros dieselbe Taste (z. B. eins hält LSHIFT dauerhaft, ein
# anderes tippt LSHIFT an), wird sie erst losgelassen, wenn KEINER sie mehr hält.
# So kann ein Makro einem anderen nicht die Taste "wegnehmen".
_held = {}
_held_lock = threading.Lock()


def _emit(code: int, value: int):
    ui.write(ecodes.EV_KEY, code, value)
    ui.syn()


def press(key_name: str):
    """Taste drücken (und gedrückt lassen, bis release() kommt)."""
    code = _resolve(key_name)
    me = threading.get_ident()
    with _held_lock:
        owners = _held.setdefault(code, {})
        first = not owners
        owners[me] = owners.get(me, 0) + 1
        if first:
            _emit(code, 1)


def release(key_name: str):
    """Taste loslassen. Hält ein anderes Makro sie noch, bleibt sie gedrückt."""
    code = _resolve(key_name)
    me = threading.get_ident()
    with _held_lock:
        owners = _held.get(code)
        if not owners or me not in owners:
            return
        owners[me] -= 1
        if owners[me] == 0:
            del owners[me]
        if not owners:
            del _held[code]
            _emit(code, 0)


def is_held(key_name: str) -> bool:
    """Hält gerade irgendein Makro diese Taste gedrückt?"""
    with _held_lock:
        return _resolve(key_name) in _held


def _release_own_keys():
    """Lässt alle Tasten los, die der aktuelle Thread noch hält."""
    me = threading.get_ident()
    with _held_lock:
        for code in list(_held):
            owners = _held[code]
            owners.pop(me, None)
            if not owners:
                del _held[code]
                _emit(code, 0)


def release_all():
    """Lässt alles los, was wir gerade gedrückt halten - egal für wen."""
    with _held_lock:
        for code in list(_held):
            _emit(code, 0)
        _held.clear()


_ctx = threading.local()   # merkt sich, welches Makro im aktuellen Thread läuft


def wait(seconds: float):
    """Pause. Endet sofort, wenn das Makro gestoppt wird oder Minecraft den Fokus verliert."""
    entry = getattr(_ctx, "entry", None)
    end = time.monotonic() + seconds
    while (left := end - time.monotonic()) > 0:
        if entry and (not entry["event"].is_set() or _stop.is_set() or not is_minecraft_active()):
            return
        time.sleep(min(left, 0.02))


def tap(key_name: str, hold: float = 0.05, pause: float = 0.05):
    """Taste drücken, `hold` Sekunden halten, loslassen, `pause` Sekunden warten."""
    press(key_name)
    try:
        wait(hold)
    finally:
        release(key_name)
    wait(pause)


# ============================================================
# 2. FENSTER-FOKUS: ist Minecraft im Vordergrund? (KWin + D-Bus)
# ============================================================
# Ein kleines Script läuft in KWin und meldet jeden Fensterwechsel per D-Bus.
# Solange keine Meldung da ist, gilt Minecraft als NICHT aktiv (es wird nichts gesendet).

_SERVICE = "local.mcmacros.Focus"
_SCRIPT_NAME = "mcmacros-focus"

_XML = """
<node>
  <interface name='local.mcmacros.Focus'>
    <method name='Update'>
      <arg type='s' name='cls' direction='in'/>
      <arg type='s' name='caption' direction='in'/>
      <arg type='s' name='pid' direction='in'/>
    </method>
  </interface>
</node>
"""

# Dieses JavaScript läuft innerhalb von KWin (Plasma 6).
_KWIN_SCRIPT = """
function report(w) {
    var cls = w ? (w.resourceClass || "") : "";
    var cap = w ? (w.caption || "") : "";
    var pid = w ? String(w.pid || 0) : "0";
    callDBus("local.mcmacros.Focus", "/Focus", "local.mcmacros.Focus", "Update", cls, cap, pid);
}
workspace.windowActivated.connect(report);
report(workspace.activeWindow);
"""

_mc_active = False
_last_seen = None
_conn = None


def is_minecraft_active() -> bool:
    return _mc_active


def _is_minecraft(window_class: str, pid: int) -> bool:
    """Fensterklasse beginnt mit "minecraft", ODER das Fenster gehört zu einem
    Java-Prozess mit "minecraft" in der Kommandozeile (z. B. über Prism-Launcher)."""
    if window_class.lower().startswith("minecraft"):
        return True
    if pid <= 0:
        return False
    try:
        with open(f"/proc/{pid}/cmdline", "rb") as f:
            cmd = f.read().replace(b"\0", b" ").decode(errors="ignore").lower()
    except OSError:
        return False
    return "java" in cmd and "minecraft" in cmd


def _on_call(conn, sender, path, iface, method, params, invocation):
    """Wird von KWin bei jedem Fensterwechsel aufgerufen."""
    global _mc_active, _last_seen
    window_class, caption, pid_str = params.unpack()
    pid = int(pid_str) if pid_str.isdigit() else 0
    _mc_active = _is_minecraft(window_class, pid)
    if (window_class, caption) != _last_seen:
        _last_seen = (window_class, caption)
        print(f"[Fokus] class={window_class!r} caption={caption!r} pid={pid} -> {_mc_active}")
    invocation.return_value(None)


def _kwin_call(conn, obj, iface, method, args=None):
    return conn.call_sync("org.kde.KWin", obj, iface, method, args,
                          None, Gio.DBusCallFlags.NONE, 2000, None)


def _load_kwin_script(conn):
    try:
        # Die Script-Datei liegt im Laufzeitordner, nicht im Projektordner.
        path = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "mcmacros-focus.js")
        with open(path, "w") as f:
            f.write(_KWIN_SCRIPT)
        # Eine evtl. übrig gebliebene Instanz von einem Absturz entfernen
        _kwin_call(conn, "/Scripting", "org.kde.kwin.Scripting", "unloadScript",
                   GLib.Variant("(s)", (_SCRIPT_NAME,)))
        res = _kwin_call(conn, "/Scripting", "org.kde.kwin.Scripting", "loadScript",
                         GLib.Variant("(ss)", (path, _SCRIPT_NAME)))
        script_id = res.unpack()[0]
        _kwin_call(conn, f"/Scripting/Script{script_id}", "org.kde.kwin.Script", "run")
        print("[Fokus] KWin-Script geladen.")
    except Exception as e:
        print(f"[Fokus] KWin-Script konnte nicht geladen werden: {e}")
        _set_problem("focus", "Fenster-Erkennung (KWin) geht nicht")


def _unload_kwin_script():
    if _conn:
        try:
            _kwin_call(_conn, "/Scripting", "org.kde.kwin.Scripting", "unloadScript",
                       GLib.Variant("(s)", (_SCRIPT_NAME,)))
        except Exception:
            pass


def _focus_service():
    # Eigener GLib-Kontext, damit es nicht mit pystray/GTK kollidiert
    ctx = GLib.MainContext.new()
    ctx.push_thread_default()
    loop = GLib.MainLoop(ctx)
    node = Gio.DBusNodeInfo.new_for_xml(_XML)

    def bus_acquired(conn, name):
        global _conn
        _conn = conn
        conn.register_object("/Focus", node.interfaces[0], _on_call, None, None)

    def name_acquired(conn, name):
        threading.Thread(target=_load_kwin_script, args=(conn,), daemon=True).start()

    def name_lost(conn, name):
        print(f"[Fokus] D-Bus-Name {_SERVICE} nicht bekommen - läuft das Programm schon?")
        _set_problem("focus", "Läuft schon ein zweites Mal?")

    Gio.bus_own_name(Gio.BusType.SESSION, _SERVICE, Gio.BusNameOwnerFlags.NONE,
                     bus_acquired, name_acquired, name_lost)
    loop.run()


# ============================================================
# 3. MAKROS ANMELDEN
# ============================================================

_entries = []     # alle angemeldeten Makros
_toggles = {}     # Auslöser-Taste -> Makro (an/aus)
_holds = {}       # Auslöser-Taste -> Liste von Makros (laufen, solange gedrückt)
_down = set()     # Tasten, die gerade physisch gedrückt sind
_stop = threading.Event()

# Tasten, die Minecraft (Java Edition) ab Werk selbst benutzt. Das Programm
# liest Tastendrücke nur mit, es fängt sie nicht ab - Minecraft bekommt also
# jeden Auslöser trotzdem. Liegt ein Makro auf F5, wechselt dabei auch die Kamera.
_MINECRAFT_KEYS = {
    "W", "A", "S", "D", "E", "Q", "F", "T", "L", "P", "C", "X",
    "1", "2", "3", "4", "5", "6", "7", "8", "9",
    "SPACE", "LSHIFT", "LCTRL", "TAB", "ESC", "SLASH",
    "F1", "F2", "F3", "F5", "F11",
    "MOUSE_LEFT", "MOUSE_RIGHT", "MOUSE_MIDDLE",
}


def _as_list(value) -> list:
    """Eine Taste ("LSHIFT") oder mehrere (["LSHIFT", "LCTRL"]) -> Liste."""
    return [value] if isinstance(value, str) else list(value)


def _check_trigger(key: str, code: int, action):
    if not callable(action):
        raise TypeError(f"Taste {key}: die Funktion OHNE Klammern angeben, "
                        f"also z. B. right_click_spam statt right_click_spam().")
    if code in {_resolve(k) for k in _MINECRAFT_KEYS}:
        print(f"[Warnung] {key.upper()} wird auch von Minecraft selbst benutzt. "
              f"Minecraft bekommt den Tastendruck trotzdem mit - besser F6-F10, MOUSE4 oder MOUSE5.")


def _new_entry(kind, func, needs=(), keep_pressed=()):
    needs = _as_list(needs)
    keep_pressed = _as_list(keep_pressed)
    for key in keep_pressed:
        _resolve(key)  # Tippfehler sofort beim Start melden
    entry = {
        "kind": kind,                 # "toggle" oder "hold"
        "event": threading.Event(),   # gesetzt = Makro läuft
        "func": func,
        "text": (func.__doc__ or func.__name__).strip().splitlines()[0],
        "needs": {_resolve(k) for k in needs},
        "keep_pressed": keep_pressed,
    }
    _entries.append(entry)
    return entry


def register_toggle(key: str, action, keep_pressed=()):
    """Taste drücken = Makro an, nochmal drücken = aus."""
    code = _resolve(key)
    if code in _toggles or code in _holds:
        raise ValueError(f"Die Taste {key} ist schon belegt.")
    _check_trigger(key, code, action)
    _toggles[code] = _new_entry("toggle", action, keep_pressed=keep_pressed)


def register_hold(key: str, action, needs=(), keep_pressed=()):
    """Makro läuft, solange die Taste gedrückt gehalten wird."""
    code = _resolve(key)
    if code in _toggles:
        raise ValueError(f"Die Taste {key} ist schon als Toggle belegt.")
    needed = {_resolve(k) for k in _as_list(needs)}
    if any(e["needs"] == needed for e in _holds.get(code, [])):
        raise ValueError(f"Die Taste {key} ist mit genau diesen needs schon belegt.")
    _check_trigger(key, code, action)
    _holds.setdefault(code, []).append(_new_entry("hold", action, needs, keep_pressed))


# ============================================================
# 4. HAUPTSCHLEIFE
# ============================================================

_MIN_LOOP = 0.001  # ein Durchlauf dauert mindestens so lange (schont die CPU,
                   # falls eine Funktion gar keine Pause enthält)
_threads = []


def _press_extra_keys(entry):
    """Hält die unter keep_pressed angegebenen Tasten gedrückt, solange das Makro läuft."""
    if not entry["keep_pressed"]:
        return
    if entry["kind"] == "toggle":
        wait(0.3)  # warten, bis die Auslöser-Taste wieder losgelassen ist
    if entry["event"].is_set() and is_minecraft_active():
        for key in entry["keep_pressed"]:
            press(key)
        wait(0.2)  # Minecraft kurz Zeit geben, die gehaltene Taste zu bemerken


def _worker(entry):
    """Ein Thread pro Makro: führt die Funktion in Schleife aus, solange das Makro läuft."""
    _ctx.entry = entry
    while not _stop.is_set():
        if not entry["event"].wait(0.2):
            continue
        try:
            _press_extra_keys(entry)
            while entry["event"].is_set() and not _stop.is_set():
                if not is_minecraft_active():
                    entry["event"].clear()
                    break
                started = time.monotonic()
                entry["func"]()
                wait(_MIN_LOOP - (time.monotonic() - started))
        except Exception as e:
            print(f"[Fehler] Makro '{entry['text']}' wurde gestoppt: {e}")
            entry["event"].clear()
        finally:
            _release_own_keys()


def _open_input(path):
    """Öffnet ein Eingabegerät, wenn es eine echte Tastatur oder Maus ist - sonst None."""
    dev = InputDevice(path)
    keys = dev.capabilities().get(ecodes.EV_KEY, [])
    is_keyboard = ecodes.KEY_A in keys and ecodes.KEY_SPACE in keys
    is_mouse = any(b in keys for b in (ecodes.BTN_LEFT, ecodes.BTN_SIDE, ecodes.BTN_EXTRA))
    if dev.name != _DEVICE_NAME and (is_keyboard or is_mouse):
        return dev
    dev.close()
    return None


def _scan_devices(devices: dict, skipped: set, sel):
    """Sucht neue Tastaturen und Mäuse (auch später eingesteckte)."""
    paths = set(list_devices())
    skipped &= paths  # frei gewordene Pfade dürfen von neuen Geräten benutzt werden
    for path in sorted(paths - devices.keys() - skipped):
        try:
            dev = _open_input(path)
        except PermissionError:
            print(f"Zugriff verweigert auf: {path} (fehlende Gruppenrechte: input)")
            dev = None
        except OSError:
            dev = None
        if dev is None:
            skipped.add(path)
            continue
        devices[path] = dev
        sel.register(dev, selectors.EVENT_READ)
        print(f"[Gerät] {dev.name}")


def _drop_device(devices: dict, dev, sel):
    """Gerät wurde abgesteckt: abmelden und alle Hold-Makros stoppen
    (sonst liefen sie weiter, weil das Loslassen nie ankommt)."""
    sel.unregister(dev)
    devices.pop(dev.path, None)
    try:
        dev.close()
    except OSError:
        pass
    print(f"[Gerät] getrennt: {dev.name}")
    _down.clear()
    for entries in _holds.values():
        for e in entries:
            e["event"].clear()


def _handle(ev):
    """Verarbeitet einen Tastendruck von einer echten Tastatur oder Maus."""
    if ev.type != ecodes.EV_KEY:
        return
    code = ev.code

    if ev.value == 0:
        _down.discard(code)
    else:
        _down.add(code)

    if ev.value == 1:  # Taste wurde gedrückt
        if not is_minecraft_active():
            return
        if code in _toggles:
            event = _toggles[code]["event"]
            if event.is_set():
                event.clear()
            else:
                event.set()
        elif code in _holds:
            usable = [e for e in _holds[code] if e["needs"] <= _down]
            if usable:
                max(usable, key=lambda e: len(e["needs"]))["event"].set()

    elif ev.value == 0 and code in _holds:  # Taste wurde losgelassen
        for e in _holds[code]:
            e["event"].clear()


def _describe(entry) -> str:
    text = entry["text"]
    if entry["keep_pressed"]:
        text += f"  [hält {' + '.join(k.upper() for k in entry['keep_pressed'])}]"
    return text


def bindings() -> list:
    """Alle Belegungen als lesbare Zeilen, z. B. "F8: Rechtsklick-Spam (an/aus)"."""
    lines = []
    for code, entry in _toggles.items():
        lines.append((_name(code), f"{_describe(entry)}  (an/aus)"))
    for code, entries in _holds.items():
        for entry in entries:
            combo = " + ".join([_name(c) for c in sorted(entry["needs"])] + [_name(code)])
            lines.append((combo, f"{_describe(entry)}  (gedrückt halten)"))
    return lines


def _print_bindings():
    """Gibt eine Übersicht aller Belegungen aus."""
    print("=" * 60)
    print("              AKTIVE TASTENBELEGUNGEN")
    print("=" * 60)
    for combo, text in bindings():
        print(f" • [{combo:<18}] {text}")
    print("=" * 60)


def start_listener():
    """Lauscht auf allen Tastaturen und Mäusen und startet die Makros."""
    _print_bindings()
    threading.Thread(target=_focus_service, daemon=True).start()

    _threads.extend(threading.Thread(target=_worker, args=(e,), daemon=True) for e in _entries)
    for t in _threads:
        t.start()

    sel = selectors.DefaultSelector()
    devices, skipped = {}, set()
    _scan_devices(devices, skipped, sel)
    if devices:
        print("Lausche auf: " + ", ".join(d.name for d in devices.values()))
    print("Strg+C zum Beenden.\n")

    next_scan = time.monotonic() + 2
    try:
        while not _stop.is_set():
            if not devices:
                _set_problem("devices", "Keine Tastatur/Maus lesbar (Gruppe input?)")
            else:
                _set_problem("devices", None)
            if time.monotonic() >= next_scan:
                _scan_devices(devices, skipped, sel)
                next_scan = time.monotonic() + 2
            for key, _ in sel.select(timeout=0.2):
                dev = key.fileobj
                try:
                    events = list(dev.read())
                except OSError:
                    _drop_device(devices, dev, sel)
                    continue
                for ev in events:
                    _handle(ev)
    finally:
        shutdown()
        ui.close()


# ============================================================
# 5. STATUS UND BEENDEN (für das Tray-Icon)
# ============================================================

_problems = {}   # Bereich -> Fehlermeldung (z. B. "devices", "focus")


def _set_problem(area: str, text):
    if text:
        _problems[area] = text
    else:
        _problems.pop(area, None)


def status() -> str:
    """Kurzer Text für das Tray-Menü."""
    if _problems:
        return "Fehler: " + "; ".join(_problems.values())
    running = [e["text"] for e in _entries if e["event"].is_set()]
    if running:
        return "Läuft: " + ", ".join(running)
    if _mc_active:
        return "Bereit (Minecraft im Vordergrund)"
    return "Wartet auf Minecraft"


def shutdown():
    """Alle Makros stoppen, alle Tasten loslassen, KWin-Script entfernen."""
    _stop.set()
    for e in _entries:
        e["event"].clear()
    for t in _threads:
        if t is not threading.current_thread():
            t.join(timeout=1)
    release_all()
    _unload_kwin_script()
