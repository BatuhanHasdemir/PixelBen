"""PixelBen: ekranın köşesinde yaşayan piksel sen (ve internetten gelen piksel sevgilin).

Sol tık: bir söz söyler ve o söze özel poz verir (döv modunda tıklanan taraftan yumruk yer).
Çift tık: sarılır.   Sol tıkla sürükle: taşı / fırlat (ekran kenarlarından seker).
Sağ tık: karakterin etrafında renkli, yuvarlak menü.

İki bilgisayarda aynı oda koduyla açılınca iki karakter de iki ekrana gelir. Hangi
karaktere, hangi ekranda ne yapılırsa öteki ekranda da aynısı olur; "İkimiz" menüsüyle
de birbirlerine sarılır, öpücük atar, çak yapar, birlikte dans ederler.
"""
import hashlib
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import threading
import time
import tkinter as tk
from collections import OrderedDict

import winutil
from bubble import KEY, Bubble
from effects import FlyingHeart
from net import Link
from radial import RadialMenu
from effects import CensorBox, ChristmasTree, burger_sprite, flower_sprite
from scenes import (AFTER_FRAMES, CENSOR_BEEP2, CENSOR_FRAMES, CHASE_WAIT, CORNER_FRAMES,
                    FLEE_STARTLE,
                    BURGER_BITE, BURGER_BITES, BURGER_FRAMES, EGG_CRACK, EGG_DROP,
                    EGG_HATCH_FRAMES, EGG_OPEN, EGG_SHELL, FAINT_DIZZY, FLOWER_COLORS,
                    GYM_FRAMES, HIGHFIVE_HIT, HIT_FRAMES, KISS_LAUNCH, LIE_Y, NOEL_FRAMES,
                    NOEL_JUMP_END, NOEL_JUMP_START, NOEL_RISE, PHRASE_POSES, PUNCH_FRAMES,
                    PUNCH_HIT, TWERK_END, TWERK_FRAMES,
                    TWERK_START, FART_AT, FART_FRAMES, SNIFF_AT, SNIFF_FAINT, SNIFF_FRAMES,
                    bee_fx, butterfly_fx, noel_lift, pose_for, render)
from sounds import Sounds
from sprites import (BOTTOMS, DEFAULT_OUTFITS, FOOT_ROW, H, OUTFITS, OX, OY, W, outfit_style,
                     palette)
from winutil import (NamedSignal, ShowSignal, already_running, create_shortcut, desktop_dir,
                     enable_dpi_awareness, force_topmost, make_tool_window, set_startup,
                     work_area)

TICK = 60  # ms
SIZES = {"kucuk": 2, "orta": 3, "buyuk": 4}
SIZE_NAMES = {"kucuk": "Küçük", "orta": "Orta", "buyuk": "Büyük"}
OUTFIT_ICONS = {"gunluk": "♥", "siyah": "■", "takim": "♦", "pijama": "☾", "forma": "⚑",
                "kislik": "❄", "elbise": "❀", "noel": "★"}
CACHE_BYTES = 16_000_000   # karakter başına bellekte tutulan karelerin bütçesi (~16 MB)
# karakterin etrafındaki boş kenar payları (mantıksal piksel): sol, sağ, üst
MARGIN_L, MARGIN_R, MARGIN_T = 10, 10, 11
DEFAULT_WORDS = ["Seni seviyorum!"]
GYM_MINUTES = 10
FAINT_MINUTES = 10                                    # "Bayıl"dan sonra uyuduğu süre
SCENE_MODES = ("tv", "sleep", "faint")                # iki ekranda da aynı tutulan modlar
# karşı bilgisayara gönderilen karakter bilgisi (görünüş + sözler + menü seçenekleri)
PROFILE_KEYS = ("gorunus", "renkler", "mesajlar", "soz_pozlari", "arili_sozler",
                "kelebekli_sozler", "sarilma_sozu", "spor_sozu", "dans_yazilari", "kiyafetler",
                "kiyafet_ozel", "spora_git", "dov", "kaslar", "yumurta_sozu", "yemek_sozu",
                "noel_sozu")
# karşıdan gelince uygulanabilen eylemler
REMOTE_ACTIONS = {"speak", "hug", "dance", "flex", "kiss", "punch", "mode", "outfit", "gym",
                  "back", "throw", "bye", "flower", "egg"}
# sonradan gelen de görsün diye saklananlar
STATE_ACTIONS = {"outfit", "mode", "gym", "back", "egg"}
COUPLE_GAP = {"saril": 20, "cak": 20, "dans": 30, "yemek": 24, "tir": 32}   # ikili hareketlerde aradaki mesafe
COUPLE_KINDS = ("saril", "opucuk", "cak", "dans", "yemek", "tir", "coskun")
CHASE_GAP = 18                      # Coşkun yakalarken aradaki mesafe
CHASE_GIVE_UP = 400                 # kovalama bir şekilde takılırsa bu kadar kareden sonra bırakır
NOEL_GAP = 54                       # Noel sahnesinde ikisinin arası (ağaç ortada durur)
PUNCH_GAP = 22                      # döverken aradaki mesafe: yumruk tam yüzüne değer
EGG_STATES = ("egg_out", "egg_in", "egg_hatch")
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
# bu bilgisayarın kısa izi: öbür program da bu bilgisayardaysa ikisinden yalnız biri iki
# karakteri birden çizer, öbürü görünmeden çalışır (yoksa ekranda iki kız, iki erkek olur)
MACHINE = hashlib.sha256(("PixelBen|" + (os.environ.get("COMPUTERNAME") or "")
                          + "|" + (os.environ.get("USERNAME") or "")).encode()).hexdigest()[:12]


SPOT_SECONDS = 10                  # bırakılan yer bu kadar sn içinde alınırsa kapısız geçilir
OFFLINE_WAKE = 65                  # uyurken internetim bu kadar sn koparsa kendimi çizerim
                                   # (çizen program da 60 sn sonra beni bırakır)
ROOM_SETTLE = 0.6                  # sunucu iletmeye başlayınca odadakilerin gelmesi için beklenir
REVEAL_MAX = 8                     # oda bilgisi hiç gelmezse açılışta en geç bu kadar sn beklenir
PRESENCE_REFRESH = 120             # sn; varlık bilgisi ara ara yeniden duyurulur (kaçıran olursa)


def spot_path(owner):
    """Bir karakterin ekrandaki yerinin aynı bilgisayardaki programlar arasında bırakıldığı
    geçici dosya (karakteri çizen program değişince kapıdan girip çıkmadan aynı yerde sürsün)."""
    return os.path.join(tempfile.gettempdir(), f"PixelPet_yer_{owner}.json")


def release_spot(c, sender=None, leaving=False):
    """c karakterini artık ben çizmiyorum: yeri (ekrandaki x ortası), onu çizmeye başlayacak
    programa kalsın; o an kapıdan giriyorsa girişin kaçıncı karesinde olduğu da.
    leaving: bırakan program odadan çıkıyor."""
    data = {"cx": c.center_x(), "t": time.time(), "from": sender, "leaving": leaving}
    if c.state == "gym_in":
        data["door"] = c.state_t
    try:
        with open(spot_path(c.owner), "w", encoding="utf-8") as f:
            json.dump(data, f)
    except OSError:
        pass


def peek_spot(owner):
    try:
        data = read_json(spot_path(owner))
    except (OSError, ValueError):
        return None
    fresh = (isinstance(data, dict) and isinstance(data.get("cx"), (int, float))
             and isinstance(data.get("t"), (int, float))
             and 0 <= time.time() - data["t"] <= SPOT_SECONDS)
    return data if fresh else None


def claim_spot(owner):
    """Bırakılmış yeri alır (bkz. release_spot); yoksa ya da bayatsa None."""
    data = peek_spot(owner)
    try:
        os.remove(spot_path(owner))
    except OSError:
        pass
    return data


def plan_room(me, peers):
    """Odadaki programlara bakıp bu programın ne yapacağına karar verir.

    me: {"id", "kr" (karakter: uygulama adı), "pc" (bilgisayar), "since" (açılış zamanı),
         "drawing" (karakterini şu an kendisi çiziyor mu)}; peers: {kimlik: varlık bilgisi}.
    Döner: (iş, öbür_kimlik, bekle)
      ("hide", host, _): karakterimi ben çizmem; host aynı bilgisayarda ikimizi çizen program
                         (None ise karakterimin asıl hâli başka bilgisayarda açık).
      ("draw", partner, bekle): karakterimi çizerim; yanına partner'ı da çizerim. bekle=True ise
                         partner aynı bilgisayarda ve hâlâ kendini çiziyor: çekilince eklenir.
    Kurallar:
      - Bir karakterin asıl hâli, öbür karakterle aynı bilgisayarda olmayıp tek başına açık
        olduğu bilgisayardakidir: sevgilin kendi bilgisayarında açıkken senin bilgisayarındaki
        PixelSevgilim gizlenir, ekranında onun gerçek karakteri görünür (öbür yön de aynı).
      - Aynı bilgisayardaki iki karakteri tek program çizer: o an ekranda olan (ilk açılan)
        çizmeye devam eder, sonradan açılanın karakteri yanına kapıdan gelir.
    """
    def info(pid, v):
        since = v.get("since")
        return {"id": pid,
                "kr": v["kr"] if isinstance(v.get("kr"), str) else "?" + pid,
                "pc": v["pc"] if isinstance(v.get("pc"), str) else "?" + pid,
                "since": since if isinstance(since, (int, float)) else float("inf"),
                "drawing": v.get("drawing") is True}
    insts = [me] + [info(k, v) for k, v in peers.items() if k != me["id"]]
    kinds = {}
    for i in insts:
        kinds.setdefault(i["pc"], set()).add(i["kr"])

    def yields(i):
        return len(kinds[i["pc"]]) > 1 and any(
            j["kr"] == i["kr"] and j["pc"] != i["pc"] and len(kinds[j["pc"]]) == 1
            for j in insts)

    if yields(me):
        return "hide", None, False
    others = [i for i in insts if i["kr"] != me["kr"] and not yields(i)]
    if not others:
        return "draw", None, False
    o = min(others, key=lambda i: (i["pc"] != me["pc"], i["since"], i["id"]))
    if o["pc"] != me["pc"]:
        return "draw", o["id"], False

    def rank(i):
        return (not i["drawing"], i["since"], i["id"])
    if rank(o) < rank(me):
        return "hide", o["id"], False
    return "draw", o["id"], o["drawing"]


def base_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def arg_value(flag):
    if flag in sys.argv:
        i = sys.argv.index(flag)
        if i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return None


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_config(path=None):
    """Exe'nin içindeki config.json + yanındaki config.json (yalnızca aynı uygulamanınsa)."""
    if path:
        return read_json(path)
    bundled = os.path.join(getattr(sys, "_MEIPASS", base_dir()), "config.json")
    beside = os.path.join(base_dir(), "config.json")
    cfg = read_json(bundled) if os.path.exists(bundled) else {}
    if os.path.normcase(beside) != os.path.normcase(bundled) and os.path.exists(beside):
        try:
            ext = read_json(beside)
        except (OSError, ValueError):
            ext = {}
        # yanlışlıkla öbür karakterin config'i yanına konduysa karışmasın
        if ext.get("uygulama_adi", "PixelBen") == cfg.get("uygulama_adi", "PixelBen"):
            cfg.update(ext)
    return cfg


def clean_profile(raw):
    """Karşıdan gelen karakter bilgisini güvenli hâle getirir (bozuk veri çizimi bozmasın)."""
    raw = raw if isinstance(raw, dict) else {}
    prof = {"gorunus": raw.get("gorunus") if isinstance(raw.get("gorunus"), dict) else {}}
    colors = raw.get("renkler") if isinstance(raw.get("renkler"), dict) else {}
    prof["renkler"] = {k: v for k, v in colors.items() if isinstance(v, str) and HEX.match(v)}
    for k in ("mesajlar", "arili_sozler", "kelebekli_sozler", "dans_yazilari", "kiyafetler"):
        v = raw.get(k)
        prof[k] = [x[:200] for x in v if isinstance(x, str)][:60] if isinstance(v, list) else []
    poses = raw.get("soz_pozlari")
    prof["soz_pozlari"] = ({k: v for k, v in poses.items() if isinstance(v, str)}
                           if isinstance(poses, dict) else {})
    for k in ("sarilma_sozu", "spor_sozu", "yumurta_sozu", "yemek_sozu", "noel_sozu"):
        if isinstance(raw.get(k), str):
            prof[k] = raw[k][:200]
    if raw.get("spora_git") in ("spor", "bayil", "yumurta"):
        prof["spora_git"] = raw["spora_git"]
    if raw.get("dov") in ("yumruk", "cicek"):
        prof["dov"] = raw["dov"]
    if raw.get("kaslar") in ("kas", "twerk"):
        prof["kaslar"] = raw["kaslar"]
    special = raw.get("kiyafet_ozel") if isinstance(raw.get("kiyafet_ozel"), dict) else {}
    prof["kiyafet_ozel"] = {}
    for outfit, opts in special.items():
        if outfit not in OUTFITS or not isinstance(opts, dict):
            continue
        clean = {k: v for k, v in opts.items()
                 if (k in ("crop", "puantiye") and isinstance(v, bool))
                 or (k == "alt" and v in BOTTOMS)}
        if isinstance(opts.get("renk"), dict):
            clean["renk"] = {k: v for k, v in opts["renk"].items()
                             if isinstance(v, str) and HEX.match(v)}
        prof["kiyafet_ozel"][outfit] = clean
    return prof


# ====================================================================== karakter

class Character:
    """Ekrandaki tek bir piksel karakter: bu bilgisayarınki (local) ya da karşıdan gelen.

    act_* metotları "eylem"lerdir: burada yapılınca karşıya da gönderilir, karşıdan
    gelince de aynen burada oynatılır.
    """

    def __init__(self, app, profile, owner, local, outfit=None):
        self.app, self.root, self.dpi = app, app.root, app.dpi
        self.cfg, self.owner, self.local = profile, owner, local
        self.look = profile.get("gorunus") or {}
        self.tear = self.look.get("kas_yirtma", True)
        self.twerk = profile.get("kaslar") == "twerk"   # "Kaslar" yerine twerk atar
        self.alive = True

        self.win = win = tk.Toplevel(self.root)
        win.withdraw()
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.attributes("-transparentcolor", KEY)
        win.config(bg=KEY)
        self.label = tk.Label(win, bg=KEY, bd=0, highlightthickness=0)
        self.label.pack()
        self.pals = {}
        self.cache = OrderedDict()
        self.bubble = Bubble(self.root, self.dpi)

        self.state, self.mode = "idle", None    # mode: None | "tv" | "sleep" | "beat"
        self.t = self.state_t = self.timer = 0
        self.vx = self.vy = 0.0
        self.target_x = None
        self.walk_then, self.walk_speed = None, 0
        self.hold = 0                            # bu kadar tick kendiliğinden gezinmesin
        self.look_dir = (0, 0)
        # kayıtlı kıyafet bu karakterin listesinde yoksa (ör. config değişti) ilk kıyafete dön
        self.outfit = outfit if outfit in self.outfits() else self.outfits()[0]
        self.drag = None
        self.hidden = False
        self.ghost = False                       # çalışır ama hiç görünmez (öbür program çiziyor)
        self.locked = False                      # Noel sahnesi sürüyor: hiçbir şey bölemez
        self.pc = MACHINE if local else None     # programı hangi bilgisayarda (varlık bilgisinden)
        self.bees = 0                            # arıların kalan süresi (tick)
        self.flies = 0                           # kelebeklerin kalan süresi (tick)
        self.return_job = None
        self.wake_job = None                     # bayılınca kendiliğinden ayılma zamanlayıcısı
        self.away_kind = "gym"                   # nasıl gitti: "gym" (kapıdan) / "egg" (düştü)
        self.kiss_target = None
        self.punch_target = None                 # dövmeye gittiği / yumruğu inecek olan
        self.punch_tries = 0                     # o yer değiştirirse yeniden yanına gitme hakkı
        self.chase_target = None                 # Coşkun: kovaladığı
        self.chaser = None                       # Coşkun: onu kovalayan
        self.flee_x = None                       # kaçarken gittiği köşe
        self.run_speed = 0                       # kovalarken / kaçarken kare başına adım
        self.pose_now = None                     # en son çizilen poz (sansür mozaiği için)
        self.grids = {}
        self.on_gone = None                      # kapıdan çıkıp tamamen gidince çağrılır
        self.x = self.y = 0
        self.set_size(app.size_name)
        win.update_idletasks()
        make_tool_window(win)

        self.label.bind("<ButtonPress-1>", self.on_press)
        self.label.bind("<B1-Motion>", self.on_motion)
        self.label.bind("<ButtonRelease-1>", self.on_release)
        self.label.bind("<Double-Button-1>", self.on_double)
        self.label.bind("<Button-3>", lambda e: app.show_menu(self, e))

    # ------------------------------------------------------------ yardımcılar
    def words(self):
        return self.cfg.get("mesajlar") or DEFAULT_WORDS

    def outfits(self):
        names = [k for k in (self.cfg.get("kiyafetler") or []) if k in OUTFITS]
        return names or DEFAULT_OUTFITS

    def dance_text(self):
        return random.choice(self.cfg.get("dans_yazilari") or ["pırtık pırtık pırtık caaan"])

    def say(self, s, ms=4500, marquee=False, sound="konus"):
        if self.hidden or self.ghost:
            return
        self.bubble.show(s, *self.head_anchor(), ms=ms, marquee=marquee)
        if s in self.cfg.get("arili_sozler", []):       # ör. "Arı Prensesim" -> arılar uçar
            self.bees = max(self.bees, ms // TICK)
            sound = "viz" if sound == "konus" else sound
        if s in self.cfg.get("kelebekli_sozler", []):   # "Aşk Kelebeğim" -> kelebekler
            self.flies = max(self.flies, ms // TICK)
            sound = "cin" if sound == "konus" else sound
        if sound:
            self.app.sounds.play(sound)

    def speak(self, msg=None, interrupt=True):
        """Bir söz söyler ve o söze özel pozu verir (config'teki soz_pozlari)."""
        msg = msg or random.choice(self.words())
        pose = self.cfg.get("soz_pozlari", {}).get(msg, "wave")
        if pose not in PHRASE_POSES:
            pose = "wave"
        can_pose = self.mode not in SCENE_MODES and not self.busy()
        if can_pose and (interrupt or self.state == "idle"):
            self.set_state(pose, 30 if pose == "wave" else 70)
        self.say(msg)

    def busy(self):
        """Kapıdan girip çıkarken tıklamalar ve menü çalışmaz."""
        return self.locked or self.state in ("gym_out", "gym_in", "away") + EGG_STATES

    def head_anchor(self):
        lying = SNIFF_FAINT + FAINT_DIZZY if self.state == "tirlandi" else FAINT_DIZZY
        if self.state in ("faint", "tirlandi") and self.state_t >= lying:   # yerde yatıyor
            return self.x + 34 * self.scale, self.y + (LIE_Y + 4) * self.scale
        top_of_head = (OY + (3 if self.state in ("tv", "sleep") else 0)) * self.scale
        return self.x + self.w / 2, self.y + top_of_head

    def center_x(self):
        return self.x + self.w / 2

    def face(self, other):
        self.look_dir = (1 if other.center_x() > self.center_x() else -1, 0)

    def set_size(self, name):
        self.scale = max(1, round(SIZES.get(name, 3) * self.dpi))
        self.w, self.h = W * self.scale, H * self.scale
        self.cache.clear()
        self.cache_max = min(150, max(40, CACHE_BYTES // (self.w * self.h * 4)))

    def keep_inside(self):
        left, _, right, _ = self.area()
        s = self.scale
        self.x = min(max(self.x, left - MARGIN_L * s), right - self.w + MARGIN_R * s)
        self.y = self.ground_y()

    def area(self):
        return work_area(self.x + self.w / 2, self.y + self.h / 2, self.root)

    def ground_y(self):
        return self.area()[3] - FOOT_ROW * self.scale

    def place(self):
        geo = f"{self.w}x{self.h}+{int(self.x)}+{int(self.y)}"
        if geo != getattr(self, "_geo", None):
            self._geo = geo
            self.win.geometry(geo)

    def outfit_now(self):
        return "pijama" if self.state == "sleep" else self.outfit   # uyurken pijama giyer

    def style_for(self, outfit):
        """(palet, görünüş): config'teki renkler ve kıyafete özel ayarlar dahil."""
        if outfit not in self.pals:
            colors, look = outfit_style(self.cfg, outfit)
            self.pals[outfit] = (palette(colors), look)
        return self.pals[outfit]

    def image_for(self, pose):
        """Kareyi çizer; son kullanılan cache_max kare bellekte tutulur (LRU)."""
        outfit = self.outfit_now()
        key = (pose, outfit)
        img = self.cache.get(key)
        if img is not None:
            self.cache.move_to_end(key)
            return img
        grid = render(pose, *self.style_for(outfit))
        base = tk.PhotoImage(width=W, height=H)
        base.put(" ".join("{" + " ".join(c or KEY for c in row) + "}" for row in grid.px))
        img = self.cache[key] = base.zoom(self.scale, self.scale)
        if len(self.cache) > self.cache_max:
            self.cache.popitem(last=False)
        return img

    def grid_now(self):
        """Ekrandaki karenin renk matrisi (sansür mozaiği bunu bulanıklaştırır)."""
        pose = self.pose_now
        if pose is None:
            return None
        key = (pose, self.outfit_now())
        grid = self.grids.get(key)
        if grid is None:
            if len(self.grids) > 40:
                self.grids.clear()
            grid = self.grids[key] = render(pose, *self.style_for(key[1]))
        return grid

    def rest_state(self):
        return self.mode if self.mode in SCENE_MODES else "idle"

    def set_state(self, state, duration=0):
        if self.state == "twerk" and self.state_t < TWERK_END and state != "twerk":
            self.app.sounds.stop()                    # twerk yarıda kalırsa ritim de sussun
        self.state, self.state_t, self.timer = state, 0, duration
        if state != "walk":
            self.walk_then = None
        if state != "dance" and self.bubble.scroll:   # dans bitince kayan yazı ve müzik de gitsin
            self.bubble.hide()
            self.app.sounds.stop()
        if state == "tv":
            left, _, right, _ = self.area()
            self.look_dir = (-1 if self.x + self.w / 2 > (left + right) / 2 else 1, 0)

    def set_mode(self, mode):
        self.mode = mode
        self.set_state(self.rest_state())
        if self.wake_job:
            self.root.after_cancel(self.wake_job)
            self.wake_job = None
        if mode == "faint":
            # sahibi 10 dk sonra "ayıldı" diye haber verir; karşıdaki kopya haber gelmezse diye yedek
            minutes = FAINT_MINUTES if self.local else FAINT_MINUTES + 1
            self.wake_job = self.root.after(int(minutes * 60000), self.auto_wake)

    def auto_wake(self):
        self.wake_job = None
        if self.mode == "faint":
            if self.local:
                self.app.perform(self, "mode", m=None)
            else:
                self.set_mode(None)

    def leave_scene(self):
        if self.mode in SCENE_MODES:
            self.mode = None

    def walk_to(self, x, then=None):
        """Hızlıca x'e yürür (en fazla ~2 sn), varınca then() çağrılır."""
        self.target_x = x
        self.walk_speed = max(2 * self.scale, abs(x - self.x) / 30)
        self.set_state("walk")
        self.walk_then = then

    def show(self):
        pose = pose_for(self.state, self.state_t, self.look_dir, self.tear)
        self.label.config(image=self.image_for(pose))
        self.place()
        self.win.deiconify()
        force_topmost(self.win)

    def take_spot(self, spot):
        """Aynı bilgisayardaki öbür programın az önce çizdiği yerden kapısız sürer (bkz.
        release_spot); o kapıdan giriyorduysa giriş kaldığı kareden devam eder."""
        self.x = spot["cx"] - self.w / 2
        door = spot.get("door")
        if type(door) is int and door >= 0:
            t = door + max(0, int((time.time() - spot["t"]) * 1000 / TICK))
            if t < GYM_FRAMES - 1:
                self.set_state("gym_in", GYM_FRAMES - t)
                self.state_t = t

    def destroy(self):
        self.alive = False
        for job in (self.return_job, self.wake_job):
            if job:
                self.root.after_cancel(job)
        self.return_job = self.wake_job = None
        self.bubble.destroy()
        self.win.destroy()

    # ------------------------------------------------------------ fare
    def on_press(self, e):
        if self.app.menu.visible:                      # menü açıkken karaktere dokununca kapansın
            self.app.menu.close()
        if self.busy():
            return
        self.drag = {"ox": e.x_root - self.x, "oy": e.y_root - self.y,
                     "sx": e.x_root, "sy": e.y_root, "moved": False,
                     "hist": [(time.time(), e.x_root, e.y_root)]}

    def on_motion(self, e):
        d = self.drag
        if not d:
            return
        if not d["moved"]:
            if abs(e.x_root - d["sx"]) + abs(e.y_root - d["sy"]) < 6:
                return
            d["moved"] = True
            self.app.menu.close()
            self.set_state("drag")
        # ekrandan çıkmasın: karakter monitörün içinde kalır
        s = self.scale
        left, top, right, bottom = work_area(e.x_root, e.y_root, self.root)
        self.x = min(max(e.x_root - d["ox"], left - MARGIN_L * s), right - self.w + MARGIN_R * s)
        self.y = min(max(e.y_root - d["oy"], top - MARGIN_T * s), bottom - FOOT_ROW * s)
        now = time.time()
        d["hist"] = [h for h in d["hist"] if now - h[0] < 0.12] + [(now, e.x_root, e.y_root)]
        self.place()

    def on_release(self, e):
        d, self.drag = self.drag, None
        if not d:
            return
        if not d["moved"]:
            self.on_click(e)
            return
        (t0, x0, y0), (t1, x1, y1) = d["hist"][0], d["hist"][-1]
        dt = max(t1 - t0, 0.016)
        limit = 20 * self.scale
        vx = max(-limit, min(limit, (x1 - x0) / dt * TICK / 1000))
        vy = max(-limit, min(limit, (y1 - y0) / dt * TICK / 1000))
        # hız ekran ölçeğinden bağımsız gönderilir; öbür ekranda da aynı hızla fırlar
        self.app.perform(self, "throw", vx=round(vx / self.scale, 3), vy=round(vy / self.scale, 3))

    def on_click(self, e):
        if self.mode == "beat":
            self.app.perform(self, "punch", r=e.x >= (OX + 16) * self.scale)
        else:
            self.app.perform(self, "speak", m=random.choice(self.words()), i=True)

    def on_double(self, e):
        if self.busy():
            return
        if self.mode == "beat":
            self.on_click(e)
        else:
            self.app.perform(self, "hug")

    # ------------------------------------------------------------ eylemler (iki ekranda da)
    def act_speak(self, m, i=True):
        if isinstance(m, str) and m:
            self.speak(m[:300], interrupt=bool(i))

    def act_hug(self):
        self.leave_scene()
        self.set_state("love", 70)
        self.say(self.cfg.get("sarilma_sozu", "VİİİİİİK"), 3500, sound="viik")

    def act_dance(self, m=None):
        self.dance(m if isinstance(m, str) and m else self.dance_text())

    def dance(self, text, silent=False):
        """Dans eder; uzun şarkı sözü balonda baştan sona kayana kadar sürer."""
        text = text[:200]
        ticks = max(110, self.bubble.marquee_ticks(text, TICK) + 15)
        self.leave_scene()
        self.set_state("dance", ticks)
        if not silent:
            bee = text in self.cfg.get("arili_sozler", [])
            self.say(text, ms=ticks * TICK, marquee=True, sound=None)
            self.app.sounds.play("vizdans" if bee else "dans", loop=ticks > 110)

    def act_flex(self):
        self.leave_scene()
        if self.twerk:
            self.set_state("twerk", TWERK_FRAMES)
        else:
            self.set_state("flex", 85)

    def act_kiss(self):
        """Öpücük atar: kalp ağzından fare imlecine uçar."""
        self.leave_scene()
        self.kiss_target = None
        px, _ = self.root.winfo_pointerxy()
        self.set_state("kissR" if px >= self.x + self.w / 2 else "kissL", 40)

    def kiss_at(self, target):
        """Öpücüğü öbür karaktere atar."""
        self.leave_scene()
        self.set_state("kissR" if target.center_x() > self.center_x() else "kissL", 40)
        self.kiss_target = target

    def launch_kiss(self):
        if self.ghost:
            self.kiss_target = None
            return
        s = self.scale
        start = (self.x + (OX + 16) * s, self.y + (OY + 16) * s)
        target, self.kiss_target = self.kiss_target, None
        if target and target.alive and not target.hidden:
            end = (target.x + (OX + 16) * target.scale, target.y + (OY + 14) * target.scale)

            def arrive():
                self.app.sounds.play("pop")
                target.kissed(self)
        else:
            end = self.root.winfo_pointerxy()
            if abs(end[0] - start[0]) + abs(end[1] - start[1]) < 80 * self.dpi:
                end = (start[0], start[1] - 150 * self.dpi)    # imleç çok yakınsa yukarı uçsun

            def arrive():
                self.app.sounds.play("pop")
        self.app.sounds.play("opucuk")
        FlyingHeart(self.root, start, end, s, on_arrive=arrive)

    def kissed(self, by):
        """Öpücük gelince utanıp ellerini yanaklarına koyar."""
        if (not self.alive or self.hidden or self.busy() or self.drag
                or self.state in ("fall", "drag")):
            return
        self.leave_scene()
        self.face(by)
        self.set_state("yanak", 40)

    def act_flower(self, k=0):
        """Çiçek atılır: öbür karakter ekrandaysa o atar, yoksa yukarıdan süzülerek gelir."""
        if self.hidden or not isinstance(k, int):
            return
        k %= len(FLOWER_COLORS)
        thrower = self.app.other(self)
        if (not thrower or thrower.hidden or thrower.busy() or thrower.drag
                or thrower.state in ("fall", "drag")):
            self.fly_flower(k, None)
            return
        thrower.leave_scene()
        thrower.set_state("atR" if self.center_x() > thrower.center_x() else "atL", 16)
        thrower.hold = max(thrower.hold, 40)
        self.root.after(4 * TICK, lambda: self.fly_flower(k, thrower))

    def fly_flower(self, k, thrower):
        if not self.alive or self.hidden or self.ghost:
            return
        s = self.scale
        end = (self.x + (OX + 16) * s, self.y + (OY + 22) * s)
        if thrower and thrower.alive and not thrower.hidden:
            ts = thrower.scale
            hand = OX + (27 if thrower.state == "atR" else 4)     # uzanan elin yeri
            start = (thrower.x + hand * ts, thrower.y + (OY + 22) * ts)
            arc = True
        else:
            _, top, _, _ = self.area()
            start = (end[0] + random.uniform(-120, 120) * self.dpi, top - 20 * self.dpi)
            arc = False
        rows, colors = flower_sprite(k)
        self.app.sounds.play("pop")
        FlyingHeart(self.root, start, end, s, rows=rows, colors=colors, burst=False, arc=arc,
                    on_arrive=lambda: self.got_flower(k, thrower))

    def got_flower(self, k, thrower):
        """Çiçeği yakalayıp koklar (uyuyor ya da baygınsa sadece ses gelir)."""
        if not self.alive or self.hidden:
            return
        self.app.sounds.play("cin")
        if (self.mode in SCENE_MODES or self.busy() or self.drag
                or self.state in ("fall", "drag")):
            return
        if thrower and thrower.alive:
            self.face(thrower)
        self.set_state(f"cicekli{k}", 45)

    def get_burger(self):
        """İkili yemekte hamburgeri yukarıdan eline düşer."""
        if not self.alive or self.hidden or self.ghost or self.state != "yemek_bekle":
            return
        s = self.scale
        end = (self.x + (OX + 16) * s, self.y + (OY + 21) * s)
        _, top, _, _ = self.area()
        start = (end[0] + random.uniform(-60, 60) * self.dpi, top - 20 * self.dpi)
        rows, colors = burger_sprite()
        self.app.sounds.play("pop")
        FlyingHeart(self.root, start, end, s, rows=rows, colors=colors, burst=False, arc=False,
                    on_arrive=self.got_burger)

    def got_burger(self):
        if self.alive and not self.hidden and self.state == "yemek_bekle":
            self.set_state("burger", BURGER_FRAMES)
            self.hold = max(self.hold, BURGER_FRAMES + 20)

    def act_punch(self, r):
        """Döv: kız (menüsünde Döv yerine Çiçek olan) da ekrandaysa yanına gelip yumruğu o atar;
        Pixel Ben ona hiç vurmaz. Yoksa karakterin sağına tıklanırsa (r) sağdan, soluna
        tıklanırsa soldan eldiven gelir."""
        beater = self.app.other(self)
        if beater and beater.cfg.get("dov") == "cicek" and beater.can_punch(self):
            beater.punch(self, r)
        else:
            self.set_state("punchR" if r else "punchL", 28)

    def can_punch(self, target):
        """Öbürünü dövmeye gidebilir mi: ikisi de ekranda, aynı monitörde ve bu serbest."""
        return (self.alive and target.alive and not (self.hidden or self.ghost or target.hidden)
                and not self.busy() and not self.drag and self.state not in ("fall", "drag")
                and self.area() == target.area())

    def punch(self, target, r, tries=2):
        """Öbür karakteri döver: yanına gider, yumruğunu yüzüne indirir. Art arda tıklanırsa
        yumruklar birbirini bölmez; her yumruk indikten sonra yenisi atılır."""
        if self.punch_target is target and (
                (self.state in ("vurL", "vurR") and self.state_t < PUNCH_HIT)
                or (self.state == "walk" and self.walk_then == self.throw_punch)):
            return                              # önceki yumruk henüz inmedi
        self.leave_scene()
        self.drag = None
        self.punch_target, self.punch_tries = target, tries
        target.hold = max(target.hold, 80)      # dövülecek olan bu arada gezinmeye kalkmasın
        if target.state == "walk" and target.walk_then is None:
            target.set_state("idle")
        s = self.scale
        left, _, right, _ = target.area()
        dx = self.center_x() - target.center_x()
        side = (1 if dx > 0 else -1) if abs(dx) >= 2 * s else (1 if r else -1)
        tx = target.x + side * PUNCH_GAP * s
        if not left - MARGIN_L * s <= tx <= right - self.w + MARGIN_R * s:
            tx = target.x - side * PUNCH_GAP * s    # o yanında yer yoksa öbür yanına geçer
        if abs(tx - self.x) <= 2 * s:
            self.throw_punch()
        else:
            self.walk_to(tx, then=self.throw_punch)

    def throw_punch(self):
        """Dövülecek olanın yanında: yumruğu savurur, PUNCH_HIT karesinde yüzüne iner."""
        target = self.punch_target
        if (not target or not self.can_punch(target) or target.busy() or target.drag
                or target.state in ("fall", "drag")):
            self.punch_target = None
            return
        if abs(abs(self.center_x() - target.center_x()) - PUNCH_GAP * self.scale) > 4 * self.scale:
            # dövülecek olan bu arada başka yere taşındı: yeniden yanına gider
            if self.punch_tries > 0:
                self.punch(target, True, self.punch_tries - 1)
            else:
                self.punch_target = None
            return
        self.face(target)
        self.set_state("vurR" if target.center_x() > self.center_x() else "vurL", PUNCH_FRAMES)
        self.hold = max(self.hold, PUNCH_FRAMES + 30)
        target.hold = max(target.hold, 40)

    def land_punch(self):
        """Yumruk iner: dövülen, vurulduğu yandan sersemler (eldivensiz)."""
        target, self.punch_target = self.punch_target, None
        if (not target or not target.alive or target.hidden or target.busy() or target.drag
                or target.state in ("fall", "drag")):
            return
        target.set_state("hitR" if self.state == "vurL" else "hitL", HIT_FRAMES)
        target.hold = max(target.hold, HIT_FRAMES + 20)
        self.app.sounds.play("yumruk")

    def act_mode(self, m=None):
        if m is None or m in SCENE_MODES:
            self.set_mode(m)

    def act_outfit(self, o):
        if o in OUTFITS:
            old, self.outfit = self.outfit, o
            self.app.sounds.play("pop")
            if self.local:
                self.app.save_settings()
            self.app.outfit_changed(self, old)

    def act_throw(self, vx, vy):
        if self.busy() or self.hidden:
            return
        s = self.scale
        limit = 20 * s
        self.vx = max(-limit, min(limit, float(vx) * s))
        self.vy = max(-limit, min(limit, float(vy) * s))
        self.set_state("fall")

    def act_gym(self):
        """Arkasında kapı açılır, içeri girer; 10 dk sonra aynı kapıdan geri gelir."""
        if self.busy():
            return
        self.mode = None
        self.bees = self.flies = 0
        self.away_kind = "gym"
        self.set_state("gym_out", GYM_FRAMES)
        self.say(self.cfg.get("spor_sozu", "10 dk sonra gelicem"), 3000, sound="kapi")

    def act_egg(self):
        """"Ben yumurtayım!" der, yumurtaya dönüşüp ekranın altından düşer;
        10 dk sonra gökten yumurta olarak düşer, kabuğu kırıp çıkar."""
        if self.busy() or self.hidden:
            return
        self.mode = None
        self.bees = self.flies = 0
        self.drag = None
        self.away_kind = "egg"
        self.vx = self.vy = 0.0
        self.set_state("egg_out")
        self.say(self.cfg.get("yumurta_sozu", "Ben yumurtayım!"), 2600)

    def egg_step(self):
        """Yumurtanın düşüşü: giderken ekranın altından çıkar, gelirken gökten yere iner."""
        s = self.scale
        if self.state == "egg_out":
            if self.state_t < EGG_DROP:
                return
            if self.state_t == EGG_DROP:
                self.vy = -3.0 * s                      # önce minik bir zıplama
            self.vy += 0.45 * s
            self.y += self.vy
            _, _, _, bottom = self.area()
            if self.y > bottom + 70 * self.dpi:          # görev çubuğunun da altına indi
                self.go_away()
            return
        self.vy += 0.45 * s                             # egg_in: gökten düşüyor
        self.y += self.vy
        ground = self.ground_y()
        if self.y >= ground:
            self.y = ground
            if self.vy > 9 * s:                         # yere çarpınca bir kez seker
                self.vy = -self.vy * 0.3
                self.app.sounds.play("kapat")
            else:
                self.vy = 0.0
                self.set_state("egg_hatch", EGG_HATCH_FRAMES)

    def act_back(self):
        if self.state == "away":
            self.come_back()

    def act_bye(self):
        """Karşı taraf kapatıyor: son sözünü söyler (kapıdan çıkışı bağlantı kopunca olur)."""
        if not self.local:
            self.mode = None
            self.speak(self.words()[0])

    # ------------------------------------------------------------ gidiş / geliş
    def go_away(self):
        self.hidden = True
        self.bubble.hide()
        self.win.withdraw()
        self.set_state("away")
        if self.on_gone:                       # karşı taraf kapandı: tamamen gidiyor
            gone, self.on_gone = self.on_gone, None
            gone()
            return
        # karşıdan gelen karakterin dönüşünü normalde sahibi bildirir; haber gelmezse diye yedek
        minutes = GYM_MINUTES if self.local else GYM_MINUTES + 5
        self.return_job = self.root.after(int(minutes * 60000), self.auto_return)

    def auto_return(self):
        self.return_job = None
        if self.state == "away":
            if self.local:
                self.app.perform(self, "back")
            else:
                self.come_back()

    def come_back(self):
        if self.return_job:
            self.root.after_cancel(self.return_job)
            self.return_job = None
        self.hidden = False
        if self.away_kind == "egg":                     # gökten yumurta olarak düşer
            self.away_kind = "gym"
            _, top, _, _ = self.area()
            self.y = top - self.h
            self.vy = 0.0
            self.set_state("egg_in")
            self.reveal_window("egg_in", "dusus")
            return
        self.y = self.ground_y()
        self.set_state("gym_in", GYM_FRAMES)
        self.reveal_window("gym_in", "kapi")

    def reveal_window(self, state, sound):
        """Kapıdan / gökten gelişte pencereyi gösterir (görünmeden çalışıyorsa göstermez)."""
        if self.ghost:
            return
        self.label.config(image=self.image_for(pose_for(state, 0)))
        self.place()
        self.win.deiconify()
        force_topmost(self.win)
        self.app.sounds.play(sound)

    def arrive(self, x):
        """Ekrana geliş (açılışta ve karşı taraf bağlanınca): yerden bir kapı çıkar, karakter
        oradan girer."""
        self.x = x
        self.hidden = True
        self.state = "away"
        self.away_kind = "gym"
        self.come_back()

    def leave(self, on_gone):
        """Karşı taraf gidince: kapıdan girip kaybolur."""
        self.on_gone = on_gone
        if self.hidden:
            self.go_away()
            return
        self.mode = None
        self.bees = self.flies = 0
        self.drag = None
        if self.state != "gym_out":
            self.set_state("gym_out", GYM_FRAMES)

    # ------------------------------------------------------------ döngü
    def fall_step(self):
        """Yerçekimi + tavana, sağa, sola ve yere çarpınca sekme."""
        s = self.scale
        self.vy += 0.35 * s
        self.x += self.vx
        self.y += self.vy
        self.vx *= 0.985
        left, top, right, _ = self.area()
        if self.x + MARGIN_L * s < left:
            self.x, self.vx = left - MARGIN_L * s, abs(self.vx) * 0.7
        elif self.x + self.w - MARGIN_R * s > right:
            self.x, self.vx = right - self.w + MARGIN_R * s, -abs(self.vx) * 0.7
        if self.y + MARGIN_T * s < top:
            self.y, self.vy = top - MARGIN_T * s, abs(self.vy) * 0.6
        ground = self.ground_y()
        if self.y >= ground:
            self.y = ground
            if self.vy > 5 * s:                       # yerden de bir sekme
                self.vy = -self.vy * 0.45
            else:
                self.vx = self.vy = 0.0
                self.set_state("land", 6)

    def timed_sounds(self):
        """Animasyonun belli karelerinde çalan sesler."""
        s, t = self.state, self.state_t
        cue = {("punchR", 2): "yumruk", ("punchL", 2): "yumruk", ("flex", 5): "yirtil",
               ("flex", 10): "tada", ("gym_out", 38): "kapat", ("gym_in", 44): "kapat",
               ("kalp", 1): "cin", ("cakR", HIGHFIVE_HIT): "cak",
               ("faint", FAINT_DIZZY): "kapat", ("twerk", TWERK_START): "twerk",
               ("twerk", TWERK_END): "tada", ("osur", FART_AT): "osur",
               ("tirlandi", SNIFF_FAINT + FAINT_DIZZY): "kapat", ("egg_out", EGG_SHELL): "pop",
               ("egg_out", EGG_DROP): "dusus", ("egg_hatch", 0): "kapat",
               ("egg_hatch", EGG_CRACK): "catla", ("egg_hatch", EGG_OPEN): "tada"}.get((s, t))
        if s == "burger" and t < BURGER_BITE * BURGER_BITES and t % BURGER_BITE == 8:
            cue = "isir"
        if cue == "yirtil" and not self.tear:
            cue = None
        if cue:
            self.app.sounds.play(cue)

    def following(self):
        return self.local and self.app.follow

    def walk_step(self):
        if self.walk_then is None and self.following():
            self.follow_target()
        dx = self.target_x - self.x
        if self.walk_then is not None:
            step = self.walk_speed
        else:
            step = self.scale * (2 if self.following() and abs(dx) > 120 * self.scale else 1)
        self.x += min(abs(dx), step) * (1 if dx > 0 else -1)
        self.look_dir = (1 if dx > 0 else -1, 0)
        if abs(dx) <= step:
            then = self.walk_then
            self.set_state("idle")
            if then:
                then()

    def flee_step(self):
        """Coşkun'dan kaçış: irkilir, sonra köşeye koşar; varınca köşede titrer."""
        if self.state_t < FLEE_STARTLE:
            return
        dx = self.flee_x - self.x
        step = self.run_speed
        self.x += min(abs(dx), step) * (1 if dx > 0 else -1)
        if abs(dx) <= step:
            self.set_state("kose", CORNER_FRAMES)
            if self.chaser:
                self.face(self.chaser)

    def chased(self):
        c = self.chaser
        return bool(c and c.alive and c.state == "kovala" and c.chase_target is self)

    def chase_step(self):
        """Coşkun: önce sırıtır, sonra kaçanın peşinden koşar; köşeye sıkışınca yakalar."""
        t = self.chase_target
        if (not t or not t.alive or t.hidden or self.hidden or t.drag or t.chaser is not self
                or t.state not in ("kac", "kose") or self.state_t > CHASE_GIVE_UP):
            self.chase_target = None
            self.set_state("idle")
            return
        if self.state_t < CHASE_WAIT:
            self.face(t)
            return
        way = 1 if t.center_x() >= self.center_x() else -1
        goal = t.x - way * CHASE_GAP * self.scale
        dx = goal - self.x
        step = self.run_speed
        self.look_dir = (way, 0)
        if abs(dx) <= step and t.state == "kose":
            self.x = goal
            self.app.caught(self, t)
            return
        self.x += min(abs(dx), step) * (1 if dx > 0 else -1)

    def step(self):
        if self.state == "away":
            return
        self.t += 1
        self.state_t += 1
        if self.hold:
            self.hold -= 1
        s = self.state
        if s == "fall":
            self.fall_step()
        elif s in ("egg_out", "egg_in"):
            self.egg_step()
            if self.state == "away":                    # ekrandan çıktı
                return
        elif s == "walk":
            self.walk_step()
        elif s == "kac":
            self.flee_step()
        elif s == "kovala":
            self.chase_step()
        elif s == "kose" and not self.chased():        # kovalayan vazgeçti: titremeyi bırakır
            self.set_state(self.rest_state())
        elif self.timer:
            self.timer -= 1
            if s in ("kissL", "kissR") and self.state_t == KISS_LAUNCH:
                self.launch_kiss()
            elif s in ("vurL", "vurR") and self.state_t == PUNCH_HIT:
                self.land_punch()
            if not self.timer:
                if s == "gym_out":
                    self.go_away()
                else:
                    self.set_state(self.rest_state())
        elif s == "idle":
            self.idle_behaviour()
        self.timed_sounds()
        if self.hidden or self.ghost:
            return
        if self.state not in ("drag", "fall", "egg_out", "egg_in"):
            self.y = self.ground_y()
            if self.state == "noel":                    # Noel'de zıplar
                self.y -= noel_lift(self.state_t) * self.scale
        pose = pose_for(self.state, self.state_t, self.look_dir, self.tear)
        if self.bees:
            self.bees -= 1
            pose = pose._replace(fx=pose.fx + bee_fx(self.t))
        if self.flies:
            self.flies -= 1
            pose = pose._replace(fx=pose.fx + butterfly_fx(self.t))
        if (self.outfit_now() == "forma" and pose.arms == "down" and pose.prop is None
                and not pose.chair and pose.door is None and not pose.lie):
            pose = pose._replace(prop=f"flag{(self.t // 4) % 2}")   # formalıyken bayrak
        self.pose_now = pose
        self.label.config(image=self.image_for(pose))
        self.place()
        if self.bubble.visible:
            self.bubble.follow(*self.head_anchor())

    def follow_target(self):
        """Peşimden gel modu: imlecin altına doğru yürür."""
        px, _ = self.root.winfo_pointerxy()
        left, _, right, _ = self.area()
        target = min(max(px - self.w / 2, left), right - self.w)
        if abs(target - self.x) > 20 * self.scale:
            self.target_x = target
            return True
        center = self.x + self.w / 2
        self.look_dir = (1 if px > center + 10 else (-1 if px < center - 10 else 0), 0)
        return False

    def idle_behaviour(self):
        menu_open = self.app.menu.visible
        if self.hold:
            return
        if self.following() and not menu_open:
            if self.follow_target():
                self.set_state("walk")
            return
        if self.state_t % 40 == 0 and random.random() < 0.35:
            self.look_dir = (random.choice((-1, 0, 0, 1)), 0)
        if (self.app.wander and not menu_open and self.state_t > 80
                and random.random() < 0.012):
            left, _, right, _ = self.area()
            target = self.x + random.uniform(-70, 70) * self.scale
            target = min(max(target, left), right - self.w)
            if abs(target - self.x) > 12 * self.scale:
                self.target_x = target
                self.set_state("walk")


# ====================================================================== uygulama

class App:
    def __init__(self, cfg):
        self.cfg = cfg
        self.name = winutil.APP_NAME
        self.settings_path = os.path.join(os.environ.get("APPDATA", base_dir()), self.name,
                                          "ayarlar.json")
        self.settings = self.load_settings()
        first_run = not self.settings
        self.my_id = self.settings.get("kimlik") or os.urandom(6).hex()

        self.root = root = tk.Tk()
        root.withdraw()                         # karakterler kendi pencerelerinde
        root.title(self.name)
        self.dpi = root.winfo_fpixels("1i") / 96
        self.menu = RadialMenu(root, self.dpi)
        self.sounds = Sounds(self.settings.get("ses", True))
        self.signal = ShowSignal()
        self.size_name = self.settings.get("boyut", "orta")
        if self.size_name not in SIZES:
            self.size_name = "orta"
        self.wander = self.settings.get("gezinme", True)
        self.follow = self.settings.get("takip", False)
        self.online = self.settings.get("baglanti", True)
        self.next_tick = None

        self.me = me = Character(self, self.profile(), self.my_id, local=True,
                                 outfit=self.settings.get("kiyafet", "gunluk"))
        _, top, right, _ = work_area(root.winfo_screenwidth() // 2, 10, root)
        me.x, me.y = right - me.w - int(30 * self.dpi), top
        me.y = me.ground_y()
        self.partner = None                     # karşı bilgisayardan gelen karakter
        self.dormant = False                    # aynı bilgisayardaki öbür program ikimizi çiziyor
        self.revealed = False
        # aynı bilgisayardaki öbür programdan gelen haberler: "kapan" ve "karakterini sen çiz"
        self.close_signal = NamedSignal(f"PixelPet_kapat_{self.my_id}")
        self.handover_signal = NamedSignal(f"PixelPet_devral_{self.my_id}")
        self.retired = set()                    # kapanırken karakterimi bana devreden program
        self.quitting = False
        self.since = time.time()                # aynı bilgisayarda kimin çizeceği için
        self.started = time.monotonic()
        self.peers = {}                         # odadaki öbür programlar (çevrimiçi)
        self.host_id = None                     # uykudayken beni çizen program
        self.wake_at = None                     # çizen çekilince uyanmak için son an
        self.offline_at = None                  # uyurken internetimin koptuğu an
        self.presence_at = 0.0                  # varlığımı en son duyurduğum an
        self.leaving = []                       # kapıdan çıkıp gitmekte olanlar
        self.noel = None                        # süren Noel sahnesi
        self.censor = None                      # Coşkun yakalayınca gelen sansür
        self.partner_lost_at = None
        self.net = None
        self.save_settings()                    # kimlik ilk açılışta kaydedilsin

        # .exe olarak her açılışta başlangıç kaydını exe'nin şu anki yerine güncelle
        # (taşınsa bile bilgisayar açılınca gelsin; Görev Yöneticisi'nden kapatılırsa kapalı kalır)
        if getattr(sys, "frozen", False) and "--deneme" not in sys.argv:
            try:
                set_startup(True, __file__)
            except OSError:
                pass
            if first_run:
                threading.Thread(target=self.make_desktop_shortcut, daemon=True).start()
        root.after(TICK, self.tick)
        root.after(1500, self.keep_on_top)
        root.after(400, self.check_signal)
        self.schedule_auto_message()
        self.start_net()
        # bağlanacaksa önce odaya bak: aynı bilgisayarda öbür program açıksa hiç görünmesin
        root.after(0, self.reveal_when_ready)

    def reveal_when_ready(self):
        """Açılışta, odada kimlerin olduğu öğrenilince karakteri gösterir. Bir sunucu mesajlarımızı
        iletmeye başladıktan kısa süre sonra; internet yoksa 2 sn, sunucular çok yavaşsa en geç
        REVEAL_MAX sn sonra."""
        if self.revealed:
            return
        net, waited = self.net, time.monotonic() - self.started
        if (not net or waited >= REVEAL_MAX or net.ready_for() >= ROOM_SETTLE
                or (waited >= 2 and net.offline)):
            self.reveal()
        else:
            self.root.after(100, self.reveal_when_ready)

    def reveal(self):
        """Karakteri ilk kez gösterir: yerden çıkan kapıdan girer (öbür program ikimizi
        çiziyorsa yalnız 'açıldı' sayar; o zaman karakterimi o, kapıdan getirir)."""
        if self.revealed:
            return
        self.revealed = True
        if not self.dormant:
            self.me.arrive(self.me.x)
            self.publish_presence()             # artık karakterimi ben çiziyorum
            self.replan()                       # öbürü ancak ben göründükten sonra gelsin
        self.root.after(GYM_FRAMES * TICK + 400, self.greet)    # kapıdan çıkınca konuşur

    def time_to_wake(self):
        """Uykudayken uyanma vakti geldi mi (çizen yerimi bıraktı ya da internetim uzun koptu)."""
        now = time.monotonic()
        if self.offline_at is not None and now - self.offline_at >= OFFLINE_WAKE:
            return True
        return self.wake_at is not None and (now >= self.wake_at or bool(peek_spot(self.my_id)))

    def drawing(self):
        """Karakterimi şu an bu program mı çiziyor (varlık bilgisinde öbürlerine söylenir)."""
        return self.revealed and not self.dormant

    def set_dormant(self, on):
        """Aynı bilgisayardaki öbür program iki karakteri de çiziyorsa (ya da karakterimin asıl
        hâli başka bilgisayarda açıksa) bu program görünmeden çalışır: karakteri ve sesleri
        gizlenir. Çizilen karakterlerin yeri bırakılır; onları çizmeye başlayan program kapıdan
        girip çıkmadan aynı yerde sürdürür."""
        if on == self.dormant:
            return
        self.dormant = on
        me = self.me
        if on:
            self.end_noel(replay=False)
            self.end_censor()
            if self.revealed and not me.hidden and not me.ghost:
                release_spot(me, self.my_id)
            p, self.partner = self.partner, None
            if p and p.alive and p.pc == MACHINE and not p.hidden:
                release_spot(p, self.my_id)
            self.partner_lost_at = None
            for c in ([p] if p else []) + self.leaving:
                c.destroy()
            self.leaving = []
            self.menu.close()
            self.sounds.stop()
            self.sounds.muted = True
            me.ghost = True
            me.drag = None
            me.bubble.hide()
            me.win.withdraw()
            self.publish_presence()
            return
        self.sounds.muted = False
        me.ghost = False
        spot = claim_spot(me.owner)
        if self.revealed and not me.hidden:
            if spot:                            # çizen bıraktı: olduğu yerde hemen görünür
                if me.state in ("walk", "fall", "drag"):
                    me.set_state("idle")
                me.take_spot(spot)
                me.keep_inside()
                me.show()
            else:                               # çizen birden kayboldu: kapıdan geri gelir
                me.arrive(me.x)
        self.publish_presence()

    # ------------------------------------------------------------ ayarlar
    def load_settings(self):
        try:
            data = read_json(self.settings_path)
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def save_settings(self):
        self.settings.update(boyut=self.size_name, gezinme=self.wander, takip=self.follow,
                             kiyafet=self.me.outfit if hasattr(self, "me") else "gunluk",
                             ses=self.sounds.enabled, baglanti=self.online, kimlik=self.my_id)
        try:
            os.makedirs(os.path.dirname(self.settings_path), exist_ok=True)
            with open(self.settings_path, "w", encoding="utf-8") as f:
                json.dump(self.settings, f, ensure_ascii=False, indent=2)
        except OSError:
            pass

    def make_desktop_shortcut(self):
        """İlk açılışta masaüstüne simgeli kısayol koyar (zaten varsa dokunmaz)."""
        try:
            lnk = os.path.join(desktop_dir(), self.name + ".lnk")
            if not os.path.exists(lnk):
                create_shortcut(lnk, sys.executable)
        except (OSError, subprocess.SubprocessError):
            pass

    def profile(self):
        return {k: self.cfg[k] for k in PROFILE_KEYS if k in self.cfg}

    def chars(self):
        return [self.me] + ([self.partner] if self.partner else []) + self.leaving

    def other(self, c):
        if c is self.me:
            return self.partner
        return self.me if c is self.partner else None

    # ------------------------------------------------------------ bağlantı
    def room_code(self):
        conn = self.cfg.get("baglanti")
        code = conn.get("oda") if isinstance(conn, dict) else None
        return code.strip() if isinstance(code, str) and code.strip() else None

    def start_net(self):
        if self.online and self.room_code() and not self.net:
            self.net = Link(self.room_code(), self.my_id)
            self.publish_presence()

    def stop_net(self):
        if self.hand_over(leaving=True):        # aynı bilgisayardaki öbürü kendini çizsin
            p, self.partner = self.partner, None
            p.destroy()
        net, self.net = self.net, None
        if net:
            threading.Thread(target=net.close, daemon=True).start()
        self.peers = {}
        self.host_id = self.wake_at = self.offline_at = None
        self.drop_partner()
        self.set_dormant(False)

    def publish_presence(self):
        if self.net:
            self.presence_at = time.monotonic()
            me = self.me
            self.net.set_presence({"cfg": self.profile(), "outfit": me.outfit,
                                   "mode": me.mode if me.mode in SCENE_MODES else None,
                                   "away": self.away_info(me), "pc": MACHINE,
                                   "kr": self.name, "since": self.since,
                                   "drawing": self.drawing()})

    @staticmethod
    def away_info(me):
        """Varlık bilgisindeki "away": yoksa False; yumurta olup düştüyse "egg"."""
        if me.state not in ("gym_out", "egg_out", "away"):
            return False
        return "egg" if me.away_kind == "egg" else True

    def perform(self, c, action, **kw):
        """Bir eylemi bu ekranda yapar ve karşı bilgisayara da gönderir."""
        if c.locked:                            # Noel sahnesi bölünmesin
            return
        getattr(c, "act_" + action)(**kw)
        self.share(c, {"c": c.owner, "a": action, "k": kw}, action)

    def share(self, c, event, action):
        if c.local and action in STATE_ACTIONS:
            self.publish_presence()
        if self.net and (self.partner or self.dormant):   # uykudayken öbür program çiziyor
            self.net.send(event)

    def poll_net(self):
        if not self.net:
            return
        for kind, data in self.net.poll():
            if kind == "event":
                self.on_event(data)
            else:
                self.on_peers(data)
        # kendi internetim koptuysa karşıyı hemen silme, bir dakika bekle
        if self.partner_lost_at and time.monotonic() - self.partner_lost_at > 60:
            self.drop_partner()

    def on_peers(self, peers):
        # karakterimi bana devredip kapanan program: odadan düşene kadar yok say
        self.retired &= set(peers)
        old, self.peers = self.peers, {k: v for k, v in peers.items() if k not in self.retired}
        self.replan()
        if set(self.peers) - set(old):
            # odaya yeni biri geldi: varlığımı ona canlı mesajla da duyur (sunucu, saklı varlık
            # mesajını yeni bağlanana bazen iletmiyor; o zaman beni hiç göremezdi)
            self.publish_presence()

    def my_info(self):
        return {"id": self.my_id, "kr": self.name, "pc": MACHINE, "since": self.since,
                "drawing": self.drawing()}

    def replan(self):
        """Odaya göre: karakterimi çizeyim mi, yanıma kimi çizeyim (bkz. plan_room)."""
        if not self.net:
            return
        action, oid, waiting = plan_room(self.my_info(), self.peers)
        if action == "hide":
            self.host_id, self.wake_at, self.offline_at = oid, None, None
            self.set_dormant(True)
            self.reveal()
            return
        if self.dormant:
            now = time.monotonic()
            if not self.net.connected:
                # kendi internetim koptu: kısa kesintide ortaya çıkmayayım; uzun sürerse beni
                # çizen program da beni bırakmıştır (1 dk), kendimi çizerim
                self.offline_at = self.offline_at or now
                self.wake_at = None
                if now - self.offline_at < OFFLINE_WAKE:
                    return
            else:
                self.offline_at = None
                if self.host_id in self.peers and not peek_spot(self.my_id):
                    # beni çizen hâlâ odada (ör. çekiliyor): yerimi bırakmasını biraz bekle
                    if self.wake_at is None:
                        self.wake_at = now + 1.5
                    if now < self.wake_at:
                        return
            self.host_id = self.wake_at = self.offline_at = None
            self.set_dormant(False)
        p = self.partner
        if p and p.owner == oid:
            self.partner_lost_at = None
            info = self.peers[oid]
            p.pc = info.get("pc")
            outfit = info.get("outfit")
            if outfit in OUTFITS and outfit != p.outfit and not p.locked:
                old, p.outfit = p.outfit, outfit
                self.outfit_changed(p, old)
            return
        if p:
            if p.owner not in self.peers and not self.net.connected:
                if not self.partner_lost_at:    # kendi internetim koptu: bir dakika bekle
                    self.partner_lost_at = time.monotonic()
                return
            self.drop_partner()                # karşı taraf kapandı, bağlantısı koptu ya da
            # yerini başka bir program aldı (ör. gerçek sevgilin kendi bilgisayarında açıldı)
        if oid and not waiting and self.revealed:
            self.add_partner(oid, self.peers[oid])

    def add_partner(self, pid, info):
        p = Character(self, clean_profile(info.get("cfg")), pid, local=False,
                      outfit=info.get("outfit"))
        p.pc = info.get("pc")
        self.partner = p
        me = self.me
        left, _, right, _ = me.area()
        gap = 0.85 * p.w
        x = me.x - gap
        if x < left - MARGIN_L * p.scale:
            x = me.x + gap
        spot = claim_spot(pid) if p.pc == MACHINE else None
        if spot and not info.get("away"):
            # aynı bilgisayardaki program az önce kendini çiziyordu: kapısız, aynı yerde sürer
            if info.get("mode") in SCENE_MODES:
                p.set_mode(info["mode"])
            p.take_spot(spot)
            if abs(p.center_x() - me.center_x()) < p.w / 3:   # üst üste açılmışlarsa yan yana
                p.x = x
            p.keep_inside()
            p.show()
            return
        if info.get("mode") in SCENE_MODES:
            p.set_mode(info["mode"])               # baygın geldiyse ayılma yedeği de kurulur
        if info.get("away"):                    # o an sporda: kapıdan sonra gelecek
            p.away_kind = "egg" if info["away"] == "egg" else "gym"
            p.x, p.y = x, p.ground_y()
            p.hidden, p.state = True, "away"
            p.return_job = self.root.after((GYM_MINUTES + 5) * 60000, p.auto_return)
            return
        p.arrive(x)
        self.root.after(GYM_FRAMES * TICK + 200, self.welcome)

    def welcome(self):
        """Karşıdaki geldi: buradaki karakter ona dönüp el sallar."""
        p, me = self.partner, self.me
        if p and not p.hidden and me.state == "idle" and not me.hidden:
            me.face(p)
            me.set_state("wave", 30)

    def drop_partner(self):
        self.end_noel(replay=False)
        self.end_censor()
        p, self.partner = self.partner, None
        self.partner_lost_at = None
        if not p:
            return
        if self.menu.visible and getattr(self.menu, "pet", None) is p.win:
            self.menu.close()
        self.leaving.append(p)

        def gone():
            if p in self.leaving:
                self.leaving.remove(p)
            p.destroy()
        p.leave(gone)

    def on_event(self, msg):
        cid, action, kw = msg.get("c"), msg.get("a"), msg.get("k")
        if not isinstance(action, str) or not isinstance(kw, dict):
            return
        if cid == self.my_id:
            c = self.me
        elif self.partner and cid == self.partner.owner:
            c = self.partner
        else:
            return
        n = self.noel
        if n and c in (n["a"], n["b"]) and action != "speak":
            if len(n["queue"]) < 20:            # sahne bitince sırayla uygulanır
                n["queue"].append(msg)
            return
        if action == "couple":
            self.couple(kw.get("k"), c, self.other(c), send=False, text=kw.get("m"))
            return
        if action not in REMOTE_ACTIONS:
            return
        if c.busy() and action not in ("speak", "outfit", "back"):
            return
        if c.drag and c.drag.get("moved") and action not in ("speak", "outfit"):
            return                              # biri onu şu an tutuyorsa elinden kaçmasın
        try:
            getattr(c, "act_" + action)(**kw)
        except (TypeError, ValueError):
            return
        if c.local and action in STATE_ACTIONS:
            self.publish_presence()

    # ------------------------------------------------------------ ikili hareketler
    def couple(self, kind, a, b, send=True, text=None):
        """a, b'ye doğru gelir ve birlikte bir şey yaparlar (iki ekranda da)."""
        if kind not in COUPLE_KINDS or not a or not b:
            return
        if a.busy() or b.busy() or a.hidden or b.hidden:
            return
        if kind == "dans" and not (isinstance(text, str) and text):
            text = a.dance_text()
        if send and self.net and self.partner:
            self.net.send({"c": a.owner, "a": "couple", "k": {"k": kind, "m": text}})
        for c in (a, b):
            c.leave_scene()
            c.drag = None
            c.hold = 200
            if c.state in ("walk", "tv", "sleep", "drag", "fall", "kac", "kovala", "kose"):
                c.set_state("idle")
        b.face(a)
        if kind == "opucuk":
            a.kiss_at(b)
            return
        if kind == "coskun":
            self.start_chase(a, b)
            return
        s = a.scale
        gap = COUPLE_GAP[kind] * s
        left, _, right, _ = b.area()
        side = -1 if a.center_x() < b.center_x() else 1
        tx = b.x + side * gap
        if not left - MARGIN_L * s <= tx <= right - a.w + MARGIN_R * s:
            tx = b.x - side * gap               # o tarafta yer yoksa öbür yana geçsin
        a.walk_to(tx, then=lambda: self.couple_go(kind, a, b, text))

    def couple_go(self, kind, a, b, text):
        if not (a.alive and b.alive) or a.hidden or b.hidden or a.busy() or b.busy():
            return
        b.leave_scene()
        left_c, right_c = (a, b) if a.center_x() < b.center_x() else (b, a)
        left_c.look_dir, right_c.look_dir = (1, 0), (-1, 0)
        if kind == "saril":
            a.set_state("love", 70)
            b.set_state("love", 70)
            a.say(a.cfg.get("sarilma_sozu", "VİİİİİİK"), 3500, sound="viik")
        elif kind == "cak":
            left_c.set_state("cakR", 26)
            right_c.set_state("cakL", 26)
        elif kind == "dans":
            a.dance(text)
            b.dance(text, silent=True)
        elif kind == "yemek":                   # gökten ikisine birer hamburger iner
            for i, c in enumerate((a, b)):
                c.set_state("yemek_bekle", 50)
                self.root.after((6 + 5 * i) * TICK, c.get_burger)
            a.say(a.cfg.get("yemek_sozu", "Hamburger geldiii!"), 2600)
        elif kind == "tir":                     # a osurur, gaz b'ye gider, b bayılır
            a.set_state("osur", FART_FRAMES)
            b.set_state("tirlandi", SNIFF_FRAMES)

            def line(c, text, ms):
                if c.alive and not c.hidden:
                    c.say(text, ms, sound=None)
            self.root.after(FART_AT * TICK, lambda: line(a, "Pırrrt!", 1800))
            self.root.after(SNIFF_AT * TICK, lambda: line(b, "IIYYY!", 1500))
        a.hold = b.hold = 160

    # ------------------------------------------------------------ Coşkun
    def start_chase(self, a, b):
        """Coşkun: a, dili dışarıda ve elleri havada b'yi kovalar. b ekranın kendine yakın alt
        köşesine kaçar (a o yolu kesiyorsa öbür köşeye) ve orada titrer; a yetişince yakalar."""
        s = b.scale
        left, _, right, _ = b.area()
        lo, hi = left - MARGIN_L * s, right - b.w + MARGIN_R * s
        side = -1 if b.x - lo <= hi - b.x else 1
        if (a.center_x() - b.center_x()) * side > 2 * s:      # kovalayan o köşenin tarafında
            side = -side
        b.flee_x = lo if side < 0 else hi
        b.chaser, a.chase_target = a, b
        # uzak köşeye de en geç ~3 sn'de varsın; kovalayan biraz daha ağır gelsin
        b.run_speed = max(3 * s, abs(b.flee_x - b.x) / 45)
        a.run_speed = max(2 * s, abs(b.flee_x - side * CHASE_GAP * s - a.x) / 70)
        b.look_dir = (side, 0)
        b.set_state("kac")
        a.set_state("kovala")
        a.face(b)
        b.say("İMDAAAT!", 2600, sound="ciglik")

        def grin():
            if a.alive and not a.hidden and a.state == "kovala":
                a.say("Hehehe... gel buraya!", 3200, sound="hehe")
        self.root.after(CHASE_WAIT * TICK, grin)

    def caught(self, a, b):
        """Yakaladı: ikisinin üstüne mozaikli "SANSÜR" bandı gelir, bip sesi çalar. Sansür
        sürerken ikisi de kilitlidir (tıklama, sürükleme, menü çalışmaz)."""
        if self.censor or a.hidden or b.hidden or a.ghost or b.ghost:
            return
        a.chase_target = b.chaser = None
        if self.menu.visible:
            self.menu.close()
        for c in (a, b):
            c.set_state("sansur", CENSOR_FRAMES + 40)
            c.locked = True
            c.drag = None
            c.hold = 400
            c.bubble.hide()
        box = CensorBox(self.root, a.scale)
        box.cover([(c.x, c.y) for c in (a, b)])
        # bir şey ters giderse kilit sonsuza dek kalmasın
        self.censor = {"a": a, "b": b, "t": 0, "box": box,
                       "job": self.root.after(15000, self.end_censor)}
        self.sounds.play("bip")

    def censor_tick(self):
        n = self.censor
        n["t"] += 1
        t, a, b = n["t"], n["a"], n["b"]
        if not (a.alive and b.alive) or a.hidden or b.hidden:
            self.end_censor()
            return
        if t % 2 == 1:                          # altındaki arbede mozaikte kıpırdasın
            n["box"].show([(c.x, c.y, c.grid_now()) for c in (a, b)])
        if t == CENSOR_BEEP2:
            self.sounds.play("bip")
        if t >= CENSOR_FRAMES:
            self.end_censor()

    def end_censor(self):
        """Sansür kalkar: kaçan sersemlemiş, Coşkun keyifli kalır (yarıda kesildiyse ikisi de
        olduğu gibi kalır)."""
        n, self.censor = self.censor, None
        if not n:
            return
        self.root.after_cancel(n["job"])
        n["box"].destroy()
        a, b = n["a"], n["b"]
        for c in (a, b):
            c.locked = False
        done = n["t"] >= CENSOR_FRAMES
        for c, after in ((a, "keyif"), (b, "perisan")):
            if not c.alive or c.state != "sansur":
                continue
            if done and not c.hidden:
                c.set_state(after, AFTER_FRAMES)
                c.hold = AFTER_FRAMES + 40
            else:
                c.set_state(c.rest_state())
        if done and a.alive and b.alive:
            a.face(b)

    # ------------------------------------------------------------ Noel
    def outfit_changed(self, c, old):
        """İkisi de Noel kıyafetini giydiği an aralarında yılbaşı ağacı çıkar (iki ekranda da:
        kıyafet değişikliği iki tarafa da gittiği için ikisi de sahneyi kendisi başlatır)."""
        o = self.other(c)
        if old != "noel" and c.outfit == "noel" and o and o.outfit == "noel":
            self.start_noel(c, o)

    def start_noel(self, a, b):
        """a, b'nin yanına gelir; arada ağaç çıkar, zıplarlar, ağaç kaybolur. Sahne bitene
        kadar iki karakter de kilitlidir: tıklama, menü, sürükleme ve gelen eylemler bekler."""
        if self.noel or not (a.alive and b.alive) or a.busy() or b.busy() or a.hidden or b.hidden:
            return
        if self.menu.visible:
            self.menu.close()
        # bir şey ters giderse kilit sonsuza dek kalmasın
        self.noel = {"a": a, "b": b, "queue": [], "tree": None, "t": 0,
                     "job": self.root.after(30000, self.end_noel)}
        for c in (a, b):
            c.locked = True
            c.leave_scene()
            c.drag = None
            c.hold = 400
            if c.state != "idle":
                c.set_state("idle")
        b.face(a)
        s = a.scale
        left, _, right, _ = b.area()
        side = -1 if a.center_x() < b.center_x() else 1
        tx = b.x + side * NOEL_GAP * s
        if not left - MARGIN_L * s <= tx <= right - a.w + MARGIN_R * s:
            tx = b.x - side * NOEL_GAP * s       # o tarafta yer yoksa öbür yana geçsin
            if not left - MARGIN_L * s <= tx <= right - a.w + MARGIN_R * s:
                tx = min(max(tx, left - MARGIN_L * s), right - a.w + MARGIN_R * s)
        a.walk_to(tx, then=self.noel_go)

    def noel_go(self):
        n = self.noel
        if not n or n["tree"]:
            return
        a, b = n["a"], n["b"]
        if not (a.alive and b.alive) or a.hidden or b.hidden:
            self.end_noel()
            return
        left_c, right_c = (a, b) if a.center_x() < b.center_x() else (b, a)
        left_c.look_dir, right_c.look_dir = (1, 0), (-1, 0)
        for c in (a, b):
            c.set_state("noel", NOEL_FRAMES + 10)
        mid = (a.center_x() + b.center_x()) / 2
        n["tree"] = ChristmasTree(self.root, mid, b.area()[3], a.scale, NOEL_RISE,
                                  NOEL_JUMP_END + 6, NOEL_FRAMES)
        n["tree"].show(0)
        self.sounds.play("agac")

    def noel_tick(self):
        n = self.noel
        if not n["tree"]:
            return
        n["t"] += 1
        t = n["t"]
        n["tree"].show(t)
        if t == NOEL_RISE:
            self.sounds.play("cin")
        elif t == NOEL_JUMP_START:
            self.sounds.play("noel")
            n["a"].say(n["a"].cfg.get("noel_sozu") or "Mutlu yıllar!", 2600, sound="")
        elif t == NOEL_JUMP_START + 40:
            n["b"].say(n["b"].cfg.get("noel_sozu") or "Mutlu yıllar!", 2600, sound="")
        elif t == NOEL_JUMP_END + 6:
            self.sounds.play("agac_in")
        elif t >= NOEL_FRAMES:
            self.end_noel()

    def end_noel(self, replay=True):
        n, self.noel = self.noel, None
        if not n:
            return
        self.root.after_cancel(n["job"])
        if n["tree"]:
            n["tree"].destroy()
            if n["t"] < NOEL_FRAMES:            # yarıda kesildiyse müzik de sussun
                self.sounds.stop()
        for c in (n["a"], n["b"]):
            c.locked = False
            if c.alive:
                c.hold = 60
                if c.state in ("noel", "walk"):
                    c.set_state(c.rest_state())
        if self.net:
            self.publish_presence()
        for msg in n["queue"] if replay else ():   # sahne sürerken gelenler
            self.on_event(msg)

    # ------------------------------------------------------------ menüler
    def open_menu(self, c, items, animate=True):
        c.bubble.hide()
        sit = 3 if c.state in ("tv", "sleep") else 0
        cx = c.x + (OX + 16) * c.scale
        cy = c.y + (OY + 20 + sit) * c.scale
        self.menu.pet = c.win
        self.menu.open(items, cx, cy, 21 * c.scale, animate)
        self.sounds.play("pop")

    def show_menu(self, c, e=None):
        if self.menu.visible and e is not None:
            self.menu.close()
            return
        if c.busy() or c.hidden or not c.alive:
            return
        tv, sleep, beat = (c.mode == m for m in ("tv", "sleep", "beat"))
        items = [
            (0, "■" if tv else "▶", "Bitir" if tv else "Dizi",
             lambda: self.perform(c, "mode", m=None if tv else "tv"), tv),
            (0, "☀" if sleep else "☾", "Uyan" if sleep else "Uyu",
             lambda: self.perform(c, "mode", m=None if sleep else "sleep"), sleep),
            (0, "♥", "Sarıl", lambda: self.perform(c, "hug"), False),
            (0, "♪", "Dans", lambda: self.perform(c, "dance", m=c.dance_text()), False),
            (0, "✦" if c.twerk else "★", "Twerk" if c.twerk else "Kaslar",
             lambda: self.perform(c, "flex"), False),
            # Çiçek: menü açık kalır, her basışta bir çiçek daha atılır
            (0, "⚘", "Çiçek", lambda: self.throw_flower(c), False, True)
            if c.cfg.get("dov") == "cicek" else
            (0, "✊", "Döv", lambda: self.toggle_beat(c), beat),
            (0, "♡", "Öpücük", lambda: self.perform(c, "kiss"), False),
            (1, "✿", "Kıyafet", lambda: self.show_outfit_menu(c), False),
        ]
        o = self.other(c)
        if o and not o.hidden and not o.busy():
            items.append((1, "♥♥", "İkimiz", lambda: self.show_couple_menu(c), False))
        # Ayarlar hangi karakterden açılırsa açılsın bu programın ayarlarıdır; iki program aynı
        # bilgisayarda açıkken üstteki karakter öbür programın kopyası olabilir, kaybolmasın
        items.append((1, "⚙", "Ayarlar", lambda: self.show_settings_menu(c), False))
        if c.cfg.get("spora_git") == "yumurta":
            items.append((1, "⬮", "Yumurta", lambda: self.perform(c, "egg"), False))
        elif c.cfg.get("spora_git") == "bayil":
            faint = c.mode == "faint"
            items.append((1, "☀" if faint else "✦", "Ayıl" if faint else "Bayıl",
                          lambda: self.perform(c, "mode", m=None if faint else "faint"), faint))
        else:
            items.append((1, "⚽", "Spora git", lambda: self.perform(c, "gym"), False))
        self.open_menu(c, items)

    def toggle_beat(self, c):
        """Döv modu yalnız bu ekranda; dizi, uyku ya da baygınlıktan çıkıyorsa onu öbür
        ekrana da bildirir."""
        if c.mode in SCENE_MODES:
            self.perform(c, "mode", m=None)
        c.set_mode(None if c.mode == "beat" else "beat")

    def throw_flower(self, c):
        """Çiçek atılır: öbür karakter (ör. Pixel Ben) açıksa o atar."""
        if c.alive and not c.hidden and not c.busy():
            self.perform(c, "flower", k=random.randrange(len(FLOWER_COLORS)))

    def show_couple_menu(self, c):
        o = self.other(c)
        if not o:
            return
        self.open_menu(c, [
            (0, "♥", "Sarılın", lambda: self.couple("saril", c, o), False),
            (0, "♡", "Öpücük at", lambda: self.couple("opucuk", c, o), False),
            (0, "✋", "Çak", lambda: self.couple("cak", c, o), False),
            (0, "♪", "Dans edin", lambda: self.couple("dans", c, o), False),
            (0, "♨", "Hamburger", lambda: self.couple("yemek", c, o), False),
            (0, "☁", "Tır yap", lambda: self.couple("tir", c, o), False),
            (0, "☻", "Coşkun", lambda: self.couple("coskun", c, o), False),
            (1, "↩", "Geri", lambda: self.show_menu(c), False),
        ])

    def show_settings_menu(self, c=None, animate=True):
        """Ayarlar halkası (c: etrafında açılacağı karakter): değiştirince menü kapanmaz,
        yeni durumu gösterir."""
        if c is None or not c.alive or c.hidden:
            c = self.me

        def act(fn):
            return lambda: (fn(), self.show_settings_menu(c, animate=False))
        items = [
            (0, "➜", "Peşimden", act(self.toggle_follow), self.follow, True),
            (0, "⇆", "Gezin", act(self.toggle_wander), self.wander, True),
            (0, "↕", SIZE_NAMES[self.size_name], act(self.cycle_size), False, True),
            (0, "♫", "Ses", act(self.toggle_sound), self.sounds.enabled, True),
        ]
        if self.room_code():
            status = ("Bağlı" if self.net.connected else "Bağlanıyor") if self.net else "Bağlantı"
            items.append((0, "☁", status, act(self.toggle_online), self.online, True))
        # Kapat, menüsü açılan karakterin programını kapatır: kendi karakterinde bu programı,
        # aynı bilgisayardaki öbür programın karakterinde onu. Başka bilgisayardaki karakter
        # buradan kapatılamaz, onda Kapat çıkmaz.
        if c is self.me:
            items.append((0, "✕", "Kapat", self.quit, False))
        elif c.pc == MACHINE:
            items.append((0, "✕", "Kapat", lambda: self.close_other(c), False))
        items.append((1, "↩", "Geri", lambda: self.show_menu(c), False))
        self.open_menu(c, items, animate)

    def show_outfit_menu(self, c):
        items = [(0, OUTFIT_ICONS.get(k, "✿"), OUTFITS[k]["ad"],
                  (lambda k=k: self.perform(c, "outfit", o=k)), k == c.outfit)
                 for k in c.outfits()]
        items.append((1, "↩", "Geri", lambda: self.show_menu(c), False))
        self.open_menu(c, items)

    # ------------------------------------------------------------ ayar eylemleri
    def toggle_follow(self):
        self.follow = not self.follow
        me = self.me
        if self.follow:
            if me.mode in SCENE_MODES:
                self.perform(me, "mode", m=None)
        elif me.state == "walk" and me.walk_then is None:
            me.set_state("idle")
        self.save_settings()

    def toggle_wander(self):
        self.wander = not self.wander
        if not self.wander:
            for c in self.chars():
                if c.state == "walk" and c.walk_then is None and not c.following():
                    c.set_state("idle")
        self.save_settings()

    def toggle_sound(self):
        self.sounds.enabled = not self.sounds.enabled
        if self.sounds.enabled:
            self.sounds.play("pop")
        else:
            self.sounds.stop()
        self.save_settings()

    def toggle_online(self):
        self.online = not self.online
        if self.online:
            self.start_net()
        else:
            self.stop_net()
        self.save_settings()

    def cycle_size(self):
        order = list(SIZES)
        self.size_name = order[(order.index(self.size_name) + 1) % len(order)]
        for c in self.chars():                   # büyüyünce ekrandan taşmasın
            c.set_size(self.size_name)
            c.keep_inside()
        self.save_settings()

    def quit(self):
        """'Seni seviyorum!' deyip kapanır."""
        if self.quitting:
            return
        self.quitting = True
        me = self.me
        me.mode = None
        me.speak(me.words()[0])
        if self.net and (self.partner or self.dormant):   # uykudaysa vedayı çizen gösterir
            self.net.send({"c": me.owner, "a": "bye", "k": {}})
        self.root.after(1500, self.shutdown)

    def close_other(self, c):
        """Aynı bilgisayardaki öbür programın karakterinde Kapat: o program vedalaşıp kapanır
        (karakteri kapıdan çıkar), bu program açık kalır."""
        self.menu.close()
        NamedSignal.send(f"PixelPet_kapat_{c.owner}")

    def hand_over(self, leaving):
        """Aynı bilgisayardaki öbür programın karakterini ben çiziyorsam, bırakırken ona haber
        veririm: kapıdan gidip gelmeden, tam benim çizdiğim yerde kendisi çizer."""
        p = self.partner
        if not (p and p.alive and p.pc == MACHINE and not p.hidden):
            return False
        release_spot(p, self.my_id, leaving)
        if not NamedSignal.send(f"PixelPet_devral_{p.owner}"):
            return False
        p.bubble.hide()
        p.win.withdraw()
        return True

    def take_over(self):
        """Beni çizen program bıraktı (kapandı ya da bağlantısını kesti): hemen kendim çizerim."""
        data = peek_spot(self.my_id)
        if not self.dormant or not data:
            return
        if data.get("leaving") and isinstance(data.get("from"), str):
            self.retired.add(data["from"])      # odadan düşene kadar onu yok say
            self.peers.pop(data["from"], None)
        self.host_id = self.wake_at = self.offline_at = None
        self.set_dormant(False)
        self.replan()

    def shutdown(self):
        self.hand_over(leaving=True)
        if self.net:
            self.net.close()                    # karşı tarafa "gittim" der
        self.root.destroy()

    # ------------------------------------------------------------ zamanlayıcılar
    def greet(self):
        # o an el sallıyorsa (öbürü de geldiyse) pozu bozulmasın, yalnız konuşsun
        self.perform(self.me, "speak", m=random.choice(self.me.words()), i=False)

    def schedule_auto_message(self):
        minutes = self.cfg.get("otomatik_mesaj_dakika", 20)
        if minutes and minutes > 0:
            self.root.after(int(minutes * 60000 * random.uniform(0.7, 1.3)), self.auto_message)

    def auto_message(self):
        me = self.me
        if me.mode != "sleep" and not me.drag and not me.busy():
            self.perform(me, "speak", m=random.choice(me.words()), i=False)
        self.schedule_auto_message()

    def check_signal(self):
        """Exe'ye tekrar çift tıklanınca: spordaysa hemen dönsün, değilse kendini göstersin."""
        if self.close_signal.triggered():       # aynı bilgisayardaki öbür programdan "kapan"
            self.quit()
        if self.signal.triggered():
            me = self.me
            if me.state == "away":
                self.perform(me, "back")
            elif not me.busy():
                force_topmost(me.win)
                self.perform(me, "speak", m=random.choice(me.words()), i=True)
        self.root.after(400, self.check_signal)

    def keep_on_top(self):
        for c in self.chars():
            if not c.hidden and not c.ghost:
                force_topmost(c.win)
                if c.bubble.visible:
                    force_topmost(c.bubble.win)
        if self.censor:                         # sansür karakterlerin üstünde kalsın
            force_topmost(self.censor["box"].win)
        if self.menu.visible:
            force_topmost(self.menu.win)
        self.root.after(1500, self.keep_on_top)

    def tick(self):
        try:
            self.poll_net()
            if self.net and time.monotonic() - self.presence_at > PRESENCE_REFRESH:
                self.publish_presence()
            if self.handover_signal.triggered():
                self.take_over()
            if self.dormant and self.time_to_wake():
                self.replan()
            if self.noel:
                self.noel_tick()
            for c in self.chars():
                try:
                    c.step()
                except Exception:
                    if c.local:
                        raise
                    if c is self.partner:        # karşıdan bozuk veri geldiyse onu kaldır
                        self.partner = None
                    if c in self.leaving:
                        self.leaving.remove(c)
                    c.destroy()
            if self.censor:                     # karakterler bu karede kımıldadıktan sonra
                self.censor_tick()
        finally:
            # zamanlamayı telafi et: iş ne kadar sürerse sürsün kareler 60 ms'de bir gelsin
            now = time.perf_counter()
            if self.next_tick is None or now - self.next_tick > 0.25:
                self.next_tick = now
            self.next_tick += TICK / 1000
            self.root.after(max(1, int((self.next_tick - now) * 1000)), self.tick)


def main():
    cfg = load_config(arg_value("--config"))
    name = re.sub(r"[^\w\- ]", "", str(cfg.get("uygulama_adi") or "PixelBen")) or "PixelBen"
    winutil.APP_NAME = name
    enable_dpi_awareness()
    if already_running():
        ShowSignal.send()          # zaten açık: ona "görün" de ve çık
        return
    App(cfg).root.mainloop()


if __name__ == "__main__":
    main()
