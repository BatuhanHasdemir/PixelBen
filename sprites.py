"""Piksel sprite çizici.

Karakter tamamen koddan, küçük dikdörtgenlerle çizilir; her kare bir
`Grid` (renk matrisi) olur ve main.py bunu Tk PhotoImage'a çevirir.
Karakter 32x40'lık yerel bir alanda çizilir ve kareye (OX, OY) kadar
kaydırılarak yerleştirilir. Kenarlıklar otomatik eklenir.
"""
from collections import namedtuple

W, H = 48, 52          # bir karenin mantıksal piksel boyutu
OX, OY = 8, 12         # karakterin kare içindeki konumu
FOOT_ROW = OY + 39     # karenin üstünden ayak tabanına kadar olan satır

DEFAULT_COLORS = {
    "sac": "#3b2619",
    "ten": "#f2c29b",
    "goz": "#2b1a10",
    "gomlek": "#e05a7a",
    "pantolon": "#3a4466",
    "ayakkabi": "#f4f4f4",
    "koltuk": "#7b5ea7",
}

Pose = namedtuple(
    "Pose",
    "dy eyes look mouth arms legs blush chair prop fx kx top door zoom",
    defaults=(0, "open", (0, 0), "smile", "down", "stand", True, False, None, (), 0, "shirt",
              None, 100),
)

# çıplak gövde (göğüs + karın kası), x=10'dan başlar
BARE_TORSO = [
    "..SSSSSSSS..",
    ".SSSSSSSSSS.",
    "SSSSSSSSSSSS",
    "SSSSSddSSSSS",
    "SddddSSddddS",
    ".SSSSddSSSS.",
    "..SddddddS..",
    "..SSSddSSS..",
    "..SddddddS..",
]
# çift pazı pozu (sol kol), x=2, y=12'den başlar; sağ kol aynalanır
FLEX1 = [
    ".SSS.....", "SSSS.....", "SdSS.....", ".SSS.....", ".SSS.....", ".SSS.SS..",
    ".SSSSSSS.", ".SSSSSSSS", ".SSdSSSSS", "..SSddSSS", "...SSSSSS", "......SSS",
]
FLEX2 = [
    ".SSS.....", "SSSS.....", "SdSS.....", ".SSS.....", ".SSS.SS..", ".SSSSSSS.",
    ".SSSSSSSS", ".SSSSSSSS", ".SSdSSSSS", "..SSddSSS", "...SSSSSS", "......SSS",
]


def mix(a, b, t):
    """İki rengi karıştırır: t=0 -> a, t=1 -> b."""
    ca = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    cb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(ca, cb))


def shade(hex_color, f):
    """f < 1 koyulaştırır, f > 1 beyaza doğru açar."""
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    if f < 1:
        r, g, b = (int(v * f) for v in (r, g, b))
    else:
        r, g, b = (int(v + (255 - v) * (f - 1)) for v in (r, g, b))
    return f"#{r:02x}{g:02x}{b:02x}"


# kıyafetler: ad (menüde görünen), renk değişiklikleri; ayrıntılar _body / _hat içinde çizilir
OUTFITS = {
    "gunluk": {"ad": "Günlük", "renk": {}},
    "siyah": {"ad": "Siyah", "renk": {"gomlek": "#2b2b30", "pantolon": "#33363f"}},
    "takim": {"ad": "Takım", "renk": {"gomlek": "#25324f", "pantolon": "#25324f",
                                     "ayakkabi": "#40342e"}},
    "pijama": {"ad": "Pijama", "renk": {"gomlek": "#7cb8f2", "pantolon": "#7cb8f2"}},
    "forma": {"ad": "Forma", "renk": {"gomlek": "#f4f4f4", "pantolon": "#1e1e22"}},
    "kislik": {"ad": "Kışlık", "renk": {"gomlek": "#2f6b4f", "pantolon": "#3a4466"}},
}


def palette(colors):
    c = {**DEFAULT_COLORS, **(colors or {})}
    return {
        "K": "#2a1a17", "W": "#ffffff",
        "H": c["sac"], "Hl": shade(c["sac"], 1.35), "Hd": shade(c["sac"], 0.7),
        "S": c["ten"], "Sd": shade(c["ten"], 0.85),
        "St": mix(c["ten"], c["sac"], 0.16), "Std": mix(c["ten"], c["sac"], 0.32),  # kirli sakal
        "E": c["goz"], "B": "#f08a8a", "M": "#8a3a3a", "tongue": "#e8787a",
        "T": c["gomlek"], "Td": shade(c["gomlek"], 0.8),
        "P": c["pantolon"], "Pd": shade(c["pantolon"], 0.75),
        "F": c["ayakkabi"], "Fd": shade(c["ayakkabi"], 0.8),
        "C": c["koltuk"], "Cd": shade(c["koltuk"], 0.75), "Cl": shade(c["koltuk"], 1.25),
        "wood": "#6b4428", "pop": "#fff4c7", "popY": "#f6d55c", "red": "#e2483d",
        "heart": "#ff4d6d", "heartL": "#ffb3c1", "z": "#ffffff", "note": "#7fd3ff",
    }


class Grid:
    def __init__(self, ox=0, oy=0):
        self.px = [[None] * W for _ in range(H)]
        self.ox, self.oy = ox, oy

    def dot(self, x, y, c):
        x += self.ox
        y += self.oy
        if 0 <= x < W and 0 <= y < H:
            self.px[y][x] = c

    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.dot(x, y, c)

    def dots(self, pts, c):
        for x, y in pts:
            self.dot(x, y, c)

    def pattern(self, x, y, rows, colors):
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in colors:
                    self.dot(x + i, y + j, colors[ch])

    def tint(self, x0, y0, x1, y1, c):
        """Yalnızca zaten dolu olan pikselleri boyar (desen çizmek için)."""
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                gx, gy = x + self.ox, y + self.oy
                if 0 <= gx < W and 0 <= gy < H and self.px[gy][gx] is not None:
                    self.px[gy][gx] = c

    def outlined(self, color):
        src = self.px
        out = [row[:] for row in src]
        for y in range(H):
            for x in range(W):
                if src[y][x] is None and (
                    (x > 0 and src[y][x - 1]) or (x < W - 1 and src[y][x + 1])
                    or (y > 0 and src[y - 1][x]) or (y < H - 1 and src[y + 1][x])
                ):
                    out[y][x] = color
        self.px = out
        return self

    def paste(self, other):
        for row, orow in zip(self.px, other.px):
            for x, c in enumerate(orow):
                if c is not None:
                    row[x] = c
        return self


# ---------------------------------------------------------------- karakter

def _legs(g, legs, p):
    P, Pd, F, Fd = p["P"], p["Pd"], p["F"], p["Fd"]
    if legs == "sit":
        g.rect(11, 32, 20, 33, P)
        g.rect(10, 34, 21, 35, P)
        g.rect(15, 34, 16, 35, Pd)
        g.rect(10, 36, 13, 37, F)
        g.rect(18, 36, 21, 37, F)
        return
    g.rect(11, 30, 20, 31, P)
    la = ra = sl = sr = 0
    if legs == "walk1":
        la = 1
    elif legs == "walk2":
        ra = 1
    elif legs == "dangle1":
        sl, sr = -1, 1
    elif legs == "dangle2":
        sl, sr = 1, -1
    g.rect(11 + sl, 32, 14 + sl, 35 - la, P)
    g.rect(14 + sl, 32, 14 + sl, 35 - la, Pd)
    g.rect(10 + sl, 36 - la, 14 + sl, 37 - la, F)
    g.rect(10 + sl, 37 - la, 14 + sl, 37 - la, Fd)
    g.rect(17 + sr, 32, 20 + sr, 35 - ra, P)
    g.rect(17 + sr, 32, 17 + sr, 35 - ra, Pd)
    g.rect(17 + sr, 36 - ra, 21 + sr, 37 - ra, F)
    g.rect(17 + sr, 37 - ra, 21 + sr, 37 - ra, Fd)


def _body(g, d, p, look, top="shirt"):
    T, Td = p["T"], p["Td"]
    g.rect(14, 20 + d, 17, 20 + d, p["Sd"])            # boyun
    if top == "bare":
        g.pattern(10, 21 + d, BARE_TORSO, {"S": p["S"], "d": p["Sd"]})
        return
    g.rect(12, 21 + d, 19, 21 + d, T)
    g.rect(11, 22 + d, 20, 29 + d, T)
    g.rect(11, 29 + d, 20, 29 + d, Td)
    g.dots([(15, 21 + d), (16, 21 + d)], p["Sd"])      # yaka
    g.dots([(14, 21 + d), (17, 21 + d)], Td)
    outfit = look.get("kiyafet", "gunluk")
    if outfit == "gunluk" and look.get("gomlekte_kalp", True):
        g.pattern(13, 23 + d, ["XX.XX", "XXXXX", ".XXX.", "..X.."], {"X": p["W"]})
    elif outfit == "takim":                             # beyaz gömlek, kırmızı kravat, cep mendili
        g.rect(14, 21 + d, 17, 22 + d, p["W"])
        g.rect(15, 23 + d, 16, 24 + d, p["W"])
        g.rect(15, 21 + d, 16, 21 + d, "#a61e1e")
        g.rect(15, 22 + d, 16, 26 + d, "#e03131")
        g.rect(15, 27 + d, 16, 27 + d, "#a61e1e")
        g.dots([(13, 22 + d), (14, 23 + d), (18, 22 + d), (17, 23 + d)], Td)
        g.dots([(18, 24 + d), (19, 24 + d)], p["W"])
    elif outfit == "pijama":                            # yatay çizgiler, düğmeler
        for y in (23, 26):
            g.tint(11, y + d, 20, y + d, "#d0e8ff")
        g.dots([(15, 24 + d), (15, 27 + d)], p["W"])
    elif outfit == "forma":                             # siyah-beyaz dikey çubuklar
        for x in (13, 14, 17, 18):
            g.tint(x, 21 + d, x, 29 + d, "#1e1e22")
        g.dots([(14, 21 + d), (17, 21 + d)], "#1e1e22")
    elif outfit == "kislik":                            # kazak deseni + kırmızı atkı
        for x in range(11, 21):
            g.dot(x, 25 + (x % 2) + d, "#f1f3f5")
        g.rect(12, 20 + d, 19, 21 + d, "#e03131")
        g.rect(17, 22 + d, 18, 27 + d, "#e03131")
        g.rect(17, 24 + d, 18, 24 + d, "#f1f3f5")
        g.dots([(17, 28 + d), (18, 28 + d)], "#a61e1e")
    if top == "torn":                                   # ortadan yırtılma
        for y in range(21, 30):
            w, j = (y - 21) // 3 + 1, y % 2
            g.rect(16 - w - j, y + d, 15 + w + j, y + d, p["S"])


def _head(g, d, pose, p, look):
    S, Sd, H, Hl, Hd, E = p["S"], p["Sd"], p["H"], p["Hl"], p["Hd"], p["E"]
    long_hair = look.get("sac_stili") == "uzun"
    # yüz ve kulaklar
    g.rect(10, 6 + d, 21, 18 + d, S)
    g.rect(9, 9 + d, 22, 17 + d, S)
    g.rect(11, 19 + d, 20, 19 + d, S)
    g.rect(8, 13 + d, 8, 15 + d, S)
    g.rect(23, 13 + d, 23, 15 + d, S)
    g.dot(8, 14 + d, Sd)
    g.dot(23, 14 + d, Sd)
    # saç
    g.dots([(16, 1 + d), (17, 0 + d)], H)              # tepedeki tutam
    g.rect(11, 2 + d, 20, 2 + d, H)
    g.rect(9, 3 + d, 22, 4 + d, H)
    g.rect(8, 5 + d, 23, 8 + d, H)
    g.rect(8, 9 + d, 9, 12 + d, H)
    g.rect(22, 9 + d, 23, 12 + d, H)
    for x in range(10, 22):
        if x % 3 != 0:
            g.dot(x, 9 + d, H)
    g.rect(12, 3 + d, 15, 3 + d, Hl)
    g.rect(10, 5 + d, 11, 5 + d, Hl)
    g.rect(20, 7 + d, 23, 8 + d, Hd)
    if long_hair:
        g.rect(8, 9 + d, 9, 21 + d, H)
        g.rect(22, 9 + d, 23, 21 + d, H)
        g.rect(22, 9 + d, 22, 21 + d, Hd)
    if pose.eyes == "back":                             # arkadan görünüş: yüz yok, ense
        g.rect(9, 6 + d, 22, 17 + d, H)
        g.rect(12, 10 + d, 19, 10 + d, Hd)
        if long_hair:
            g.rect(8, 9 + d, 23, 22 + d, H)
        return
    if look.get("sakal"):
        g.rect(9, 15 + d, 9, 17 + d, H)
        g.rect(22, 15 + d, 22, 17 + d, H)
        g.rect(10, 17 + d, 21, 18 + d, H)
        g.rect(11, 19 + d, 20, 19 + d, H)
        g.rect(14, 15 + d, 17, 15 + d, H)
    elif look.get("kirli_sakal"):                       # hafif kirli sakal: gölge + seyrek noktalar
        St, Std = p["St"], p["Std"]
        area = ([(9, y) for y in (15, 16, 17)] + [(22, y) for y in (15, 16, 17)]
                + [(x, 17) for x in (10, 11, 12, 13, 18, 19, 20, 21)]
                + [(x, 18) for x in range(10, 22)] + [(x, 19) for x in range(11, 21)]
                + [(x, 15) for x in (14, 15, 16, 17)])
        for x, y in area:
            g.dot(x, y + d, Std if (x * 2 + y) % 5 == 0 else St)
    # gözler
    lx, ly = pose.look
    if look.get("gozluk"):
        lx = 0
    ey = 12 + d + ly
    for ex in (12 + lx, 18 + lx):
        eyes = pose.eyes
        if eyes == "wink":                              # sol göz kırpık, sağ açık
            eyes = "happy" if ex < 16 else "open"
        if eyes == "open":
            g.rect(ex, ey, ex + 1, ey + 2, E)
            g.dot(ex, ey, p["W"])
        elif eyes == "wide":
            g.rect(ex, ey - 1, ex + 1, ey + 2, E)
            g.dots([(ex, ey - 1), (ex, ey)], p["W"])
        elif eyes == "happy":
            g.dots([(ex - 1, ey + 2), (ex, ey + 1), (ex + 1, ey + 1), (ex + 2, ey + 2)], E)
        elif eyes == "x":                               # sersemlemiş X göz
            x0 = ex - 1 if ex < 16 else ex
            g.dots([(x0, ey), (x0 + 2, ey), (x0 + 1, ey + 1), (x0, ey + 2), (x0 + 2, ey + 2)], E)
        else:  # closed
            g.rect(ex, ey + 2, ex + 1, ey + 2, E)
    if look.get("gozluk"):
        K = p["K"]
        for bx in (10, 17):
            g.rect(bx, 11 + d, bx + 4, 11 + d, K)
            g.rect(bx, 15 + d, bx + 4, 15 + d, K)
            g.rect(bx, 11 + d, bx, 15 + d, K)
            g.rect(bx + 4, 11 + d, bx + 4, 15 + d, K)
        g.dots([(15, 12 + d), (16, 12 + d), (9, 12 + d), (22, 12 + d)], K)
    # yanaklar
    if pose.blush:
        g.dots([(10, 16 + d), (11, 16 + d), (20, 16 + d), (21, 16 + d)], p["B"])
    # ağız
    my, M = 16 + d, p["M"]
    if pose.mouth == "smile":
        g.dots([(14, my), (15, my + 1), (16, my + 1), (17, my)], M)
    elif pose.mouth == "o":
        g.rect(15, my, 16, my + 1, M)
    elif pose.mouth == "laugh":
        g.rect(14, my, 17, my + 1, M)
        g.dots([(15, my + 1), (16, my + 1)], p["tongue"])
    elif pose.mouth == "grit":                          # dişleri sıkmış
        g.rect(14, my, 17, my + 1, M)
        g.rect(14, my, 17, my, p["W"])
    elif pose.mouth == "chomp":                         # kocaman açık, dişli ağız
        g.rect(13, my - 1, 18, my + 1, M)
        g.dots([(13, my - 1), (15, my - 1), (17, my - 1),
                (14, my + 1), (16, my + 1), (18, my + 1)], p["W"])
        g.dots([(15, my), (16, my)], p["tongue"])
    else:  # flat
        g.rect(15, my + 1, 16, my + 1, M)


def _arms(g, d, arms, p):
    T, Td, S, Sd = p["T"], p["Td"], p["S"], p["Sd"]

    def mrect(side, x0, y0, x1, y1, c):
        if side == 0:
            g.rect(x0, y0 + d, x1, y1 + d, c)
        else:
            g.rect(31 - x1, y0 + d, 31 - x0, y1 + d, c)

    def down(side):
        mrect(side, 9, 22, 10, 24, T)
        mrect(side, 10, 22, 10, 24, Td)
        mrect(side, 9, 25, 10, 27, S)

    def out(side):
        mrect(side, 6, 22, 10, 23, T)
        mrect(side, 3, 22, 5, 23, S)

    def up(side, alt=0):
        mrect(side, 9, 21, 10, 23, T)
        mrect(side, 7, 19, 9, 20, T)
        mrect(side, 6, 16, 7, 18, S)
        mrect(side, 5 - alt, 13 + alt, 6 - alt, 15, S)

    def hold(side):
        mrect(side, 9, 22, 10, 24, T)
        mrect(side, 10, 22, 10, 24, Td)
        mrect(side, 9, 25, 10, 26, S)
        mrect(side, 11, 26, 12, 27, S)

    def grab(side):                                     # yakadan tutup yırtma
        mrect(side, 9, 22, 10, 24, T)
        mrect(side, 10, 22, 10, 24, Td)
        mrect(side, 11, 22, 13, 23, S)

    if arms == "heart":                                 # elleriyle göğsünde kalp
        for side in (0, 1):
            mrect(side, 9, 22, 10, 24, T)
            mrect(side, 10, 22, 10, 24, Td)
            mrect(side, 9, 25, 10, 26, S)
            mrect(side, 11, 24, 12, 25, S)
        g.pattern(12, 22 + d, [".KK.KK.", "KRhKRRK", "KRRRRRK", ".KRRRK.", "..KRK..", "...K..."],
                  {"K": p["K"], "R": "#ff4d6d", "h": "#ffffff"})
    elif arms == "cheeks":                              # elleri yanaklarında
        for side in (0, 1):
            mrect(side, 9, 21, 10, 23, T)
            mrect(side, 6, 21, 8, 23, S)
            mrect(side, 6, 17, 7, 20, S)
            mrect(side, 7, 14, 9, 16, Sd)
            mrect(side, 10, 14, 10, 15, p["K"])
    elif arms == "thumb":                               # sağ el başparmak yukarı
        down(0)
        g.rect(21, 21 + d, 23, 23 + d, T)
        g.rect(24, 19 + d, 25, 22 + d, S)
        g.rect(24, 16 + d, 27, 18 + d, S)
        g.rect(24, 18 + d, 27, 18 + d, Sd)
        g.rect(25, 14 + d, 26, 15 + d, S)
    elif arms == "bow":                                 # reverans: sol kol aşağı süpürür, sağ el göğüste
        mrect(0, 8, 22, 10, 24, T)
        mrect(0, 6, 25, 8, 26, S)
        mrect(0, 4, 27, 6, 28, S)
        g.rect(21, 21 + d, 22, 23 + d, Td)
        g.rect(17, 24 + d, 22, 25 + d, S)
        g.rect(16, 24 + d, 17, 25 + d, Sd)
    elif arms == "kiss":                                # eli dudağında öpücük hazırlığı
        down(0)
        g.rect(21, 21 + d, 22, 23 + d, Td)
        g.rect(19, 19 + d, 20, 20 + d, Sd)
        g.rect(17, 17 + d, 18, 18 + d, Sd)
        g.dots([(16, 17 + d), (16, 18 + d)], p["K"])
    elif arms in ("kissL", "kissR"):                    # öpücüğü gönderdiği yana kol uzatır
        side = 0 if arms == "kissL" else 1
        out(side), down(1 - side)
    elif arms in ("flex1", "flex2"):
        rows = FLEX1 if arms == "flex1" else FLEX2
        colors = {"S": S, "d": Sd}
        g.pattern(2, 12 + d, rows, colors)
        g.pattern(21, 12 + d, [r[::-1] for r in rows], colors)
    elif arms == "grab":
        grab(0), grab(1)
    elif arms == "out":
        out(0), out(1)
    elif arms == "up":
        up(0), up(1)
    elif arms == "upL":
        up(0), down(1)
    elif arms == "upR":
        down(0), up(1)
    elif arms in ("wave1", "wave2"):
        down(0), up(1, 1 if arms == "wave2" else 0)
    elif arms == "hold":
        hold(0), hold(1)
    elif arms == "eat":
        hold(0)
        g.rect(21, 21 + d, 22, 23 + d, Td)
        g.rect(19, 19 + d, 20, 20 + d, Td)
        g.rect(17, 18 + d, 18, 19 + d, Sd)
        g.dots([(16, 18 + d), (16, 19 + d)], p["K"])
        g.dot(17, 17 + d, p["pop"])
    else:
        down(0), down(1)


def _hat(g, d, p, look):
    """Kıyafete ait şapka: pijamada uyku şapkası, kışlıkta bere (arkadan da görünür)."""
    outfit = look.get("kiyafet", "gunluk")
    white = "#f1f3f5"
    if outfit == "pijama":
        cap = "#4dabf7"
        g.rect(11, 0 + d, 20, 0 + d, cap)
        g.rect(9, 1 + d, 22, 4 + d, cap)
        g.rect(12, 2 + d, 19, 2 + d, "#a5d8ff")
        g.rect(8, 5 + d, 23, 6 + d, white)
        g.rect(20, 0 + d, 23, 1 + d, cap)               # yana sarkan uç
        g.rect(23, 1 + d, 25, 3 + d, cap)
        g.rect(25, 3 + d, 26, 6 + d, cap)
        g.rect(25, 6 + d, 27, 8 + d, "#ffffff")         # ponpon
    elif outfit == "kislik":
        beanie = "#e03131"
        g.rect(10, 0 + d, 21, 0 + d, beanie)
        g.rect(9, 1 + d, 22, 4 + d, beanie)
        for x in range(10, 22, 2):
            g.dot(x, 3 + d, "#a61e1e")                  # örgü dokusu
        g.rect(8, 5 + d, 23, 6 + d, white)
        g.rect(15, -2 + d, 16, -1 + d, "#ffffff")       # ponpon
        g.dots([(14, -1 + d), (17, -1 + d)], "#ffffff")


def draw_character(pose, p, look):
    g = Grid(OX + pose.kx, OY)
    d = pose.dy
    if look.get("sac_stili") == "uzun":
        g.rect(7, 7 + d, 24, 24 + d, p["Hd"])          # arka saç
    _legs(g, pose.legs, p)
    if pose.eyes == "back" or pose.arms in ("heart", "bow"):
        look = {**look, "gomlekte_kalp": False}
    _body(g, d, p, look, pose.top)
    _head(g, d, pose, p, look)
    _hat(g, d, p, look)
    _arms(g, d, pose.arms, p)
    return g.outlined(p["K"])
