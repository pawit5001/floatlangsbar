"""
Floating Language Bar
=====================
Windows 11-style floating language-switcher cards.

  • Enter how many cards you want (1–10) and click Launch
  • Drag any card anywhere on screen
  • Click a card to cycle through your installed keyboard layouts
  • Press × to close a single card
  • Click "✕ Close All" in the launcher to remove every card
"""

import tkinter as tk
import ctypes
import ctypes.wintypes
import os
import sys


def _resource(rel: str) -> str:
    """Resolve path to a bundled resource (works both in .py and PyInstaller .exe)."""
    if hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, rel)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), rel)

# ── Windows API helpers ───────────────────────────────────────────────────────

_u32 = ctypes.windll.user32
_k32 = ctypes.windll.kernel32

WM_INPUTLANGCHANGEREQUEST = 0x0050


def _get_layouts() -> list:
    """Return all installed HKL handles."""
    n = _u32.GetKeyboardLayoutList(0, None)
    if n == 0:
        return []
    arr = (ctypes.wintypes.HKL * n)()
    _u32.GetKeyboardLayoutList(n, arr)
    return list(arr)


def _current_layout():
    """Return the HKL of the foreground window's active layout."""
    hwnd = _u32.GetForegroundWindow()
    tid  = _u32.GetWindowThreadProcessId(hwnd, None)
    return _u32.GetKeyboardLayout(tid)


def _abbr(hkl) -> str:
    """Return a short 2-3 char abbreviation for an HKL (e.g. 'EN', 'TH')."""
    if hkl is None:
        return "??"
    lid = int(hkl) & 0xFFFF
    buf = ctypes.create_unicode_buffer(9)
    # LOCALE_SISO639LANGNAME = 0x59
    _k32.GetLocaleInfoW(lid, 0x59, buf, 9)
    name = buf.value.upper()
    if 2 <= len(name) <= 3:
        return name
    # Hard-coded fallbacks
    NAMES = {
        0x0409: "EN", 0x0411: "JA", 0x0412: "KO",
        0x0804: "ZH", 0x0404: "ZH", 0x040C: "FR",
        0x0407: "DE", 0x040A: "ES", 0x0419: "RU",
        0x041E: "TH", 0x0416: "PT", 0x0410: "IT",
        0x0415: "PL", 0x0422: "UK", 0x0402: "BG",
        0x040E: "HU", 0x0413: "NL", 0x0406: "DA",
    }
    return NAMES.get(lid, f"{lid:04X}"[:3])


def _switch(hkl) -> None:
    """Ask the foreground window to switch to the given keyboard layout."""
    hwnd = _u32.GetForegroundWindow()
    _u32.PostMessageW(hwnd, WM_INPUTLANGCHANGEREQUEST, 0, int(hkl))


# ── Colour / font constants ───────────────────────────────────────────────────

BG    = "#111120"   # launcher background
CARD  = "#1b1b2f"   # card background
HOVER = "#252540"   # card hover / flash
AC    = "#7c6cf6"   # accent (purple)
FG    = "#e8e8f4"   # primary text
DIM   = "#60608a"   # dim text / dots
RED   = "#e53935"   # close-button hover
F     = "Segoe UI"  # font family


# ── Floating Language Card ────────────────────────────────────────────────────

class LangCard:
    """A small always-on-top draggable card that shows the current language."""

    W, H = 82, 50
    # Close button hit area (canvas coords)
    CX1, CY1, CX2, CY2 = 62, 2, 80, 18
    DRAG_THRESH = 5

    def __init__(self, master: tk.Misc, index: int, layouts: list, on_close):
        self.layouts  = layouts if layouts else [None]
        self.idx      = 0
        self.on_close = on_close
        self.alive    = True

        # Sync initial index to the system's current layout
        cur = _current_layout()
        for i, l in enumerate(self.layouts):
            if int(l) == int(cur):
                self.idx = i
                break

        # ── Window ──────────────────────────────────────────────────────────
        sw = master.winfo_screenwidth()
        sh = master.winfo_screenheight()
        x  = sw - 110 - index * (self.W + 8)
        y  = sh - 90

        self.win = tk.Toplevel(master)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.attributes("-alpha", 0.93)
        self.win.configure(bg=CARD)
        self.win.geometry(f"{self.W}x{self.H}+{x}+{y}")

        # ── Canvas ──────────────────────────────────────────────────────────
        self.cv = tk.Canvas(
            self.win, width=self.W, height=self.H,
            bg=CARD, highlightthickness=0, bd=0,
        )
        self.cv.pack()
        self._draw()

        # ── Bindings ────────────────────────────────────────────────────────
        self._sx = self._sy = 0
        self._wx = self._wy = 0
        self._dragging = False

        self.cv.bind("<ButtonPress-1>",   self._press)
        self.cv.bind("<B1-Motion>",       self._drag)
        self.cv.bind("<ButtonRelease-1>", self._release)
        self.cv.bind("<Motion>",          self._motion)
        self.cv.bind("<Leave>",           self._leave)

        # ── Poll for external language changes ───────────────────────────────
        self._poll()

    # ── Drawing ──────────────────────────────────────────────────────────────

    def _draw(self) -> None:
        """Populate the canvas elements once."""
        # Language abbreviation
        self.lbl = self.cv.create_text(
            30, 26,
            text=_abbr(self.layouts[self.idx]),
            fill=FG, font=(F, 15, "bold"),
        )
        # Drag-hint dots (3×2 grid)
        for row in range(3):
            for col in range(2):
                self.cv.create_oval(
                    52 + col * 6, 16 + row * 6,
                    54 + col * 6, 18 + row * 6,
                    fill=DIM, outline="",
                )
        # Close button
        self.cbg = self.cv.create_rectangle(
            self.CX1, self.CY1, self.CX2, self.CY2,
            fill=CARD, outline="",
        )
        self.ctx = self.cv.create_text(
            (self.CX1 + self.CX2) // 2,
            (self.CY1 + self.CY2) // 2,
            text="✕", fill=DIM, font=(F, 9, "bold"),
        )

    # ── Helpers ──────────────────────────────────────────────────────────────

    def _in_close(self, x: int, y: int) -> bool:
        return self.CX1 <= x <= self.CX2 and self.CY1 <= y <= self.CY2

    def _set_bg(self, colour: str) -> None:
        self.cv.configure(bg=colour)
        self.win.configure(bg=colour)

    # ── Event handlers ───────────────────────────────────────────────────────

    def _motion(self, e) -> None:
        if self._in_close(e.x, e.y):
            self.cv.itemconfig(self.cbg, fill=RED)
            self.cv.itemconfig(self.ctx, fill=FG)
            self.cv.configure(cursor="hand2")
        else:
            self.cv.itemconfig(self.cbg, fill=CARD)
            self.cv.itemconfig(self.ctx, fill=DIM)
            self.cv.configure(cursor="fleur")

    def _leave(self, _e) -> None:
        self.cv.itemconfig(self.cbg, fill=CARD)
        self.cv.itemconfig(self.ctx, fill=DIM)
        self._set_bg(CARD)

    def _press(self, e) -> None:
        self._sx, self._sy = e.x_root, e.y_root
        self._wx = self.win.winfo_x()
        self._wy = self.win.winfo_y()
        self._dragging = False

    def _drag(self, e) -> None:
        if (abs(e.x_root - self._sx) > self.DRAG_THRESH or
                abs(e.y_root - self._sy) > self.DRAG_THRESH):
            self._dragging = True
        if self._dragging:
            nx = self._wx + (e.x_root - self._sx)
            ny = self._wy + (e.y_root - self._sy)
            self.win.geometry(f"+{nx}+{ny}")

    def _release(self, e) -> None:
        if not self._dragging:
            if self._in_close(e.x, e.y):
                self._close()
            else:
                self._cycle()

    def _cycle(self) -> None:
        """Advance to the next layout and switch the system."""
        self.idx = (self.idx + 1) % len(self.layouts)
        hkl = self.layouts[self.idx]
        _switch(hkl)
        self.cv.itemconfig(self.lbl, text=_abbr(hkl))
        # Brief accent flash
        self._set_bg(AC)
        self.win.after(110, lambda: self._set_bg(CARD))

    def _poll(self) -> None:
        """Check every 600 ms if another app changed the layout."""
        if not self.alive:
            return
        try:
            cur = _current_layout()
            for i, l in enumerate(self.layouts):
                if int(l) == int(cur) and i != self.idx:
                    self.idx = i
                    self.cv.itemconfig(self.lbl, text=_abbr(l))
                    break
        except Exception:
            pass
        if self.alive:
            self.win.after(600, self._poll)

    def _close(self) -> None:
        self.alive = False
        self.on_close(self)
        self.win.destroy()

    def destroy(self) -> None:
        """External destroy (e.g. 'Close All' button)."""
        self.alive = False
        try:
            self.win.destroy()
        except Exception:
            pass


# ── Launcher window ───────────────────────────────────────────────────────────

def _apply_dark_titlebar(hwnd: int) -> None:
    """Ask Windows to paint the title bar dark (Windows 10 build 18985+)."""
    try:
        DWMWA_USE_IMMERSIVE_DARK_MODE = 20
        val = ctypes.c_int(1)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            hwnd, DWMWA_USE_IMMERSIVE_DARK_MODE,
            ctypes.byref(val), ctypes.sizeof(val),
        )
    except Exception:
        pass  # Older Windows — falls back to light title bar, still functional


class App:
    """Main launcher — native window (close & minimise always work)."""

    LW, LH = 350, 240

    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("Floating Lang Bar")
        self.root.configure(bg=BG)
        self.root.resizable(False, False)
        self.root.attributes("-topmost", True)

        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x  = (sw - self.LW) // 2
        y  = (sh - self.LH) // 2
        self.root.geometry(f"{self.LW}x{self.LH}+{x}+{y}")

        self.layouts = _get_layouts()
        self.cards: list[LangCard] = []

        # Set window icon
        try:
            ico = _resource("app_icon.ico")
            self.root.iconbitmap(ico)
        except Exception:
            pass

        self._build_ui()
        self.root.bind("<Return>", lambda _: self._launch())

        # Apply dark title bar after the window is rendered
        self.root.update()
        _apply_dark_titlebar(self.root.winfo_id())

    # ── UI construction ───────────────────────────────────────────────────────

    def _build_ui(self) -> None:
        # ── Body ────────────────────────────────────────────────────────────
        body = tk.Frame(self.root, bg=BG)
        body.pack(fill="both", expand=True, padx=20, pady=14)

        tk.Label(
            body, text="🌐  Floating Lang Bar",
            bg=BG, fg=FG, font=(F, 13, "bold"),
        ).pack(anchor="w")

        tk.Label(
            body, text="Windows 11-style language switcher",
            bg=BG, fg=DIM, font=(F, 9),
        ).pack(anchor="w")

        # Detected layouts row
        abbrs = "  ·  ".join(_abbr(l) for l in self.layouts) if self.layouts else "—"
        tk.Label(
            body, text=f"Installed layouts:  {abbrs}",
            bg=BG, fg=AC, font=(F, 9, "bold"),
        ).pack(anchor="w", pady=(6, 0))

        tk.Frame(body, bg=HOVER, height=1).pack(fill="x", pady=12)

        # Number-of-cards row
        row = tk.Frame(body, bg=BG)
        row.pack(anchor="w")

        tk.Label(row, text="Number of cards:", bg=BG, fg=FG,
                 font=(F, 10)).pack(side="left", padx=(0, 10))

        self.num_var = tk.IntVar(value=1)
        tk.Spinbox(
            row, from_=1, to=10,
            textvariable=self.num_var,
            width=4, justify="center",
            font=(F, 12, "bold"),
            bg=CARD, fg=FG,
            insertbackground=FG,
            buttonbackground=HOVER,
            relief="flat", bd=0,
        ).pack(side="left")

        # Buttons row
        btn_row = tk.Frame(body, bg=BG)
        btn_row.pack(pady=18, anchor="w")

        self._mk_btn(btn_row, "⚡  Launch", self._launch, AC,
                     "#6a58e8").pack(side="left", padx=(0, 10))

        self._mk_btn(btn_row, "✕  Close All", self._close_all, "#333355",
                     RED).pack(side="left")

    @staticmethod
    def _mk_btn(parent, text, cmd, bg, hbg) -> tk.Button:
        b = tk.Button(
            parent, text=text, command=cmd,
            font=(F, 10, "bold"),
            bg=bg, fg=FG,
            activebackground=hbg, activeforeground=FG,
            relief="flat", bd=0, cursor="hand2",
            padx=14, pady=7,
        )
        b.bind("<Enter>", lambda _: b.config(bg=hbg))
        b.bind("<Leave>", lambda _: b.config(bg=bg))
        return b

    # ── Card management ───────────────────────────────────────────────────────

    def _launch(self) -> None:
        """Destroy any existing cards and spawn N new ones."""
        self._close_all()
        n = max(1, min(10, self.num_var.get()))
        for i in range(n):
            card = LangCard(self.root, i, self.layouts, self._card_closed)
            self.cards.append(card)

    def _close_all(self) -> None:
        for card in list(self.cards):
            card.destroy()
        self.cards.clear()

    def _card_closed(self, card: LangCard) -> None:
        if card in self.cards:
            self.cards.remove(card)

    # ── Entry point ───────────────────────────────────────────────────────────

    def run(self) -> None:
        self.root.mainloop()


# ── Main ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    # Request per-monitor DPI awareness so the UI isn't blurry on HiDPI screens
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass

    App().run()
