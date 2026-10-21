"""PixelBen: ekranın köşesinde yaşayan piksel sen.

Sol tık: bir söz söyler ve o söze özel poz verir (döv modunda tıklanan taraftan yumruk yer).
Çift tık: sarılır.   Sol tıkla sürükle: taşı / fırlat (ekran kenarlarından seker).
Sağ tık: karakterin etrafında renkli, yuvarlak menü.
"""
import json
import os
import random
import subprocess
import sys
import threading
import time
import tkinter as tk
from collections import OrderedDict

from bubble import KEY, Bubble
from effects import FlyingHeart
from radial import RadialMenu
from scenes import (GYM_FRAMES, KISS_LAUNCH, PHRASE_POSES, bee_fx, butterfly_fx, pose_for,
                    render)
from sounds import Sounds
from sprites import FOOT_ROW, H, OUTFITS, OX, OY, W, palette
from winutil import (APP_NAME, ShowSignal, already_running, create_shortcut, desktop_dir,
                     enable_dpi_awareness, force_topmost, make_tool_window, set_startup,
                     work_area)

TICK = 60  # ms
SIZES = {"kucuk": 2, "orta": 3, "buyuk": 4}
SIZE_NAMES = {"kucuk": "Küçük", "orta": "Orta", "buyuk": "Büyük"}
OUTFIT_ICONS = {"gunluk": "♥", "siyah": "■", "takim": "♦", "pijama": "☾", "forma": "⚑",
                "kislik": "❄"}
CACHE_BYTES = 32_000_000   # bellekte tutulan karelerin toplam bütçesi (~32 MB)
# karakterin etrafındaki boş kenar payları (mantıksal piksel): sol, sağ, üst
MARGIN_L, MARGIN_R, MARGIN_T = 10, 10, 11
DEFAULT_WORDS = ["Seni seviyorum!"]


def base_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def load_config():
    cfg = {}
    paths = [os.path.join(getattr(sys, "_MEIPASS", base_dir()), "config.json"),
             os.path.join(base_dir(), "config.json")]
    for path in dict.fromkeys(paths):
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                cfg.update(json.load(f))
    return cfg


SETTINGS_PATH = os.path.join(os.environ.get("APPDATA", base_dir()), APP_NAME, "ayarlar.json")


def load_settings():
    try:
        with open(SETTINGS_PATH, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


class Pet:
    def __init__(self):
        self.cfg = load_config()
        self.settings = load_settings()
        first_run = not self.settings

        self.root = root = tk.Tk()
        root.title(APP_NAME)
        root.overrideredirect(True)
        root.attributes("-topmost", True)
        root.attributes("-transparentcolor", KEY)
        root.config(bg=KEY)
        self.label = tk.Label(root, bg=KEY, bd=0, highlightthickness=0)
        self.label.pack()

        self.dpi = root.winfo_fpixels("1i") / 96
        self.look = self.cfg.get("gorunus", {})
        self.pals = {}
        self.cache = OrderedDict()
        self.bubble = Bubble(root, self.dpi)
        self.menu = RadialMenu(root, self.dpi)
        self.sounds = Sounds(self.settings.get("ses", True))
        self.signal = ShowSignal()

        self.state, self.mode = "idle", None    # mode: None | "tv" | "sleep" | "beat"
        self.t = self.state_t = self.timer = 0
        self.vx = self.vy = 0.0
        self.target_x = None
        self.look_dir = (0, 0)
        self.wander = self.settings.get("gezinme", True)
        self.follow = self.settings.get("takip", False)
        self.outfit = self.settings.get("kiyafet", "gunluk")
        if self.outfit not in OUTFITS:
            self.outfit = "gunluk"
        self.drag = None
        self.hidden = False
        self.bees = 0                            # arıların kalan süresi (tick)
        self.flies = 0                           # kelebeklerin kalan süresi (tick)
        self.return_job = None
        self.next_tick = None

        self.set_size(self.settings.get("boyut", "orta"), save=False)
        _, top, right, _ = work_area(root.winfo_screenwidth() // 2, 10, root)
        self.x, self.y = right - self.w - int(30 * self.dpi), top
        self.y = self.ground_y()
        self.place()
        root.update_idletasks()
        make_tool_window(root)

        self.label.bind("<ButtonPress-1>", self.on_press)
        self.label.bind("<B1-Motion>", self.on_motion)
        self.label.bind("<ButtonRelease-1>", self.on_release)
        self.label.bind("<Double-Button-1>", self.on_double)
        self.label.bind("<Button-3>", self.show_menu)

        # .exe olarak her açılışta başlangıç kaydını exe'nin şu anki yerine güncelle
        # (taşınsa bile bilgisayar açılınca gelsin; Görev Yöneticisi'nden kapatılırsa kapalı kalır)
        if getattr(sys, "frozen", False) and "--deneme" not in sys.argv:
            try:
                set_startup(True, __file__)
            except OSError:
                pass
            if first_run:
                self.save_settings()
                threading.Thread(target=self.make_desktop_shortcut, daemon=True).start()
        root.after(TICK, self.tick)
        root.after(1500, self.keep_on_top)
        root.after(400, self.check_signal)
        root.after(900, self.greet)
        self.schedule_auto_message()

    # ------------------------------------------------------------ yardımcılar
    @staticmethod
    def make_desktop_shortcut():
        """İlk açılışta masaüstüne simgeli 'PixelBen' kısayolu koyar (zaten varsa dokunmaz)."""
        try:
            lnk = os.path.join(desktop_dir(), APP_NAME + ".lnk")
            if not os.path.exists(lnk):
                create_shortcut(lnk, sys.executable)
        except (OSError, subprocess.SubprocessError):
            pass

    def words(self):
        return self.cfg.get("mesajlar") or DEFAULT_WORDS

    def say(self, s, ms=4500, marquee=False, sound="konus"):
        if self.hidden:
            return
        self.bubble.show(s, *self.head_anchor(), ms=ms, marquee=marquee)
        if s in self.cfg.get("arili_sozler", []):       # ör. "Arı Prensesim" -> arılar uçar
            self.bees = max(self.bees, ms // TICK)
            sound = "viz" if sound == "konus" else sound
        if s in self.cfg.get("kelebekli_sozler", []):   # "Aşk Kelebeğim" -> kelebekler
            self.flies = max(self.flies, ms // TICK)
            sound = "cin" if sound == "konus" else sound
        if sound:
            self.sounds.play(sound)

    def speak(self, msg=None, interrupt=True):
        """Bir söz söyler ve o söze özel pozu verir (config'teki soz_pozlari)."""
        msg = msg or random.choice(self.words())
        pose = self.cfg.get("soz_pozlari", {}).get(msg, "wave")
        if pose not in PHRASE_POSES:
            pose = "wave"
        can_pose = self.mode not in ("tv", "sleep") and not self.busy()
        if can_pose and (interrupt or self.state == "idle"):
            self.set_state(pose, 30 if pose == "wave" else 70)
        self.say(msg)

    def busy(self):
        """Spora gidip gelirken tıklamalar ve menü çalışmaz."""
        return self.state in ("gym_out", "gym_in", "away")

    def head_anchor(self):
        top_of_head = (OY + (3 if self.state in ("tv", "sleep") else 0)) * self.scale
        return self.x + self.w / 2, self.y + top_of_head

    def save_settings(self):
        self.settings.update(boyut=self.size_name, gezinme=self.wander, takip=self.follow,
                             kiyafet=self.outfit, ses=self.sounds.enabled)
        try:
            os.makedirs(os.path.dirname(SETTINGS_PATH), exist_ok=True)
            with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
                json.dump(self.settings, f, ensure_ascii=False, indent=2)
        except OSError:
            pass

    def set_size(self, name, save=True):
        self.size_name = name if name in SIZES else "orta"
        self.scale = max(1, round(SIZES[self.size_name] * self.dpi))
        self.w, self.h = W * self.scale, H * self.scale
        self.cache.clear()
        self.cache_max = min(150, max(40, CACHE_BYTES // (self.w * self.h * 4)))
        if save:
            left, _, right, _ = self.area()          # büyüyünce ekrandan taşmasın
            s = self.scale
            self.x = min(max(self.x, left - MARGIN_L * s), right - self.w + MARGIN_R * s)
            self.y = self.ground_y()
            self.save_settings()

    def area(self):
        return work_area(self.x + self.w / 2, self.y + self.h / 2, self.root)

    def ground_y(self):
        return self.area()[3] - FOOT_ROW * self.scale

    def place(self):
        geo = f"{self.w}x{self.h}+{int(self.x)}+{int(self.y)}"
        if geo != getattr(self, "_geo", None):
            self._geo = geo
            self.root.geometry(geo)

    def outfit_now(self):
        return "pijama" if self.state == "sleep" else self.outfit   # uyurken pijama giyer

    def palette_for(self, outfit):
        if outfit not in self.pals:
            colors = {**(self.cfg.get("renkler") or {}), **OUTFITS[outfit]["renk"]}
            self.pals[outfit] = palette(colors)
        return self.pals[outfit]

    def image_for(self, pose):
        """Kareyi çizer; son kullanılan cache_max kare bellekte tutulur (LRU)."""
        outfit = self.outfit_now()
        key = (pose, outfit)
        img = self.cache.get(key)
        if img is not None:
            self.cache.move_to_end(key)
            return img
        grid = render(pose, self.palette_for(outfit), {**self.look, "kiyafet": outfit})
        base = tk.PhotoImage(width=W, height=H)
        base.put(" ".join("{" + " ".join(c or KEY for c in row) + "}" for row in grid.px))
        img = self.cache[key] = base.zoom(self.scale, self.scale)
        if len(self.cache) > self.cache_max:
            self.cache.popitem(last=False)
        return img

    def rest_state(self):
        return self.mode if self.mode in ("tv", "sleep") else "idle"

    def set_state(self, state, duration=0):
        self.state, self.state_t, self.timer = state, 0, duration
        if state != "dance" and self.bubble.scroll:   # dans bitince kayan yazı ve müzik de gitsin
            self.bubble.hide()
            self.sounds.stop()
        if state == "tv":
            left, _, right, _ = self.area()
            self.look_dir = (-1 if self.x + self.w / 2 > (left + right) / 2 else 1, 0)

    def set_mode(self, mode):
        self.mode = mode
        self.set_state(self.rest_state())

    def leave_scene(self):
        if self.mode in ("tv", "sleep"):
            self.mode = None

    # ------------------------------------------------------------ fare
    def on_press(self, e):
        if self.menu.visible:                          # menü açıkken karaktere dokununca kapansın
            self.menu.close()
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
            self.menu.close()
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
        self.vx = max(-limit, min(limit, (x1 - x0) / dt * TICK / 1000))
        self.vy = max(-limit, min(limit, (y1 - y0) / dt * TICK / 1000))
        self.set_state("fall")

    def on_click(self, e):
        if self.mode == "beat":
            self.punch(e.x)
        else:
            self.speak()

    def on_double(self, e):
        if self.busy():
            return
        if self.mode == "beat":
            self.punch(e.x)
        else:
            self.hug()

    # ------------------------------------------------------------ eylemler
    def punch(self, click_x):
        """Karakterin sağına tıklanırsa sağdan, soluna tıklanırsa soldan yumruk."""
        from_right = click_x >= (OX + 16) * self.scale
        self.set_state("punchR" if from_right else "punchL", 28)

    def hug(self):
        self.leave_scene()
        self.set_state("love", 70)
        self.say(self.cfg.get("sarilma_sozu", "VİİİİİİK"), 3500, sound="viik")

    def dance(self):
        self.leave_scene()
        self.set_state("dance", 110)
        text = random.choice(self.cfg.get("dans_yazilari") or ["pırtık pırtık pırtık caaan"])
        bee = text in self.cfg.get("arili_sozler", [])
        self.say(text, ms=110 * TICK, marquee=True, sound="vizdans" if bee else "dans")

    def flex(self):
        self.leave_scene()
        self.set_state("flex", 85)

    def kiss(self):
        """Öpücük atar: kalp ağzından fare imlecine uçar."""
        self.leave_scene()
        px, _ = self.root.winfo_pointerxy()
        self.set_state("kissR" if px >= self.x + self.w / 2 else "kissL", 40)

    def launch_kiss(self):
        s = self.scale
        start = (self.x + (OX + 16) * s, self.y + (OY + 16) * s)
        end = self.root.winfo_pointerxy()
        if abs(end[0] - start[0]) + abs(end[1] - start[1]) < 80 * self.dpi:
            end = (start[0], start[1] - 150 * self.dpi)        # imleç çok yakınsa yukarı uçsun
        self.sounds.play("opucuk")
        FlyingHeart(self.root, start, end, s, on_arrive=lambda: self.sounds.play("pop"))

    def toggle_beat(self):
        self.set_mode(None if self.mode == "beat" else "beat")

    def toggle_follow(self):
        self.follow = not self.follow
        if self.follow:
            self.leave_scene()
            if self.state in ("tv", "sleep"):
                self.set_state("idle")
        elif self.state == "walk":
            self.set_state("idle")
        self.save_settings()

    def toggle_sound(self):
        self.sounds.enabled = not self.sounds.enabled
        if self.sounds.enabled:
            self.sounds.play("pop")
        else:
            self.sounds.stop()
        self.save_settings()

    def set_outfit(self, outfit):
        self.outfit = outfit
        self.sounds.play("pop")
        self.save_settings()

    def greet(self):
        self.speak()

    def schedule_auto_message(self):
        minutes = self.cfg.get("otomatik_mesaj_dakika", 20)
        if minutes and minutes > 0:
            self.root.after(int(minutes * 60000 * random.uniform(0.7, 1.3)), self.auto_message)

    def auto_message(self):
        if self.mode != "sleep" and not self.drag and not self.busy():
            self.speak(interrupt=False)
        self.schedule_auto_message()

    def go_gym(self):
        """Arkasında kapı açılır, içeri girer; 10 dk sonra aynı kapıdan geri gelir."""
        self.mode = None
        self.bees = self.flies = 0
        self.set_state("gym_out", GYM_FRAMES)
        self.say(self.cfg.get("spor_sozu", "10 dk sonra gelicem"), 3000, sound="kapi")

    def go_away(self, minutes=10):
        self.hidden = True
        self.bubble.hide()
        self.root.withdraw()
        self.set_state("away")
        self.return_job = self.root.after(int(minutes * 60000), self.come_back)

    def come_back(self):
        if self.return_job:
            self.root.after_cancel(self.return_job)
            self.return_job = None
        self.hidden = False
        self.y = self.ground_y()
        self.set_state("gym_in", GYM_FRAMES)
        self.label.config(image=self.image_for(pose_for("gym_in", 0)))
        self.root.deiconify()
        force_topmost(self.root)
        self.sounds.play("kapi")

    def check_signal(self):
        """Exe'ye tekrar çift tıklanınca: spordaysa hemen dönsün, değilse kendini göstersin."""
        if self.signal.triggered():
            if self.state == "away":
                self.come_back()
            elif not self.busy():
                force_topmost(self.root)
                self.speak()
        self.root.after(400, self.check_signal)

    def keep_on_top(self):
        if not self.hidden:
            force_topmost(self.root)
            for win, shown in ((self.bubble.win, self.bubble.visible),
                               (self.menu.win, self.menu.visible)):
                if shown:
                    force_topmost(win)
        self.root.after(1500, self.keep_on_top)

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
               ("kalp", 1): "cin"}.get((s, t))
        if cue:
            self.sounds.play(cue)

    def tick(self):
        self.t += 1
        self.state_t += 1
        s = self.state
        if s == "fall":
            self.fall_step()
        elif s == "walk":
            if self.follow:
                self.follow_target()
            dx = self.target_x - self.x
            step = self.scale * (2 if self.follow and abs(dx) > 120 * self.scale else 1)
            self.x += min(abs(dx), step) * (1 if dx > 0 else -1)
            self.look_dir = (1 if dx > 0 else -1, 0)
            if abs(dx) <= step:
                self.set_state("idle")
        elif self.timer:
            self.timer -= 1
            if s in ("kissL", "kissR") and self.state_t == KISS_LAUNCH:
                self.launch_kiss()
            if not self.timer:
                if s == "gym_out":
                    self.go_away()
                else:
                    self.set_state(self.rest_state())
        elif s == "idle":
            self.idle_behaviour()
        self.timed_sounds()
        if self.state not in ("drag", "fall"):
            self.y = self.ground_y()
        if not self.hidden:
            pose = pose_for(self.state, self.state_t, self.look_dir)
            if self.bees:
                self.bees -= 1
                pose = pose._replace(fx=pose.fx + bee_fx(self.t))
            if self.flies:
                self.flies -= 1
                pose = pose._replace(fx=pose.fx + butterfly_fx(self.t))
            if (self.outfit_now() == "forma" and pose.arms == "down" and pose.prop is None
                    and not pose.chair and pose.door is None):
                pose = pose._replace(prop=f"flag{(self.t // 4) % 2}")   # formalıyken bayrak
            self.label.config(image=self.image_for(pose))
            self.place()
            if self.bubble.visible:
                self.bubble.follow(*self.head_anchor())
        # zamanlamayı telafi et: iş ne kadar sürerse sürsün kareler 60 ms'de bir gelsin
        now = time.perf_counter()
        if self.next_tick is None or now - self.next_tick > 0.25:
            self.next_tick = now
        self.next_tick += TICK / 1000
        self.root.after(max(1, int((self.next_tick - now) * 1000)), self.tick)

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
        if self.follow and not self.menu.visible:
            if self.follow_target():
                self.set_state("walk")
            return
        if self.state_t % 40 == 0 and random.random() < 0.35:
            self.look_dir = (random.choice((-1, 0, 0, 1)), 0)
        if (self.wander and not self.menu.visible and self.state_t > 80
                and random.random() < 0.012):
            left, _, right, _ = self.area()
            target = self.x + random.uniform(-70, 70) * self.scale
            target = min(max(target, left), right - self.w)
            if abs(target - self.x) > 12 * self.scale:
                self.target_x = target
                self.set_state("walk")

    # ------------------------------------------------------------ menü
    def open_menu(self, items, animate=True):
        self.bubble.hide()
        sit = 3 if self.state in ("tv", "sleep") else 0
        cx = self.x + (OX + 16) * self.scale
        cy = self.y + (OY + 20 + sit) * self.scale
        self.menu.open(items, cx, cy, 21 * self.scale, animate)
        self.sounds.play("pop")

    def show_menu(self, e=None):
        if self.menu.visible and e is not None:
            self.menu.close()
            return
        if self.busy():
            return
        tv, sleep, beat = (self.mode == m for m in ("tv", "sleep", "beat"))
        self.open_menu([
            (0, "■" if tv else "▶", "Bitir" if tv else "Dizi",
             lambda: self.set_mode(None if tv else "tv"), tv),
            (0, "☀" if sleep else "☾", "Uyan" if sleep else "Uyu",
             lambda: self.set_mode(None if sleep else "sleep"), sleep),
            (0, "♥", "Sarıl", self.hug, False),
            (0, "♪", "Dans", self.dance, False),
            (0, "★", "Kaslar", self.flex, False),
            (0, "✊", "Döv", self.toggle_beat, beat),
            (0, "♡", "Öpücük", self.kiss, False),
            (1, "✿", "Kıyafet", self.show_outfit_menu, False),
            (1, "⚙", "Ayarlar", self.show_settings_menu, False),
            (1, "⚽", "Spora git", self.go_gym, False),
        ])

    def show_settings_menu(self, animate=True):
        """Ayarlar halkası: değiştirince menü kapanmaz, yeni durumu gösterir."""
        def act(fn):
            return lambda: (fn(), self.show_settings_menu(animate=False))
        self.open_menu([
            (0, "➜", "Peşimden", act(self.toggle_follow), self.follow, True),
            (0, "⇆", "Gezin", act(self.toggle_wander), self.wander, True),
            (0, "↕", SIZE_NAMES[self.size_name], act(self.cycle_size), False, True),
            (0, "♫", "Ses", act(self.toggle_sound), self.sounds.enabled, True),
            (0, "✕", "Kapat", self.quit, False),
            (1, "↩", "Geri", self.show_menu, False),
        ], animate)

    def show_outfit_menu(self):
        items = [(0, OUTFIT_ICONS[k], v["ad"], (lambda k=k: self.set_outfit(k)), k == self.outfit)
                 for k, v in OUTFITS.items()]
        items.append((1, "↩", "Geri", self.show_menu, False))
        self.open_menu(items)

    def toggle_wander(self):
        self.wander = not self.wander
        if not self.wander and self.state == "walk" and not self.follow:
            self.set_state("idle")
        self.save_settings()

    def cycle_size(self):
        order = list(SIZES)
        self.set_size(order[(order.index(self.size_name) + 1) % len(order)])

    def quit(self):
        """'Seni seviyorum!' deyip kapanır."""
        self.mode = None
        self.speak(self.words()[0])
        self.root.after(1500, self.root.destroy)


def main():
    enable_dpi_awareness()
    if already_running():
        ShowSignal.send()          # zaten açık: ona "görün" de ve çık
        return
    Pet().root.mainloop()


if __name__ == "__main__":
    main()
