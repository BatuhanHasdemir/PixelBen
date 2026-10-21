"""config.json'daki görünüşe göre karakterin yüzünden ikon.ico üretir (Pillow gerekir)."""
import json
import os

from PIL import Image

from scenes import pose_for, render
from sprites import palette

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "config.json"), encoding="utf-8") as f:
    cfg = json.load(f)

grid = render(pose_for("love", 1), palette(cfg.get("renkler")), cfg.get("gorunus", {}))
x0, y0, size = 13, 11, 22
img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
for y in range(size):
    for x in range(size):
        c = grid.px[y0 + y][x0 + x]
        if c:
            img.putpixel((x, y), tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) + (255,))
img = img.resize((256, 256), Image.NEAREST)
img.save(os.path.join(HERE, "ikon.ico"), sizes=[(16, 16), (32, 32), (48, 48), (256, 256)])
print("ikon.ico yazıldı")
