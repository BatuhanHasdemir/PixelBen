"""Ekranda serbestçe uçan efektler: öpücük kalbi imlece uçar ve minik kalplere dağılır,
çiçek atılınca lale yay çizerek karakterin eline uçar. Ayrıca Coşkun'un sansür kutusu ve
Noel'deki yılbaşı ağacı."""
import math
import tkinter as tk

from bubble import KEY
from winutil import force_topmost, make_tool_window

HEART = [".KK.KK.", "KRhKRRK", "KRRRRRK", ".KRRRK.", "..KRK..", "...K..."]
MINI = [".R.R.", "RRRRR", ".RRR.", "..R.."]
COLORS = {"K": "#2a1a17", "R": "#ff4d6d", "h": "#ffffff"}
FLY_FRAMES, BURST_FRAMES, FRAME_MS = 22, 12, 22


def outline(rows):
    """Desenin çevresine koyu ("K") kenar ekler."""
    h, w = len(rows) + 2, len(rows[0]) + 2
    grid = [["."] * w for _ in range(h)]
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            grid[y + 1][x + 1] = ch
    out = [r[:] for r in grid]
    for y in range(h):
        for x in range(w):
            if grid[y][x] == "." and any(
                    0 <= y + dy < h and 0 <= x + dx < w and grid[y + dy][x + dx] != "."
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out[y][x] = "K"
    return ["".join(r) for r in out]


def flower_sprite(k):
    """Atılan lale (k: renk sırası, scenes.FLOWER_COLORS ile aynı)."""
    from scenes import FLOWER_COLORS, TULIP
    main, light = FLOWER_COLORS[k % len(FLOWER_COLORS)]
    return outline(TULIP), {"K": "#2a1a17", "X": main, "h": light, "G": "#40c057"}


def burger_sprite():
    """Gökten inen hamburger."""
    from scenes import BURGER, BURGER_COLORS
    return outline(BURGER), {"K": "#2a1a17", **BURGER_COLORS}


def _draw(cv, rows, x0, y0, u, colors):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in colors:
                x, y = x0 + i * u, y0 + j * u
                cv.create_rectangle(x, y, x + u, y + u, fill=colors[ch], width=0)


class FlyingHeart:
    """Bir deseni start'tan end'e uçurur. arc=True: yukarı doğru yay çizer (fırlatma),
    False: düz iner. burst=True: varınca minik kalplere dağılır."""

    def __init__(self, root, start, end, unit, on_arrive=None, rows=HEART, colors=COLORS,
                 burst=True, arc=True):
        self.root, self.start, self.end = root, start, end
        self.u = max(2, unit)
        self.on_arrive = on_arrive
        self.rows, self.colors, self.burst, self.arc = rows, colors, burst, arc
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
        if self.arc:
            lift = min(260.0, abs(x1 - x0) * 0.5 + 80)         # yay çizerek uçsun
            cx, cy = (x0 + x1) / 2, min(y0, y1) - lift
        else:
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        x = (1 - f) ** 2 * x0 + 2 * (1 - f) * f * cx + f * f * x1
        y = (1 - f) ** 2 * y0 + 2 * (1 - f) * f * cy + f * f * y1
        u = max(2, round(self.u * (0.7 + 0.6 * f)))            # yaklaştıkça büyür
        w, h = len(self.rows[0]) * u, len(self.rows) * u
        self.cv.delete("all")
        self.cv.config(width=w, height=h)
        _draw(self.cv, self.rows, 0, 0, u, self.colors)
        self.win.geometry(f"{w}x{h}+{int(x - w / 2)}+{int(y - h / 2)}")
        self.frame += 1
        if self.frame <= FLY_FRAMES:
            self.root.after(FRAME_MS, self._fly)
            return
        if self.on_arrive:
            self.on_arrive()
        if self.burst:
            self.frame = 0
            self._burst()
        else:
            self.win.destroy()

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


# ------------------------------------------------------------ sansür
GLYPHS = {
    "S": [".XXXX", "X....", "X....", ".XXX.", "....X", "....X", "XXXX."],
    "A": [".XXX.", "X...X", "X...X", "XXXXX", "X...X", "X...X", "X...X"],
    "N": ["X...X", "XX..X", "XX..X", "X.X.X", "X..XX", "X..XX", "X...X"],
    "Ü": ["X...X", "X...X", "X...X", "X...X", "X...X", "X...X", ".XXX."],
    "R": ["XXXX.", "X...X", "X...X", "XXXX.", "X.X..", "X..X.", "X...X"],
}
CENSOR_TEXT = "SANSÜR"
CENSOR_BLOCK = 4                       # mozaiğin bir karesi (mantıksal piksel)
BAR_H, BAR_PAD = 12, 3                 # bandın yüksekliği, yazının banttaki üst boşluğu
BAR_COLOR, TEXT_COLOR = "#0b0b0b", "#ffffff"
# karakterin karesinde (48x52) sansürün örttüğü bölge: kollar, yana savrulma ve ayaklar dahil
COVER_X0, COVER_X1, COVER_Y0, COVER_Y1 = 6, 42, 8, 52
_RGB = {}


def _rgb(c):
    v = _RGB.get(c)
    if v is None:
        v = _RGB[c] = tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
    return v


def text_width(text):
    return len(text) * 7 - 1                           # 5 genişlik + kalınlık + 1 boşluk


def mosaic(px, block=CENSOR_BLOCK):
    """Renk matrisini kare kare bulanıklaştırır: içinde tek piksel bile olan kare, içindeki
    renklerin ortalamasıyla boyanır (alttaki karakter kenardan sızmasın); boş kareler saydam."""
    h, w = len(px), len(px[0])
    out = [[None] * w for _ in range(h)]
    for by in range(0, h, block):
        for bx in range(0, w, block):
            r = g = b = n = 0
            for y in range(by, min(by + block, h)):
                row = px[y]
                for x in range(bx, min(bx + block, w)):
                    c = row[x]
                    if c:
                        cr, cg, cb = _rgb(c)
                        r, g, b, n = r + cr, g + cg, b + cb, n + 1
            if not n:
                continue
            color = f"#{r // n:02x}{g // n:02x}{b // n:02x}"
            for y in range(by, min(by + block, h)):
                out[y][bx:bx + block] = [color] * len(out[y][bx:bx + block])
    return out


def censor_bar(px):
    """Mozaiğin üstüne, belden geçen siyah bant ve içinde kalın piksel "SANSÜR" yazısı."""
    h, w = len(px), len(px[0])
    top = max(0, min(h - BAR_H, round(h * 0.56 - BAR_H / 2)))
    for y in range(top, top + BAR_H):
        px[y] = [BAR_COLOR] * w
    x = (w - text_width(CENSOR_TEXT)) // 2
    y0 = top + BAR_PAD
    for ch in CENSOR_TEXT:
        for j, row in enumerate(GLYPHS[ch]):
            for i, bit in enumerate(row):
                if bit == "X":
                    for k in (0, 1):                   # kalın yazı
                        if 0 <= x + i + k < w:
                            px[y0 + j][x + i + k] = TEXT_COLOR
        if ch == "Ü":                                  # noktalar iki sapın üstünde
            for i in (0, 4):
                for k in (0, 1):
                    if 0 <= x + i + k < w:
                        px[y0 - 2][x + i + k] = TEXT_COLOR
        x += 7
    return px


class CensorBox:
    """Coşkun yakalayınca iki karakterin üstüne gelen sansür: altta olanların mozaiklenmiş
    hâli ve belden geçen siyah "SANSÜR" bandı. Kareleri dışarıdan show() ile sürülür."""

    def __init__(self, root, unit):
        self.u = max(1, unit)
        self.x0 = self.y0 = 0
        self.lw = self.lh = CENSOR_BLOCK
        self.img = None
        self.win = tk.Toplevel(root)
        self.win.withdraw()
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.attributes("-transparentcolor", KEY)
        self.win.config(bg=KEY)
        self.label = tk.Label(self.win, bg=KEY, bd=0, highlightthickness=0)
        self.label.pack()
        self.win.update_idletasks()
        make_tool_window(self.win)

    def cover(self, spots):
        """spots: karakter karelerinin ekrandaki sol üst köşeleri. Sansür hepsini örter; yazı
        sığmazsa iki yana genişler."""
        u, block = self.u, CENSOR_BLOCK
        x0 = min(x + COVER_X0 * u for x, _ in spots)
        x1 = max(x + COVER_X1 * u for x, _ in spots)
        y0 = min(y + COVER_Y0 * u for _, y in spots)
        y1 = max(y + COVER_Y1 * u for _, y in spots)
        lw = -(-round((x1 - x0) / u) // block) * block
        need = -(-(text_width(CENSOR_TEXT) + 8) // block) * block
        if lw < need:
            x0 -= (need - lw) // 2 * u
            lw = need
        self.lw, self.lh = lw, -(-round((y1 - y0) / u) // block) * block
        self.x0, self.y0 = int(x0), int(y1 - self.lh * u)       # alt kenar yere otursun
        self.win.geometry(f"{lw * u}x{self.lh * u}+{self.x0}+{self.y0}")

    def frame(self, layers):
        """layers: (x, y, grid) — karakterlerin yeri ve o anki renk matrisi."""
        px = [[None] * self.lw for _ in range(self.lh)]
        for x, y, grid in layers:
            if grid is None:
                continue
            ox, oy = round((x - self.x0) / self.u), round((y - self.y0) / self.u)
            for j, row in enumerate(grid.px):
                ty = oy + j
                if not 0 <= ty < self.lh:
                    continue
                line = px[ty]
                for i, c in enumerate(row):
                    if c and 0 <= ox + i < self.lw:
                        line[ox + i] = c
        return censor_bar(mosaic(px))

    def show(self, layers):
        rows = self.frame(layers)
        base = tk.PhotoImage(width=self.lw, height=self.lh)
        base.put(" ".join("{" + " ".join(c or KEY for c in row) + "}" for row in rows))
        self.img = base.zoom(self.u, self.u)
        self.label.config(image=self.img)
        if self.win.state() == "withdrawn":
            self.win.deiconify()
        force_topmost(self.win)

    def destroy(self):
        try:
            self.win.destroy()
        except tk.TclError:
            pass


# ------------------------------------------------------------ yılbaşı ağacı
TREE_COLORS = {"K": "#2a1a17", "G": "#2f9e44", "g": "#237032", "l": "#51cf66",
               "Y": "#ffd43b", "y": "#fff3bf", "o": "#fcc419", "R": "#e03131", "B": "#339af0",
               "P": "#f783ac", "T": "#8d5524", "t": "#6b3e1f", "r": "#e03131", "w": "#f8f9fa",
               "b": "#4dabf7", "n": "#fcc419"}
LIGHTS = ("#fff3bf", "#ff8787")          # yanıp sönen ampullerin iki rengi


def tree_rows():
    """Yıldızlı, süslü, ampullü üç katlı çam; dibinde iki hediye kutusu."""
    width, c = 25, 12
    rows = [list(r.center(width, ".")) for r in
            ("...Y...", "..YyY..", "YYYYYYY", ".YYYYY.", ".YY.YY.")]
    for w0, n in ((3, 6), (7, 7), (11, 8)):               # katlar: ilk genişlik, satır sayısı
        top = len(rows)
        for i in range(n):
            h = (w0 + 2 * i) // 2
            row = ["."] * width
            for x in range(c - h, c + h + 1):
                row[x] = "g" if i == n - 1 or x >= c + h - 1 else "G"
            row[c - h] = "l"
            rows.append(row)
        for x in range(c - h + 1, c + h - 1) if w0 > 3 else ():   # sarkan altın sim
            y = top + n - 5 + round(2 * (1 - ((x - c) / h) ** 2))
            if rows[y][x] in "Gg":
                rows[y][x] = "o"
    for x, y, ch in ((12, 8, "R"), (10, 13, "B"), (15, 15, "P"), (8, 20, "R"), (16, 21, "B"),
                     (12, 23, "P"), (6, 24, "B"), (19, 24, "R"), (9, 17, "R"),
                     (11, 7, "1"), (14, 12, "1"), (8, 15, "1"), (13, 19, "1"), (18, 22, "1"),
                     (9, 23, "1"), (13, 10, "2"), (11, 16, "2"), (16, 18, "2"), (6, 21, "2"),
                     (14, 25, "2"), (4, 25, "1"), (21, 25, "2")):
        if rows[y][x] in "Ggo":
            rows[y][x] = ch
    gifts = ["...rrwrr.TTtTT.bbnbb....", "...wwwww.TTtTT.nnnnn....", "...rrwrr.TTtTT.bbnbb...."]
    rows += [list(("." + g)[:width].ljust(width, ".")) for g in gifts]
    return outline(["".join(r) for r in rows])


class ChristmasTree:
    """İki karakterin arasında yerden yükselen, ampulleri yanıp sönen, sonra yere batıp
    kaybolan yılbaşı ağacı. Kareleri dışarıdan show(t) ile sürülür (karakterlerle aynı anda)."""

    def __init__(self, root, cx, ground, unit, rise, stay_until, frames):
        self.rows = tree_rows()
        self.u = max(1, unit)
        self.rise, self.stay_until, self.frames = rise, stay_until, frames
        self.w, self.h = len(self.rows[0]) * self.u, len(self.rows) * self.u
        self.win = tk.Toplevel(root)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.attributes("-transparentcolor", KEY)
        self.win.config(bg=KEY)
        self.cv = tk.Canvas(self.win, bg=KEY, highlightthickness=0, bd=0,
                            width=self.w, height=self.h)
        self.cv.pack()
        self.win.geometry(f"{self.w}x{self.h}+{int(cx - self.w / 2)}+{int(ground - self.h)}")
        self.win.update_idletasks()
        make_tool_window(self.win)
        force_topmost(self.win)
        self.last = None

    def show(self, t):
        if t < self.rise:                                  # yerden yükselir
            f = 1 - (1 - t / self.rise) ** 2
        elif t < self.stay_until:
            f = 1.0
        else:                                              # yere batar
            f = max(0.0, 1 - ((t - self.stay_until) / max(1, self.frames - self.stay_until)) ** 2)
        visible = round(len(self.rows) * f)
        blink = (t // 5) % 2
        key = (visible, blink)
        if key == self.last:
            return
        self.last = key
        colors = {**TREE_COLORS, "1": LIGHTS[blink], "2": LIGHTS[1 - blink],
                  "y": "#ffffff" if blink else TREE_COLORS["y"]}
        self.cv.delete("all")
        _draw(self.cv, self.rows[:visible], 0, (len(self.rows) - visible) * self.u, self.u,
              colors)

    def destroy(self):
        try:
            self.win.destroy()
        except tk.TclError:
            pass
