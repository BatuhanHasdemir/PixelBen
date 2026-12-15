"""Karakterin başının üstünde çıkan piksel tarzı konuşma balonu."""
import tkinter as tk
import tkinter.font as tkfont

from winutil import force_topmost, make_tool_window, work_area

KEY = "#ff00fe"
BORDER = "#2a1a17"
FILL = "#fffaf3"
SCROLL_MS = 30


class Bubble:
    def __init__(self, root, dpi):
        self.root = root
        self.dpi = dpi
        self.win = tk.Toplevel(root)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.attributes("-transparentcolor", KEY)
        self.win.config(bg=KEY)
        self.cv = tk.Canvas(self.win, bg=KEY, highlightthickness=0, bd=0)
        self.cv.pack()
        self.font = tkfont.Font(family="Segoe UI", size=10, weight="bold")
        self.win.withdraw()
        self.visible = False
        self.job = None
        self.scroll = None
        self.scroll_job = None
        self.size = (0, 0)
        self.win.update_idletasks()
        make_tool_window(self.win)

    def show(self, text, anchor_x, anchor_y, ms=4500, marquee=False):
        """marquee=True: yazı balonun içinde sürekli sağdan sola kayar."""
        cv = self.cv
        cv.delete("all")
        self._stop_scroll()
        u = max(2, round(2 * self.dpi))          # piksel birimi
        pad = 5 * u
        if marquee:
            unit = text + "   ♪   "
            unit_w = self.font.measure(unit)
            tid = cv.create_text(pad, pad, text=unit * 3, font=self.font, fill=BORDER, anchor="nw")
            _, y0, _, y1 = cv.bbox(tid)
            w, h = int(190 * self.dpi), (y1 - y0) + 2 * pad
        else:
            tid = cv.create_text(pad, pad, text=text, font=self.font, fill=BORDER,
                                 width=int(220 * self.dpi), anchor="nw", justify="center")
            x0, y0, x1, y1 = cv.bbox(tid)
            w, h = (x1 - x0) + 2 * pad, (y1 - y0) + 2 * pad
        tail = 4 * u
        # köşeleri kırık piksel kutu
        cv.create_rectangle(u, 0, w - u, h, fill=BORDER, width=0)
        cv.create_rectangle(0, u, w, h - u, fill=BORDER, width=0)
        cv.create_rectangle(2 * u, u, w - 2 * u, h - u, fill=FILL, width=0)
        cv.create_rectangle(u, 2 * u, w - u, h - 2 * u, fill=FILL, width=0)
        # kuyruk (merdiven şeklinde)
        cx = w // 2
        for i in range(4):
            cv.create_rectangle(cx - (4 - i) * u, h - u + i * u, cx + (3 - i) * u, h + i * u,
                                fill=BORDER, width=0)
            if i < 3:
                cv.create_rectangle(cx - (3 - i) * u, h - u + i * u, cx + (2 - i) * u,
                                    h + i * u, fill=FILL, width=0)
        cv.tag_raise(tid)
        if marquee:
            # kayan yazı kenarlarda kaybolsun diye üstüne dolgu ve çerçeve şeritleri
            for x0, x1 in ((u, pad), (w - pad, w - u)):
                cv.create_rectangle(x0, 2 * u, x1, h - 2 * u, fill=FILL, width=0)
            cv.create_rectangle(0, u, u, h - u, fill=BORDER, width=0)
            cv.create_rectangle(w - u, u, w, h - u, fill=BORDER, width=0)
            self.scroll = (tid, unit_w, pad)
            self.scroll_job = self.root.after(SCROLL_MS, self._step_scroll)
        self.size = (w, h + tail)
        cv.config(width=w, height=h + tail)
        self.visible = True
        self.follow(anchor_x, anchor_y)
        self.win.deiconify()
        force_topmost(self.win)
        if self.job:
            self.root.after_cancel(self.job)
        self.job = self.root.after(ms, self.hide)

    def marquee_ticks(self, text, tick_ms):
        """Kayan yazının balondan bir kez baştan sona geçmesi için gereken tick sayısı."""
        width = self.font.measure(text + "   ♪   ") + 190 * self.dpi
        speed = max(1, round(2 * self.dpi)) * tick_ms / SCROLL_MS     # tick başına piksel
        return int(width / speed) + 1

    def _step_scroll(self):
        tid, unit_w, pad = self.scroll
        self.cv.move(tid, -max(1, round(2 * self.dpi)), 0)
        if self.cv.coords(tid)[0] <= pad - unit_w:
            self.cv.move(tid, unit_w, 0)
        self.scroll_job = self.root.after(SCROLL_MS, self._step_scroll)

    def _stop_scroll(self):
        if self.scroll_job:
            self.root.after_cancel(self.scroll_job)
        self.scroll = self.scroll_job = None

    def follow(self, anchor_x, anchor_y):
        """anchor_x: balonun ortalanacağı x, anchor_y: kuyruğun değeceği y."""
        if not self.visible:
            return
        w, h = self.size
        left, top, right, _ = work_area(anchor_x, anchor_y, self.root)
        x = min(max(int(anchor_x - w / 2), left), right - w)
        y = max(int(anchor_y - h), top)
        self.win.geometry(f"{w}x{h}+{x}+{y}")

    def hide(self):
        if self.job:                   # elle gizlendiyse bekleyen zamanlayıcı da iptal
            self.root.after_cancel(self.job)   # (yoksa pencere kapandıktan sonra çalışırdı)
            self.job = None
        self._stop_scroll()
        self.visible = False
        self.win.withdraw()

    def destroy(self):
        if self.job:
            self.root.after_cancel(self.job)
            self.job = None
        self._stop_scroll()
        self.visible = False
        self.win.destroy()
