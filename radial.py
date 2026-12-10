"""Karakterin etrafında renk renk dairelerle dönerek açılan menü.

İç halkada eylemler, dış halkada ayarlar vardır. Daireler karakterin
içinden sarmal çizerek fırlar, etrafa renkli ışıltılar saçılır.
"""
import ctypes
import math
import time
import tkinter as tk
import tkinter.font as tkfont

from bubble import KEY
from winutil import force_topmost, make_tool_window, work_area

COLORS = ["#ff5f6d", "#ff9f43", "#ffd43b", "#51cf66", "#339af0", "#845ef7",
          "#f06595", "#20c997", "#ff8787", "#74c0fc", "#b197fc", "#fcc419"]
OUTLINE = "#2a1a17"
FRAME_MS = 16
OPEN_FRAMES, CLOSE_FRAMES, STAGGER, SPARKLE_FRAMES = 16, 9, 1.5, 24


def _ease_out_back(x):
    c1 = 1.70158
    return 1 + (c1 + 1) * (x - 1) ** 3 + c1 * (x - 1) ** 2


def _mouse_down():
    """Sol ya da sağ fare tuşu şu an basılı mı (hangi pencerede olursa olsun)."""
    try:
        state = ctypes.windll.user32.GetAsyncKeyState
        return bool(state(0x01) & 0x8000 or state(0x02) & 0x8000)
    except Exception:
        return False


def _text_color(hex_color):
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return OUTLINE if 0.299 * r + 0.587 * g + 0.114 * b > 165 else "#ffffff"


class RadialMenu:
    def __init__(self, root, dpi):
        self.root, self.dpi = root, dpi
        self.win = tk.Toplevel(root)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.attributes("-transparentcolor", KEY)
        self.win.config(bg=KEY)
        self.cv = tk.Canvas(self.win, bg=KEY, highlightthickness=0, bd=0)
        self.cv.pack()
        self.icon_font = tkfont.Font(family="Segoe UI Symbol", size=12, weight="bold")
        self.text_font = tkfont.Font(family="Segoe UI", size=7, weight="bold")
        self.small_font = tkfont.Font(family="Segoe UI", size=6, weight="bold")
        self.win.withdraw()
        self.items, self.visible, self.anim = [], False, None
        self.pet = None                  # menünün açıldığı karakterin penceresi
        self.hover, self.job, self.idle_job = -1, None, None
        self.cv.bind("<Motion>", self.on_motion)
        self.cv.bind("<Button-1>", self.on_click)
        self.cv.bind("<Button-3>", lambda e: self.close())
        self.win.bind("<Escape>", lambda e: self.close())
        self.win.bind("<FocusOut>", lambda e: self.root.after(80, self._check_focus))
        self.win.update_idletasks()
        make_tool_window(self.win)

    # ------------------------------------------------------------ açma / kapama
    def open(self, items, char_x, char_y, clear, animate=True):
        """items: [(halka, simge, yazı, komut, aktif_mi[, açık_kalsın])]; clear: karakterin
        yarıçapı (px). açık_kalsın=True olan daireye tıklanınca menü kapanmaz (komut menüyü
        animate=False ile yeniler)."""
        d = self.dpi
        left, top, right, _ = work_area(char_x, char_y, self.root)
        rings = {0: [it for it in items if it[0] == 0], 1: [it for it in items if it[0] == 1]}
        r1, r2 = 26 * d, 24 * d
        # halka hep karakteri merkez alır; ekran kenarına yakınsa yay daralır, yarıçap büyür
        R1, lo1, hi1 = self._fit_ring(len(rings[0]), r1, max(clear + r1 + 4 * d, 84 * d),
                                      -10, 190, char_x, left, right)
        R2, lo2, hi2 = self._fit_ring(len(rings[1]), r2, R1 + r1 + r2 + 8 * d,
                                      0, 180, char_x, left, right)
        reach = R2 + r2 + 10 * d
        cx, cy = char_x, max(char_y, top + reach)
        size = int(2 * reach)
        wx, wy = int(cx - size / 2), int(cy - size / 2)
        self.center = (cx - wx, cy - wy)
        self.start = (char_x - wx, char_y - wy)
        self.reach = reach

        spans = {0: (hi1, lo1), 1: (hi2, lo2)}
        self.items = []
        for ring, its in rings.items():
            a0, a1 = spans[ring]
            R, r = (R1, r1) if ring == 0 else (R2, r2)
            for i, (_, icon, label, command, active, *keep) in enumerate(its):
                deg = 90 if len(its) == 1 else a0 + (a1 - a0) * i / (len(its) - 1)
                ang = math.radians(deg)
                self.items.append({
                    "pos": (self.center[0] + R * math.cos(ang), self.center[1] - R * math.sin(ang)),
                    "r": r, "icon": icon, "label": label, "command": command, "active": active,
                    "keep": bool(keep and keep[0]), "color": COLORS[len(self.items) % len(COLORS)],
                })
        self.hover = -1
        self.cv.config(width=size, height=size)
        self.win.geometry(f"{size}x{size}+{wx}+{wy}")
        self.win.deiconify()
        force_topmost(self.win)
        self.win.focus_force()
        self.visible = True
        self.opened_at = time.monotonic()
        if animate:
            self._run("open")
        else:                                            # yerinde yenile (ayar değişince)
            if self.job:
                self.root.after_cancel(self.job)
            self.job = self.anim = None
            self.draw()
        self._reset_idle()
        # o an basılı olan tuş (ör. "Kıyafet"e basan tıklama) yeni halkada "dışarı tıklama" sayılmasın
        self.was_down = _mouse_down()
        if not getattr(self, "watching", False):
            self.watching = True
            self._watch_clicks()

    def _watch_clicks(self):
        """Menü dışında bir yere tıklanınca kapat (odak gelmese bile çalışır)."""
        if not self.visible or (self.anim and self.anim[0] == "close"):
            self.watching = False
            return
        down = _mouse_down()
        if down and not self.was_down and time.monotonic() - self.opened_at > 0.3:
            px, py = self.root.winfo_pointerxy()
            wx, wy = self.win.winfo_rootx(), self.win.winfo_rooty()
            on_item = any((px - wx - it["pos"][0]) ** 2 + (py - wy - it["pos"][1]) ** 2
                          <= it["r"] ** 2 for it in self.items)
            r = self.pet if self.pet is not None and self.pet.winfo_exists() else self.root
            on_pet = (r.winfo_rootx() <= px < r.winfo_rootx() + r.winfo_width()
                      and r.winfo_rooty() <= py < r.winfo_rooty() + r.winfo_height())
            if not on_item and not on_pet:
                self.close()
        self.was_down = down
        self.root.after(50, self._watch_clicks)

    def _fit_ring(self, n, r, R, lo, hi, cx, left, right):
        """Dairelerin ekrana sığacağı açı aralığını ve gereken yarıçapı bulur (derece)."""
        gap = 2 * r + 6 * self.dpi
        for _ in range(8):
            a_lo = math.degrees(math.acos(max(-1.0, min(1.0, (right - cx - r) / R))))
            a_hi = math.degrees(math.acos(max(-1.0, min(1.0, (left - cx + r) / R))))
            lo_f = lo if a_lo <= 0.5 else max(lo, a_lo)
            hi_f = hi if a_hi >= 179.5 else min(hi, a_hi)
            span = math.radians(max(20.0, hi_f - lo_f))
            need = (n - 1) * gap / span
            if need <= R:
                return R, lo_f, hi_f
            R = need
        return R, lo_f, hi_f

    def close(self):
        if not self.visible or (self.anim and self.anim[0] == "close"):
            return
        if self.idle_job:
            self.root.after_cancel(self.idle_job)
            self.idle_job = None
        self._run("close")

    def _check_focus(self):
        if time.monotonic() - getattr(self, "opened_at", 0) < 0.8:
            return                                       # açılıştaki odak kaymalarını yok say
        focus = self.root.focus_get()
        if self.visible and (focus is None or not str(focus).startswith(str(self.win))):
            self.close()

    def _reset_idle(self):
        if self.idle_job:
            self.root.after_cancel(self.idle_job)
        self.idle_job = self.root.after(12000, self.close)

    # ------------------------------------------------------------ animasyon
    def _run(self, mode):
        if self.job:
            self.root.after_cancel(self.job)
        self.anim = (mode, 0)
        self.anim_start = time.monotonic()
        self._step()

    def _step(self):
        # kare numarası geçen süreden hesaplanır: zamanlayıcı yavaş olsa da animasyon süresi sabit
        mode = self.anim[0]
        f = int((time.monotonic() - self.anim_start) * 1000 / FRAME_MS)
        self.anim = (mode, f)
        self.draw()
        total = (OPEN_FRAMES + STAGGER * len(self.items) + 2) if mode == "open" else CLOSE_FRAMES
        total = max(total, SPARKLE_FRAMES) if mode == "open" else total
        if f >= total:
            self.job = None
            self.anim = None
            if mode == "close":
                self.visible = False
                self.win.withdraw()
            else:
                self.draw()
            return
        self.job = self.root.after(FRAME_MS, self._step)

    def _progress(self, i):
        if not self.anim:
            return 1.0
        mode, f = self.anim
        if mode == "open":
            return min(1.0, max(0.0, (f - i * STAGGER) / OPEN_FRAMES))
        return max(0.0, 1 - f / CLOSE_FRAMES)

    def draw(self):
        cv, d = self.cv, self.dpi
        cv.delete("all")
        sx, sy = self.start
        if self.anim and self.anim[0] == "open" and self.anim[1] < SPARKLE_FRAMES:
            prog = self.anim[1] / SPARKLE_FRAMES
            for k in range(28):                              # renkli ışıltı halkası
                a = k * 2 * math.pi / 28 + prog * 3.0
                rad = self.reach * (0.2 + 0.75 * prog) * (0.55 + 0.45 * (k % 3) / 2)
                s = max(1.0, 6 * d * (1 - prog))
                x, y = sx + rad * math.cos(a), sy - rad * math.sin(a)
                cv.create_oval(x - s, y - s, x + s, y + s, fill=COLORS[k % len(COLORS)], width=0)
        for i, it in enumerate(self.items):
            p = self._progress(i)
            if p <= 0:
                continue
            e = _ease_out_back(p)
            tx, ty = it["pos"]
            dx, dy = tx - sx, ty - sy
            swirl = math.sin(math.pi * p) * 0.35                # sarmal yol
            x, y = sx + dx * e - dy * swirl, sy + dy * e + dx * swirl
            r = it["r"] * min(1.0, 0.25 + 0.75 * e) * (1.12 if i == self.hover else 1.0)
            cv.create_oval(x - r, y - r, x + r, y + r, fill=it["color"],
                           outline=OUTLINE, width=max(2, round(2 * d)))
            if it["active"]:
                g = 4 * d
                cv.create_oval(x - r + g, y - r + g, x + r - g, y + r - g,
                               outline="#ffffff", width=max(2, round(2 * d)))
            if p > 0.55:
                tc = _text_color(it["color"])
                cv.create_text(x, y - r * 0.2, text=it["icon"], font=self.icon_font, fill=tc)
                font = self.text_font
                if font.measure(it["label"]) > 1.6 * it["r"]:   # uzun yazı daireye sığsın
                    font = self.small_font
                cv.create_text(x, y + r * 0.42, text=it["label"], font=font, fill=tc)

    # ------------------------------------------------------------ fare
    def _hit(self, e):
        for i, it in enumerate(self.items):
            x, y = it["pos"]
            if (e.x - x) ** 2 + (e.y - y) ** 2 <= it["r"] ** 2:
                return i
        return -1

    def on_motion(self, e):
        self._reset_idle()
        i = self._hit(e)
        if i != self.hover:
            self.hover = i
            self.cv.config(cursor="hand2" if i >= 0 else "")
            if not self.anim:
                self.draw()

    def on_click(self, e):
        i = self._hit(e)
        if i >= 0 and not (self.anim and self.anim[0] == "close"):
            item = self.items[i]
            if not item["keep"]:
                self.close()
            item["command"]()
