"""Tüm pozları tek bir PNG'ye çizer (görünüşü ayarlarken kontrol için).

Kullanım:  python onizleme.py                       ->  onizleme.png (config.json)
           python onizleme.py sevgili\\config.json   ->  sevgili\\onizleme.png
Her kıyafetin bir örneği de sona eklenir.
"""
import json
import os
import sys
import tkinter as tk

from scenes import bee_fx, butterfly_fx, pose_for, render
from sprites import DEFAULT_OUTFITS, H, OUTFITS, W, outfit_style, palette

HERE = os.path.dirname(os.path.abspath(__file__))
SHOTS = [("idle", 0), ("idle", 8), ("walk", 0), ("walk", 3), ("drag", 0), ("fall", 0),
         ("wave", 0), ("love", 5), ("dance", 4), ("sleep", 8), ("tv", 10), ("tv", 55),
         ("tv", 80), ("flex", 2), ("flex", 6), ("flex", 12), ("flex", 24), ("punchR", 1),
         ("punchR", 2), ("punchR", 8), ("punchL", 2), ("vurR", 1), ("vurR", 4),
         ("hitL", 1), ("gym_out", 3), ("gym_out", 10),
         ("gym_out", 17), ("gym_out", 25), ("gym_out", 32), ("gym_out", 38), ("gym_out", 46),
         ("gym_in", 26), ("bees", 3), ("bees", 14), ("kalp", 3), ("yanak", 0), ("yiyecem", 4),
         ("goz_kirp", 0), ("reverans", 10), ("kanat", 3), ("flies", 5), ("cakR", 6),
         ("cakL", 6), ("kissL", 12), ("faint", 4), ("faint", 20), ("faint", 70),
         ("cicekli1", 5), ("atR", 3), ("egg_out", 4), ("egg_out", 16), ("egg_out", 34),
         ("egg_hatch", 20), ("egg_hatch", 30), ("yemek_bekle", 0), ("burger", 9),
         ("burger", 13), ("burger", 70), ("noel", 4), ("noel", 30), ("kovala", 3),
         ("kovala", 12), ("kac", 1), ("kac", 8), ("kose", 3), ("perisan", 8), ("keyif", 14)]
SCALE = 4

cfg_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "config.json")
with open(cfg_path, encoding="utf-8") as f:
    cfg = json.load(f)
out_path = os.path.join(os.path.dirname(os.path.abspath(cfg_path)), "onizleme.png")
tear = cfg.get("gorunus", {}).get("kas_yirtma", True)
if cfg.get("kaslar") == "twerk":                       # kas yerine twerk pozları
    i = next(k for k, (s, _) in enumerate(SHOTS) if s == "flex")
    SHOTS = (SHOTS[:i] + [("twerk", t) for t in (2, 8, 10, 11, 34, 36, 58, 80)]
             + [x for x in SHOTS[i:] if x[0] != "flex"])
outfits =[k for k in cfg.get("kiyafetler", []) if k in OUTFITS] or DEFAULT_OUTFITS
frames = [(s, t, "gunluk") for s, t in SHOTS] + [("idle", 8, k) for k in outfits]

root = tk.Tk()
root.withdraw()
sheet = tk.PhotoImage(width=W * len(frames), height=H)
sheet.put("#d9e4f0", to=(0, 0, W * len(frames), H))
for i, (state, t, outfit) in enumerate(frames):
    if state == "bees":
        pose = pose_for("idle", t)._replace(fx=bee_fx(t))
    elif state == "flies":
        pose = pose_for("kanat", t)._replace(fx=butterfly_fx(t))
    else:
        pose = pose_for(state, t, (1, 0), tear)
    outfit = "pijama" if state == "sleep" else outfit      # uygulamadaki gibi uyurken pijama
    colors, look = outfit_style(cfg, outfit)
    grid = render(pose, palette(colors), look)
    for y, row in enumerate(grid.px):
        for x, c in enumerate(row):
            if c:
                sheet.put(c, to=(i * W + x, y))
sheet.zoom(SCALE, SCALE).write(out_path, format="png")
print(out_path, "yazıldı")
