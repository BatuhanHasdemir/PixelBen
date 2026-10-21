"""Tüm pozları tek bir PNG'ye çizer (görünüşü ayarlarken kontrol için).

Kullanım:  python onizleme.py   ->  onizleme.png
"""
import json
import os
import tkinter as tk

from scenes import bee_fx, butterfly_fx, pose_for, render
from sprites import H, W, palette

HERE = os.path.dirname(os.path.abspath(__file__))
SHOTS = [("idle", 0), ("idle", 8), ("walk", 0), ("walk", 3), ("drag", 0), ("fall", 0),
         ("wave", 0), ("love", 5), ("dance", 4), ("sleep", 8), ("tv", 10), ("tv", 55),
         ("tv", 80), ("flex", 2), ("flex", 6), ("flex", 12), ("flex", 24), ("punchR", 1),
         ("punchR", 2), ("punchR", 8), ("punchL", 2), ("gym_out", 3), ("gym_out", 10),
         ("gym_out", 17), ("gym_out", 25), ("gym_out", 32), ("gym_out", 38), ("gym_out", 46),
         ("gym_in", 26), ("bees", 3), ("bees", 14), ("kalp", 3), ("yanak", 0), ("yiyecem", 4),
         ("goz_kirp", 0), ("reverans", 10), ("kanat", 3), ("flies", 5)]
SCALE = 4

with open(os.path.join(HERE, "config.json"), encoding="utf-8") as f:
    cfg = json.load(f)
pal = palette(cfg.get("renkler"))
look = cfg.get("gorunus", {})

root = tk.Tk()
root.withdraw()
sheet = tk.PhotoImage(width=W * len(SHOTS), height=H)
sheet.put("#d9e4f0", to=(0, 0, W * len(SHOTS), H))
for i, (state, t) in enumerate(SHOTS):
    if state == "bees":
        pose = pose_for("idle", t)._replace(fx=bee_fx(t))
    elif state == "flies":
        pose = pose_for("kanat", t)._replace(fx=butterfly_fx(t))
    else:
        pose = pose_for(state, t, (1, 0))
    grid = render(pose, pal, look)
    for y, row in enumerate(grid.px):
        for x, c in enumerate(row):
            if c:
                sheet.put(c, to=(i * W + x, y))
sheet.zoom(SCALE, SCALE).write(os.path.join(HERE, "onizleme.png"), format="png")
print("onizleme.png yazıldı")
