"""Oneko fuer Windows: eine kleine Katze, die deiner Maus folgt.

Starten: Doppelklick auf diese Datei (oder die Desktop-Verknuepfung).
Beenden: Rechtsklick auf die Katze -> "Beenden".
Bild: oneko.gif aus github.com/adryd325/oneko.js (MIT-Lizenz).
Verhalten nachgebaut nach oneko.js; nur Python-Standardbibliothek.
"""

import ctypes
import json
import math
import os
import random
import time
import tkinter as tk

# --- Einstellungen ---------------------------------------------------------
SPEED = 10  # Pixel pro Schritt (vor Skalierung)
FRAME_MS = 100  # Zeit pro Bild in Millisekunden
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
HEART_COOLDOWN = 0.5  # Sekunden zwischen zwei Herzchen beim Streicheln
SETTINGS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "oneko_settings.json")

# Position der Bilder im Sprite-Bild (Spalte, Zeile), wie in oneko.js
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


def load_settings():
    try:
        with open(SETTINGS_FILE, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_settings(data):
    try:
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

    back = tk.PhotoImage(width=W * scale, height=H * scale)
    front = tk.PhotoImage(width=W * scale, height=H * scale)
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
            box = (x * scale, y * scale, (x + 1) * scale, (y + 1) * scale)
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


def make_click_through(hwnd):
    """Fenster ignoriert Mausklicks (fuer die Herzchen)."""
    gwl_exstyle = -20
    style = ctypes.windll.user32.GetWindowLongW(ctypes.c_void_p(hwnd), gwl_exstyle)
    style |= 0x00000020 | 0x00080000 | 0x08000000  # TRANSPARENT | LAYERED | NOACTIVATE
    ctypes.windll.user32.SetWindowLongW(ctypes.c_void_p(hwnd), gwl_exstyle, style)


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
        self.size = 32 * scale
        self.speed = SPEED * scale

        here = os.path.dirname(os.path.abspath(__file__))
        sheet = tk.PhotoImage(file=os.path.join(here, "oneko.gif"))
        self.frames = {}
        for name, cells in SPRITES.items():
            imgs = []
            for cx, cy in cells:
                img = tk.PhotoImage(width=self.size, height=self.size)
                x0, y0 = cx * 32, cy * 32
                img.tk.call(img, "copy", sheet, "-from", x0, y0, x0 + 32, y0 + 32, "-zoom", scale, scale)
                imgs.append(img)
            self.frames[name] = imgs
        self.sheet = sheet

        self.label = tk.Label(self.root, bg=KEY, bd=0, highlightthickness=0)
        self.label.pack()

        self.mode = "follow"  # "follow" = Maus folgen, "home" = zum Schlafplatz
        self.settings = load_settings()
        self.moving_bed = False
        self.arrived = False
        self.hidden = False

        self.menu = tk.Menu(self.root, tearoff=0)
        self.menu.add_command(label="🛏  Geh in dein Bett", command=self.go_home)
        self.menu.add_command(label="🐾  Komm mit", command=self.go_follow)
        self.menu.add_separator()
        self.menu.add_command(label="↔  Bett verschieben", command=self.start_move_bed)
        self.menu.add_separator()
        self.menu.add_command(label="Beenden", command=self.root.destroy)
        self.label.bind("<Button-3>", self.open_menu)

        self.make_bed()
        self.home_pos()  # beim 1. Start: Bett auf den Monitor legen, wo man gestartet hat
        self.make_hearts()

        self.x, self.y = self.root.winfo_pointerxy()
        self.x += 64 * scale
        self.frame_count = 0
        self.idle_time = 0
        self.idle_anim = None
        self.idle_anim_frame = 0
        self.current = None
        self.hwnd = None
        self.hidden = False
        self.arrived = False

        self.set_sprite("idle", 0)
        self.place()
        self.root.after(FRAME_MS, self.tick)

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
        return int(hx - self.bw // 2), int(hy + self.size // 2 - 18 * self.scale)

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
        self.bw, self.bh = BED_W * self.scale, BED_H * self.scale
        self.bed_back, self.bed_back_label = self.make_overlay()
        self.bed_front, self.bed_front_label = self.make_overlay()
        self.bed_back_hwnd = None
        self.bed_front_hwnd = None
        self.bed_visible = False
        self.paint_bed()

        m = tk.Menu(self.root, tearoff=0)
        m.add_command(label="↔  Bett verschieben", command=self.start_move_bed)
        colors = tk.Menu(m, tearoff=0)
        self.color_var = tk.StringVar(value=self.settings.get("color", "Lila"))
        for name in BED_THEMES:
            colors.add_radiobutton(label=name, variable=self.color_var, value=name, command=self.change_color)
        m.add_cascade(label="🎨  Farbe", menu=colors)
        m.add_command(label="⟲  Zurück nach oben rechts", command=self.reset_bed)
        m.add_separator()
        m.add_command(label="🛏  Katze: Geh in dein Bett", command=self.go_home)
        m.add_command(label="🐾  Katze: Komm mit", command=self.go_follow)
        m.add_separator()
        m.add_command(label="Beenden", command=self.root.destroy)
        self.bed_menu = m

    def paint_bed(self):
        theme = self.settings.get("color", "Lila")
        back, front = draw_bed(self.scale, BED_THEMES.get(theme, BED_THEMES["Lila"]))
        self.bed_imgs = (back, front)
        self.bed_back_label.config(image=back)
        self.bed_front_label.config(image=front)

    def change_color(self):
        self.settings["color"] = self.color_var.get()
        save_settings(self.settings)
        self.paint_bed()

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
            SetWindowPos(h, -1, x, y, 0, 0, 0x0011)
        self.stack_windows()

    def stack_windows(self):
        """Katze vor dem Bett; liegt sie drin, kommt der Bett-Rand vor die Katze."""
        if self.bed_visible:
            self.raise_hwnd(self.bed_back_hwnd)
        if self.mode == "home" and self.arrived and not self.moving_bed:
            self.raise_hwnd(self.hwnd)
            self.raise_hwnd(self.bed_front_hwnd)
        else:
            self.raise_hwnd(self.bed_front_hwnd)
            self.raise_hwnd(self.hwnd)

    def open_menu(self, e):
        if self.mode == "home" or self.moving_bed:
            # Katze ist im/auf dem Weg ins Bett: ein Menue fuer Katze + Bett
            self.open_bed_menu(e)
            return
        home = self.mode == "home"
        self.menu.entryconfig(0, state="disabled" if home else "normal")
        self.menu.entryconfig(1, state="normal" if home else "disabled")
        self.menu.tk_popup(e.x_root, e.y_root)

    def open_bed_menu(self, e):
        if self.moving_bed:
            self.drop_bed()
            return
        home = self.mode == "home"
        self.bed_menu.entryconfig(4, state="disabled" if home else "normal")
        self.bed_menu.entryconfig(5, state="normal" if home else "disabled")
        self.bed_menu.tk_popup(e.x_root, e.y_root)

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
        hx, hy = px, py - (self.size // 2 - 9 * self.scale)
        self.settings["bed"] = [int(hx), int(hy)]
        x, y = self.bed_topleft(hx, hy)
        for h in (self.bed_back_hwnd, self.bed_front_hwnd):
            SetWindowPos(h, -1, x, y, 0, 0, 0x0011)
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

    def hide_bed_if_unused(self):
        if self.mode != "home" and not self.moving_bed:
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
        if not self.moving_bed:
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

    # --- Hilfen ------------------------------------------------------------
    def bounds(self):
        vs = virtual_screen()
        if vs is None:
            vs = (0, 0, self.root.winfo_screenwidth(), self.root.winfo_screenheight())
        return vs

    def place(self):
        # Direkt ueber Windows verschieben (Tk's geometry() bewegt rahmenlose
        # Fenster bei hoher Bildschirm-Skalierung nicht zuverlaessig).
        half = self.size // 2
        x, y = int(self.x) - half, int(self.y) - half
        if self.hwnd is None:
            self.root.geometry(f"{self.size}x{self.size}+{x}+{y}")
            self.root.update()  # erst danach gibt es das echte Windows-Fenster
            self.hwnd = int(self.root.wm_frame(), 16)
        # HWND_TOPMOST = -1, SWP_NOSIZE | SWP_NOACTIVATE = 0x0001 | 0x0010
        SetWindowPos(self.hwnd, -1, x, y, 0, 0, 0x0011)

    def set_sprite(self, name, frame):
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
            if self.mode == "home" or self.moving_bed:
                self.show_bed(not hide)
        if hide:
            self.root.after(FRAME_MS * 3, self.tick)
            return

        self.frame_count += 1
        if self.frame_count % 3 == 0:
            # Taskleiste & Co. schieben sich beim Anklicken nach vorne:
            # Katze und Bett regelmaessig wieder obenauf legen
            self.stack_windows()
        if self.mode == "home":
            mx, my = self.home_pos()
        else:
            mx, my = self.root.winfo_pointerxy()
        dx = self.x - mx
        dy = self.y - my
        dist = math.hypot(dx, dy)

        if self.mode == "home" and dist <= self.speed:
            # angekommen: aufs Kissen setzen und schlafen, bis man sie weckt
            if not self.arrived:
                self.arrived = True
                self.x, self.y = mx, my
                self.place()
                self.stack_windows()  # Bett-Rand vor die Katze
                self.reset_idle()
            self.sleep_at_home()
        elif self.mode == "follow" and (dist < self.speed or dist < 48 * self.scale):
            self.idle()
        else:
            self.reset_idle()
            self.arrived = False
            if self.idle_time > 1:
                self.set_sprite("alert", 0)
                self.idle_time = min(self.idle_time, 7) - 1
            else:
                direction = ""
                if dy / dist > 0.5:
                    direction += "N"
                elif dy / dist < -0.5:
                    direction += "S"
                if dx / dist > 0.5:
                    direction += "W"
                elif dx / dist < -0.5:
                    direction += "E"
                self.set_sprite(direction, self.frame_count)

                self.x -= dx / dist * self.speed
                self.y -= dy / dist * self.speed
                left, top, right, bottom = self.bounds()
                half = self.size // 2
                self.x = min(max(left + half, self.x), right - half)
                self.y = min(max(top + half, self.y), bottom - half)
                self.place()

        self.root.after(FRAME_MS, self.tick)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    Neko().run()
