"""Oneko fuer Windows: eine kleine Katze, die deiner Maus folgt.

Starten: Doppelklick auf diese Datei (oder die Desktop-Verknuepfung).
Beenden: Rechtsklick auf die Katze -> "Beenden".
Bild: oneko.gif aus github.com/adryd325/oneko.js (MIT-Lizenz).
Verhalten nachgebaut nach oneko.js; nur Python-Standardbibliothek.
"""

import base64
import colorsys
import ctypes
import faulthandler
import json
import math
import os
import queue
import random
import re
import shutil
import struct
import subprocess
import sys
import threading
import time
import traceback
import urllib.parse
import urllib.request
import zlib
import tkinter as tk
import tkinter.font as tkfont

# --- Einstellungen ---------------------------------------------------------
VERSION = "1.20"  # bei jeder neuen Version hochzaehlen UND version.txt anpassen
UPDATE_URL = "https://raw.githubusercontent.com/ReZYoshi/Oneko/main/"
UPDATE_FILES = ["oneko.pyw", "oneko.gif", "LIES MICH.txt", "README.md"]
UPDATE_EVERY_H = 6  # so oft im Hintergrund nach neuen Versionen schauen

SPEED = 10  # Pixel pro Schritt (vor Skalierung)
AUTO_NEAR = 200  # Auto-Tempo: bis zu diesem Abstand normales Tempo (Pixel vor Skalierung)
AUTO_RAMP = 250  # je so viele Pixel mehr Abstand: +1x Tempo
AUTO_MAX = 2.5  # hoechstens so viel schneller (gilt fuer jede Tempo-Stufe)
AUTO_ACCEL = 1.0  # Anlauf: so viel schneller pro Sekunde (1.0 = in 1,5 s von 1x auf 2,5x)
FRAME_MS = 100  # Zeit pro Animations-Bild in Millisekunden (Beine, Schlafen ...)
MAX_LEG_STEPS = 9  # hoechstens so viele Bein-Wechsel pro Sekunde (auch beim Rennen)
MOVE_MS = 16  # Laufen wird so oft neu gezeichnet (16 ms = ca. 60 FPS, fluessig)
SCALE = 0  # 0 = automatisch nach Bildschirm-Skalierung, sonst 1, 2, 3 ...
KEY = "#ff00ff"  # Farbe, die unsichtbar gemacht wird
# Katze verstecken, solange ein Programm im Vollbild vorne ist (Spiele, Videos)
HIDE_IN_FULLSCREEN = True
# Katze auch verstecken, wenn eins dieser Programme vorne ist (auch im Fenster)
HIDE_FOR_PROGRAMS = ["RobloxPlayerBeta.exe"]
# Schlafplatz: Abstand von der oberen rechten Ecke des Hauptbildschirms
# (in Pixeln vor Skalierung; etwas tiefer, damit das X von Fenstern frei bleibt)
HOME_FROM_RIGHT = 60
HOME_FROM_TOP = 90
# Bett-Farben: Glanz, Rand, Rand dunkel, Streifen, Innenkante
BED_THEMES = {
    "Lila": ("#d4c6ff", "#9d87e8", "#7a63c9", "#6550b0", "#4b3a8f"),
    "Blau": ("#c4e6ff", "#6fb3f2", "#4a8fd6", "#3a76b8", "#2b5a91"),
    "Rosa": ("#ffd6ea", "#f78fbf", "#d96aa0", "#bf5288", "#94386a"),
    "Grün": ("#d8f7c9", "#8fd47a", "#62b350", "#4e9a3f", "#3a7530"),
    "Orange": ("#ffe2bd", "#f6a85a", "#dc8337", "#c26d26", "#93501a"),
    "Grau": ("#e6e6e6", "#b3b3b8", "#8c8c94", "#76767e", "#55555c"),
}
CUSHION = ("#fff4dc", "#ecd3a6")  # Kissen, Kissen-Schatten
OUTLINE = "#231f33"
BED_W, BED_H = 46, 23  # Bett-Groesse in Pixeln (vor Skalierung)
# Streicheln: so oft muss man ueber der stillen Katze hin und her wischen
PET_WIPES = 2  # Richtungswechsel
PET_WINDOW = 1.2  # ... innerhalb von so vielen Sekunden
HEART_COLORS = ("#ff5c8a", "#a3164a", "#ffd0de")  # Herz, Umriss, Glanz
MAX_SAVED_COLORS = 6  # so viele Lieblingsfarben passen unter den Farbkreis
HEART_COOLDOWN = 0.5  # Sekunden zwischen zwei Herzchen beim Streicheln
# Einstellungen liegen im Windows-Ordner fuer Programmdaten (%APPDATA%\Oneko),
# egal wo oneko.pyw liegt oder von wo die Katze gestartet wird
SETTINGS_FILE = os.path.join(
    os.environ.get("APPDATA") or os.path.dirname(os.path.abspath(__file__)), "Oneko", "oneko_settings.json"
)
DEFAULT_SETTINGS_FILE = SETTINGS_FILE

# Position der Bilder im Sprite-Bild (Spalte, Zeile), wie in oneko.js
# Katze anpassen (im Menue): Groesse und Tempo
CAT_SIZES = {"S": 0.75, "M": 1.0, "L": 1.5, "XL": 2.0}
CAT_SPEEDS = {"Langsam": 0.6, "Normal": 1.0, "Schnell": 1.6}
DEFAULT_NAME = "Oneko"
MAX_NAME = 16
# Extras
FOOD_MAX = 5  # so viele Mahlzeiten passen in den Napf
FEED_EVERY = 300  # alle so viele Sekunden geht sie fressen (300 = 5 Minuten)
FEED_RETRY = 60  # Napf leer: nach so vielen Sekunden schaut sie wieder nach
EAT_TIME = 4.0  # so lange frisst sie (Sekunden)
SAD_TIME = 15.0  # so lange miaut sie am leeren Napf
FLAT_TIME = 2.5  # so lange bleibt sie nach dem Hammer platt
TOY_KICK = 200  # Spielmaus: so schnell rutscht sie beim Tatzen-Stupser (Pixel/s vor Skalierung)
TOY_FRICTION = 3.5  # ... und so schnell bremst sie wieder ab
TOY_BATS = (3, 5)  # so oft haut sie die Maus weg, bevor sie sie zurueckbringt
PLAY_OUT = 150  # so weit traegt sie die Maus vom Bett weg zum Spielen (Pixel vor Skalierung)
PLAY_TIME = 25.0  # spaetestens dann raeumt sie auf (Sekunden)
PLAY_IDLE = 60  # erst nach so vielen ruhigen Bildern (60 = 6 s) wird ihr langweilig ...
PLAY_CHANCE = 250  # ... dann pro Bild 1:250, dass sie spielen geht (im Schnitt nach ca. 25 s)

SPRITES = {
    "idle": [(3, 3)],
    "alert": [(7, 3)],
    "scratchSelf": [(5, 0), (6, 0), (7, 0)],
    "scratchWallN": [(0, 0), (0, 1)],
    "scratchWallS": [(7, 1), (6, 2)],
    "scratchWallE": [(2, 2), (2, 3)],
    "scratchWallW": [(4, 0), (4, 1)],
    "tired": [(3, 2)],
    "sleeping": [(2, 0), (2, 1)],
    "N": [(1, 2), (1, 3)],
    "NE": [(0, 2), (0, 3)],
    "E": [(3, 0), (3, 1)],
    "SE": [(5, 1), (5, 2)],
    "S": [(6, 3), (7, 2)],
    "SW": [(5, 3), (6, 1)],
    "W": [(4, 2), (4, 3)],
    "NW": [(1, 0), (1, 1)],
}

# Fenster-Reihenfolge in einem Rutsch setzen (sonst flackert es kurz)
_u32 = ctypes.windll.user32
_u32.BeginDeferWindowPos.restype = ctypes.c_void_p
_u32.DeferWindowPos.restype = ctypes.c_void_p
_u32.DeferWindowPos.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p] + [ctypes.c_int] * 4 + [ctypes.c_uint]
_u32.EndDeferWindowPos.argtypes = [ctypes.c_void_p]
_u32.GetWindow.restype = ctypes.c_void_p
_u32.GetWindow.argtypes = [ctypes.c_void_p, ctypes.c_uint]
_u32.GetTopWindow.restype = ctypes.c_void_p
_u32.GetTopWindow.argtypes = [ctypes.c_void_p]


def set_window_order(hwnds):
    """hwnds von oben nach unten, alle ganz nach vorne (topmost). Ist die
    Reihenfolge schon richtig, passiert nichts."""
    hwnds = [h for h in hwnds if h]
    if not hwnds:
        return
    ok = _u32.GetTopWindow(None) == hwnds[0]
    for a, b in zip(hwnds, hwnds[1:]):
        if not ok:
            break
        ok = _u32.GetWindow(a, 2) == b  # GW_HWNDNEXT: direkt darunter
    if ok:
        return
    hdwp = _u32.BeginDeferWindowPos(len(hwnds))
    after = ctypes.c_void_p(-1)  # HWND_TOPMOST
    for h in hwnds:
        if hdwp:
            # SWP_NOSIZE | SWP_NOMOVE | SWP_NOACTIVATE
            hdwp = _u32.DeferWindowPos(hdwp, h, after, 0, 0, 0, 0, 0x0013)
        after = h
    if hdwp:
        _u32.EndDeferWindowPos(hdwp)


# Scharfe Koordinaten auch bei Windows-Skalierung (125 %, 150 % ...)
DPI_SETUP = "keiner"
try:
    # -4 = PER_MONITOR_AWARE_V2: echte Pixel auf allen Monitoren, auch bei
    # unterschiedlicher Skalierung (z. B. 150 % und 100 %)
    if ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)):
        DPI_SETUP = "PerMonitorV2"
except Exception:
    pass
if DPI_SETUP == "keiner":
    try:
        if ctypes.windll.shcore.SetProcessDpiAwareness(2) == 0:
            DPI_SETUP = "PerMonitor"
    except Exception:
        pass
if DPI_SETUP == "keiner":
    try:
        if ctypes.windll.user32.SetProcessDPIAware():
            DPI_SETUP = "System"
    except Exception:
        pass


_user32 = ctypes.WinDLL("user32")
SetWindowPos = _user32.SetWindowPos
SetWindowPos.argtypes = [
    ctypes.c_void_p,
    ctypes.c_void_p,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_uint,
]


import ctypes.wintypes as wt  # noqa: E402

_user32.GetForegroundWindow.restype = ctypes.c_void_p
_user32.GetWindowRect.argtypes = [ctypes.c_void_p, ctypes.POINTER(wt.RECT)]
_user32.MonitorFromWindow.argtypes = [ctypes.c_void_p, ctypes.c_uint]
_user32.MonitorFromWindow.restype = ctypes.c_void_p
_user32.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
_user32.GetClassNameW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int]
_user32.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p, ctypes.POINTER(wt.DWORD)]
_user32.ShowWindow.argtypes = [ctypes.c_void_p, ctypes.c_int]
_kernel32 = ctypes.WinDLL("kernel32")
_kernel32.OpenProcess.restype = ctypes.c_void_p
_kernel32.QueryFullProcessImageNameW.argtypes = [
    ctypes.c_void_p,
    wt.DWORD,
    ctypes.c_wchar_p,
    ctypes.POINTER(wt.DWORD),
]
_kernel32.CloseHandle.argtypes = [ctypes.c_void_p]


class MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", wt.DWORD), ("rcMonitor", wt.RECT), ("rcWork", wt.RECT), ("dwFlags", wt.DWORD)]


def program_name(hwnd):
    pid = wt.DWORD()
    _user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    h = _kernel32.OpenProcess(0x1000, False, pid.value)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return ""
    try:
        buf = ctypes.create_unicode_buffer(1024)
        size = wt.DWORD(1024)
        if _kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size)):
            return os.path.basename(buf.value)
        return ""
    finally:
        _kernel32.CloseHandle(h)


def should_hide(own_hwnd):
    """True, wenn gerade ein Spiel/Vollbild-Programm vorne ist."""
    fg = _user32.GetForegroundWindow()
    if not fg or fg == own_hwnd:
        return False
    pid = ctypes.c_ulong()
    _user32.GetWindowThreadProcessId(fg, ctypes.byref(pid))
    if pid.value == os.getpid():
        return False  # eigenes Fenster (Menue, Pipette) ist kein Spiel
    cls = ctypes.create_unicode_buffer(256)
    _user32.GetClassNameW(fg, cls, 256)
    if cls.value in ("Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"):
        return False  # Desktop oder Taskleiste
    if HIDE_FOR_PROGRAMS:
        name = program_name(fg).lower()
        if name and name in (p.lower() for p in HIDE_FOR_PROGRAMS):
            return True
    if HIDE_IN_FULLSCREEN:
        r = wt.RECT()
        _user32.GetWindowRect(fg, ctypes.byref(r))
        mi = MONITORINFO()
        mi.cbSize = ctypes.sizeof(MONITORINFO)
        mon = _user32.MonitorFromWindow(fg, 2)  # MONITOR_DEFAULTTONEAREST
        if mon and _user32.GetMonitorInfoW(mon, ctypes.byref(mi)):
            m = mi.rcMonitor
            if r.left <= m.left and r.top <= m.top and r.right >= m.right and r.bottom >= m.bottom:
                return True
    return False


def virtual_screen():
    """Gesamter Bereich aller Monitore: links, oben, rechts, unten."""
    try:
        m = ctypes.windll.user32.GetSystemMetrics
        x, y, w, h = m(76), m(77), m(78), m(79)
        if w > 0 and h > 0:
            return x, y, x + w, y + h
    except Exception:
        pass
    return None


_user32.MonitorFromPoint.argtypes = [wt.POINT, ctypes.c_uint]
_user32.MonitorFromPoint.restype = ctypes.c_void_p


def work_area(x, y):
    """Bereich (ohne Taskleiste) des Monitors, auf dem der Punkt x, y liegt."""
    mon = _user32.MonitorFromPoint(wt.POINT(int(x), int(y)), 2)  # MONITOR_DEFAULTTONEAREST
    mi = MONITORINFO()
    mi.cbSize = ctypes.sizeof(MONITORINFO)
    if mon and _user32.GetMonitorInfoW(mon, ctypes.byref(mi)):
        r = mi.rcWork
        return r.left, r.top, r.right, r.bottom
    return None


def on_some_monitor(x, y):
    """True, wenn der Punkt auf einem angeschlossenen Monitor liegt."""
    return bool(_user32.MonitorFromPoint(wt.POINT(int(x), int(y)), 0))  # MONITOR_DEFAULTTONULL


def desktop_dir():
    try:
        buf = ctypes.create_unicode_buffer(260)
        ctypes.windll.shell32.SHGetFolderPathW(None, 0x10, None, 0, buf)  # CSIDL_DESKTOPDIRECTORY
        return buf.value or None
    except Exception:
        return None


def move_old_settings():
    """Fruehere Versionen speicherten neben oneko.pyw (oder landeten auf dem
    Desktop): solche Dateien einmal nach %APPDATA%/Oneko umziehen."""
    places = [os.path.dirname(os.path.abspath(__file__)), os.getcwd(), desktop_dir()]
    for folder in places:
        if not folder:
            continue
        old = os.path.join(folder, "oneko_settings.json")
        if os.path.normcase(os.path.abspath(old)) == os.path.normcase(SETTINGS_FILE) or not os.path.isfile(old):
            continue
        try:
            if not os.path.exists(SETTINGS_FILE):
                os.makedirs(os.path.dirname(SETTINGS_FILE), exist_ok=True)
                shutil.move(old, SETTINGS_FILE)
            else:
                os.remove(old)  # alte Kopie, die neue liegt schon in %APPDATA%
        except Exception:
            pass


def load_settings():
    if SETTINGS_FILE == DEFAULT_SETTINGS_FILE:  # (Tests nutzen eine eigene Datei)
        move_old_settings()
    try:
        with open(SETTINGS_FILE, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_settings(data):
    try:
        os.makedirs(os.path.dirname(SETTINGS_FILE), exist_ok=True)
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def draw_bed(scale, theme):
    """Zeichnet ein Katzenkoerbchen als Pixel-Art (passend zum Oneko-Stil).

    Gibt zwei Bilder zurueck: das ganze Bett (hinter der Katze) und nur den
    vorderen Rand (vor der Katze), damit sie richtig *im* Bett liegt.
    """
    glow, rim, rim_dark, stripe, inner = theme
    W, H = BED_W, BED_H
    cx = (W - 1) / 2
    body = (cx, 12.0, W / 2 - 0.5, 9.8)  # Mitte x, Mitte y, Radius x, Radius y
    hole = (cx, 9.0, W / 2 - 7.0, 5.0)

    def inside(e, x, y):
        ex, ey, rx, ry = e
        return ((x - ex) / rx) ** 2 + ((y - ey) / ry) ** 2 <= 1.0

    def in_body(x, y):
        return 0 <= x < W and 0 <= y < H and inside(body, x, y)

    def in_hole(x, y):
        return in_body(x, y) and inside(hole, x, y)

    back = tk.PhotoImage(width=round(W * scale), height=round(H * scale))
    front = tk.PhotoImage(width=round(W * scale), height=round(H * scale))
    for y in range(H):
        for x in range(W):
            if not in_body(x, y):
                continue
            n4 = [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
            is_front = y > hole[1] and not in_hole(x, y)
            if any(not in_body(a, b) for a, b in n4):
                c = OUTLINE  # Aussenlinie
            elif in_hole(x, y):
                c = CUSHION[1] if not in_hole(x, y - 2) else CUSHION[0]
            elif any(in_hole(a, b) for a, b in n4):
                c = inner  # Kante zum Kissen
            elif is_front:
                if in_hole(x, y - 2) or in_hole(x, y - 3):
                    c = rim  # oberer Wulst vom Vorderrand
                elif (x + (y // 3)) % 4 == 0:
                    c = stripe  # Flecht-Muster
                else:
                    c = rim_dark
            else:
                c = glow if not in_body(x, y - 2) else rim  # hinterer Rand
            box = (round(x * scale), round(y * scale), round((x + 1) * scale), round((y + 1) * scale))
            back.put(c, to=box)
            if is_front:
                front.put(c, to=box)
    return back, front


HEART_MASK = [
    ".XX.XX.",
    "XXXXXXX",
    "XXXXXXX",
    ".XXXXX.",
    "..XXX..",
    "...X...",
]


def draw_heart(px):
    """Pixel-Herz mit Umriss; px = Groesse eines Pixels."""
    fill, edge, shine = HEART_COLORS
    mask = {(x + 1, y + 1) for y, row in enumerate(HEART_MASK) for x, ch in enumerate(row) if ch == "X"}
    w, h = len(HEART_MASK[0]) + 2, len(HEART_MASK) + 2
    img = tk.PhotoImage(width=w * px, height=h * px)
    for y in range(h):
        for x in range(w):
            if (x, y) in mask:
                c = shine if (x, y) in ((2, 2), (2, 3)) else fill
            elif any((x + a, y + b) in mask for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                c = edge
            else:
                continue
            img.put(c, to=(x * px, y * px, (x + 1) * px, (y + 1) * px))
    return img, w * px, h * px

# --- Pixel-Bilder fuer Spielmaus, Napf, Hammer, Sternchen ---------------------
def raster_image(w, h, px, fn, outline=OUTLINE):
    """Pixel-Art aus einer Funktion fn(x, y) -> Farbe oder None, mit Umriss."""
    pad = 1 if outline else 0
    W, H = w + 2 * pad, h + 2 * pad
    grid = {}
    for y in range(h):
        for x in range(w):
            c = fn(x, y)
            if c:
                grid[(x + pad, y + pad)] = c
    img = tk.PhotoImage(width=max(1, round(W * px)), height=max(1, round(H * px)))
    for y in range(H):
        for x in range(W):
            c = grid.get((x, y))
            if c is None and outline and any((x + a, y + b) in grid for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                c = outline
            if c:
                img.put(c, to=(round(x * px), round(y * px), round((x + 1) * px), round((y + 1) * px)))
    return img


def art_image(rows, colors, px, outline=OUTLINE):
    return raster_image(len(rows[0]), len(rows), px, lambda x, y: colors.get(rows[y][x]), outline)


TOY_ART = [
    ".....pp......",
    "....pPPp.....",
    "..gggpp......",
    ".gggggggg..t.",
    "gegggggggg.t.",
    "ngggggggggtt.",
    ".hhhhhhhhh...",
]
TOY_COLORS = {"g": "#9aa3b5", "h": "#c9cfdb", "p": "#ff9fb8", "P": "#ffd0de", "e": "#231f33",
              "n": "#ff5c8a", "t": "#ff9fb8"}  # fmt: skip
STAR_ART = ["..Y..", ".YYY.", "YYWYY", ".YYY.", ".Y.Y."]
STAR_COLORS = {"Y": "#ffd23f", "W": "#fff6c2"}


def draw_toy(px, flip=False):
    rows = [r[::-1] for r in TOY_ART] if flip else TOY_ART  # flip: schaut nach rechts
    return art_image(rows, TOY_COLORS, px)


def draw_bowl(px, food, theme):
    """Futternapf in den Farben vom Bett; food = 0 (leer) bis FOOD_MAX."""
    glow, rim, rim_dark, stripe, inner = theme
    kib = ("#c47a3a", "#8a4a1c", "#e09a55")
    rows = {2: (1, 15, 1), 1: (3, 13, 3), 0: (5, 11, 5)}  # Futter-Zeile: von, bis, ab wie viel Futter

    def fn(x, y):
        if y >= 3:  # Schuessel
            inset = {3: 0, 4: 0, 5: 1, 6: 2}[y]
            if x < inset or x >= 16 - inset:
                return None
            if y == 3:
                return glow if 0 < x < 15 else rim
            if y == 4:
                return stripe if (x + 1) % 4 == 0 else rim
            return rim_dark
        a, b, need = rows[y]
        if food <= 0:
            return "#3a2a40" if y == 2 and 2 <= x < 14 else None  # leer: dunkel innen
        if food < need or not (a <= x < b):
            return None
        if (y == 2 and food == 1 or y == 1 and food == 3) and x % 2:
            return None  # nur noch ein paar Broeckchen
        return kib[(x * 7 + y * 3) % 3]

    return raster_image(16, 7, px, fn)


HAMMER_N, HAMMER_PIVOT = 24, (20, 18)  # Bildgroesse und Griff-Ende (in Hammer-Pixeln)


def _hammer_local(lx, ly):
    if abs(lx) <= 5 and -17 <= ly <= -11:  # Kopf
        if abs(lx) > 3.6:
            return "#ffd23f"  # Gummi-Kappen
        return "#ff8a8a" if ly < -15.8 else "#ff4d4d"
    if abs(lx) <= 1.1 and -11 <= ly <= 0.5:  # Stiel
        return "#7a4bd8" if ly > -4 else "#ffe28a"
    return None


def draw_hammer(px, angle):
    """Gummihammer, um den Griff gedreht (angle in Grad, minus = nach links)."""
    t = math.radians(angle)
    cs, sn = math.cos(t), math.sin(t)
    ox, oy = HAMMER_PIVOT

    def fn(x, y):
        X, Y = x + 0.5 - ox, y + 0.5 - oy
        return _hammer_local(X * cs + Y * sn, -X * sn + Y * cs)

    return raster_image(HAMMER_N, HAMMER_N, px, fn)


def hammer_head(px, angle):
    """Wo im Bild die Schlag-Seite vom Hammerkopf ist (in Bildschirm-Pixeln)."""
    t = math.radians(angle)
    cs, sn = math.cos(t), math.sin(t)
    lx, ly = -5.0, -14.0
    ox, oy = HAMMER_PIVOT
    return (lx * cs - ly * sn + ox + 1) * px, (lx * sn + ly * cs + oy + 1) * px



def make_click_through(hwnd):
    """Fenster ignoriert Mausklicks (fuer die Herzchen)."""
    gwl_exstyle = -20
    style = ctypes.windll.user32.GetWindowLongW(ctypes.c_void_p(hwnd), gwl_exstyle)
    style |= 0x00000020 | 0x00080000 | 0x08000000  # TRANSPARENT | LAYERED | NOACTIVATE
    ctypes.windll.user32.SetWindowLongW(ctypes.c_void_p(hwnd), gwl_exstyle, style)


# --- Farben ------------------------------------------------------------------
def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) / 255 for i in (0, 2, 4))


def rgb_to_hex(r, g, b):
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(v * 255))) for v in (r, g, b))


def mix(c1, c2, t):
    a, b = hex_to_rgb(c1), hex_to_rgb(c2)
    return rgb_to_hex(*(x + (y - x) * t for x, y in zip(a, b)))


def shade(hex_color, dl, ds=0.0):
    """Farbe heller (dl > 0) oder dunkler (dl < 0) machen."""
    h, l, s = colorsys.rgb_to_hls(*hex_to_rgb(hex_color))
    return rgb_to_hex(*colorsys.hls_to_rgb(h, max(0.0, min(1.0, l + dl)), max(0.0, min(1.0, s + ds))))


def base_color(color):
    """Gespeicherte Farbe (Name einer alten Vorlage oder #hex) -> #hex."""
    if color in BED_THEMES:
        return BED_THEMES[color][1]
    if isinstance(color, str) and len(color) == 7 and color.startswith("#"):
        return color
    return BED_THEMES["Lila"][1]


def theme_for(color):
    """Aus einer Grundfarbe alle Bett-Farben ableiten (Glanz, Rand, dunkel, Streifen, Kante)."""
    if color in BED_THEMES:
        return BED_THEMES[color]
    c = base_color(color)
    h, l, s = colorsys.rgb_to_hls(*hex_to_rgb(c))
    l = max(0.35, min(0.75, l))  # ganz weiss/schwarz sieht beim Korb nicht gut aus
    c = rgb_to_hex(*colorsys.hls_to_rgb(h, l, s))
    return (shade(c, 0.2, -0.05), c, shade(c, -0.1), shade(c, -0.17), shade(c, -0.27))


# --- Menue im dunklen Glow-Stil ---------------------------------------------
UI = {
    "bg_top": "#2f2b7c",
    "bg_bottom": "#1b1849",
    "card": "#28256a",
    "card_hover": "#3b37a0",
    "tile": "#3d39a3",
    "border": "#5b55d6",
    "text": "#eeecff",
    "muted": "#a8a3ea",
    "accent1": "#f8a85a",
    "accent2": "#ee6a90",
    "danger": "#ff7a9a",
}


# Weiche Kanten: Formen werden als Bild mit Transparenz (PNG) berechnet.
# Tk zeichnet Kreise und Ecken sonst ohne Kantenglaettung (pixelig).
def _rgb255(h):
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


def png_image(w, h, rgba):
    """RGBA-Bytes -> tk.PhotoImage (ueber ein selbst gebautes PNG, ohne Pillow)."""
    stride = w * 4
    raw = b"".join(b"\x00" + bytes(rgba[y * stride : (y + 1) * stride]) for y in range(h))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    data = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw, 6))
        + chunk(b"IEND", b"")
    )
    return tk.PhotoImage(data=base64.b64encode(data))


_SHAPES = {}


def shape(w, h, r, fill, border=None, bw=0.0, grad=None, cache=True):
    """Abgerundetes Rechteck (r = h/2 -> Pille, w = h und r = w/2 -> Kreis) mit
    weichen Kanten. fill/border als #hex, grad = (#links, #rechts) fuer Verlauf."""
    w, h = max(1, int(round(w))), max(1, int(round(h)))
    key = (w, h, round(r, 2), fill, border, round(bw, 2), grad)
    if cache and key in _SHAPES:
        return _SHAPES[key]
    f = _rgb255(fill) if fill else (0, 0, 0)
    b = _rgb255(border) if border else None
    g = (_rgb255(grad[0]), _rgb255(grad[1])) if grad else None
    hw, hh = w / 2, h / 2
    r = min(r, hw, hh)
    buf = bytearray(w * h * 4)
    i = 0
    for y in range(h):
        qy = abs(y + 0.5 - hh) - hh + r
        for x in range(w):
            qx = abs(x + 0.5 - hw) - hw + r
            d = math.hypot(max(qx, 0.0), max(qy, 0.0)) + min(max(qx, qy), 0.0) - r
            ao = 0.5 - d
            if ao <= 0:
                i += 4
                continue
            ao = 1.0 if ao > 1 else ao
            if g:
                t = x / (w - 1 or 1)
                fc = tuple(g[0][k] + (g[1][k] - g[0][k]) * t for k in range(3))
            else:
                fc = f
            if b and bw > 0:
                ai = min(max(0.5 - (d + bw), 0.0), 1.0)
                col = tuple((b[k] * (ao - ai) + fc[k] * ai) / ao for k in range(3))
            else:
                col = fc
            buf[i] = int(col[0])
            buf[i + 1] = int(col[1])
            buf[i + 2] = int(col[2])
            buf[i + 3] = int(ao * 255)
            i += 4
    img = png_image(w, h, buf)
    if cache:
        _SHAPES[key] = img
    return img


def color_wheel(d, border, bw):
    """Farbkreis (Farbton rundherum, nach innen heller) mit weichem Rand."""
    key = ("wheel", d, border, bw)
    if key in _SHAPES:
        return _SHAPES[key]
    R = d / 2
    b = _rgb255(border)
    buf = bytearray(d * d * 4)
    i = 0
    for py in range(d):
        dy = py + 0.5 - R
        for px in range(d):
            dx = px + 0.5 - R
            dist = math.hypot(dx, dy)
            sd = dist - R
            ao = 0.5 - sd
            if ao <= 0:
                i += 4
                continue
            ao = 1.0 if ao > 1 else ao
            hue = (math.atan2(-dy, dx) / (2 * math.pi)) % 1.0
            rr, gg, bb = colorsys.hsv_to_rgb(hue, min(dist / R, 1.0), 1.0)
            ai = min(max(0.5 - (sd + bw), 0.0), 1.0)
            col = [(b[k] * (ao - ai) + c * 255 * ai) / ao for k, c in enumerate((rr, gg, bb))]
            buf[i : i + 4] = bytes((int(col[0]), int(col[1]), int(col[2]), int(ao * 255)))
            i += 4
    img = png_image(d, d, buf)
    _SHAPES[key] = img
    return img


# --- Fellmuster ---------------------------------------------------------------
# Jedes Einzelbild der Katze wird fuer sich vermessen: Koerper-Achse (laengste
# Richtung der Fell-Pixel), Abstand zur Mitte und Hoehe im Bild. Oben ist bei
# fast allen Posen Kopf und Ruecken, unten Bauch und Pfoten - daran haengen die
# Muster, damit sie in jeder Pose an der richtigen Stelle sitzen.
PATTERNS = [("none", "Einfarbig"), ("tabby", "Tiger"), ("spots", "Flecken"), ("dots", "Punkte"), ("points", "Siam")]
DEFAULT_PATTERN_COLOR = "#c8762e"
_SHEET_PX = {}
_PATTERN_RUNS = {}


def sheet_pixels(sheet):
    """Farben aller Pixel (Zeilen-Listen), einmal gelesen und gemerkt."""
    key = str(sheet)
    if key not in _SHEET_PX:
        rows = sheet.tk.splitlist(sheet.tk.call(sheet, "data", "-background", "#ff00fe"))
        _SHEET_PX[key] = [sheet.tk.splitlist(r) for r in rows]
    return _SHEET_PX[key]


def _noise(x, y, seed):
    """Weicher Zufallswert 0..1: gleiche Stelle -> gleicher Wert (Value-Noise)."""

    def h(ix, iy):
        n = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0xFFFFFFFF
        n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
        return ((n ^ (n >> 16)) & 0xFFFF) / 0xFFFF

    x0, y0 = math.floor(x), math.floor(y)
    fx, fy = x - x0, y - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    top = h(x0, y0) + (h(x0 + 1, y0) - h(x0, y0)) * fx
    bot = h(x0, y0 + 1) + (h(x0 + 1, y0 + 1) - h(x0, y0 + 1)) * fx
    return top + (bot - top) * fy


def _pattern_class(pattern, along, across, r, lx, ly, ny):
    """Welche Farbe bekommt dieser Fell-Pixel? 0 = Fell, 1.. = Muster-Farben.
    along/across: Lage entlang/quer zur Koerper-Achse, r: 0 Mitte .. 1 Rand,
    lx/ly: Lage im 32x32-Bild, ny: 0 = oberster .. 1 = unterster Fell-Pixel."""
    if pattern == "tabby":
        if ny > 0.8 + 0.08 * math.sin(lx * 0.9):
            return 0  # heller Bauch und Pfoten
        band = along + 1.1 * math.sin(across * 0.55)
        if band % 5 < 2.1:
            return 2 if ny < 0.35 else 1  # auf dem Ruecken dunkler
        return 0
    if pattern == "points":
        return max(0, min(3, round((r - 0.5) / 0.4 * 3)))
    return 0


def _dots(fur, cx, cy, ca, sa, dmax):
    """Gepunktetes Fell: kleine runde Punkte auf einem verwackelten Raster
    entlang der Koerper-Achse. Jeder Punkt ist ein fester 2x2-Pixel-Stempel,
    damit er in jeder Drehung sauber aussieht. Punkte kleben nie direkt am
    Umriss (sonst sehen sie aus wie Augen) und Reste < 3 Pixel fallen weg."""
    inner = {p for p in fur if all((p[0] + dx, p[1] + dy) in fur for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))}
    cls = dict.fromkeys(fur, 0)
    step, n = 4.3, int(dmax / 4.3) + 2
    dot = ((0, 0), (1, 0), (0, 1), (1, 1))
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            jx = (_noise(i + 0.5, j + 0.5, 11) - 0.5) * 2.4
            jy = (_noise(i + 0.5, j + 0.5, 12) - 0.5) * 2.4
            al = i * step + jx + (step / 2 if j % 2 else 0)  # versetzte Reihen
            ac = j * step * 0.9 + jy
            x0 = round(cx + al * ca - ac * sa)
            y0 = round(cy + al * sa + ac * ca)
            pix = [(x0 + dx, y0 + dy) for dx, dy in dot]
            pix = [p for p in pix if p in inner]
            if len(pix) >= 3:
                for p in pix:
                    cls[p] = 1
    return cls


def _rosettes(fur, cx, cy, ca, sa, dmax, ytop, yh):
    """Geflecktes Fell wie bei einer Bengalkatze: unregelmaessige, laengliche
    Flecken entlang der Koerper-Achse - dunkler Rand, etwas hellere Mitte
    (Rosette) - und heller Bauch. Flecken kleben nie am Umriss."""
    inner = {p for p in fur if all((p[0] + dx, p[1] + dy) in fur for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))}
    spot = {}
    step, n = 5.4, int(dmax / 5.4) + 2
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            al = i * step + (_noise(i + 0.5, j + 0.5, 21) - 0.5) * 2.6 + (step / 2 if j % 2 else 0)
            ac = j * step * 0.85 + (_noise(i + 0.5, j + 0.5, 22) - 0.5) * 2.0
            ra = 1.8 + _noise(i + 0.5, j + 0.5, 23) * 1.3  # laenglich entlang der Achse
            rb = 1.2 + _noise(i + 0.5, j + 0.5, 24) * 0.5
            tilt = (_noise(i + 0.5, j + 0.5, 25) - 0.5) * 0.8
            sx = cx + al * ca - ac * sa
            sy = cy + al * sa + ac * ca
            ct, st = math.cos(tilt), math.sin(tilt)
            for x in range(int(sx - 4), int(sx + 5)):
                for y in range(int(sy - 4), int(sy + 5)):
                    if (x, y) not in inner or (y - ytop) / yh > 0.82:
                        continue
                    dx, dy = x - sx, y - sy
                    u = dx * ca + dy * sa
                    v = -dx * sa + dy * ca
                    u, v = u * ct + v * st, -u * st + v * ct
                    if (u / ra) ** 2 + (v / rb) ** 2 <= 1.0 and (x, y) not in spot:
                        # nie direkt an einen anderen Fleck anstossen (Fell dazwischen)
                        if not any(spot.get((x + a, y + b), (i, j)) != (i, j)
                                   for a in (-1, 0, 1) for b in (-1, 0, 1)):  # fmt: skip
                            spot[(x, y)] = (i, j)
    cls = {}
    for x, y in fur:
        sid = spot.get((x, y))
        if sid is not None:
            edge = any(spot.get((x + dx, y + dy)) != sid for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            cls[(x, y)] = 1 if edge else 2  # Rand dunkel, Mitte heller
        elif (y - ytop) / yh > 0.78 + 0.06 * math.sin(x * 0.9):
            cls[(x, y)] = 3  # heller Bauch
        else:
            cls[(x, y)] = 0
    # winzige Reste (< 3 Pixel) wieder weg
    for sid in set(spot.values()):
        pix = [p for p, s in spot.items() if s == sid]
        if len(pix) < 3:
            for p in pix:
                cls[p] = 0
    return cls


def _smooth(cls, fur, passes, thin):
    """Einzelne Pixel-Kruemel entfernen. thin=True (Streifen): nur ganz
    alleinstehende Pixel; sonst Mehrheit der Nachbarn (rundere Flecken)."""
    for _ in range(passes):
        new = {}
        for x, y in fur:
            own = cls[(x, y)] > 0
            nb = [cls[(x + dx, y + dy)] > 0 for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                  if (dx or dy) and (x + dx, y + dy) in cls]  # fmt: skip
            n1 = sum(nb)
            k = cls[(x, y)]
            if thin:
                if own and n1 <= 1:
                    k = 0
                elif not own and n1 >= len(nb) - 1 and len(nb) >= 5:
                    k = 1
            elif n1 * 2 > len(nb) + 1 and not own:
                k = 1
            elif n1 * 2 < len(nb) - 1 and own:
                k = 0
            new[(x, y)] = k
        cls = new
    return cls


def pattern_runs(sheet, pattern):
    """Fuer jedes 32x32-Bild: Liste von (x0, y, x1, klasse) - gleichfarbige
    Pixel-Stuecke einer Zeile. Klasse -1 = schwarzer Umriss. Haengt nur vom
    Muster ab (nicht von den Farben) und wird deshalb gemerkt."""
    key = (str(sheet), pattern)
    if key in _PATTERN_RUNS:
        return _PATTERN_RUNS[key]
    px = sheet_pixels(sheet)
    H, W = len(px), len(px[0]) if px else 0
    tiles = {}
    for ty in range(H // 32):
        for tx in range(W // 32):
            fur = [(x, y) for y in range(ty * 32, ty * 32 + 32) for x in range(tx * 32, tx * 32 + 32)
                   if px[y][x] == "#ffffff"]  # fmt: skip
            runs = []
            cls = {}
            if fur:
                cx = sum(p[0] for p in fur) / len(fur)
                cy = sum(p[1] for p in fur) / len(fur)
                sxx = sum((p[0] - cx) ** 2 for p in fur)
                syy = sum((p[1] - cy) ** 2 for p in fur)
                sxy = sum((p[0] - cx) * (p[1] - cy) for p in fur)
                ang = 0.5 * math.atan2(2 * sxy, sxx - syy)  # Koerper-Achse
                ca, sa = math.cos(ang), math.sin(ang)
                dmax = max(math.hypot(x - cx, y - cy) for x, y in fur) or 1
                ytop = min(p[1] for p in fur)
                yh = max(1, max(p[1] for p in fur) - ytop)
                for x, y in fur:
                    dx, dy = x - cx, y - cy
                    along, across = dx * ca + dy * sa, -dx * sa + dy * ca
                    cls[(x, y)] = _pattern_class(pattern, along, across, math.hypot(dx, dy) / dmax,
                                                 x - tx * 32, y - ty * 32, (y - ytop) / yh)  # fmt: skip
                if pattern == "dots":
                    cls = _dots(set(fur), cx, cy, ca, sa, dmax)
                elif pattern == "spots":
                    cls = _rosettes(set(fur), cx, cy, ca, sa, dmax, ytop, yh)
                elif pattern == "tabby":
                    cls = _smooth(cls, fur, 1, thin=True)
            for y in range(ty * 32, ty * 32 + 32):
                row = px[y]
                x, x_end = tx * 32, tx * 32 + 32
                while x < x_end:
                    c = row[x]
                    if c == "#000000":
                        k = -1
                    elif c == "#ffffff":
                        k = cls[(x, y)]
                    else:
                        x += 1
                        continue
                    x0 = x
                    while x < x_end and (row[x] == c) and (k == -1 or cls[(x, y)] == k):
                        x += 1
                    runs.append((x0, y, x, k))
            tiles[(tx, ty)] = runs
    _PATTERN_RUNS[key] = tiles
    return tiles


def fur_colors(fur, pattern, pcol):
    """Farben je Klasse: [-1] = Umriss (None = schwarz lassen), [0] = Fell, 1.. = Muster."""
    fur = (fur or "#ffffff").lower()
    pcol = (pcol or DEFAULT_PATTERN_COLOR).lower()
    r, g, b = hex_to_rgb(fur)
    dark = 0.3 * r + 0.59 * g + 0.11 * b < 0.3
    cols = {-1: mix(fur, "#ffffff", 0.6) if dark else None, 0: fur}
    if pattern == "points":
        cols[1], cols[2], cols[3] = mix(fur, pcol, 0.35), mix(fur, pcol, 0.7), pcol
    elif pattern == "tabby":
        cols[1], cols[2] = pcol, mix(pcol, "#000000", 0.3)
    elif pattern == "spots":
        cols[1], cols[2], cols[3] = mix(pcol, "#000000", 0.35), pcol, mix(fur, "#ffffff", 0.55)
    else:
        cols[1] = pcol
    return cols


def _paint_runs(img, runs, cols, dx=0, dy=0):
    for x0, y, x1, k in runs:
        col = cols.get(k)
        if col is None or (k == 0 and col == "#ffffff"):
            continue  # schwarzer Umriss bzw. weisses Fell bleiben wie im Bild
        img.put(col, to=(x0 - dx, y - dy, x1 - dx, y + 1 - dy))


def tinted_sheet(sheet, fur, pattern="none", pcol=None):
    """Katzenbild umfaerben: weisses Fell -> fur, dazu ggf. ein Fellmuster in
    pcol. Bei dunklem Fell wird der schwarze Rand hell, sonst sieht man die
    Katze nicht mehr."""
    fur = (fur or "#ffffff").lower()
    if pattern not in dict(PATTERNS):
        pattern = "none"
    if fur == "#ffffff" and pattern == "none":
        return sheet
    cols = fur_colors(fur, pattern, pcol)
    out = tk.PhotoImage(width=sheet.width(), height=sheet.height())
    out.tk.call(out, "copy", sheet)
    for runs in pattern_runs(sheet, pattern).values():
        _paint_runs(out, runs, cols)
    return out


def tinted_tile(sheet, cell, fur, pattern, pcol):
    """Ein einzelnes 32x32-Katzenbild mit Fell und Muster (fuer die Vorschau im Menue)."""
    cx, cy = cell
    out = tk.PhotoImage(width=32, height=32)
    out.tk.call(out, "copy", sheet, "-from", cx * 32, cy * 32, cx * 32 + 32, cy * 32 + 32)
    if pattern not in dict(PATTERNS):
        pattern = "none"
    cols = fur_colors(fur, pattern, pcol)
    _paint_runs(out, pattern_runs(sheet, pattern)[(cx, cy)], cols, cx * 32, cy * 32)
    return out


def pick_font(*names):
    fams = set(tkfont.families())
    for n in names:
        if n in fams:
            return n
    return "Segoe UI"


# Moderne Windows-Symbole (Segoe Fluent Icons / Segoe MDL2 Assets)
ICONS = {
    "edit": "\ue70f",
    "settings": "\ue713",
    "back": "\ue72b",
    "update": "\ue896",
    "close": "",
    "move": "",
    "reset": "",
    "add": "",
    "power": "",
    "moon": "",
    "go": "",
    "pipette": "",
}


class FancyMenu:
    """Rechtsklick-Menue: dunkles Lila, Verlaufs-Knopf, Farbkreis fuers Bett."""

    def __init__(self, neko):
        self.n = neko
        self.win = None
        self.picking = False
        self.pip_wins = []
        self.target = "bed"  # Farbkreis faerbt "bed", "cat" (Fell) oder "pattern" (Muster)
        self.u = neko.root.winfo_fpixels("1i") / 96
        self.font = pick_font("Segoe UI Variable Display", "Segoe UI")
        self.font_text = pick_font("Segoe UI Variable Text", "Segoe UI")
        self.icon_font = pick_font("Segoe Fluent Icons", "Segoe MDL2 Assets")
        self.has_icons = self.icon_font in ("Segoe Fluent Icons", "Segoe MDL2 Assets")

    def is_open(self):
        return self.win is not None

    def close(self):
        self.stop_pipette()
        self.name_entry = None
        if self.win is not None:
            self.win.destroy()
            self.win = None

    def run(self, action):
        self.close()
        action()

    # Bausteine -----------------------------------------------------------------
    def img(self, x, y, image, tags=()):
        return self.c.create_image(round(x), round(y), image=image, anchor="nw", tags=tags)

    def icon(self, x, y, key, fallback, color, size=10, tags=()):
        if self.has_icons:
            return self.c.create_text(x, y, text=ICONS[key], fill=color, font=(self.icon_font, size), tags=tags)
        return self.c.create_text(x, y, text=fallback, fill=color, font=("Segoe UI Symbol", size), tags=tags)

    def hover(self, tag, item, normal, hot):
        self.c.tag_bind(tag, "<Enter>", lambda e: self.c.itemconfig(item, image=hot))
        self.c.tag_bind(tag, "<Leave>", lambda e: self.c.itemconfig(item, image=normal))

    def row(self, y, icon_key, fallback, text, action, danger=False, close=True):
        u, c, w = self.u, self.c, self.w
        tag = f"row{int(y)}"
        x1, x2, h = 14 * u, w - 14 * u, 38 * u
        rw = x2 - x1
        normal = shape(rw, h, 12 * u, UI["card"])
        hot = shape(rw, h, 12 * u, UI["card_hover"], border=UI["border"], bw=1.0 * u)
        bg = self.img(x1, y, normal, tag)
        ts = 28 * u
        tx, ty = x1 + 5 * u, y + (h - ts) / 2
        self.img(tx, ty, shape(ts, ts, 9 * u, UI["tile"]), tag)
        col = UI["danger"] if danger else UI["text"]
        self.icon(tx + ts / 2, ty + ts / 2, icon_key, fallback, col, 10, tag)
        c.create_text(tx + ts + 11 * u, y + h / 2, text=text, anchor="w", fill=col,
                      font=(self.font_text, 10, "bold" if danger else "normal"), tags=tag)  # fmt: skip
        self.hover(tag, bg, normal, hot)
        c.tag_bind(tag, "<Button-1>", lambda e: self.run(action) if close else action())
        return y + h + 6 * u

    def tile(self, x, y, tw, th, image, label, sub, action, on=False):
        """Grosser Schnell-Knopf auf der Startseite (Bild, Name, kleine Info)."""
        u, c = self.u, self.c
        tag = f"tile{int(x)}"
        if on:
            normal = shape(tw, th, 14 * u, UI["card"], border=UI["accent2"], bw=1.5 * u)
        else:
            normal = shape(tw, th, 14 * u, UI["card"])
        hot = shape(tw, th, 14 * u, UI["card_hover"], border=UI["border"], bw=1.0 * u)
        bg = self.img(x, y, normal, tag)
        c.create_image(round(x + tw / 2), round(y + 25 * u), image=image, tags=tag)
        c.create_text(x + tw / 2, y + th - 27 * u, text=label, fill=UI["text"],
                      font=(self.font_text, 9, "bold"), tags=tag)  # fmt: skip
        c.create_text(x + tw / 2, y + th - 12 * u, text=sub, fill=UI["accent1"] if on else UI["muted"],
                      font=(self.font_text, 7), tags=tag)  # fmt: skip
        self.hover(tag, bg, normal, hot)
        c.tag_bind(tag, "<Button-1>", lambda e: action())

    def section(self, y, title):
        """Gruppen-Ueberschrift auf der Einstellungs-Seite."""
        u, c, w = self.u, self.c, self.w
        f = (self.font_text, 8, "bold")
        c.create_text(18 * u, y + 8 * u, text=title, anchor="w", fill=UI["accent1"], font=f)
        x = 18 * u + tkfont.Font(family=self.font_text, size=8, weight="bold").measure(title) + 8 * u
        c.create_line(x, y + 8 * u, w - 18 * u, y + 8 * u, fill="#3a3690")
        return y + 22 * u

    def show_page(self, page):
        self.stop_pipette()
        self.page = page
        self.reopen()

    # Farbe fuer Bett, Fell oder Muster -------------------------------------------
    def cur_color(self):
        if self.target == "cat":
            return self.n.settings.get("cat_color", "#ffffff")
        if self.target == "pattern":
            return self.n.settings.get("cat_pattern_color", DEFAULT_PATTERN_COLOR)
        return base_color(self.n.settings.get("color", "Lila"))

    def apply_color(self, col, save=True):
        if self.target == "cat":
            self.n.set_cat_color(col, save=save)
        elif self.target == "pattern":
            self.n.set_cat_color(col, save=save, key="cat_pattern_color")
        else:
            self.n.set_bed_color(col, save=save)

    def set_target(self, t):
        self.target = t
        self.reopen()

    def seg(self, y, label, options, current, on_pick):
        """Beschriftung links, rechts eine Pillen-Leiste zum Auswaehlen."""
        u, c, w = self.u, self.c, self.w
        h = 26 * u
        c.create_text(18 * u, y + h / 2, text=label, anchor="w", fill=UI["muted"],
                      font=(self.font_text, 8, "bold"))  # fmt: skip
        tx1, tx2 = 80 * u, w - 14 * u
        self.img(tx1, y, shape(tx2 - tx1, h, h / 2, UI["card"]))
        pw = (tx2 - tx1 - 4 * u) / len(options)
        for i, (key, text) in enumerate(options):
            px = tx1 + 2 * u + i * pw
            tag = f"seg{int(y)}_{i}"
            if key == current:
                im = shape(pw, h - 4 * u, (h - 4 * u) / 2, None, grad=(UI["accent1"], UI["accent2"]))
                self.img(px, y + 2 * u, im, tag)
                col = "#ffffff"
            else:
                normal = shape(pw, h - 4 * u, (h - 4 * u) / 2, UI["card"])
                hot = shape(pw, h - 4 * u, (h - 4 * u) / 2, UI["card_hover"])
                bg = self.img(px, y + 2 * u, normal, tag)
                self.hover(tag, bg, normal, hot)
                col = UI["text"]
            c.create_text(px + pw / 2, y + h / 2, text=text, fill=col, font=(self.font_text, 8, "bold"), tags=tag)
            c.tag_bind(tag, "<Button-1>", lambda e, k=key: on_pick(k))
        return y + h + 8 * u

    def pattern_picker(self, y):
        """Fellmuster: eine kleine Katze pro Muster, Klick waehlt es aus."""
        u, c, n, w = self.u, self.c, self.n, self.w
        st = n.settings
        cur = st.get("cat_pattern", "none")
        fur = st.get("cat_color", "#ffffff")
        pcol = st.get("cat_pattern_color", DEFAULT_PATTERN_COLOR)
        x1, x2, gap = 14 * u, w - 14 * u, 5 * u
        tw = (x2 - x1 - gap * (len(PATTERNS) - 1)) / len(PATTERNS)
        th = 66 * u
        z = max(1, round(u * 6))  # Katze in 1,5-facher Groesse (in Vierteln)
        self.pattern_imgs = []
        for i, (key, label) in enumerate(PATTERNS):
            x = x1 + i * (tw + gap)
            tag = f"pat{i}"
            on = key == cur
            if on:
                normal = shape(tw, th, 12 * u, UI["card"], border=UI["accent2"], bw=1.5 * u)
            else:
                normal = shape(tw, th, 12 * u, UI["card"])
            hot = shape(tw, th, 12 * u, UI["card_hover"], border=UI["border"], bw=1.0 * u)
            bg = self.img(x, y, normal, tag)
            cat = tinted_tile(n.sheet, SPRITES["idle"][0], fur, key, pcol)
            big = tk.PhotoImage(width=32 * z, height=32 * z)
            big.tk.call(big, "copy", cat, "-zoom", z, z)
            img = tk.PhotoImage(width=8 * z, height=8 * z)
            img.tk.call(img, "copy", big, "-subsample", 4, 4)
            self.pattern_imgs.append(img)
            c.create_image(round(x + tw / 2), round(y + 2 * u + 4 * z), image=img, tags=tag)
            c.create_text(x + tw / 2, y + th - 10 * u, text=label, fill=UI["accent1"] if on else UI["text"],
                          font=(self.font_text, 7, "bold"), tags=tag)  # fmt: skip
            self.hover(tag, bg, normal, hot)
            c.tag_bind(tag, "<Button-1>", lambda e, k=key: self.pick_pattern(k))
        return y + th + 10 * u

    def pick_pattern(self, key):
        self.n.set_cat_pattern(key)
        if key != "none" and self.target == "bed":
            self.target = "pattern"  # gleich die Musterfarbe einstellen koennen
        self.reopen()

    # Name aendern -------------------------------------------------------------
    def edit_name(self):
        u, c, n = self.u, self.c, self.n
        if getattr(self, "name_entry", None) is not None:
            return
        var = tk.StringVar(value=n.settings.get("name", DEFAULT_NAME))
        e = tk.Entry(c, textvariable=var, font=(self.font, 14, "bold"), bg=UI["card"], fg=UI["text"],
                     insertbackground=UI["text"], relief="flat", bd=0, highlightthickness=1,
                     highlightcolor=UI["border"], highlightbackground=UI["border"])  # fmt: skip
        c.create_window(16 * u, 12 * u, window=e, anchor="nw", width=self.w - 80 * u, height=30 * u)
        self.name_entry = e

        def done(save):
            if self.name_entry is None:
                return
            self.name_entry = None
            name = var.get().strip()[:MAX_NAME] or DEFAULT_NAME
            e.destroy()
            if save:
                n.settings["name"] = name
                save_settings(n.settings)
            self.reopen()

        e.bind("<Return>", lambda ev: done(True))
        e.bind("<Escape>", lambda ev: done(False))
        e.bind("<FocusOut>", lambda ev: done(True))
        self.win.focus_force()
        e.focus_set()
        e.select_range(0, "end")

    # Farbkreis ----------------------------------------------------------------
    def wheel(self, y):
        u, c, w = self.u, self.c, self.w
        d = int(128 * u)
        R = d / 2
        pad = 12 * u
        bar = 30 * u  # Platz fuer den Helligkeits-Regler unter dem Kreis
        self.img(14 * u, y, shape(w - 28 * u, d + 2 * pad + bar, 16 * u, UI["card"]))
        # Pipetten-Knopf oben rechts in der Karte
        ps = 30 * u
        bx, by = w - 14 * u - 8 * u - ps, y + 8 * u
        if self.picking:  # aktiv: farbig hervorheben
            pn = ph = shape(ps, ps, 10 * u, None, grad=(UI["accent1"], UI["accent2"]))
        else:
            pn = shape(ps, ps, 10 * u, UI["tile"])
            ph = shape(ps, ps, 10 * u, UI["card_hover"], border=UI["border"], bw=1.0 * u)
        pbg = self.img(bx, by, pn, "pipette")
        self.icon(bx + ps / 2, by + ps / 2, "pipette", "✎", UI["text"], 10, "pipette")
        self.hover("pipette", pbg, pn, ph)
        c.tag_bind("pipette", "<Button-1>", lambda e: self.pipette_done() if self.picking else self.start_pipette())
        # Reset-Knopf oben links: zurueck auf Weiss
        rx = 14 * u + 8 * u
        rn = shape(ps, ps, 10 * u, UI["tile"])
        rh = shape(ps, ps, 10 * u, UI["card_hover"], border=UI["border"], bw=1.0 * u)
        rbg = self.img(rx, by, rn, "colreset")
        self.icon(rx + ps / 2, by + ps / 2, "reset", "↺", UI["text"], 10, "colreset")
        self.hover("colreset", rbg, rn, rh)
        reset_col = DEFAULT_PATTERN_COLOR if self.target == "pattern" else "#ffffff"
        c.tag_bind("colreset", "<Button-1>", lambda e: (self.apply_color(reset_col, save=True), self.reopen()))
        cx, cy = w / 2, y + pad + R
        self.img(cx - R, cy - R, color_wheel(d, UI["border"], 2.0 * u), "wheel")
        self.wheel_geo = (cx, cy, R)
        # Markierung auf der aktuellen Farbe
        cur = self.cur_color()
        hh, ss, vv = colorsys.rgb_to_hsv(*hex_to_rgb(cur))
        self.hsv = [hh, ss, vv]
        self.marker_d = int(20 * u)
        self.cur_marker = self.marker_img(cur)  # Referenz halten, sonst raeumt Python das Bild weg
        self.marker = self.img(0, 0, self.cur_marker, "marker")
        self.move_marker(cx + math.cos(hh * 2 * math.pi) * ss * R, cy - math.sin(hh * 2 * math.pi) * ss * R)
        for tag in ("wheel", "marker"):
            c.tag_bind(tag, "<Button-1>", lambda e: self.pick(e, False))
        # Helligkeit: links schwarz, rechts volle Farbe
        self.vdrag = False
        bx1, bx2 = 30 * u, w - 30 * u
        bh = 10 * u
        by = y + d + 2 * pad + (bar - bh) / 2 - 6 * u
        self.vbar_geo = (bx1, bx2, by + bh / 2)
        self.vbar = self.img(bx1, by, self.vbar_img_for(), "vbar")
        self.vknob_d = int(18 * u)
        self.vknob = self.img(0, 0, self.marker_img(cur, self.vknob_d), "vknob")
        self.vknob_ref = None
        self.update_vbar(cur)
        for tag in ("vbar", "vknob"):
            c.tag_bind(tag, "<Button-1>", lambda e: self.vpick(e, False))
        c.bind("<B1-Motion>", self.b1_motion)
        c.bind("<ButtonRelease-1>", self.b1_release)
        return y + d + 2 * pad + bar + 10 * u

    def b1_motion(self, e):
        if self.dragging:
            self.pick(e, False)
        elif self.vdrag:
            self.vpick(e, False)
        else:
            self.drag_move(e)

    def b1_release(self, e):
        if self.dragging:
            self.pick(e, True)
        elif self.vdrag:
            self.vpick(e, True)
        else:
            self.drag_end()

    def vbar_img_for(self):
        bx1, bx2, _ = self.vbar_geo
        full = rgb_to_hex(*colorsys.hsv_to_rgb(self.hsv[0], self.hsv[1], 1.0))
        self.vbar_ref = shape(bx2 - bx1, 10 * self.u, 5 * self.u, None, grad=("#000000", full), cache=False)
        return self.vbar_ref

    def update_vbar(self, col, bar=False):
        bx1, bx2, my = self.vbar_geo
        if bar:
            self.c.itemconfig(self.vbar, image=self.vbar_img_for())
        kd = self.vknob_d
        self.vknob_ref = self.marker_img(col, kd)  # Referenz halten
        self.c.itemconfig(self.vknob, image=self.vknob_ref)
        x = bx1 + self.hsv[2] * (bx2 - bx1)
        self.c.coords(self.vknob, round(x - kd / 2), round(my - kd / 2))
        self.c.tag_raise(self.vknob)

    def vpick(self, e, release):
        bx1, bx2, _ = self.vbar_geo
        self.vdrag = not release
        self.hsv[2] = min(1.0, max(0.0, (e.x - bx1) / (bx2 - bx1)))
        col = rgb_to_hex(*colorsys.hsv_to_rgb(*self.hsv))
        self.cur_marker = self.marker_img(col)
        self.c.itemconfig(self.marker, image=self.cur_marker)
        self.update_vbar(col)
        self.apply_color(col, save=release)

    def marker_img(self, col, md=None):
        md = md or self.marker_d
        return shape(md, md, md / 2, col, border="#ffffff", bw=3.0 * self.u, cache=False)

    def move_marker(self, x, y):
        md = self.marker_d
        self.c.coords(self.marker, round(x - md / 2), round(y - md / 2))
        self.c.tag_raise(self.marker)

    def pick(self, e, release):
        cx, cy, R = self.wheel_geo
        dx, dy = e.x - cx, e.y - cy
        dist = math.hypot(dx, dy)
        if not self.dragging and dist > R + 2:
            return
        self.dragging = not release
        if dist > R:
            dx, dy, dist = dx * R / dist, dy * R / dist, R
        hue = (math.atan2(-dy, dx) / (2 * math.pi)) % 1.0
        if self.hsv[2] < 0.15:  # war (fast) schwarz: im Kreis wieder hell anfangen
            self.hsv[2] = 1.0
        self.hsv[0], self.hsv[1] = hue, dist / R
        col = rgb_to_hex(*colorsys.hsv_to_rgb(*self.hsv))
        self.move_marker(cx + dx, cy + dy)
        self.cur_marker = self.marker_img(col)  # Referenz halten
        self.c.itemconfig(self.marker, image=self.cur_marker)
        self.update_vbar(col, bar=True)
        self.apply_color(col, save=release)

    # Gespeicherte Farben ------------------------------------------------------
    def swatches(self, y):
        """Gespeicherte Farben: + speichert die aktuelle, Klick waehlt, Rechtsklick loescht."""
        u, c, n = self.u, self.c, self.n
        saved = n.settings.get("saved_colors", [])
        current = self.cur_color()
        d, gap = 26 * u, 8 * u
        x = 16 * u
        normal = shape(d, d, d / 2, UI["tile"], border=UI["border"], bw=1.2 * u)
        hot = shape(d, d, d / 2, UI["card_hover"], border="#8f89ff", bw=1.2 * u)
        pbg = self.img(x, y, normal, "addcol")
        self.icon(x + d / 2, y + d / 2, "add", "+", UI["text"], 9, "addcol")
        self.hover("addcol", pbg, normal, hot)
        c.tag_bind("addcol", "<Button-1>", lambda e: self.save_color())
        x += d + gap
        for i, col in enumerate(saved[:MAX_SAVED_COLORS]):
            tag = f"sw{i}"
            sel = col.lower() == current.lower()
            if sel:
                im = shape(d, d, d / 2, col, border="#ffffff", bw=2.5 * u)
            else:
                im = shape(d, d, d / 2, col, border=shade(col, -0.2), bw=1.0 * u)
            group, xtag = f"swg{i}", f"swx{i}"
            self.img(x, y, im, (tag, group))
            c.tag_bind(tag, "<Button-1>", lambda e, col=col: self.use_color(col))
            c.tag_bind(tag, "<Button-3>", lambda e, i=i: self.delete_color(i))
            # kleines X oben rechts, erscheint beim Drueberfahren
            bd = int(14 * u)
            bx, by = x + d - bd + 4 * u, y - 4 * u
            badge = self.img(bx, by, shape(bd, bd, bd / 2, "#1b1849", border="#ffffff", bw=1.2 * u), (xtag, group))
            btxt = self.icon(bx + bd / 2, by + bd / 2, "close", "✕", "#ffffff", 5, (xtag, group))
            for it in (badge, btxt):
                c.itemconfig(it, state="hidden")
            c.tag_bind(group, "<Enter>", lambda e, a=badge, b=btxt: [c.itemconfig(t, state="normal") for t in (a, b)])
            c.tag_bind(group, "<Leave>", lambda e, a=badge, b=btxt: [c.itemconfig(t, state="hidden") for t in (a, b)])
            c.tag_bind(xtag, "<Button-1>", lambda e, i=i: self.delete_color(i))
            x += d + gap
        if not saved:
            c.create_text(x, y + d / 2, text="Farbe mit + speichern", anchor="w", fill=UI["muted"],
                          font=(self.font_text, 8))  # fmt: skip
        return y + d + 14 * u

    # Pipette: Farbe irgendwo vom Bildschirm aufnehmen ------------------------------
    def start_pipette(self):
        """Fast unsichtbare Decke ueber alle Monitore faengt den Klick ab (damit
        man nichts darunter anklickt); eine kleine Vorschau zeigt die Farbe."""
        if self.picking:
            return
        n, u = self.n, self.u
        self.picking = True
        left, top, right, bottom = virtual_screen() or (0, 0, n.root.winfo_screenwidth(), n.root.winfo_screenheight())
        cover = tk.Toplevel(n.root)
        cover.overrideredirect(True)
        cover.attributes("-topmost", True)
        cover.attributes("-alpha", 0.01)
        tk.Frame(cover, bg="#000000", cursor="crosshair").pack(fill="both", expand=True)
        cover.geometry(f"{right - left}x{bottom - top}+{left}+{top}")
        cover.bind("<Button-1>", lambda e: self.pipette_take())
        cover.bind("<Button-3>", lambda e: self.pipette_done())
        cover.bind("<Escape>", lambda e: self.pipette_done())
        cover.update()
        self.cover_hwnd = int(cover.wm_frame(), 16)
        self.cover_origin = (left, top)
        self._hole = None
        SetWindowPos(self.cover_hwnd, -1, left, top, right - left, bottom - top, 0x0010)
        cover.focus_force()

        pv = tk.Toplevel(n.root)
        pv.overrideredirect(True)
        pv.attributes("-topmost", True)
        self.pv_w, self.pv_h = int(150 * u), int(40 * u)
        pc = tk.Canvas(pv, width=self.pv_w, height=self.pv_h, highlightthickness=0, bd=0, bg=UI["bg_top"])
        pc.pack()
        self.pv_dot = pc.create_image(int(8 * u), int(8 * u), anchor="nw")
        self.pv_text = pc.create_text(int(40 * u), self.pv_h / 2, anchor="w", fill=UI["text"],
                                      font=(self.font_text, 10, "bold"))  # fmt: skip
        pc.create_text(int(40 * u), self.pv_h - 2 * u, anchor="sw", text="Links: nehmen · Rechts: fertig", fill=UI["muted"],
                       font=(self.font_text, 7))  # fmt: skip
        pv.update()
        self.pv_hwnd = int(pv.wm_frame(), 16)
        try:
            ctypes.windll.dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(self.pv_hwnd), 33,
                                                       ctypes.byref(ctypes.c_int(2)), 4)  # fmt: skip
        except Exception:
            pass
        self.pv_canvas = pc
        self.pip_wins = [cover, pv]
        self.pip_color = "#000000"
        self.pipette_loop()
        self.reopen()  # Knopf als aktiv zeigen

    def screen_color(self, x, y):
        dc = ctypes.windll.user32.GetDC(0)
        try:
            v = ctypes.windll.gdi32.GetPixel(dc, int(x), int(y))
        finally:
            ctypes.windll.user32.ReleaseDC(0, dc)
        if v < 0 or v == 0xFFFFFFFF:
            return None
        return "#%02x%02x%02x" % (v & 0xFF, (v >> 8) & 0xFF, (v >> 16) & 0xFF)

    def pipette_loop(self):
        if not self.picking:
            return
        u = self.u
        px, py = self.n.root.winfo_pointerxy()
        # Loch in der Decke, wo das Menue ist: dort klickt man ganz normal (+, Farben, ...)
        if self.rect != self._hole:
            self._hole = self.rect
            ox, oy = self.cover_origin
            x1, y1, x2, y2 = self.rect
            g = ctypes.windll.gdi32
            full = g.CreateRectRgn(0, 0, 32000, 32000)
            hole = g.CreateRectRgn(x1 - ox, y1 - oy, x2 - ox, y2 - oy)
            g.CombineRgn(full, full, hole, 4)  # RGN_DIFF
            g.DeleteObject(hole)
            ctypes.windll.user32.SetWindowRgn(ctypes.c_void_p(self.cover_hwnd), full, True)
        x1, y1, x2, y2 = self.rect
        over_menu = x1 <= px < x2 and y1 <= py < y2
        _user32.ShowWindow(self.pv_hwnd, 0 if over_menu else 4)
        col = None if over_menu else self.screen_color(px, py)
        if col:
            self.pip_color = col
            d = int(24 * u)
            self.pv_img = shape(d, d, d / 2, col, border="#ffffff", bw=2.0 * u, cache=False)
            self.pv_canvas.itemconfig(self.pv_dot, image=self.pv_img)
            self.pv_canvas.itemconfig(self.pv_text, text=col.upper())
        # Decke bleibt ueber dem Bett (das sich sonst regelmaessig nach vorne holt)
        SetWindowPos(self.cover_hwnd, -1, 0, 0, 0, 0, 0x0013)
        # Vorschau rechts unter dem Mauszeiger (nicht direkt drunter, sonst misst sie sich selbst)
        SetWindowPos(self.pv_hwnd, -1, int(px + 20 * u), int(py + 20 * u), 0, 0, 0x0011)
        self.n.root.after(30, self.pipette_loop)

    def pipette_take(self):
        """Linksklick: Farbe in den Farbkreis und aufs Bett, Pipette bleibt an.
        Speichern geht danach selbst mit +."""
        if self.pip_color:
            self.apply_color(self.pip_color, save=True)
            self.reopen()

    def pipette_done(self):
        """Rechtsklick/Esc: Pipette aus, Menue bleibt offen."""
        self.stop_pipette()
        self.reopen()

    def stop_pipette(self):
        self.picking = False
        for wdw in self.pip_wins:
            try:
                wdw.destroy()
            except Exception:
                pass
        self.pip_wins = []

    def save_color(self):
        n = self.n
        col = self.cur_color()
        saved = [s for s in n.settings.get("saved_colors", []) if s.lower() != col.lower()]
        saved.insert(0, col)
        n.settings["saved_colors"] = saved[:MAX_SAVED_COLORS]
        save_settings(n.settings)
        self.reopen()

    def use_color(self, col):
        self.apply_color(col, save=True)
        self.reopen()

    def delete_color(self, i):
        saved = list(self.n.settings.get("saved_colors", []))
        if 0 <= i < len(saved):
            saved.pop(i)
            self.n.settings["saved_colors"] = saved
            save_settings(self.n.settings)
        self.reopen()

    def reopen(self):
        # Menue an derselben Stelle neu aufbauen (ohne es neu zu verschieben)
        if getattr(self, "_reopen_job", None):
            self.n.root.after_cancel(self._reopen_job)

        def do():
            self._reopen_job = None
            if self.win is not None:
                self.open(*self.pos, exact=True, rebuild=True)

        self._reopen_job = self.n.root.after(1, do)

    def after_edit(self):
        self.moving = None
        self.n.root.after(1, self.edit_name)

    # Fenster verschieben ------------------------------------------------------
    def in_head(self, e):
        hx, hy = self.head
        return e.y < hy and e.x < hx

    def drag_start(self, e):
        if self.in_head(e) and not {"editname", "back"} & set(self.c.gettags("current")):
            self.moving = (e.x_root, e.y_root, *self.pos)
        else:
            self.moving = None

    def drag_move(self, e):
        if not getattr(self, "moving", None) or self.win is None:
            return
        mx, my, ox, oy = self.moving
        px, py = int(ox + e.x_root - mx), int(oy + e.y_root - my)
        self.pos = (px, py)
        x1, y1, x2, y2 = self.rect
        self.rect = (px, py, px + x2 - x1, py + y2 - y1)
        SetWindowPos(int(self.win.wm_frame(), 16), -1, px, py, 0, 0, 0x0011)

    def drag_end(self):
        self.moving = None

    # Startseite ----------------------------------------------------------------
    def main_body(self, yy, food):
        n, u, c, w = self.n, self.u, self.c, self.w
        # Hauptknopf mit Verlauf
        home = n.mode == "home"
        pw, ph = w - 28 * u, 42 * u
        mn = shape(pw, ph, ph / 2, None, grad=(UI["accent1"], UI["accent2"]))
        mh = shape(pw, ph, ph / 2, None, grad=(mix(UI["accent1"], "#ffffff", 0.2), mix(UI["accent2"], "#ffffff", 0.2)))
        mbg = self.img(14 * u, yy, mn, "main")
        label = "KOMM MIT" if home else "AB INS KÖRBCHEN"
        f = tkfont.Font(family=self.font, size=10, weight="bold")
        iw = 16 * u
        total = iw + 8 * u + f.measure(label)
        sx = w / 2 - total / 2
        self.icon(sx + iw / 2, yy + ph / 2, "go" if home else "moon", "➜" if home else "☾", "#ffffff", 10, "main")
        c.create_text(sx + iw + 8 * u, yy + ph / 2, text=label, anchor="w", fill="#ffffff", font=f, tags="main")
        self.main_font = f
        self.hover("main", mbg, mn, mh)
        c.tag_bind("main", "<Button-1>", lambda e: self.run(n.go_follow if home else n.go_home))
        yy += ph + 10 * u

        # Schnell-Knoepfe: Spielen, Fuettern, (Hammer)
        theme = theme_for(n.settings.get("color", "Lila"))
        self.tile_imgs = {
            "play": draw_toy(2.4 * u),
            "food": draw_bowl(2.0 * u, food, theme),
            "hammer": draw_hammer(1.25 * u, -40),
        }
        tiles = [
            ("play", "Spielen", "spielt gerade" if n.activity == "play" else "holt ihre Maus",
             lambda: self.run(n.play_now), n.activity == "play"),
            ("food", "Füttern", f"Napf {food}/{FOOD_MAX}" if food else "Napf leer!",
             lambda: (n.fill_bowl(), self.reopen()), food <= 0),
        ]  # fmt: skip
        if n.hammer_code():
            on = n.hammer_on()
            tiles.append(("hammer", "Hammer", "an" if on else "aus", lambda: (n.toggle_hammer(), self.reopen()), on))
        gap = 8 * u
        tw = (w - 28 * u - gap * (len(tiles) - 1)) / len(tiles)
        th = 76 * u
        for i, (key, label, sub, action, on) in enumerate(tiles):
            self.tile(14 * u + i * (tw + gap), yy, tw, th, self.tile_imgs[key], label, sub, action, on)
        yy += th + 10 * u
        yy = self.row(yy, "settings", "⚙", "Einstellungen", lambda: self.show_page("settings"), close=False)

        c.create_line(18 * u, yy + 2 * u, w - 18 * u, yy + 2 * u, fill="#3a3690")
        yy += 12 * u
        up = n.update
        if up.get("state") == "available":
            yy = self.row(yy, "update", "⟳", f"Update auf v{up['remote']} installieren", n.install_update)
        elif up.get("state") == "installing":
            c.create_text(w / 2, yy + 12 * u, text="Update wird geladen …", fill=UI["accent1"],
                          font=(self.font_text, 9, "bold"))  # fmt: skip
            yy += 30 * u
        yy = self.row(yy, "power", "✕", "Beenden", n.quit_app, danger=True)
        info = {"available": "Update da!", "current": "aktuell", "error": up.get("msg", "kein Update-Check möglich"),
                "checking": "suche …", "installing": "lädt …"}.get(up.get("state"), "")  # fmt: skip
        c.create_text(w / 2, yy + 4 * u, text=f"Version {VERSION}  ·  " + (f"{info}  ·  " if info else "") + "neu prüfen", fill=UI["muted"],
                      font=(self.font_text, 7), tags="vercheck")  # fmt: skip
        c.tag_bind("vercheck", "<Enter>", lambda e: c.itemconfig("vercheck", fill=UI["text"]))
        c.tag_bind("vercheck", "<Leave>", lambda e: c.itemconfig("vercheck", fill=UI["muted"]))
        c.tag_bind("vercheck", "<Button-1>", lambda e: n.check_update(manual=True, install=True))
        return yy + 16 * u

    # Einstellungs-Seite (gruppiert) ---------------------------------------------
    def settings_body(self, yy):
        n, u = self.n, self.u
        st = n.settings
        yy = self.section(yy, "KÖRBCHEN & NAPF")
        yy = self.row(yy, "move", "✥", "Bett verschieben", n.start_move_bed)
        yy = self.row(yy, "reset", "↺", "Zurück nach oben rechts", n.reset_bed)
        yy = self.seg(yy + 2 * u, "BETT", [(False, "Nur bei Bedarf"), (True, "Immer da")],
                      bool(st.get("bed_always")), lambda k: (n.set_bed_always(k), self.reopen()))  # fmt: skip

        yy = self.section(yy, "AUSSEHEN")
        yy = self.pattern_picker(yy)
        yy = self.seg(yy, "FARBE", [("bed", "Bett"), ("cat", "Fell"), ("pattern", "Muster")], self.target,
                      self.set_target)  # fmt: skip
        yy = self.wheel(yy)
        yy = self.swatches(yy)
        yy = self.seg(yy, "GRÖSSE", [(k, k) for k in CAT_SIZES], st.get("cat_size", "M"),
                      lambda k: (n.set_cat_option("cat_size", k), self.reopen()))  # fmt: skip

        yy = self.section(yy, "BEWEGUNG")
        yy = self.seg(yy, "TEMPO", [(k, k) for k in CAT_SPEEDS], st.get("cat_speed", "Normal"),
                      lambda k: (n.set_cat_option("cat_speed", k), self.reopen()))  # fmt: skip
        yy = self.seg(yy, "ADAPTIV", [(False, "Aus"), (True, "An")], bool(st.get("auto_speed", False)),
                      lambda k: (n.set_cat_option("auto_speed", k), self.reopen()))  # fmt: skip
        yy = self.seg(yy, "FPS", [("low", "Low (10)"), ("high", "High (60)")], st.get("fps", "high"),
                      lambda k: (n.set_cat_option("fps", k), self.reopen()))  # fmt: skip

        return yy

    # Oeffnen ------------------------------------------------------------------
    def open(self, x, y, exact=False, rebuild=False, page=None):
        n, u = self.n, self.u
        self.dragging = False
        self.w = w = int(272 * u)
        new = not (rebuild and self.win is not None)
        if new:
            self.close()
            self.pos = (x, y)
            self.page = page or "main"
            win = tk.Toplevel(n.root)
            win.overrideredirect(True)
            win.attributes("-topmost", True)
            c = tk.Canvas(win, width=w, height=10, highlightthickness=0, bd=0, bg=UI["bg_bottom"])
            c.pack()
            self.win, self.c = win, c
        else:
            # gleiches Fenster behalten, nur den Inhalt neu malen (kein Flackern)
            win, c = self.win, self.c
            c.delete("all")

        # Kopf
        yy = 16 * u
        settings_page = self.page == "settings"
        food = int(n.settings.get("food", FOOD_MAX))
        if n.flat_until:
            status = "ist platt!  ·  gleich wieder fit"
        elif n.activity == "eat":
            status = "wartet am leeren Napf …" if n.at_target and food <= 0 else "geht fressen …"
        elif n.activity == "play":
            status = "spielt mit der Maus"
        elif n.mode == "home":
            status = "schläft im Körbchen  ·  z z z" if n.arrived else "läuft zum Körbchen …"
        else:
            status = "folgt deiner Maus"
        nf = tkfont.Font(family=self.font, size=15, weight="bold")
        self.name_font = nf
        if settings_page:
            bs = 30 * u
            bn = shape(bs, bs, 10 * u, UI["tile"])
            bh = shape(bs, bs, 10 * u, UI["card_hover"], border=UI["border"], bw=1.0 * u)
            bbg = self.img(14 * u, 14 * u, bn, "back")
            self.icon(14 * u + bs / 2, 14 * u + bs / 2, "back", "←", UI["text"], 9, "back")
            self.hover("back", bbg, bn, bh)
            c.tag_bind("back", "<Button-1>", lambda e: self.show_page("main"))
            tx = 14 * u + bs + 10 * u
            c.create_text(tx, yy, text="Einstellungen", anchor="nw", fill=UI["text"], font=nf)
            c.create_text(tx, yy + 28 * u, text=f"für {n.display_name()}", anchor="nw", fill=UI["muted"],
                          font=(self.font_text, 9))  # fmt: skip
        else:
            name = n.display_name()
            c.create_text(18 * u, yy, text=name, anchor="nw", fill=UI["text"], font=nf)
            ex = 18 * u + nf.measure(name) + 14 * u
            self.icon(ex, yy + 15 * u, "edit", "✎", UI["muted"], 9, "editname")
            c.tag_bind("editname", "<Enter>", lambda e: c.itemconfig("editname", fill=UI["text"]))
            c.tag_bind("editname", "<Leave>", lambda e: c.itemconfig("editname", fill=UI["muted"]))
            c.tag_bind("editname", "<Double-Button-1>", lambda e: None)
            c.tag_bind("editname", "<Button-1>", lambda e: self.after_edit())
            c.create_text(18 * u, yy + 28 * u, text=status, anchor="nw", fill=UI["muted"], font=(self.font_text, 9))
        # Schliessen-Knopf oben rechts
        cs = 30 * u
        bx, by = w - 14 * u - cs, 14 * u
        cn = shape(cs, cs, 10 * u, UI["tile"])
        ch = shape(cs, cs, 10 * u, UI["card_hover"], border=UI["border"], bw=1.0 * u)
        cbg = self.img(bx, by, cn, "close")
        self.icon(bx + cs / 2, by + cs / 2, "close", "✕", UI["text"], 9, "close")
        self.hover("close", cbg, cn, ch)
        c.tag_bind("close", "<Button-1>", lambda e: self.close())
        yy += 58 * u
        # Kopfzeile zum Verschieben (Drag & Drop)
        self.head = (bx - 4 * u, yy - 6 * u)
        if new:
            self.vdrag = False
            c.bind("<Button-1>", self.drag_start, add="+")
            c.bind("<B1-Motion>", self.b1_motion)
            c.bind("<ButtonRelease-1>", self.b1_release)

        yy = self.settings_body(yy) if settings_page else self.main_body(yy, food)
        h = int(yy + 8 * u)

        # Hintergrund-Verlauf ganz nach hinten (waagerechte Linien sind nicht pixelig)
        for i in range(0, h, 2):
            line = c.create_line(0, i, w, i, fill=mix(UI["bg_top"], UI["bg_bottom"], i / h), width=2)
            c.tag_lower(line)
        c.config(height=h)
        if not new:
            # z. B. Startseite -> Einstellungen: groesser geworden, also so weit
            # hochschieben, dass alles im Bildschirm bleibt
            px, py = self.pos
            wa = work_area(int(px + w / 2), int(py)) or (0, 0, n.root.winfo_screenwidth(), n.root.winfo_screenheight())
            px = max(wa[0] + 4, min(px, wa[2] - w - 4))
            py = max(wa[1] + 4, min(py, wa[3] - h - 4))
            self.pos = (px, py)
            win.geometry(f"{w}x{h}+{int(px)}+{int(py)}")
            self.rect = (int(px), int(py), int(px) + w, int(py) + h)
            return

        # Position: neben der Maus, aber im Bildschirm bleiben
        wa = work_area(x, y) or (0, 0, n.root.winfo_screenwidth(), n.root.winfo_screenheight())
        off = 0 if exact else 6
        px = min(max(wa[0] + 4, x + off), wa[2] - w - 4)
        py = min(max(wa[1] + 4, y + off), wa[3] - h - 4)
        self.pos = (px, py)
        win.geometry(f"{w}x{h}+{int(px)}+{int(py)}")
        win.update()
        if self.win is not win:  # waehrenddessen schon wieder geschlossen/neu geoeffnet
            return
        hwnd = int(win.wm_frame(), 16)
        SetWindowPos(hwnd, -1, int(px), int(py), 0, 0, 0x0011)
        try:  # Windows 11: runde Ecken und leuchtender Rand
            dwm = ctypes.windll.dwmapi.DwmSetWindowAttribute
            dwm(ctypes.c_void_p(hwnd), 33, ctypes.byref(ctypes.c_int(2)), 4)
            br, bg, bb = (int(UI["border"][i : i + 2], 16) for i in (1, 3, 5))
            dwm(ctypes.c_void_p(hwnd), 34, ctypes.byref(ctypes.c_int(br | bg << 8 | bb << 16)), 4)
        except Exception:
            pass
        self.rect = (int(px), int(py), int(px) + w, int(py) + h)
        # Klick ausserhalb schliesst das Menue nicht (nur das X oben rechts)


class Neko:
    def __init__(self):
        self.root = tk.Tk()
        self.root.overrideredirect(True)  # kein Rahmen, kein Taskleisten-Knopf
        self.root.attributes("-topmost", True)
        self.root.attributes("-transparentcolor", KEY)
        self.root.config(bg=KEY)

        scale = SCALE
        if scale <= 0:
            scale = max(1, round(self.root.winfo_fpixels("1i") / 96))
        self.scale = scale
        self.base = 32 * scale  # Katzen-Groesse "M" (Bett ist darauf abgestimmt)

        here = os.path.dirname(os.path.abspath(__file__))
        self.sheet = tk.PhotoImage(file=os.path.join(here, "oneko.gif"))
        self.settings = load_settings()

        # Zustand der Katze (alles hier, bevor irgendwas davon gelesen wird)
        self.hwnd = None  # Windows-Fenster der Katze, gibt es erst nach dem 1. place()
        self.mode = "follow"  # "follow" = Maus folgen, "home" = zum Schlafplatz
        self.arrived = False  # sitzt schon im Koerbchen
        self.hidden = False  # versteckt (Vollbild-Spiel o. Ae.)
        self.activity = None  # None, "eat" (zum Napf) oder "play" (Spielmaus)
        self.flat_until = 0.0  # nach dem Hammer: bis dahin platt
        self.moving_bed = False
        self.cur_sprite = ("idle", 0)
        self.current = None  # gerade angezeigtes Bild
        self.frame_count = 0
        self.idle_time = 0
        self.idle_anim = None
        self.idle_anim_frame = 0
        self.moving = False  # move_loop laeuft gerade (fluessiges Laufen)
        self.walking_low = False  # laeuft im Low-FPS-Modus (Spruenge in tick)
        self.boost = 1.0  # Auto-Tempo, waechst beim Anlauf
        self.walk_dist = 0.0
        self.last_move = time.perf_counter()
        self._cat_job = None
        self.x, self.y = self.root.winfo_pointerxy()
        self.x += 64 * scale

        self.build_cat()
        self.label = tk.Label(self.root, bg=KEY, bd=0, highlightthickness=0)
        self.label.pack()
        self.label.bind("<Button-3>", self.open_menu)

        self.make_bed()
        self.home_pos()  # beim 1. Start: Bett auf den Monitor legen, wo man gestartet hat
        self.make_hearts()
        self.fancy_menu = FancyMenu(self)
        self.make_extras()

        self.update = {"state": None}
        # Neben-Threads (Update-Suche) duerfen Tk nie selbst anfassen, sonst stuerzt
        # Tk ab ("alloc: invalid block"). Sie legen Auftraege hier rein, das
        # Hauptprogramm holt sie ab.
        self.inbox = queue.SimpleQueue()

        self.set_sprite("idle", 0)
        self.place()
        if self.bed_wanted():
            self.show_bed(True)  # "Bett immer da"
        try:  # Windows-Timer genauer stellen, sonst schafft after() nur ca. 32 FPS
            ctypes.windll.winmm.timeBeginPeriod(1)
        except Exception:
            pass

        self.root.after(200, self.check_inbox)
        self.root.after(3000, lambda: self.check_update(install=True))  # beim Start: gleich einspielen
        self.root.after(FRAME_MS, self.tick)
        self.root.after(MOVE_MS, self.move_loop)

    # --- Katze anpassen (Fell, Groesse, Tempo) ---------------------------------
    def build_cat(self, color_only=False):
        self._cat_job = None
        st = self.settings
        f = CAT_SIZES.get(st.get("cat_size", "M"), 1.0)
        self.speed = SPEED * self.scale * CAT_SPEEDS.get(st.get("cat_speed", "Normal"), 1.0)
        z, sub = round(self.scale * f * 4), 4  # Zoom in Vierteln
        g = math.gcd(z, sub)
        z, sub = z // g, sub // g
        size = 32 * z // sub
        sheet = tinted_sheet(self.sheet, st.get("cat_color", "#ffffff"), st.get("cat_pattern", "none"),
                             st.get("cat_pattern_color", DEFAULT_PATTERN_COLOR))  # fmt: skip
        frames = {}
        for name, cells in SPRITES.items():
            imgs = []
            for cx, cy in cells:
                x0, y0 = cx * 32, cy * 32
                big = tk.PhotoImage(width=32 * z, height=32 * z)
                big.tk.call(big, "copy", sheet, "-from", x0, y0, x0 + 32, y0 + 32, "-zoom", z, z)
                if sub > 1:
                    img = tk.PhotoImage(width=size, height=size)
                    img.tk.call(img, "copy", big, "-subsample", sub, sub)
                else:
                    img = big
                imgs.append(img)
            frames[name] = imgs
        self.tinted = sheet
        self.frames, self.size = frames, size
        if color_only and self.hwnd is not None:
            # nur neue Fellfarbe: Bilder tauschen, nichts verschieben (sonst
            # rutscht sie im Koerbchen vor den Bett-Rand und flackert)
            if not self.flat_until:
                self.current = None
                self.set_sprite(*self.cur_sprite)
            return
        self.bs = self.scale * f  # Bett waechst mit der Katze
        if getattr(self, "bed_back", None) is not None:
            self.bw, self.bh = round(BED_W * self.bs), round(BED_H * self.bs)
            self.paint_bed()
            if getattr(self, "extras_ready", False):
                self.paint_toy()
                self.show_toy()
            if self.bed_visible:
                self.show_bed(True)
        if self.hwnd is not None:
            self.root.geometry(f"{size}x{size}")
            self.current = None
            self.set_sprite(*self.cur_sprite)
            if self.mode == "home" and self.arrived:
                self.x, self.y = self.home_target()
            self.place(resize=True)
            self.stack_windows()  # liegt sie im Bett: Bett-Rand wieder vor die Katze

    def set_cat_color(self, col, save=True, key="cat_color"):
        """Fell- oder Musterfarbe (key="cat_pattern_color") aendern."""
        self.settings[key] = col
        if save:
            save_settings(self.settings)
        if not self._cat_job:  # beim Ziehen im Farbkreis nicht jedes Mal neu bauen
            self._cat_job = self.root.after(40, lambda: self.build_cat(color_only=True))

    def set_cat_pattern(self, pattern):
        self.settings["cat_pattern"] = pattern
        save_settings(self.settings)
        self.build_cat(color_only=True)  # nur Bilder tauschen, nichts verschieben

    def set_cat_option(self, key, value):
        self.settings[key] = value
        save_settings(self.settings)
        self.build_cat()

    def step_speed(self, dist):
        """Auto-Tempo: in der Naehe normales Tempo, weit weg schneller."""
        if not self.settings.get("auto_speed"):
            return self.speed
        near = AUTO_NEAR * self.scale
        if dist <= near:
            return self.speed
        return self.speed * min(AUTO_MAX, 1 + (dist - near) / (AUTO_RAMP * self.scale))

    def eased_speed(self, dist, dt_ms):
        """Wie step_speed, aber mit Anlauf: schneller wird sie nur nach und nach,
        langsamer sofort."""
        target = self.step_speed(dist) / self.speed
        if target > self.boost:
            self.boost = min(target, self.boost + AUTO_ACCEL * dt_ms / 1000)
        else:
            self.boost = target
        return self.speed * self.boost

    # --- Updates (von GitHub) ------------------------------------------------
    def check_update(self, manual=False, install=False):
        """Nach neuer Version schauen. install=True: gefundenes Update gleich
        einspielen (beim Start und beim Klick auf "neu pruefen")."""
        if self.update.get("state") in ("checking", "installing"):
            return
        self.update = {"state": "checking"}
        self.refresh_menu()

        def work():
            try:
                with urllib.request.urlopen(UPDATE_URL + "version.txt", timeout=10) as r:
                    remote = r.read().decode("utf-8").strip()
                newer = tuple(int(x) for x in remote.split(".")) > tuple(int(x) for x in VERSION.split("."))
                result = {"state": "available" if newer else "current", "remote": remote}
            except Exception as e:
                msg = "Update-Server nicht erreichbar"
                if getattr(e, "code", None) == 404:
                    msg = "Repo ist privat / nicht gefunden"
                result = {"state": "error", "msg": msg}
            self.inbox.put(lambda: self.update_done(result, install))

        threading.Thread(target=work, daemon=True).start()
        if not manual:  # regelmaessig wieder schauen
            self.root.after(UPDATE_EVERY_H * 3600 * 1000, self.check_update)

    def check_inbox(self):
        while True:
            try:
                job = self.inbox.get_nowait()
            except queue.Empty:
                break
            job()
        self.root.after(200, self.check_inbox)

    def update_done(self, result, install=False):
        self.update = result
        self.refresh_menu()
        if install and result.get("state") == "available":
            self.install_update()

    def refresh_menu(self):
        fm = self.fancy_menu
        # nicht mitten beim Ziehen im Farbkreis oder beim Namen-Tippen neu malen
        if fm.is_open() and not fm.dragging and not getattr(fm, "vdrag", False) and not getattr(fm, "name_entry", None):
            fm.reopen()

    def install_update(self):
        """Neue Dateien laden, pruefen, alte als .bak sichern, Katze neu starten.
        Einstellungen (oneko_settings.json) bleiben erhalten."""
        self.update = {"state": "installing", "remote": self.update.get("remote")}
        self.refresh_menu()
        here = os.path.dirname(os.path.abspath(__file__))

        def work():
            try:
                data = {}
                for name in UPDATE_FILES:
                    url = UPDATE_URL + urllib.parse.quote(name)
                    with urllib.request.urlopen(url, timeout=20) as r:
                        data[name] = r.read()
                code = data["oneko.pyw"].decode("utf-8")
                compile(code, "oneko.pyw", "exec")  # kaputte Datei nie einspielen
                remote = self.update.get("remote")
                # passt die Datei wirklich zur neuen Version? (sonst Neustart-Schleife)
                if f'VERSION = "{remote}"' not in code or not data["oneko.gif"].startswith(b"GIF"):
                    raise ValueError("Dateien sehen falsch aus")
                for name, raw in data.items():
                    dst = os.path.join(here, name)
                    if name == "oneko.pyw" and os.path.exists(dst):
                        os.replace(dst, dst + ".bak")
                    with open(dst + ".new", "wb") as f:
                        f.write(raw)
                    os.replace(dst + ".new", dst)
                self.inbox.put(self.restart)
            except Exception:
                log_error("Update fehlgeschlagen")
                self.inbox.put(lambda: self.update_done({"state": "error", "msg": "Update fehlgeschlagen"}))

        threading.Thread(target=work, daemon=True).start()

    def restart(self):
        script = os.path.abspath(__file__)
        exe = sys.executable
        if exe.lower().endswith("python.exe"):
            exe = exe[:-10] + "pythonw.exe"
        subprocess.Popen([exe, script], cwd=os.path.dirname(script))
        self.quit_app()

    def quit_app(self):
        """Katze beenden. Bewusst ohne Tk-Aufraeumen: das stuerzt auf manchen
        PCs ab ("Fatal Error: alloc: invalid block"). Einstellungen sind schon
        gespeichert (jede Aenderung wird sofort gesichert)."""
        save_settings(self.settings)
        try:
            ctypes.windll.winmm.timeEndPeriod(1)
        except Exception:
            pass
        try:
            sys.stdout.flush()
            sys.stderr.flush()
        except Exception:
            pass
        try:  # sofort hart beenden, Tk bekommt davon nichts mehr mit
            k32 = ctypes.windll.kernel32
            k32.TerminateProcess(ctypes.c_void_p(k32.GetCurrentProcess()), 0)
        except Exception:
            pass
        os._exit(0)

    def home_target(self):
        # Katze liegt mit dem Bauch auf dem Kissen, egal wie gross sie ist
        hx, hy = self.home_pos()
        return hx, hy + (self.base - self.size) / 2

    # --- Schlafplatz (Bett) --------------------------------------------------
    def home_pos(self):
        pos = self.settings.get("bed")
        if pos and on_some_monitor(pos[0], pos[1]):
            return pos[0], pos[1]
        # Noch kein Platz (oder Monitor abgesteckt): oben rechts auf dem
        # Monitor, auf dem gerade die Maus ist, und das merken.
        pos = self.default_home()
        self.settings["bed"] = list(pos)
        save_settings(self.settings)
        return pos

    def default_home(self):
        px, py = self.root.winfo_pointerxy()
        wa = work_area(px, py) or (0, 0, self.root.winfo_screenwidth(), self.root.winfo_screenheight())
        return wa[2] - HOME_FROM_RIGHT * self.scale, wa[1] + HOME_FROM_TOP * self.scale

    def bed_topleft(self, hx, hy):
        # Katze liegt im Bett: ihr unterer Rand sitzt auf Bett-Zeile 18
        # (Zeile 18 liegt immer auf derselben Hoehe, egal wie gross Katze/Bett sind)
        return int(hx - self.bw // 2), int(hy + self.base // 2 - 18 * self.bs)

    def make_overlay(self):
        win = tk.Toplevel(self.root)
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.attributes("-transparentcolor", KEY)
        win.config(bg=KEY)
        lab = tk.Label(win, bg=KEY, bd=0, highlightthickness=0)
        lab.pack()
        lab.bind("<Button-3>", self.open_bed_menu)
        lab.bind("<Button-1>", self.bed_click)
        win.withdraw()
        return win, lab

    def make_bed(self):
        self.bw, self.bh = round(BED_W * self.bs), round(BED_H * self.bs)
        self.bed_back, self.bed_back_label = self.make_overlay()
        self.bed_front, self.bed_front_label = self.make_overlay()
        self.bed_back_hwnd = None
        self.bed_front_hwnd = None
        self.bed_visible = False
        self.paint_bed()

    def paint_bed(self):
        back, front = draw_bed(self.bs, theme_for(self.settings.get("color", "Lila")))
        self.bed_imgs = (back, front)
        self.bed_back_label.config(image=back)
        self.bed_front_label.config(image=front)
        if getattr(self, "extras_ready", False):
            self.paint_bowl()  # Napf in Bett-Farbe

    def set_bed_color(self, hex_color, save=True):
        self.settings["color"] = hex_color
        self.paint_bed()
        if not self.bed_visible:
            self.show_bed(True)  # Vorschau: Bett kurz zeigen
        if save:
            save_settings(self.settings)
            if self.mode != "home":
                self.root.after(1500, self.hide_bed_if_unused)

    def raise_hwnd(self, hwnd):
        # HWND_TOPMOST, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE
        if hwnd:
            SetWindowPos(hwnd, -1, 0, 0, 0, 0, 0x0013)

    def show_bed(self, show):
        """Bett zeigen/verstecken. Reihenfolge: Rueckteil, Katze, Vorderteil."""
        self.bed_visible = show
        if not show:
            self.bed_back.withdraw()
            self.bed_front.withdraw()
            if getattr(self, "extras_ready", False):
                self.ov_show(self.bowl, 0, 0, False)
                self.show_toy()
            return
        x, y = self.bed_topleft(*self.home_pos())
        for win in (self.bed_back, self.bed_front):
            win.geometry(f"{self.bw}x{self.bh}+{x}+{y}")
            win.deiconify()
        self.root.update_idletasks()
        if self.bed_back_hwnd is None:
            self.bed_back_hwnd = int(self.bed_back.wm_frame(), 16)
            self.bed_front_hwnd = int(self.bed_front.wm_frame(), 16)
        for h in (self.bed_back_hwnd, self.bed_front_hwnd):
            SetWindowPos(h, -1, x, y, 0, 0, 0x0015)
        if getattr(self, "extras_ready", False):
            self.place_bowl()
            self.show_toy()
        self.stack_windows()

    def stack_windows(self):
        """Katze vor dem Bett; liegt sie drin, kommt der Bett-Rand vor die Katze.
        Beim Fressen steht der Napf vor ihr, Namensschild ganz oben.
        Alles in einem Schritt, damit nichts kurz falsch herum zu sehen ist."""
        ready = getattr(self, "extras_ready", False)
        eating = ready and self.activity == "eat" and self.at_target
        up = []  # von unten nach oben
        if self.bed_visible:
            up.append(self.bed_back_hwnd)
            if ready and not eating:
                up.append(self.bowl["hwnd"])
        if ready and self.toy["shown"] and not self.toy_carried:
            up.append(self.toy["hwnd"])
        front = self.bed_front_hwnd if self.bed_visible else None
        if self.mode == "home" and self.arrived and not self.moving_bed:
            up += [self.hwnd, front]
        else:
            up += [front, self.hwnd]
        if eating and self.bed_visible:
            up.append(self.bowl["hwnd"])
        if ready and self.toy_carried:
            up.append(self.toy["hwnd"])  # im Maul: vor der Katze
        if ready and self.tag_text:
            up.append(self.tag_hwnd)
        set_window_order(up[::-1])

    def open_menu(self, e):
        self.fancy_menu.open(e.x_root, e.y_root)

    def open_bed_menu(self, e):
        if self.moving_bed:
            self.drop_bed()
            return
        self.fancy_menu.open(e.x_root, e.y_root)  # immer erst die Startseite

    # Bett verschieben: Bett klebt an der Maus, Linksklick stellt es ab
    def start_move_bed(self):
        self.moving_bed = True
        self.show_bed(True)
        self.move_bed_step()

    def move_bed_step(self):
        if not self.moving_bed:
            return
        px, py = self.root.winfo_pointerxy()
        # Maus auf die Kissen-Mitte (Bett-Zeile 9) legen
        hx, hy = px, py - (self.base // 2 - 9 * self.bs)
        self.settings["bed"] = [int(hx), int(hy)]
        x, y = self.bed_topleft(hx, hy)
        for h in (self.bed_back_hwnd, self.bed_front_hwnd):
            SetWindowPos(h, -1, x, y, 0, 0, 0x0015)
        self.place_bowl()
        self.show_toy()
        self.root.after(15, self.move_bed_step)

    def bed_click(self, e):
        if self.moving_bed:
            self.drop_bed()

    def drop_bed(self):
        self.moving_bed = False
        save_settings(self.settings)
        self.arrived = False
        if self.mode == "home":
            self.show_bed(True)  # Katze laeuft von selbst zum neuen Platz
        else:
            self.root.after(1500, self.hide_bed_if_unused)

    def bed_wanted(self):
        """Soll das Bett gerade zu sehen sein?"""
        return (self.mode == "home" or self.moving_bed or bool(self.settings.get("bed_always"))
                or self.activity in ("eat", "play"))  # fmt: skip

    def set_bed_always(self, on):
        self.settings["bed_always"] = on
        save_settings(self.settings)
        self.show_bed(self.bed_wanted() and not self.hidden)

    def hide_bed_if_unused(self):
        if self.fancy_menu.is_open():
            self.root.after(1500, self.hide_bed_if_unused)  # Menue noch offen: Vorschau lassen
            return
        if not self.bed_wanted():
            self.show_bed(False)

    def reset_bed(self):
        # oben rechts auf dem Monitor, auf dem man gerade klickt
        self.settings["bed"] = list(self.default_home())
        save_settings(self.settings)
        self.arrived = False
        self.show_bed(True)
        if self.mode != "home":
            self.root.after(1500, self.hide_bed_if_unused)

    def go_home(self):
        self.mode = "home"
        self.arrived = False
        self.reset_idle()
        self.show_bed(True)

    def go_follow(self):
        self.mode = "follow"
        self.arrived = False
        if not self.bed_wanted():
            self.show_bed(False)
        self.reset_idle()
        self.idle_time = 8  # kurz aufwachen und gucken, dann loslaufen
        self.stack_windows()

    def sleep_at_home(self):
        f = self.idle_anim_frame
        if f < 8:
            self.set_sprite("tired", 0)
        else:
            self.set_sprite("sleeping", f // 4)
        self.idle_anim_frame += 1

    # =====================================================================
    # Extras: Namensschild, Gummihammer, Spielmaus, Futternapf
    # =====================================================================
    def display_name(self):
        """Name ohne Geheim-Codes wie #hammer."""
        name = re.sub(r"(?i)#hammer", "", self.settings.get("name", DEFAULT_NAME))
        return " ".join(name.split()) or DEFAULT_NAME

    def hammer_code(self):
        return "#hammer" in self.settings.get("name", "").lower()

    def hammer_on(self):
        return self.hammer_code() and self.settings.get("hammer", True)

    def toggle_hammer(self):
        self.settings["hammer"] = not self.settings.get("hammer", True)
        save_settings(self.settings)

    def new_overlay(self, click_through=False, img=None):
        win = tk.Toplevel(self.root)
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.attributes("-transparentcolor", KEY)
        win.config(bg=KEY)
        lab = tk.Label(win, bg=KEY, bd=0, highlightthickness=0)
        if img is not None:
            lab.config(image=img)
        lab.pack()
        win.geometry("+-32000+-32000")
        win.update()
        hwnd = int(win.wm_frame(), 16)
        if click_through:
            make_click_through(hwnd)
        return {"win": win, "lab": lab, "hwnd": hwnd, "shown": True}

    def ov_show(self, ov, x, y, show=True):
        if show:
            if not ov["shown"]:
                ov["win"].deiconify()
                ov["shown"] = True
            # Napf und Spielmaus: Reihenfolge macht stack_windows
            keep = ov is getattr(self, "bowl", None) or ov is getattr(self, "toy", None)
            SetWindowPos(ov["hwnd"], -1, int(x), int(y), 0, 0, 0x0015 if keep else 0x0011)
        elif ov["shown"]:
            ov["win"].withdraw()
            ov["shown"] = False

    def make_extras(self):
        self.u = self.root.winfo_fpixels("1i") / 96
        now = time.monotonic()
        self.at_target = False
        self.act_start = 0.0
        self.next_feed = now + FEED_EVERY
        self.flat_img = None
        self.tag_text = None
        self.tag_flash = ("", 0.0)
        self.hover_since = None
        self.lb_was = False
        self.swing_until = 0.0
        self.play_phase = ""
        self.play_until = 0.0
        # Namensschild / Sprechblase: eigenes Fenster mit runden Ecken, klickt durch
        tw = tk.Toplevel(self.root)
        tw.overrideredirect(True)
        tw.attributes("-topmost", True)
        tw.attributes("-alpha", 0.96)
        self.tag_canvas = tk.Canvas(tw, width=10, height=10, highlightthickness=0, bd=0, bg=UI["accent2"])
        self.tag_canvas.pack()
        tw.geometry("10x10+-32000+-32000")
        tw.update()
        self.tag_hwnd = int(tw.wm_frame(), 16)
        make_click_through(self.tag_hwnd)
        try:  # Windows 11: runde Ecken
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                ctypes.c_void_p(self.tag_hwnd), 33, ctypes.byref(ctypes.c_int(2)), 4
            )
        except Exception:
            pass
        tw.withdraw()
        self.tag_win = tw
        self.tag_size = (0, 0)
        # Gummihammer (klickt durch, damit der Klick bei der Katze ankommt)
        hp = 1.5 * self.scale
        self.hammer_imgs = {k: draw_hammer(hp, a) for k, a in (("up", -25), ("hit", -85))}
        self.hammer_hot = hammer_head(hp, -85)
        self.hammer = self.new_overlay(True, self.hammer_imgs["up"])
        self.ov_show(self.hammer, 0, 0, False)
        self.hammer_pose = "up"
        # Sternchen nach dem Bonk
        self.star_img = art_image(STAR_ART, STAR_COLORS, self.scale)
        self.stars = [self.new_overlay(True, self.star_img) for _ in range(3)]
        for s in self.stars:
            self.ov_show(s, 0, 0, False)
        # Futternapf (neben dem Bett)
        self.bowl = self.new_overlay(False)
        self.paint_bowl()
        self.bowl["lab"].bind("<Button-1>", lambda e: self.fill_bowl())
        self.bowl["lab"].bind("<Button-3>", self.open_bed_menu)
        self.ov_show(self.bowl, 0, 0, False)
        # Spielmaus: hat ihren Platz auf der anderen Seite vom Bett
        self.toy = self.new_overlay(False)
        self.toy_carried = False
        self.toy_v = (0.0, 0.0)
        self.toy_flip = False
        self.face = -1  # -1 = Katze schaut nach links, 1 = nach rechts
        self.play_side = 1
        self.play_returning = False
        self.paint_toy()
        self.toy_x, self.toy_y = self.toy_home()
        self.toy["lab"].bind("<Button-1>", lambda e: self.activity != "play" and self.play_now())
        self.toy["lab"].bind("<Button-3>", self.open_bed_menu)
        self.ov_show(self.toy, 0, 0, False)
        self.label.bind("<Button-1>", self.cat_click)
        self.extras_ready = True

    def hide_extras(self):
        for ov in (self.toy, self.bowl, self.hammer, *self.stars):
            self.ov_show(ov, 0, 0, False)
        self.set_tag(None)

    # --- Namensschild -----------------------------------------------------------
    def set_tag(self, text):
        if text == self.tag_text:
            return
        self.tag_text = text
        if not text:
            self.tag_win.withdraw()
            return
        u, c = self.u, self.tag_canvas
        f = tkfont.Font(family=self.fancy_menu.font, size=10, weight="bold")
        w, h = int(f.measure(text) + 24 * u), int(24 * u)
        c.delete("all")
        c.config(width=w, height=h)
        for i in range(0, w, 2):  # Verlauf wie der Hauptknopf im Menue
            c.create_line(i, 0, i, h, fill=mix(UI["accent1"], UI["accent2"], i / max(1, w)), width=2)
        c.create_text(w / 2 + 1, h / 2 + 1, text=text, fill="#a0405a", font=f)
        c.create_text(w / 2, h / 2, text=text, fill="#ffffff", font=f)
        self.tag_font = f
        self.tag_size = (w, h)
        self.tag_win.deiconify()
        self.place_tag()

    def place_tag(self):
        if not self.tag_text:
            return
        w, h = self.tag_size
        top = self.y if self.flat_until else self.y - self.size / 2 + 2 * self.scale
        x, y = int(self.x - w / 2), int(top - h - 2 * self.u)
        left, t, right, bottom = self.bounds()
        x = min(max(left, x), right - w)
        y = max(t, y)
        SetWindowPos(self.tag_hwnd, -1, x, y, w, h, 0x0014)

    def update_tag(self, now, over):
        if self.hidden or self.moving_bed:
            self.set_tag(None)
            return
        if over and self.hover_since is None:
            self.hover_since = now
        elif not over:
            self.hover_since = None
        text = None
        if self.activity == "eat" and self.at_target and self.settings.get("food", FOOD_MAX) <= 0:
            text = "Miau? Napf ist leer!" if (now // 4) % 2 == 0 else "Miau! Hunger!"
        elif now < self.tag_flash[1]:
            text = self.tag_flash[0]
        elif self.hover_since is not None and now - self.hover_since > 0.25:
            text = self.display_name()
        self.set_tag(text)
        self.place_tag()

    # --- Gummihammer ------------------------------------------------------------
    def update_hammer(self, now, px, py):
        down = bool(ctypes.windll.user32.GetAsyncKeyState(0x01) & 0x8000)
        clicked = down and not self.lb_was
        self.lb_was = down
        near = math.hypot(px - self.x, py - self.y) < self.size / 2 + 60 * self.scale
        show = (self.hammer_on() and near and not self.hidden and not self.moving_bed
                and not self.fancy_menu.is_open())  # fmt: skip
        if not show:
            self.ov_show(self.hammer, 0, 0, False)
            return
        if clicked:
            self.swing_until = now + 0.15  # Schlag-Animation (auch daneben)
        pose = "hit" if now < self.swing_until else "up"
        if pose != self.hammer_pose:
            self.hammer_pose = pose
            self.hammer["lab"].config(image=self.hammer_imgs[pose])
        hx, hy = self.hammer_hot
        self.ov_show(self.hammer, px - hx, py - hy)
        self.raise_hwnd(self.hammer["hwnd"])

    def cat_click(self, e):
        if self.hammer_on():
            self.swing_until = time.monotonic() + 0.15
            self.bonk()

    def bonk(self):
        now = time.monotonic()
        if not self.flat_until and self.current is not None:
            # Katze plattdruecken: halb so hoch, etwas breiter, unten bleiben
            s = self.size
            tmp = tk.PhotoImage(width=s * 5, height=s)
            tmp.tk.call(tmp, "copy", self.current, "-zoom", 5, 1)
            sq = tk.PhotoImage(width=(s * 5 + 3) // 4, height=s // 2)
            sq.tk.call(sq, "copy", tmp, "-subsample", 4, 2)
            flat = tk.PhotoImage(width=s, height=s)
            off = (sq.width() - s) // 2
            flat.tk.call(flat, "copy", sq, "-from", off, 0, off + s, s // 2, "-to", 0, s - s // 2)
            self.flat_img = flat
            self.label.config(image=flat)
            self.current = flat
        self.flat_until = now + FLAT_TIME
        self.moving = False
        self.walking_low = False
        self.tag_flash = ("Bonk!", now + 0.9)

    def update_stars(self, now):
        if not self.flat_until or self.hidden:
            for s in self.stars:
                self.ov_show(s, 0, 0, False)
            return
        cy = self.y + self.size * 0.2
        sw = self.star_img.width() / 2
        for i, s in enumerate(self.stars):
            a = now * 5 + i * 2.094
            x = self.x + math.cos(a) * self.size * 0.4 - sw
            y = cy + math.sin(a) * self.size * 0.12 - sw
            self.ov_show(s, x, y)
            self.raise_hwnd(s["hwnd"])

    # --- Spielmaus --------------------------------------------------------------
    def paint_toy(self):
        self.toy_imgs = {f: draw_toy(self.bs * 1.25, f) for f in (False, True)}
        self.toy_w, self.toy_h = self.toy_imgs[False].width(), self.toy_imgs[False].height()
        self.toy_shown_img = None

    def toy_home(self):
        """Platz der Spielmaus: auf der anderen Seite vom Bett als der Napf."""
        x, y = self.bed_topleft(*self.home_pos())
        bx, _ = self.bowl_topleft()
        gap = round(3 * self.bs)
        right = self.bounds()[2]
        if bx < x:  # Napf links -> Maus rechts vom Bett
            tx = x + self.bw + gap + self.toy_w / 2
            if tx + self.toy_w / 2 > right:  # kein Platz: links neben den Napf
                tx = bx - gap - self.toy_w / 2
        else:
            tx = bx + self.bowl_w + gap + self.toy_w / 2
        return tx, y + self.bh - self.toy_h / 2 - round(1 * self.bs)

    def show_toy(self):
        playing = self.activity == "play"
        on = not self.hidden and (self.bed_visible or playing)  # liegt immer am Bett
        if not playing:  # liegt an ihrem Platz
            self.toy_x, self.toy_y = self.toy_home()
            self.toy_flip = False
        img = self.toy_imgs[self.toy_flip]
        if img is not self.toy_shown_img:
            self.toy_shown_img = img
            self.toy["lab"].config(image=img)
        self.ov_show(self.toy, self.toy_x - self.toy_w / 2, self.toy_y - self.toy_h / 2, on)

    def play_now(self):
        """Knopf "Spielen" oder Klick auf die Maus: sie holt die Maus und spielt."""
        if self.mode == "home":
            self.go_follow()
        self.start_activity("play")
        self.play_ptr = None  # selbst gestartet: nicht abbrechen, wenn du die Maus bewegst

    def move_toy(self, dt):
        """Spielmaus bewegen: im Maul mittragen oder nach dem Hieb rutschen lassen."""
        if self.activity != "play" or self.hidden:
            return
        if self.toy_carried:
            self.toy_x = self.x + self.face * self.size * 0.3
            self.toy_y = self.y + self.size * 0.12
            self.toy_flip = self.face > 0
        else:
            vx, vy = self.toy_v
            if not (vx or vy):
                return
            self.toy_x += vx * dt / 1000
            self.toy_y += vy * dt / 1000
            left, top, right, bottom = self.bounds()
            hw, hh = self.toy_w / 2, self.toy_h / 2
            if not left + hw <= self.toy_x <= right - hw:  # an der Bildschirmkante abprallen
                vx = -vx
                self.toy_x = min(max(left + hw, self.toy_x), right - hw)
            if not top + hh <= self.toy_y <= bottom - hh:
                vy = -vy
                self.toy_y = min(max(top + hh, self.toy_y), bottom - hh)
            k = math.exp(-TOY_FRICTION * dt / 1000)
            vx, vy = vx * k, vy * k
            if math.hypot(vx, vy) < 15 * self.scale:
                vx = vy = 0.0
            self.toy_v = (vx, vy)
            self.toy_flip = vx > 0
        self.show_toy()

    def play_spot(self):
        """Hierhin traegt sie die Maus zum Spielen: vom Bett aus Richtung Bildschirmmitte."""
        hx, hy = self.toy_home()
        wa = work_area(hx, hy) or self.bounds()
        cx, cy = (wa[0] + wa[2]) / 2, (wa[1] + wa[3]) / 2
        d = math.hypot(cx - hx, cy - hy) or 1
        out = min(PLAY_OUT * self.scale, d * 0.6)
        return hx + (cx - hx) / d * out, hy + (cy - hy) / d * out

    def play_set(self, phase, now):
        self.play_phase = phase
        self.play_t = now
        if phase in ("fetch", "return_fetch"):
            self.play_side = 1 if self.toy_x >= self.x else -1  # von dieser Seite rangehen
        elif phase == "chase":
            # um die Maus herumlaufen, damit sie sie zurueck Richtung Spielplatz haut
            sx = self.play_spot()[0]
            if abs(sx - self.toy_x) > 30 * self.scale:
                self.play_side = 1 if sx >= self.toy_x else -1
            else:
                self.play_side = random.choice((-1, 1))

    def play_return(self, now):
        """Aufraeumen: Maus zurueck an ihren Platz bringen."""
        if self.play_returning:
            return
        self.play_returning = True
        self.play_set("return_carry" if self.toy_carried else "return_fetch", now)

    def pick_toy(self):
        self.toy_carried = True
        self.toy_v = (0.0, 0.0)
        self.face = self.play_side

    def play_step(self, now, dist):
        """Ein Schritt beim Spielen. True = Katze bleibt stehen, False = laufen."""
        ph = self.play_phase
        reach = max(self.speed, 4 * self.scale)
        if ph in ("fetch", "return_fetch", "chase", "carry", "return_carry"):
            sliding = self.toy_v != (0.0, 0.0)
            if dist > reach or (ph == "chase" and sliding):
                return False  # hinlaufen
            if ph == "fetch":  # Maus am Platz aufheben
                self.pick_toy()
                self.play_set("carry", now)
            elif ph == "return_fetch":
                self.pick_toy()
                self.play_set("return_carry", now)
            elif ph == "chase":  # eingeholt
                self.play_bats += 1
                if self.play_bats >= self.play_max:
                    self.play_return(now)
                    self.pick_toy()
                    self.play_set("return_carry", now)
                else:
                    self.play_set("stalk", now)
            elif ph == "carry":  # abgelegt, jetzt geht's los
                self.toy_carried = False
                self.toy_y += self.size * 0.2  # auf den Boden fallen lassen
                self.show_toy()
                self.play_set("stalk", now)
            else:  # zurueck am Platz
                self.toy_carried = False
                self.end_activity()
                self.set_sprite("idle", 0)
                return True
            self.set_sprite("idle", 0)
            return True
        t = now - self.play_t
        side = 1 if self.toy_x >= self.x else -1
        if ph == "stalk":  # ducken, Maus fixieren
            self.set_sprite("alert", 0)
            if t > self.play_wait:
                self.play_wait = random.uniform(0.4, 1.0)
                self.play_set("bat", now)
        elif ph == "bat":  # Pfoten-Hieb
            self.set_sprite("scratchWallE" if side > 0 else "scratchWallW", self.frame_count)
            if t > 0.3:
                sx, sy = self.play_spot()
                a = math.atan2(sy - self.toy_y, abs(sx - self.toy_x) + 40 * self.scale) * 0.6
                a = min(0.9, max(-0.9, a + random.uniform(-0.5, 0.5)))
                v = TOY_KICK * self.scale * random.uniform(0.8, 1.25)
                self.toy_v = (side * math.cos(a) * v, math.sin(a) * v)
                self.play_set("slide", now)
        elif ph == "slide":  # hinterherschauen, dann losrennen
            self.set_sprite("alert", 0)
            if t > 0.35:
                self.play_set("chase", now)
        return True

    # --- Futternapf -------------------------------------------------------------
    def paint_bowl(self):
        food = int(self.settings.get("food", FOOD_MAX))
        img = draw_bowl(self.bs * 1.6, food, theme_for(self.settings.get("color", "Lila")))
        self.bowl_img = img
        self.bowl["lab"].config(image=img)
        self.bowl_w, self.bowl_h = img.width(), img.height()

    def bowl_topleft(self):
        x, y = self.bed_topleft(*self.home_pos())
        bx = x - self.bowl_w - round(2 * self.bs)
        if bx < self.bounds()[0]:  # Bett ganz links: Napf auf die rechte Seite
            bx = x + self.bw + round(2 * self.bs)
        return bx, y + self.bh - self.bowl_h - round(1 * self.bs)

    def bowl_spot(self):
        """Hier steht die Katze beim Fressen (hinter dem Napf)."""
        bx, by = self.bowl_topleft()
        return bx + self.bowl_w / 2, by + self.bowl_h * 0.55 - self.size / 2

    def place_bowl(self):
        bx, by = self.bowl_topleft()
        self.ov_show(self.bowl, bx, by, self.bed_visible and not self.hidden)

    def fill_bowl(self):
        if self.moving_bed:
            self.drop_bed()
            return
        self.settings["food"] = FOOD_MAX
        save_settings(self.settings)
        self.paint_bowl()
        if self.activity == "eat" and self.at_target:
            self.tag_flash = ("Futter! Danke!", time.monotonic() + 1.5)
            self.act_start = time.monotonic()  # jetzt richtig fressen
        if not self.bed_visible:  # kurz zeigen, dass der Napf voll ist
            self.show_bed(True)
            self.root.after(2500, self.hide_bed_if_unused)

    # --- Aktivitaeten (Fressen, Spielen) ----------------------------------------
    def start_activity(self, kind):
        self.activity = kind
        self.at_target = False
        self.act_start = time.monotonic()
        self.reset_idle()
        self.idle_time = 0
        if kind == "eat":
            self.show_bed(True)
        else:
            now = time.monotonic()
            self.show_bed(True)  # die Maus liegt am Bett
            self.toy_x, self.toy_y = self.toy_home()
            self.toy_carried = False
            self.toy_v = (0.0, 0.0)
            self.play_returning = False
            self.play_bats = 0
            self.play_max = random.randint(*TOY_BATS)
            self.play_wait = 0.6
            self.play_until = now + PLAY_TIME
            self.play_ptr = self.root.winfo_pointerxy()
            self.play_set("fetch", now)

    def end_activity(self):
        kind = self.activity
        self.activity = None
        self.at_target = False
        self.play_phase = ""
        self.idle_time = 0
        self.reset_idle()
        if kind == "eat":
            self.root.after(1500, self.hide_bed_if_unused)
            self.stack_windows()
        elif kind == "play":
            self.toy_carried = False
            self.toy_v = (0.0, 0.0)
            self.show_toy()  # liegt wieder an ihrem Platz
            self.root.after(1500, self.hide_bed_if_unused)

    def target(self):
        if self.activity == "eat":
            return self.bowl_spot()
        if self.activity == "play":
            ph, s, sz = self.play_phase, self.play_side, self.size
            if ph in ("fetch", "return_fetch"):
                return self.toy_x - s * sz * 0.35, self.toy_y - sz * 0.3
            if ph == "chase":
                return self.toy_x - s * sz * 0.5, self.toy_y - sz * 0.3
            if ph == "carry":
                return self.play_spot()
            if ph == "return_carry":
                hx, hy = self.toy_home()
                return hx - self.face * sz * 0.3, hy - sz * 0.12
            return self.x, self.y  # steht beim Spielen
        if self.mode == "home":
            return self.home_target()
        return self.root.winfo_pointerxy()

    def check_activities(self, now):
        if self.moving_bed:
            self.next_feed = max(self.next_feed, now + 60)
            if self.activity:
                self.end_activity()
            return
        if self.mode == "home":
            # Im Koerbchen: ab und zu aufstehen, zum Napf, fressen, zurueck ins Bett
            if self.activity == "eat":
                return  # frisst gerade, danach laeuft sie von selbst zurueck
            if self.activity:
                self.end_activity()
            if not self.arrived:
                self.next_feed = max(self.next_feed, now + FEED_EVERY)  # erst mal schlafen
            elif now >= self.next_feed:
                self.next_feed = now + FEED_EVERY
                if int(self.settings.get("food", FOOD_MAX)) > 0:  # leerer Napf: weiterschlafen
                    self.arrived = False
                    self.start_activity("eat")
            return
        if self.activity is None and now >= self.next_feed:
            self.next_feed = now + FEED_EVERY
            self.start_activity("eat")
        elif (self.activity is None and self.idle_time > PLAY_IDLE
              and random.randint(1, PLAY_CHANCE) == 1):  # fmt: skip
            self.start_activity("play")  # langweilig: mit der Maus spielen
        if self.activity == "play":
            px, py = self.root.winfo_pointerxy()
            moved = self.play_ptr is not None and math.hypot(px - self.play_ptr[0], py - self.play_ptr[1]) > 200 * self.scale
            if now > self.play_until + 20:  # klemmt irgendwo: Maus einfach zurueck
                self.end_activity()
            elif now > self.play_until or moved:  # Zeit um oder du rufst sie: erst aufraeumen
                self.play_return(now)

    def at_bowl(self, now, mx, my):
        if not self.at_target:
            self.at_target = True
            self.act_start = now
            self.x, self.y = mx, my
            self.place()
            self.stack_windows()  # Napf vor die Katze
        food = int(self.settings.get("food", FOOD_MAX))
        if food > 0:
            # mampfen: Kopf runter, Kopf hoch
            self.set_sprite("tired" if (self.frame_count // 3) % 2 else "idle", 0)
            if now - self.act_start > EAT_TIME:
                self.settings["food"] = food - 1
                save_settings(self.settings)
                self.paint_bowl()
                self.spawn_heart()
                self.end_activity()
        else:
            self.set_sprite("alert" if (self.frame_count // 6) % 2 else "idle", 0)
            if now - self.act_start > SAD_TIME:
                self.next_feed = now + FEED_RETRY
                self.end_activity()

    # =====================================================================

    # --- Hilfen ------------------------------------------------------------
    def bounds(self):
        vs = virtual_screen()
        if vs is None:
            vs = (0, 0, self.root.winfo_screenwidth(), self.root.winfo_screenheight())
        return vs

    def place(self, resize=False):
        # Direkt ueber Windows verschieben (Tk's geometry() bewegt rahmenlose
        # Fenster bei hoher Bildschirm-Skalierung nicht zuverlaessig).
        half = self.size // 2
        x, y = int(self.x) - half, int(self.y) - half
        if self.hwnd is None:
            self.root.geometry(f"{self.size}x{self.size}+{x}+{y}")
            self.root.update()  # erst danach gibt es das echte Windows-Fenster
            self.hwnd = int(self.root.wm_frame(), 16)
        # Nur verschieben, Reihenfolge nicht anfassen (SWP_NOZORDER 0x0004):
        # die setzt stack_windows, sonst rutscht die Katze kurz vor den Bett-Rand
        if resize:
            SetWindowPos(self.hwnd, -1, x, y, self.size, self.size, 0x0014)
        else:
            SetWindowPos(self.hwnd, -1, x, y, 0, 0, 0x0015)

    def set_sprite(self, name, frame):
        self.cur_sprite = (name, frame)
        if len(name) <= 2:  # Lauf-Richtung, z. B. "E", "NW"
            self.face = 1 if "E" in name else -1 if "W" in name else self.face
        imgs = self.frames[name]
        img = imgs[frame % len(imgs)]
        if img is not self.current:
            self.label.config(image=img)
            self.current = img

    def reset_idle(self):
        self.idle_anim = None
        self.idle_anim_frame = 0

    # --- Verhalten (wie oneko.js) -------------------------------------------
    # --- Streicheln -------------------------------------------------------------
    def make_hearts(self):
        self.pet_until = 0.0
        self.pet_flips = []
        self.pet_dir = 0
        self.pet_last_x = None
        self.last_heart = 0.0
        img, self.heart_w, self.heart_h = draw_heart(2 * self.scale)
        self.heart_img = img
        self.hearts = []
        for _ in range(8):
            win = tk.Toplevel(self.root)
            win.overrideredirect(True)
            win.attributes("-topmost", True)
            win.attributes("-transparentcolor", KEY)
            win.config(bg=KEY)
            tk.Label(win, image=img, bg=KEY, bd=0, highlightthickness=0).pack()
            win.geometry(f"{self.heart_w}x{self.heart_h}+-32000+-32000")
            win.update()
            hwnd = int(win.wm_frame(), 16)
            make_click_through(hwnd)
            self.hearts.append({"win": win, "hwnd": hwnd, "age": -1, "x": 0.0, "y": 0.0, "phase": 0.0})
        self.root.after(30, self.pet_loop)

    def can_pet(self):
        if self.hidden or self.moving_bed or self.hwnd is None:
            return False
        if self.mode == "home":
            return self.arrived  # schlaeft im Korb
        mx, my = self.root.winfo_pointerxy()
        return math.hypot(self.x - mx, self.y - my) < 48 * self.scale  # sitzt still

    def pet_loop(self):
        now = time.monotonic()
        px, py = self.root.winfo_pointerxy()
        half = self.size // 2 + 4 * self.scale
        over = abs(px - self.x) <= half and abs(py - self.y) <= half
        if over and self.can_pet():
            if self.pet_last_x is not None:
                dx = px - self.pet_last_x
                if abs(dx) >= 2 * self.scale:
                    d = 1 if dx > 0 else -1
                    if self.pet_dir and d != self.pet_dir:
                        self.pet_flips.append(now)
                    self.pet_dir = d
            self.pet_last_x = px
            self.pet_flips = [t for t in self.pet_flips if now - t <= PET_WINDOW]
            if len(self.pet_flips) >= PET_WIPES:
                self.pet_until = now + 0.8
                if now - self.last_heart > HEART_COOLDOWN:
                    self.last_heart = now
                    self.spawn_heart()
        else:
            self.pet_last_x = None
            self.pet_dir = 0
            self.pet_flips = []
        if getattr(self, "extras_ready", False):
            self.update_tag(now, over)
            self.update_hammer(now, px, py)
            self.update_stars(now)
        self.animate_hearts()
        self.root.after(30, self.pet_loop)

    def spawn_heart(self):
        for h in self.hearts:
            if h["age"] < 0:
                h["age"] = 0
                h["x"] = self.x + random.uniform(-10, 10) * self.scale
                h["y"] = self.y - self.size // 2 + 2 * self.scale
                h["phase"] = random.uniform(0, 6.28)
                return

    def animate_hearts(self):
        for h in self.hearts:
            if h["age"] < 0:
                continue
            h["age"] += 1
            if h["age"] > 30:
                h["age"] = -1
                SetWindowPos(h["hwnd"], -1, -32000, -32000, 0, 0, 0x0011)
                continue
            h["y"] -= 1.3 * self.scale
            x = h["x"] + math.sin(h["phase"] + h["age"] * 0.35) * 3 * self.scale
            SetWindowPos(
                h["hwnd"], -1, int(x - self.heart_w / 2), int(h["y"] - self.heart_h / 2), 0, 0, 0x0011
            )

    def idle(self):
        if time.monotonic() < self.pet_until:
            # wird gestreichelt: Augen zu, zufrieden sitzen bleiben
            self.idle_time += 1
            self.reset_idle()
            self.set_sprite("tired", 0)
            return
        self.idle_time += 1
        if self.idle_time > 10 and random.randint(0, 199) == 0 and self.idle_anim is None:
            left, top, right, bottom = self.bounds()
            m = self.size
            choices = ["sleeping", "scratchSelf"]
            if self.x < left + m:
                choices.append("scratchWallW")
            if self.y < top + m:
                choices.append("scratchWallN")
            if self.x > right - m:
                choices.append("scratchWallE")
            if self.y > bottom - m:
                choices.append("scratchWallS")
            self.idle_anim = random.choice(choices)

        a = self.idle_anim
        f = self.idle_anim_frame
        if a == "sleeping":
            if f < 8:
                self.set_sprite("tired", 0)
            else:
                self.set_sprite("sleeping", f // 4)
                if f > 192:
                    self.reset_idle()
                    return
        elif a is not None:
            self.set_sprite(a, f)
            if f > 9:
                self.reset_idle()
                return
        else:
            self.set_sprite("idle", 0)
            return
        self.idle_anim_frame += 1

    def tick(self):
        hide = self.hwnd is not None and should_hide(self.hwnd)
        if hide != self.hidden:
            self.hidden = hide
            # SW_HIDE = 0, SW_SHOWNOACTIVATE = 4
            _user32.ShowWindow(self.hwnd, 0 if hide else 4)
            if self.bed_wanted():
                self.show_bed(not hide)
            if hide:
                self.hide_extras()
            else:
                self.show_toy()
        if hide:
            self.moving = False
            self.root.after(FRAME_MS * 3, self.tick)
            return

        self.frame_count += 1
        if self.frame_count % 3 == 0:
            # Taskleiste & Co. schieben sich beim Anklicken nach vorne:
            # Katze und Bett regelmaessig wieder obenauf legen
            self.stack_windows()
        now = time.monotonic()
        if self.flat_until:
            if now < self.flat_until:  # platt: nicht bewegen
                self.moving = False
                self.walking_low = False
                self.root.after(FRAME_MS, self.tick)
                return
            self.flat_until = 0.0  # wieder rund, kurz verdutzt gucken
            self.current = None
            self.set_sprite("alert", 0)
            self.idle_time = 6
        self.check_activities(now)
        mx, my = self.target()
        dx = self.x - mx
        dy = self.y - my
        dist = math.hypot(dx, dy)

        was_moving = self.moving or self.walking_low
        self.moving = False
        self.walking_low = False
        if self.activity == "eat" and dist <= max(self.speed, 2 * self.scale):
            self.at_bowl(now, mx, my)
        elif self.activity == "play" and self.play_step(now, dist):
            pass
        elif self.mode == "home" and dist <= self.speed:
            # angekommen: aufs Kissen setzen und schlafen, bis man sie weckt
            if not self.arrived:
                self.arrived = True
                self.x, self.y = mx, my
                self.place()
                self.stack_windows()  # Bett-Rand vor die Katze
                self.reset_idle()
            self.sleep_at_home()
        elif self.mode == "follow" and self.activity is None and (dist < self.speed or dist < 48 * self.scale):
            self.idle()
        else:
            self.reset_idle()
            self.arrived = False
            if self.idle_time > 1:
                self.set_sprite("alert", 0)
                self.idle_time = min(self.idle_time, 7) - 1
            elif self.settings.get("fps", "high") == "low":
                # Low FPS: wie das Original, 10 Spruenge pro Sekunde
                self.set_sprite(self.direction(dx, dy, dist), self.frame_count)
                if not was_moving:
                    self.boost = 1.0
                self.walking_low = True
                step = self.eased_speed(dist, FRAME_MS)
                self.x -= dx / dist * step
                self.y -= dy / dist * step
                left, top, right, bottom = self.bounds()
                half = self.size // 2
                self.x = min(max(left + half, self.x), right - half)
                self.y = min(max(top + half, self.y), bottom - half)
                self.place()
            else:
                self.set_sprite(self.direction(dx, dy, dist), int(self.walk_dist))
                if not was_moving:
                    self.boost = 1.0  # aus dem Stand: Anlauf nehmen
                self.moving = True  # das eigentliche Laufen macht move_loop (fluessig)

        status = (self.mode, self.arrived, self.activity, self.at_target)
        if status != getattr(self, "_status", None):
            self._status = status
            self.refresh_menu()  # z. B. "laeuft zum Koerbchen" -> "schlaeft im Koerbchen"
        self.root.after(FRAME_MS, self.tick)

    @staticmethod
    def direction(dx, dy, dist):
        d = ""
        if dy / dist > 0.5:
            d += "N"
        elif dy / dist < -0.5:
            d += "S"
        if dx / dist > 0.5:
            d += "W"
        elif dx / dist < -0.5:
            d += "E"
        return d or "E"

    def move_loop(self):
        """Laeuft ca. 60x pro Sekunde und schiebt die Katze in kleinen Schritten
        weiter. Gleiches Tempo wie vorher (speed pro FRAME_MS), nur fluessiger."""
        now = time.perf_counter()
        dt = min(50.0, (now - self.last_move) * 1000)
        self.last_move = now
        if self.moving and not self.hidden:
            mx, my = self.target()
            dx, dy = self.x - mx, self.y - my
            dist = math.hypot(dx, dy)
            if dist > 0.5:
                cur = self.eased_speed(dist, dt)
                step = min(dist, cur * dt / FRAME_MS)
                self.x -= dx / dist * step
                self.y -= dy / dist * step
                left, top, right, bottom = self.bounds()
                half = self.size // 2
                self.x = min(max(left + half, self.x), right - half)
                self.y = min(max(top + half, self.y), bottom - half)
                # Beine passend zum Weg (sonst rutscht sie), aber hoechstens
                # MAX_LEG_STEPS Bilder pro Sekunde: beim schnellen Rennen werden
                # die Schritte laenger statt hektischer
                stride = max(self.speed, cur * 10 / MAX_LEG_STEPS)
                self.walk_dist += step / stride
                self.set_sprite(self.direction(dx, dy, dist), int(self.walk_dist))
                self.place()
        if getattr(self, "extras_ready", False):
            self.move_toy(dt)
        self.root.after(MOVE_MS, self.move_loop)

    def run(self):
        self.root.mainloop()


CRASH_LOG = None


def log_error(what):
    """Aktuellen Fehler ins crash.log schreiben (geht auch aus Neben-Threads,
    fasst Tk nicht an). Ohne crash.log passiert nichts."""
    try:
        if CRASH_LOG is not None:
            CRASH_LOG.write(time.strftime("%H:%M:%S ") + what + ":\n" + traceback.format_exc())
            CRASH_LOG.flush()
    except Exception:
        pass


def start_crash_log(neko):
    """Stuerzt die Katze ab, steht in %APPDATA%/Oneko/crash.log, wo genau."""
    global CRASH_LOG
    try:
        path = os.path.join(os.path.dirname(SETTINGS_FILE), "crash.log")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if os.path.exists(path) and os.path.getsize(path) > 200_000:
            os.replace(path, path + ".alt")
        f = open(path, "a", encoding="utf-8")
        tkv = neko.root.tk.call("info", "patchlevel")
        f.write(f"\n--- Start {time.strftime('%Y-%m-%d %H:%M:%S')}  Oneko {VERSION}  "
                f"Python {sys.version.split()[0]}  Tk {tkv}\n")  # fmt: skip
        f.flush()
        faulthandler.enable(file=f, all_threads=True)  # schwere Abstuerze (Fatal Error)

        def report(exc, val, tb):  # normale Fehler in der Katze
            f.write(time.strftime("%H:%M:%S ") + "".join(traceback.format_exception(exc, val, tb)))
            f.flush()

        neko.root.report_callback_exception = report
        CRASH_LOG = f
    except Exception:
        pass


if __name__ == "__main__":
    cat = Neko()
    start_crash_log(cat)
    cat.run()
