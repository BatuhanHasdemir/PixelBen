"""Ekranda serbestçe uçan efektler: öpücük kalbi imlece uçar ve minik kalplere dağılır."""
import math
import tkinter as tk

from bubble import KEY
from winutil import force_topmost, make_tool_window

HEART = [".KK.KK.", "KRhKRRK", "KRRRRRK", ".KRRRK.", "..KRK..", "...K..."]
MINI = [".R.R.", "RRRRR", ".RRR.", "..R.."]
COLORS = {"K": "#2a1a17", "R": "#ff4d6d", "h": "#ffffff"}
FLY_FRAMES, BURST_FRAMES, FRAME_MS = 22, 12, 22


def _draw(cv, rows, x0, y0, u, colors):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in colors:
                x, y = x0 + i * u, y0 + j * u
                cv.create_rectangle(x, y, x + u, y + u, fill=colors[ch], width=0)


class FlyingHeart:
    def __init__(self, root, start, end, unit, on_arrive=None):
        self.root, self.start, self.end = root, start, end
        self.u = max(2, unit)
        self.on_arrive = on_arrive
        self.win = tk.Toplevel(root)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.attributes("-transparentcolor", KEY)
        self.win.config(bg=KEY)
        self.cv = tk.Canvas(self.win, bg=KEY, highlightthickness=0, bd=0)
        self.cv.pack()
        self.win.update_idletasks()
        make_tool_window(self.win)
        force_topmost(self.win)
        self.frame = 0
        self._fly()

    def _fly(self):
        f = self.frame / FLY_FRAMES
        (x0, y0), (x1, y1) = self.start, self.end
        lift = min(260.0, abs(x1 - x0) * 0.5 + 80)             # yay çizerek uçsun
        cx, cy = (x0 + x1) / 2, min(y0, y1) - lift
        x = (1 - f) ** 2 * x0 + 2 * (1 - f) * f * cx + f * f * x1
        y = (1 - f) ** 2 * y0 + 2 * (1 - f) * f * cy + f * f * y1
        u = max(2, round(self.u * (0.7 + 0.6 * f)))            # yaklaştıkça büyür
        w, h = 7 * u, 6 * u
        self.cv.delete("all")
        self.cv.config(width=w, height=h)
        _draw(self.cv, HEART, 0, 0, u, COLORS)
        self.win.geometry(f"{w}x{h}+{int(x - w / 2)}+{int(y - h / 2)}")
        self.frame += 1
        if self.frame <= FLY_FRAMES:
            self.root.after(FRAME_MS, self._fly)
        else:
            if self.on_arrive:
                self.on_arrive()
            self.frame = 0
            self._burst()

    def _burst(self):
        u = max(2, self.u // 2 + 1)
        size = int(self.u * 26)
        f = self.frame / BURST_FRAMES
        self.cv.delete("all")
        self.cv.config(width=size, height=size)
        c = size / 2
        for k in range(6):                                      # 6 minik kalp dışa saçılır
            a = k * math.pi / 3 + 0.3
            r = f * size * 0.4
            _draw(self.cv, MINI, c + r * math.cos(a) - 2.5 * u, c - r * math.sin(a) - 2 * u, u,
                  {"R": ("#ff4d6d", "#ff8fab", "#ffb3c1")[k % 3]})
        x1, y1 = self.end
        self.win.geometry(f"{size}x{size}+{int(x1 - c)}+{int(y1 - c)}")
        self.frame += 1
        if self.frame <= BURST_FRAMES:
            self.root.after(FRAME_MS, self._burst)
        else:
            self.win.destroy()
