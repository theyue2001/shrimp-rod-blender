"""Render an .ai (PDF) back to the pixel grid of its source picture and measure the difference.

usage: compare.py SOURCE.png FILE.ai OUT_PREFIX [--bg R,G,B] [--zoom x0,y0,x1,y1,k ...]

Writes OUT_PREFIX_side.png (source | file | difference x4) and one OUT_PREFIX_zoomN.png per --zoom
(source above, file below, both enlarged k times; the file is re-rendered at that enlargement)."""
import argparse, json, os
import numpy as np
from PIL import Image
import pymupdf

ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("ai"); ap.add_argument("prefix")
ap.add_argument("--bg", default="255,0,255")
ap.add_argument("--zoom", action="append", default=[])
a = ap.parse_args()
bg = tuple(int(v) for v in a.bg.split(","))
info = json.load(open(os.path.splitext(a.ai)[0] + ".json"))
bx0, by0, bx1, by1 = info["px_box"]

src = Image.open(a.src).convert("RGBA")
canvas = Image.new("RGBA", src.size, bg + (255,)); canvas.alpha_composite(src)
S = np.array(canvas.convert("RGB")).astype(np.int16)
H, W = S.shape[:2]

doc = pymupdf.open(a.ai); page = doc[0]
kx = page.rect.width / (bx1 - bx0)                  # points per source pixel


def render(x0, y0, x1, y1, k):
    """Source-pixel window of the file, enlarged k times, composited on bg."""
    clip = pymupdf.Rect((x0 - bx0) * kx, (y0 - by0) * kx, (x1 - bx0) * kx, (y1 - by0) * kx)
    pix = page.get_pixmap(matrix=pymupdf.Matrix(k / kx, k / kx), clip=clip, alpha=True)
    im = Image.frombytes("RGBA", (pix.width, pix.height), pix.samples)
    # pymupdf returns premultiplied alpha
    arr = np.array(im).astype(np.float32); al = arr[..., 3:4] / 255
    out = arr[..., :3] + (1 - al) * np.array(bg, np.float32)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


R = np.array(render(0, 0, W, H, 1).resize((W, H))).astype(np.int16)
diff = np.abs(R - S).max(2)
print("pixels differing by more than 32/255: %.2f %%   more than 96/255: %.2f %%   mean abs diff %.2f" %
      ((diff > 32).mean() * 100, (diff > 96).mean() * 100, np.abs(R - S).mean()))
side = Image.new("RGB", (W, H * 3 + 20), (255, 255, 255))
side.paste(Image.fromarray(S.astype(np.uint8)), (0, 0))
side.paste(Image.fromarray(R.astype(np.uint8)), (0, H + 10))
side.paste(Image.fromarray(np.clip(diff * 4, 0, 255).astype(np.uint8)).convert("RGB"), (0, 2 * H + 20))
side.save(a.prefix + "_side.png")
for n, z in enumerate(a.zoom, 1):
    x0, y0, x1, y1, k = (float(v) for v in z.split(","))
    k = int(k)
    top = canvas.convert("RGB").crop((int(x0), int(y0), int(x1), int(y1))).resize((int(x1 - x0) * k, int(y1 - y0) * k), Image.LANCZOS)
    bot = render(x0, y0, x1, y1, k).resize(top.size)
    out = Image.new("RGB", (top.width, top.height * 2 + 10), (255, 255, 255))
    out.paste(top, (0, 0)); out.paste(bot, (0, top.height + 10))
    out.save("%s_zoom%d.png" % (a.prefix, n))
