"""Sahneler: koltuk, mısır kovası, parçacıklar ve durum -> poz eşlemesi."""
import math

from sprites import OX, OY, H, W, Grid, Pose, draw_character

HEART = [".XX.XX.", "XhXXXXX", "XXXXXXX", ".XXXXX.", "..XXX..", "...X..."]
Z_BIG = ["XXXXX", "...X.", "..X..", ".X...", "XXXXX"]
Z_SMALL = ["XXXX", "..X.", ".X..", "XXXX"]
NOTE = ["..XXX", "..X.X", "..X..", "XXX..", "XXX.."]
GLOVE = [".GGGG.cc", "GGhGGGcc", "GhGGGGcc", "GGGGGGcc", "GddGGGcc", "GGGGGGcc", ".GGGG.cc"]
POW = ["...X...", ".X.X.X.", "..XXX..", "XXXXXXX", "..XXX..", ".X.X.X.", "...X..."]
STAR = [".X.", "XXX", ".X."]
SHINE = ["..X..", "..X..", "XXXXX", "..X..", "..X.."]
RAG = ["XX.", "XXX", ".XX"]
GLOVE_COLORS = {"G": "#e03131", "h": "#ff8787", "d": "#a61e1e", "c": "#ffffff"}
BEE_UP = [".WW....", ".WWW...", ".YKYKYK", "YYKYKYK", ".YKYKY."]
BEE_DOWN = [".......", "..WWW..", ".YKYKYK", "YYKYKYK", ".YKYKY."]
BEE_COLORS = {"Y": "#ffd43b", "K": "#2a1a17", "W": "#e7f5ff"}
FLY_OPEN = ["XX.B.XX", "XxXBXxX", "XXXBXXX", ".XXBXX.", ".X.B.X."]
FLY_SHUT = [".X.B.X.", ".XXBXX.", "..XBX..", "..XBX..", "...B..."]
FLY_COLORS = [("#ff6b9a", "#ffc2d6"), ("#b197fc", "#e5dbff"), ("#74c0fc", "#d0ebff")]
PHRASE_POSES = ("kalp", "yanak", "yiyecem", "goz_kirp", "reverans", "kanat")
DUMBBELL = ["XX.....XX", "XXXXXXXXX", "XX.....XX"]
DOOR_TOP, DOOR_BOTTOM = 7, 50          # kare koordinatı
GYM_FRAMES = 52


def draw_door(p, rise, opened):
    """rise: 0-1 kapının yerden yükselme oranı, opened: 0-1 açılma oranı."""
    g = Grid()
    frame, inside = "#6b4428", "#1d1b26"
    panel, plank = "#b07a43", "#c8925a"
    g.rect(11, DOOR_TOP, 36, DOOR_BOTTOM, frame)
    g.rect(13, DOOR_TOP + 2, 34, DOOR_BOTTOM, inside)
    width = max(2, round(22 * (1 - 0.85 * opened)))   # menteşe solda
    g.rect(13, DOOR_TOP + 2, 12 + width, DOOR_BOTTOM, panel)
    for x in range(15, 13 + width, 4):
        g.rect(x, DOOR_TOP + 3, x, DOOR_BOTTOM - 1, plank)
    if width > 8:
        g.dot(12 + width - 2, 30, "#ffd43b")           # kapı kolu
    if width > 16:
        g.pattern(19, 16, DUMBBELL, {"X": "#adb5bd"})
    cut = DOOR_BOTTOM - round((DOOR_BOTTOM - DOOR_TOP + 1) * rise)
    for y in range(0, cut + 1):                         # henüz yükselmemiş kısım
        g.px[y] = [None] * W
    return g.outlined(p["K"])


def shrink(src, f, ax, ay):
    """Karakteri (ax, ay) noktasına doğru küçültür: kapıdan uzaklaşma hissi."""
    g = Grid()
    for y in range(H):
        sy = round(ay + (y - ay) / f)
        if not 0 <= sy < H:
            continue
        row, srow = g.px[y], src.px[sy]
        for x in range(W):
            sx = round(ax + (x - ax) / f)
            if 0 <= sx < W:
                row[x] = srow[sx]
    return g


def bee_fx(t):
    """Karakterin etrafında dönen arılar."""
    fx = []
    for i in range(3):
        a = t * 0.18 + i * 2.094
        x = 20 + 18 * math.cos(a)
        y = 27 + 16 * math.sin(a) + 2 * math.sin(t * 0.9 + i)
        side = "R" if -math.sin(a) > 0 else "L"
        fx.append(("bee" + side + str((t // 2 + i) % 2), round(x), round(y)))
    return tuple(fx)


def butterfly_fx(t):
    """Karakterin etrafında sekiz çizerek uçan renkli kelebekler."""
    fx = []
    for i in range(3):
        a = t * 0.12 + i * 2.094
        x = 20 + 18 * math.cos(a)
        y = 24 + 10 * math.sin(2 * a) + 2 * math.sin(t * 0.7 + i)
        fx.append((f"fly{i}{(t // 3 + i) % 2}", round(x), round(y)))
    return tuple(fx)


def _phrase(state, t):
    """Her söze özel poz."""
    if state == "kalp":                                 # Seni seviyorum
        return Pose(arms="heart", eyes="happy" if (t // 10) % 2 else "open",
                    dy=(t // 8) % 2, fx=_hearts(t))
    if state == "yanak":                                # MUNNUK
        return Pose(arms="cheeks", eyes="happy", mouth="o", kx=(-1, 0, 1, 0)[(t // 5) % 4])
    if state == "yiyecem":                              # YİYCM
        bite = (t // 4) % 2
        return Pose(arms="up", eyes="wide", mouth="chomp" if bite else "grit", dy=bite,
                    legs="walk1" if bite else "stand")
    if state == "goz_kirp":                             # Sen çok güzelsin
        fx = (("shine", 3, 14),) if (t // 4) % 2 else (("shine", 39, 12),)
        return Pose(arms="thumb", eyes="wink", mouth="laugh", fx=fx)
    if state == "reverans":                             # Arı Prensesim
        return Pose(arms="bow", eyes="closed", dy=0 if t < 4 else (1 if t < 8 else 3))
    # kanat: Aşk Kelebeğim
    flap = (t // 3) % 2
    return Pose(arms="up" if flap else "out", eyes="happy", dy=flap)


def draw_chair_back(p):
    g = Grid(OX, OY)
    C, Cd, Cl = p["C"], p["Cd"], p["Cl"]
    g.rect(5, 11, 26, 11, C)
    g.rect(4, 12, 27, 34, C)
    g.rect(6, 12, 25, 12, Cl)
    g.rect(4, 12, 5, 34, Cd)
    g.dots([(9, 18), (22, 18), (9, 26), (22, 26), (15, 22), (16, 22)], Cd)
    g.rect(5, 31, 26, 35, C)
    g.rect(5, 35, 26, 35, Cd)
    g.rect(6, 36, 7, 37, p["wood"])
    g.rect(24, 36, 25, 37, p["wood"])
    return g.outlined(p["K"])


def draw_chair_front(p):
    g = Grid(OX, OY)
    C, Cd, Cl = p["C"], p["Cd"], p["Cl"]
    for x0 in (2, 25):
        g.rect(x0, 26, x0 + 4, 35, C)
        g.rect(x0 + 1, 25, x0 + 3, 25, C)
        g.rect(x0 + 1, 26, x0 + 3, 26, Cl)
        g.rect(x0, 34, x0 + 4, 35, Cd)
    return g.outlined(p["K"])


def draw_popcorn(p, d):
    g = Grid(OX, OY)
    for x in range(13, 19):
        g.rect(x, 25 + d, x, 28 + d, p["red"] if x % 2 else p["W"])
    for x in range(14, 18):
        g.dot(x, 29 + d, p["red"] if x % 2 else p["W"])
    g.rect(13, 24 + d, 18, 24 + d, p["pop"])
    g.dots([(14, 23 + d), (16, 23 + d), (17, 23 + d), (15, 22 + d)], p["pop"])
    g.dots([(15, 24 + d), (17, 23 + d), (14, 24 + d)], p["popY"])
    return g.outlined(p["K"])


def draw_flag(p, frame, kx, d):
    """Formalıyken sağ elde dalgalanan siyah-beyaz bayrak."""
    g = Grid(OX + kx, OY)
    g.rect(23, 4 + d, 23, 29 + d, "#ced4da")             # sap
    g.dot(23, 3 + d, "#fcc419")                          # sapın topuzu
    for x in range(24, 32):
        wave = (0, 1, 1, 0)[(x - 24 + frame * 2) % 4]
        g.rect(x, 4 + d + wave, x, 10 + d + wave, "#1e1e22" if x <= 27 else "#f8f9fa")
    return g.outlined(p["K"])


def draw_fx(fx, p):
    g = Grid()
    for kind, x, y in fx:
        if kind == "heart":
            g.pattern(x, y, HEART, {"X": p["heart"], "h": p["heartL"]})
        elif kind == "zbig":
            g.pattern(x, y, Z_BIG, {"X": p["z"]})
        elif kind == "zsmall":
            g.pattern(x, y, Z_SMALL, {"X": p["z"]})
        elif kind == "note":
            g.pattern(x, y, NOTE, {"X": p["note"]})
        elif kind == "gloveR":
            g.pattern(x, y, GLOVE, GLOVE_COLORS)
        elif kind == "gloveL":
            g.pattern(x, y, [r[::-1] for r in GLOVE], GLOVE_COLORS)
        elif kind == "pow":
            g.pattern(x, y, POW, {"X": "#ffe066"})
        elif kind == "star":
            g.pattern(x, y, STAR, {"X": "#ffd43b"})
        elif kind == "shine":
            g.pattern(x, y, SHINE, {"X": "#fff9db"})
        elif kind == "rag":
            g.pattern(x, y, RAG, {"X": p["T"]})
        elif kind.startswith("fly"):                    # fly<renk><kanat>
            main_c, light_c = FLY_COLORS[int(kind[3])]
            g.pattern(x, y, FLY_OPEN if kind[4] == "1" else FLY_SHUT,
                      {"X": main_c, "x": light_c, "B": "#2a1a17"})
        elif kind.startswith("bee"):
            rows = BEE_UP if kind.endswith("1") else BEE_DOWN
            if kind[3] == "L":
                rows = [r[::-1] for r in rows]
            g.pattern(x, y, rows, BEE_COLORS)
    return g.outlined(p["K"])


def render(pose, p, look):
    """Bir Pose'u tam kareye (Grid) çevirir."""
    if pose.door:
        g = draw_door(p, *pose.door)
        if pose.zoom > 0:
            char = draw_character(pose, p, look)
            if pose.zoom < 100:
                f = pose.zoom / 100
                char = shrink(char, f, OX + 16, OY + 38 - round((1 - f) * 6))
            g.paste(char)
    elif pose.chair:
        g = draw_chair_back(p)
        g.paste(draw_character(pose, p, look))
        g.paste(draw_chair_front(p))
    else:
        g = draw_character(pose, p, look)
    if pose.prop == "popcorn":
        g.paste(draw_popcorn(p, pose.dy))
    elif pose.prop and pose.prop.startswith("flag"):
        g.paste(draw_flag(p, int(pose.prop[-1]), pose.kx, pose.dy))
    if pose.fx:
        g.paste(draw_fx(pose.fx, p))
    return g


# ------------------------------------------------------- durum -> poz

def _hearts(t):
    fx = []
    for x0, ph in ((1, 0), (39, 9), (2, 18), (38, 27)):
        k = (t + ph) % 36
        if k < 32:
            fx.append(("heart", x0 + (k // 6) % 2, 30 - k))
    return tuple(fx)


def _zs(t):
    fx = []
    for ph in (0, 10, 20):
        k = (t + ph) % 30
        if k < 28:
            fx.append(("zbig" if k > 14 else "zsmall", 33 + k // 4, 14 - k // 2))
    return tuple(fx)


def _notes(t):
    fx = []
    for x0, ph in ((2, 0), (40, 12)):
        k = (t + ph) % 24
        fx.append(("note", x0 + (k // 4) % 2, 28 - k))
    return tuple(fx)


def _punch(state, t):
    """Yumruk: eldiven gelir, çarpar, geri döner; karakter ters yöne savrulur."""
    side = 1 if state == "punchR" else -1
    fx = []
    glove_x = {0: 41, 1: 36, 2: 31, 3: 32, 4: 36, 5: 41}.get(t)
    if glove_x is not None:
        fx.append(("gloveR" if side == 1 else "gloveL", glove_x if side == 1 else 40 - glove_x, 19))
    if 2 <= t <= 4:
        fx.append(("pow", 28 if side == 1 else 13, 14))
    if 3 <= t < 24:                                     # başın etrafında dönen yıldızlar
        for i in range(3):
            a = t * 0.55 + i * 2.094
            fx.append(("star", round(22 + 9 * math.cos(a)), round(10 + 2.5 * math.sin(a))))
    kx = {2: -2, 3: -2, 4: -1, 5: -1}.get(t, 0) * side
    return Pose(kx=kx, fx=tuple(fx),
                eyes="x" if 2 <= t < 18 else ("closed" if t < 2 else "open"),
                mouth="o" if t >= 2 else "grit",
                arms="out" if 2 <= t < 6 else "down")


def _flex(t):
    """Tişörtü yırtıp kas gösterme."""
    if t < 4:
        return Pose(arms="grab", eyes="closed", mouth="grit")
    if t < 9:
        return Pose(arms="grab", eyes="closed", mouth="grit", top="torn", kx=(t % 2) * 2 - 1)
    k, fx = t - 9, []
    if k < 12:                                          # yanlara uçuşan tişört parçaları
        y = 34 - 2 * k + k * k // 4
        fx += [("rag", 14 - 3 * k, y), ("rag", 31 + 3 * k, y),
               ("rag", 12 - 4 * k, y + 4), ("rag", 33 + 4 * k, y + 4)]
    if (t // 4) % 2:
        fx.append(("shine", 3, 21))
    else:
        fx.append(("shine", 40, 21))
    beat = (t // 6) % 2
    return Pose(dy=beat, arms="flex1" if beat else "flex2", top="bare", fx=tuple(fx),
                eyes="happy" if (t // 12) % 2 else "open", mouth="smile")


def _gym(t, leaving):
    """Spora gitme: kapı yerden çıkar, açılır, içeri girer, kapı kapanıp kaybolur.
    Dönüşte aynı kareler ters sırayla oynar (ama yüzü bize dönük)."""
    u = min(t, GYM_FRAMES - 1) if leaving else max(0, GYM_FRAMES - 1 - t)
    face = "back" if leaving else "open"
    if u < 6:
        return Pose(door=((u + 1) / 6, 0.0))
    if u < 14:
        return Pose(door=(1.0, (u - 5) / 8), arms="wave1" if (u // 2) % 2 else "wave2",
                    eyes="happy", mouth="laugh")
    if u < 20:
        return Pose(door=(1.0, 1.0), eyes=face)
    if u < 35:
        zoom = round(100 - (u - 19) * 70 / 15)
        return Pose(door=(1.0, 1.0), eyes=face, zoom=zoom,
                    legs="walk1" if (u // 3) % 2 else "walk2")
    if u < 43:
        return Pose(door=(1.0, 1 - (u - 34) / 8), zoom=0)
    if u < 51:
        return Pose(door=(1 - (u - 42) / 8, 0.0), zoom=0)
    return Pose(door=(0.0, 0.0), zoom=0)


KISS_LAUNCH = 10   # öpücük kalbinin fırladığı kare


def pose_for(state, t, look=(0, 0)):
    if state in ("kissL", "kissR"):                     # öpücük: önce el dudakta, sonra gönderir
        if t < KISS_LAUNCH:
            return Pose(arms="kiss", eyes="closed", mouth="o")
        return Pose(arms=state, eyes="happy")
    if state in PHRASE_POSES:
        return _phrase(state, t)
    if state in ("gym_out", "gym_in"):
        return _gym(t, state == "gym_out")
    if state in ("punchR", "punchL"):
        return _punch(state, t)
    if state == "flex":
        return _flex(t)
    eyes = "closed" if t % 50 in (0, 1) else "open"
    if state == "walk":
        return Pose(legs="walk1" if (t // 3) % 2 else "walk2", eyes=eyes, look=look)
    if state in ("drag", "fall"):
        return Pose(legs="dangle1" if (t // 3) % 2 else "dangle2", eyes="wide",
                    mouth="o", arms="out" if state == "drag" else "up")
    if state == "land":
        return Pose(dy=1, eyes="happy")
    if state == "wave":
        return Pose(arms="wave1" if (t // 3) % 2 else "wave2",
                    eyes="happy" if (t // 8) % 2 else "open", mouth="laugh")
    if state == "love":
        return Pose(arms="out", eyes="happy", fx=_hearts(t))
    if state == "dance":
        step = (t // 4) % 4
        return Pose(dy=step % 2, eyes="happy", mouth="laugh",
                    arms=("upL", "up", "upR", "up")[step],
                    legs=("walk1", "stand", "walk2", "stand")[step], fx=_notes(t))
    if state == "sleep":
        breath = (t // 12) % 2
        return Pose(dy=3 + breath, legs="sit", eyes="closed",
                    mouth="o" if breath else "flat", fx=_zs(t))
    if state == "tv":
        c = t % 90
        tv_look = (look[0], -1)
        if 50 <= c < 66:
            return Pose(dy=3, legs="sit", chair=True, prop="popcorn", arms="eat",
                        look=tv_look, mouth="o" if (t // 2) % 2 else "flat")
        if c >= 78:
            return Pose(dy=3, legs="sit", chair=True, prop="popcorn", arms="hold",
                        eyes="happy", mouth="laugh")
        return Pose(dy=3, legs="sit", chair=True, prop="popcorn", arms="hold",
                    look=tv_look, eyes="closed" if c in (20, 21) else "open")
    # idle
    return Pose(dy=(t // 8) % 2, eyes=eyes, look=look)
