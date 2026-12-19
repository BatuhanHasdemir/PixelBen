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
TULIP = ["X.X.X", "XXXXX", "XhXXX", "XXXXX", ".XXX.", "..G..", "GGG..", "..GGG", "..G.."]
FLOWER_COLORS = [("#ff6b9a", "#ffc2d6"), ("#ffd43b", "#fff3bf"), ("#e03131", "#ff8787")]
WIGGLE_L = [".X", "X.", "X.", ".X"]    # kalça sallanırken yanlardaki hareket çizgileri
WIGGLE_R = ["X.", ".X", ".X", "X."]
TWERK_FRAMES = 85                      # twerk'ün toplam süresi (kare)
TWERK_START, TWERK_END = 10, 77        # arkasını dönüp sallamaya başladığı / geri döndüğü kare
# "Tır yap": biri osurur (yeşil gaz bulutu öbürüne süzülür), öbürü koklayıp bayılır
GAS_BIG = [".XXX.", "XXhXX", "XXXXX", ".XXX."]
GAS_SMALL = [".X.", "XhX", ".X."]
GAS_COLORS = {"X": "#94d82d", "h": "#d8f5a2"}
FART_FRAMES = 52                       # osuranın toplam süresi
FART_AT = 14                           # gazın çıktığı kare
SNIFF_AT = 22                          # öbürünün kokuyu aldığı kare
SNIFF_FAINT = 30                       # öbürünün bayılmaya başladığı kare
SNIFF_FRAMES = SNIFF_AT + 100          # bayılanın toplam süresi (sonra kalkar)
FAINT_DIZZY = 10                       # bayılırken ayakta sersemlediği kare sayısı
EGG_SHELL, EGG_DROP = 12, 30           # "Ben yumurtayım": yumurtaya dönüştüğü / düşmeye başladığı kare
EGG_HATCH_FRAMES = 50                  # geri gelişte yere düşen yumurtadan çıkışı
EGG_CRACK, EGG_OPEN = 18, 26
NOEL_RISE, NOEL_SINK = 14, 14         # yılbaşı ağacının yerden çıkışı / yere batışı (kare)
NOEL_JUMP, NOEL_JUMPS, NOEL_LIFT = 12, 6, 9   # bir zıplama (kare), zıplama sayısı, yükseklik
NOEL_JUMP_START = NOEL_RISE + 4
NOEL_JUMP_END = NOEL_JUMP_START + NOEL_JUMP * NOEL_JUMPS
NOEL_FRAMES = NOEL_JUMP_END + 6 + NOEL_SINK   # ağaç tamamen kaybolana kadar
BURGER_BITE, BURGER_BITES = 16, 4      # bir ısırık döngüsü (kare) ve ısırık sayısı
BURGER_FRAMES = BURGER_BITE * BURGER_BITES + 36
BURGER = ["...TTTT...", ".TTsTTsTT.", "TTTTTTTTTT", "LLLLLLLLLL", "MMMMMMMMMM", "CCCCCCCCCC",
          ".BBBBBBBB."]
BURGER_COLORS = {"T": "#e09a3e", "s": "#fff3d6", "L": "#69c34a", "M": "#7a4524", "C": "#ffd43b",
                 "B": "#d98b35"}
# yumurta kabuğu: satır -> (sol, sağ) karakter koordinatında; üstte kırık kenar
EGG_ROWS = {18: (6, 25), 19: (5, 26), 20: (5, 26), **{y: (4, 27) for y in range(21, 32)},
            32: (5, 26), 33: (5, 26), 34: (6, 25), 35: (7, 24), 36: (8, 23), 37: (10, 21),
            38: (12, 19)}
EGG_COLORS = ("#fff6e5", "#ead8b8", "#ffffff", "#dcc29a")   # kabuk, gölge, parlama, benek
SHELL_BIT = [".KKK.", "KWWWK", "KWWK.", ".KK.."]
LIE_Y = 25                             # yatarken karakterin kare içindeki yüksekliği
# "Coşkun": biri dili dışarıda öbürünü köşeye kadar kovalar, yakalayınca sansür gelir
CHASE_WAIT = 8                         # kovalayan koşmaya başlamadan önce sırıtır
FLEE_STARTLE = 5                       # kaçan önce irkilir
CORNER_FRAMES = 200                    # köşede titremenin en uzun süresi (yakalanmazsa)
CENSOR_FRAMES = 60                     # sansürün ekranda kaldığı süre
CENSOR_BEEP2 = 30                      # ikinci "biiip"
AFTER_FRAMES = 50                      # sansür kalkınca ikisinin hâli
DROP = [".X.", "XXX", "XhX", ".X."]    # ter damlası
DROP_COLORS = {"X": "#74c0fc", "h": "#e7f5ff"}
BANG = ["X", "X", "X", ".", "X"]       # irkilince başının üstündeki ünlem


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


def draw_flower(p, k, kx, d):
    """Elinde tuttuğu lale (k: renk)."""
    g = Grid(OX + kx, OY)
    main, light = FLOWER_COLORS[k % len(FLOWER_COLORS)]
    g.pattern(13, 20 + d, TULIP, {"X": main, "h": light, "G": "#40c057"})
    return g.outlined(p["K"])


def draw_egg(p, part, kx):
    """Yumurta kabuğu: "egg" bütün, "eggcrack" çatlamış, "eggbottom" kırılmış alt yarısı."""
    g = Grid(OX + kx, OY)
    base, shade_c, light, speck = EGG_COLORS
    top = 30 if part == "eggbottom" else 18
    for y, (l, r) in EGG_ROWS.items():
        if y < top:
            continue
        g.rect(l, y, r, y, base)
        g.rect(max(l, r - 2), y, r, y, shade_c)
    g.rect(10, 37, 21, 38, shade_c)
    l, r = EGG_ROWS[top]
    for x in range(l, r + 1):                       # kırık kenarın dişleri
        if x % 4 in (2, 3):
            g.dot(x, top - 1, base)
    if part != "eggbottom":
        g.dots([(8, 21), (8, 22), (9, 20)], light)
        g.dots([(12, 30), (20, 25), (17, 34)], speck)
    if part == "eggcrack":
        for x in range(5, 27):
            g.dot(x, 27 + (x // 2) % 2, "#8a6d3b")
    return g.outlined(p["K"])


def burger_rows(stage):
    """Hamburger deseni; stage 0 bütün, her ısırıkta sağdan biraz eksilir, 4'te biter."""
    if stage <= 0:
        return BURGER
    cut = (10, 8, 6, 3, 0)[min(stage, 4)]
    return ["".join(ch if x < cut + (1 if y in (0, 6) else 0) else "."
                    for x, ch in enumerate(row)) for y, row in enumerate(BURGER)]


def draw_burger(p, stage, up, kx, d):
    """Elinde tuttuğu hamburger; up=True iken ağzına götürmüş."""
    g = Grid(OX + kx, OY)
    if stage < 4:
        g.pattern(11, (16 if up else 18) + d, burger_rows(stage), BURGER_COLORS)
    return g.outlined(p["K"])


def lie_down(src):
    """Karakteri 90° döndürüp yere yatırır (bayılınca): baş sağda, ayaklar solda."""
    g = Grid()
    for y, row in enumerate(src.px):
        for x, c in enumerate(row):
            if c is not None:
                nx, ny = 4 + 39 - (y - OY), LIE_Y + (x - OX)
                if 0 <= nx < W and 0 <= ny < H:
                    g.px[ny][nx] = c
    return g


def draw_fx(fx, p):
    g = Grid()
    for kind, x, y in fx:
        if kind == "heart":
            g.pattern(x, y, HEART, {"X": p["heart"], "h": p["heartL"]})
        elif kind in ("gas", "gasS"):
            g.pattern(x, y, GAS_BIG if kind == "gas" else GAS_SMALL, GAS_COLORS)
        elif kind == "sweat":
            g.pattern(x, y, DROP, DROP_COLORS)
        elif kind.startswith("drool"):                  # dilden sarkan salya (drool<boy>)
            g.rect(x, y, x, y + int(kind[5:]) - 1, "#a5d8ff")
        elif kind == "bang":
            g.pattern(x, y, BANG, {"X": "#ff3b3b"})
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
        elif kind == "shell":                           # kırılan yumurta kabuğu parçası
            g.pattern(x, y, SHELL_BIT, {"K": "#2a1a17", "W": EGG_COLORS[0]})
        elif kind == "snow":                            # kar tanesi
            g.pattern(x, y, STAR, {"X": "#f1f3f5"})
        elif kind == "crumb":                           # hamburger kırıntısı
            g.dot(x, y, BURGER_COLORS["T"])
        elif kind == "shine":
            g.pattern(x, y, SHINE, {"X": "#fff9db"})
        elif kind == "rag":
            g.pattern(x, y, RAG, {"X": p["T"]})
        elif kind in ("wigL", "wigR"):
            g.pattern(x, y, WIGGLE_L if kind == "wigL" else WIGGLE_R, {"X": "#ffffff"})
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
    elif pose.lie:
        g = lie_down(draw_character(pose, p, look))
    else:
        g = draw_character(pose, p, look)
    if pose.prop == "popcorn":
        g.paste(draw_popcorn(p, pose.dy))
    elif pose.prop and pose.prop.startswith("flag"):
        g.paste(draw_flag(p, int(pose.prop[-1]), pose.kx, pose.dy))
    elif pose.prop and pose.prop.startswith("flower"):
        g.paste(draw_flower(p, int(pose.prop[-1]), pose.kx, pose.dy))
    elif pose.prop in ("egg", "eggcrack", "eggbottom"):
        g.paste(draw_egg(p, pose.prop, pose.kx))
    elif pose.prop and pose.prop.startswith("burger"):      # burger<ısırık><u: ağızda>
        g.paste(draw_burger(p, int(pose.prop[6]), pose.prop.endswith("u"), pose.kx, pose.dy))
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


PUNCH_HIT = 3        # dövme: dövenin yumruğunun öbürüne değdiği kare
PUNCH_FRAMES = 16    # dövenin toplam süresi
HIT_FRAMES = 27      # öbür karakterin yumruğunu yiyenin toplam süresi


def _punch(state, t):
    """Yumruk yeme. punchR/L: eldiven sağdan/soldan gelir, çarpar, geri döner. hitR/L: yumruğu
    yanındaki öbür karakter atar (eldiven yok, ilk görünen kare çarpma anı). Karakter ters yöne
    savrulur."""
    side = 1 if state.endswith("R") else -1
    fx = []
    hit = state.startswith("hit")
    if hit:
        t += 1
        if 2 <= t <= 4:                                 # yumruğun değdiği yanak
            fx.append(("pow", 29 if side == 1 else 12, 17))
    else:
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
    # yanındakinden yiyince yalnız uzak yandaki kolu savrulur (öbürünün koluna girmesin)
    arms = ("kissL" if side == 1 else "kissR") if hit else "out"
    return Pose(kx=kx, fx=tuple(fx),
                eyes="x" if 2 <= t < 18 else ("closed" if t < 2 else "open"),
                mouth="o" if t >= 2 else "grit",
                arms=arms if 2 <= t < 6 else "down")


def _flex(t, tear=True):
    """Tişörtü yırtıp kas gösterme (tear=False: tişört yerinde kalır, sadece kol kası)."""
    if not tear:
        if t < 9:                                       # güç toplama
            return Pose(arms="up", eyes="closed", mouth="grit", kx=(t % 2) * 2 - 1 if t > 4 else 0)
        beat = (t // 6) % 2
        fx = (("shine", 3, 21),) if (t // 4) % 2 else (("shine", 40, 21),)
        return Pose(dy=beat, arms="flex1" if beat else "flex2", fx=fx,
                    eyes="happy" if (t // 12) % 2 else "wink", mouth="laugh")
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


def _twerk(t):
    """Twerk: göz kırpıp arkasını döner, dizlerini kırıp kalçasını sallar
    (önce yukarı aşağı, sonra sağa sola, sonra eller havada); en sonda dönüp güler."""
    if t < 6:
        return Pose(arms="upR", eyes="wink", mouth="laugh", fx=(("shine", 39, 12),))
    if t < TWERK_START:
        return Pose(eyes="back")
    if t >= TWERK_END:
        fx = (("shine", 3, 14),) if (t // 4) % 2 else (("shine", 39, 12),)
        return Pose(arms="thumb", eyes="wink", mouth="laugh", fx=fx)
    k = t - TWERK_START
    hx, hy, arms = 0, (k // 2) % 2, "knees"
    if 24 <= k < 44:                                    # sağa sola
        hx, hy = (-1, 1)[(k // 2) % 2], (k // 4) % 2
    elif k >= 44:                                       # eller havada
        arms = "up"
    fx = list(_notes(t))
    if hy or hx:
        if hx <= 0:
            fx.append(("wigL", 10, 41 + hy))
        if hx >= 0:
            fx.append(("wigR", 36, 41 + hy))
    return Pose(eyes="back", dy=1, arms=arms, legs=f"twerk{hx + 1}{hy}", fx=tuple(fx))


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


def _jab(state, t):
    """Döven: yumruklarını kaldırır, PUNCH_HIT karesinde yanındakinin yüzüne savurur, geri
    çeker, sonra keyifle güler. vurR: sağındakini, vurL: solundakini döver."""
    side = 1 if state == "vurR" else -1
    look = (side, 0)
    if t < PUNCH_HIT:                                   # gard alıp hafifçe geri çekilir
        return Pose(arms="guard", kx=-side, mouth="grit", look=look)
    if t < PUNCH_HIT + 4:                               # yumruk öbürünün yüzünde
        return Pose(arms="jabR" if side == 1 else "jabL", mouth="grit", look=look,
                    kx=side * (2 if t < PUNCH_HIT + 2 else 1))
    if t < PUNCH_HIT + 7:
        return Pose(arms="guard", mouth="grit", look=look)
    return Pose(eyes="happy", mouth="laugh")


KISS_LAUNCH = 10   # öpücük kalbinin fırladığı kare
HIGHFIVE_HIT = 5   # çak: ellerin buluştuğu kare


def _highfive(state, t):
    """Çak: iki karakter yan yana, içteki elleri havada buluşur.
    cakR: sağ elini kaldıran (soldaki karakter), cakL: sol elini kaldıran (sağdaki)."""
    if t < HIGHFIVE_HIT:
        return Pose(arms="upR" if state == "cakR" else "upL", mouth="o")
    if t < HIGHFIVE_HIT + 8:
        fx = ()
        if state == "cakR":                             # çarpışma yıldızı (bir kez çizilsin)
            fx = (("pow", 31, 18),) if t < HIGHFIVE_HIT + 4 else (("star", 33, 15), ("star", 38, 20))
        return Pose(arms="upR" if state == "cakR" else "upL", eyes="happy", mouth="laugh",
                    kx=(-1 if state == "cakR" else 1) if t < HIGHFIVE_HIT + 2 else 0, fx=fx)
    return Pose(arms="up", eyes="happy", mouth="laugh", dy=(t // 3) % 2)


def _stars(t, cx, cy, rx, ry):
    """Başın etrafında dönen sersemlik yıldızları."""
    fx = []
    for i in range(3):
        a = t * 0.55 + i * 2.094
        fx.append(("star", round(cx + rx * math.cos(a)), round(cy + ry * math.sin(a))))
    return tuple(fx)


def _faint(t):
    """Bayılma: önce ayakta sersemler, sonra yere yığılır; bir süre yıldızlar, sonra uyur."""
    if t < FAINT_DIZZY:
        return Pose(eyes="x", mouth="o", arms="up" if (t // 2) % 2 else "out",
                    kx=(-1, 0, 1, 0)[t % 4], fx=_stars(t, 22, 10, 9, 2.5))
    k = t - FAINT_DIZZY
    if k < 40:
        return Pose(lie=True, eyes="x", mouth="o", fx=_stars(t, 35, 27, 8, 2))
    fx = []
    for ph in (0, 10, 20):
        z = (k + ph) % 30
        if z < 28:
            fx.append(("zbig" if z > 14 else "zsmall", 36 + z // 4, 30 - z // 2))
    breath = (k // 12) % 2
    return Pose(lie=True, eyes="closed", mouth="o" if breath else "flat", fx=tuple(fx))


def _wobble(t, speed=2):
    return (0, 1, 0, -1)[(t // speed) % 4]


def _fart(t, side):
    """Tır yapan: sinsice güler, ıkınır, gaz kalçasından öbürüne (side: +1 sağ, -1 sol)
    doğru süzülür, sonra kahkaha atar."""
    if t < 6:
        return Pose(eyes="wink", mouth="laugh", look=(side, 0))
    if t < FART_AT:
        return Pose(eyes="closed", mouth="grit", dy=1, kx=(t % 2) * side)
    fx = []
    for i in range(4):                                  # arka arkaya çıkan bulutlar
        k = t - FART_AT - 4 * i
        if 0 <= k < 22:
            big = k > 4
            w = 5 if big else 3
            x = 30 + k if side > 0 else 18 - w - k
            fx.append(("gas" if big else "gasS", x, 40 - k // 3 - (i % 2)))
    return Pose(eyes="happy", mouth="laugh", arms="upR" if side > 0 else "upL",
                dy=(t // 4) % 2, fx=tuple(fx))


def _sniff(t, side):
    """Tıra maruz kalan: bekler, gaz yüzüne gelince yüzünü buruşturur, sonra bayılır
    (side: osuranın olduğu yan)."""
    if t < SNIFF_AT:
        return Pose(eyes="open", look=(side, 0))
    gas_x = 33 if side > 0 else 10
    if t < SNIFF_FAINT:
        fx = (("gas", gas_x, 23 + t % 2), ("gasS", gas_x + side * 2, 29 - t % 2))
        return Pose(eyes="wide", mouth="grit", arms="cheeks", kx=(-1, 0, 1, 0)[t % 4], fx=fx)
    pose = _faint(t - SNIFF_FAINT)
    if t < SNIFF_FAINT + 8:                             # kalan gaz dağılırken
        pose = pose._replace(fx=pose.fx + (("gasS", gas_x, 21 - (t - SNIFF_FAINT)),))
    return pose


def _creep(t, look):
    """Coşkun: dili dışarıda sallanır, elleri havada parmakları kıpır kıpır, kaşlarını oynatıp
    sapık sapık bakar, salyası akar, hızlı hızlı solur. Önce yerinde sırıtır, sonra koşar."""
    wag = (0, 1, 2, 1)[(t // 2) % 4]
    run = t >= CHASE_WAIT
    dy = (t // 2) % 2 if run else (t // 4) % 2
    k = t % 12                                          # dilin ucundan uzayıp kopan salya
    x, top = OX + 15 + wag - 1 + (t // 12) % 2, OY + 22 + dy
    if k < 6:
        fx = (("drool" + str(k + 1), x, top),)
    elif k < 10:
        fx = (("drool2", x, top + 6 + 2 * (k - 6)),)
    else:
        fx = ()
    return Pose(arms=f"sapik{(t // 2) % 2}", eyes=f"leer{(t // 3) % 2}", mouth=f"tongue{wag}",
                look=look, dy=dy, fx=tuple(fx),
                legs=("walk1", "walk2")[(t // 2) % 2] if run else "stand")


def _flee(t, look):
    """Kaçan: önce irkilip bağırır, sonra elleri havada, ter içinde köşeye koşar."""
    side = 1 if look[0] >= 0 else -1
    if t < FLEE_STARTLE:
        return Pose(arms="up", eyes="terror", mouth="scream", blush=False, look=look,
                    fx=(("bang", OX + 16 + side * 12, OY - 4),))
    fx = []
    for i in range(2):                                  # arkasında uçuşan ter damlaları
        k = (t + 4 * i) % 8
        fx.append(("sweat", OX + 16 - side * (9 + k) - 1, OY + 2 + k // 2 + 3 * i))
    step = (t // 2) % 2
    return Pose(arms=("upL", "upR")[step], legs=("walk1", "walk2")[step], dy=step,
                eyes="terror", mouth="scream", blush=False, look=look, fx=tuple(fx))


def _cornered(t, look):
    """Köşeye sıkışan: elleri yüzünde, tir tir titreyip bağırır."""
    fx = (("sweat", OX + 3, OY + 4 + t % 10), ("sweat", OX + 26, OY + 6 + (t + 5) % 10))
    return Pose(arms="cheeks", eyes="terror", mouth="scream" if (t // 8) % 2 == 0 else "o",
                kx=(-1, 1)[t % 2], blush=False, look=look, fx=fx)


def _scuffle(t):
    """Sansürün altında olanlar: bir o yana bir bu yana savrulurlar (mozaikten seçilir)."""
    return Pose(kx=(-2, 1, 2, -1)[t % 4], arms=("up", "out", "upL", "upR")[(t // 2) % 4],
                legs=("walk1", "dangle1", "walk2", "dangle2")[(t // 2) % 4],
                eyes=("x", "closed", "wide")[(t // 3) % 3], mouth="o", dy=(t // 2) % 2)


def _dazed(t):
    """Sansür kalkınca kaçan: sersemlemiş, başında yıldızlar dönüyor."""
    return Pose(eyes="x" if t < 30 else "wide", mouth="o" if (t // 6) % 2 else "flat",
                kx=_wobble(t, 3), fx=_stars(t, 22, 10, 9, 2.5))


def _smug(t, look):
    """Sansür kalkınca Coşkun: keyifli, dudaklarını yalar, başparmak kaldırır."""
    return Pose(eyes="happy", mouth=f"tongue{(0, 2)[(t // 4) % 2]}", look=look,
                dy=(t // 6) % 2, arms="thumb" if t >= 10 else "down")


def _egg_out(t):
    """"Ben yumurtayım!": kollar havada söyler, yumurtaya dönüşüp sallanır, sonra düşer."""
    if t < EGG_SHELL:
        return Pose(arms="up", eyes="happy", mouth="laugh", dy=(t // 3) % 2)
    if t < EGG_DROP:
        return Pose(eyes="happy", mouth="smile", prop="egg", kx=_wobble(t))
    return Pose(eyes="x", mouth="o", prop="egg")


def _egg_hatch(t):
    """Gökten düşen yumurta yere iner, sallanır, çatlar ve içinden çıkar."""
    if t < 6:
        return Pose(eyes="closed", mouth="grit", prop="egg")
    if t < EGG_CRACK:
        return Pose(eyes="open", mouth="o", prop="egg", kx=_wobble(t, 3))
    if t < EGG_OPEN:
        return Pose(eyes="closed", mouth="grit", prop="eggcrack", kx=_wobble(t, 1))
    k = t - EGG_OPEN
    fx = []
    if k < 12:                                         # kabuk parçaları dört yana saçılır
        fx = [("shell", 7 - k, 20 - k + k * k // 8), ("shell", 36 + k, 20 - k + k * k // 8),
              ("shell", 13 - k // 2, 14 - k), ("shell", 30 + k // 2, 14 - k)]
        if k < 5:
            fx.append(("pow", 20, 0))
    return Pose(arms="up", eyes="happy", mouth="laugh", prop="eggbottom", fx=tuple(fx),
                dy=(k // 4) % 2)


def _burger(t, look):
    """Hamburger yer: ağzına götürüp ısırır, çiğner; bitince kalpler çıkar."""
    if t >= BURGER_BITE * BURGER_BITES:
        return Pose(eyes="happy", mouth="laugh", look=look, fx=_hearts(t))
    n, k = divmod(t, BURGER_BITE)
    if 8 <= k < 12:                                    # ısırık
        return Pose(arms="hold", eyes="closed", mouth="chomp", look=look,
                    prop=f"burger{n}u")
    stage = n + 1 if k >= 12 else n
    fx = ()
    if k >= 12:                                        # kırıntılar düşer
        fx = (("crumb", 18, 22 + (k - 12) * 3), ("crumb", 30, 23 + (k - 12) * 3))
    return Pose(arms="hold", eyes="happy", mouth="o" if (k // 2) % 2 else "smile", look=look,
                prop=f"burger{stage}d", fx=fx)


def noel_lift(t):
    """Noel sahnesinde t. karede yerden yükseklik (kare piksel): art arda zıplamalar."""
    if not NOEL_JUMP_START <= t < NOEL_JUMP_END:
        return 0
    k = (t - NOEL_JUMP_START) % NOEL_JUMP
    return round(4 * NOEL_LIFT * k * (NOEL_JUMP - k) / NOEL_JUMP ** 2)


def _snow(t):
    fx = []
    for x0, ph in ((3, 0), (41, 9), (8, 15), (36, 22)):
        k = (t + ph) % 28
        fx.append(("snow", x0 + (k // 6) % 2, k - 3))
    return tuple(fx)


def _noel(t, look):
    """İkisi de Noel kıyafetindeyken: aralarında ağaç çıkar, şaşırırlar, zıplarlar."""
    if t < NOEL_JUMP_START:
        return Pose(arms="out", eyes="wide", mouth="o", look=look)
    if t < NOEL_JUMP_END:
        k = (t - NOEL_JUMP_START) % NOEL_JUMP
        crouch = k in (0, NOEL_JUMP - 1)                # kalkış ve iniş anında çömelir
        return Pose(arms="down" if crouch else "up", dy=1 if crouch else 0, eyes="happy",
                    mouth="laugh", look=look, fx=_snow(t))
    return Pose(eyes="happy", mouth="laugh", look=look, fx=_snow(t))


def pose_for(state, t, look=(0, 0), tear=True):
    if state in ("kissL", "kissR"):                     # öpücük: önce el dudakta, sonra gönderir
        if t < KISS_LAUNCH:
            return Pose(arms="kiss", eyes="closed", mouth="o")
        return Pose(arms=state, eyes="happy")
    if state in PHRASE_POSES:
        return _phrase(state, t)
    if state in ("gym_out", "gym_in"):
        return _gym(t, state == "gym_out")
    if state in ("punchR", "punchL", "hitR", "hitL"):
        return _punch(state, t)
    if state in ("vurR", "vurL"):
        return _jab(state, t)
    if state == "flex":
        return _flex(t, tear)
    if state == "twerk":
        return _twerk(t)
    if state == "osur":
        return _fart(t, 1 if look[0] >= 0 else -1)
    if state == "tirlandi":
        return _sniff(t, 1 if look[0] >= 0 else -1)
    if state == "kovala":
        return _creep(t, look)
    if state == "kac":
        return _flee(t, look)
    if state == "kose":
        return _cornered(t, look)
    if state == "sansur":
        return _scuffle(t)
    if state == "perisan":
        return _dazed(t)
    if state == "keyif":
        return _smug(t, look)
    if state in ("cakL", "cakR"):
        return _highfive(state, t)
    if state == "faint":
        return _faint(t)
    if state == "egg_out":
        return _egg_out(t)
    if state == "egg_in":                              # gökten düşen yumurta
        return Pose(eyes="open", mouth="o", prop="egg")
    if state == "egg_hatch":
        return _egg_hatch(t)
    if state == "yemek_bekle":                          # hamburgerler gelirken
        return Pose(arms="hold", eyes="happy", mouth="laugh", look=look)
    if state == "burger":
        return _burger(t, look)
    if state == "noel":
        return _noel(t, look)
    if state.startswith("cicekli"):                    # çiçeği alıp kokluyor
        return Pose(arms="hold", eyes="happy", mouth="smile", prop="flower" + state[-1],
                    dy=(t // 10) % 2, fx=_hearts(t))
    if state in ("atL", "atR"):                         # çiçek fırlatıyor
        return Pose(arms="kissL" if state == "atL" else "kissR", eyes="happy", mouth="laugh")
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
