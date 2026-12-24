"""Lay the Behance frames out: render + small labels in the manner of the KHIONE project.

    python make_frames.py            all frames  -> frames/NN_name.jpg  (4000 x 2250)
    python make_frames.py 01 08      only these numbers
    python make_frames.py --cover    also writes frames/cover_2134x1669.jpg (Behance cover size) from frame 01

What is drawn (sizes measured on the KHIONE frames, 4000 px wide):
  label    “ Text ” in a wide extra-bold face, cap height about 30 px, white, no leader line
  marker   a thin white ring 28 px across on the part the label names
  caption  small capitals at the bottom centre
  title    the product name (the same art that is printed on the blank) at the top centre of the cover
A light film grain goes over the whole picture, as on the reference, after a faint lens glow and vignette.  Texts and positions are in FRAMES below;
positions are fractions of the picture (x from the left, y from the top) and mean the centre of the item.
Every item is white with a soft dark halo, as on the reference; where the picture behind it is light (the sunlit
floor) it is drawn in near-black instead, without the halo.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

Image.MAX_IMAGE_PIXELS = None
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "assets", "fonts", "Archivo-VF.ttf")          # SIL OFL, see assets/fonts/OFL.txt
NAME_ART = os.path.join(HERE, "..", "archive_v2_ribbon_ribs", "drawing_A3", "patterns", "layout_d", "name.png")
W, H = 4000, 2250
GRAIN = 2.4                    # standard deviation of the grain in 8-bit steps; 0 turns it off
BLOOM = 0.16                   # glow around the brightest highlights (0 turns it off)
VIGNETTE = 0.10                # darkening of the corners (0 turns it off)

COVER_ZOOM = 1.18              # Behance cover: how much tighter than the full frame height
COVER_CENTRE = (0.50, 0.47)    # its centre in the cover render (x from the left, y from the top)
COVER_TITLE = (0.5, 0.115)     # the name on it

FRAMES = {
    "01": dict(src="01_cover", title=(0.5, 0.093), by=("YUE.", (0.5, 0.932)),
               labels=[("2026", (0.15, 0.5)), ("SHRIMP ROD", (0.85, 0.5))]),
    "02": dict(src="02_pattern", labels=[("Scale Pattern", (0.16, 0.30))]),
    "03": dict(src="03_sunframe", labels=[("Scale Frame", (0.16, 0.16))]),
    "04": dict(src="04_lean", labels=[("Scale Frame", (0.80, 0.30))]),
    "05": dict(src="05_pair", labels=[("Emerald Frame", (0.19, 0.50)), ("Gold Frame", (0.81, 0.50))],
               markers=[(0.428, 0.50), (0.572, 0.50)], caption="HANDLE"),
    "06": dict(src="06_exploded", labels=[("Emerald Frame", (0.19, 0.50)), ("Gold Frame", (0.81, 0.50))],
               markers=[(0.428, 0.50), (0.572, 0.50)], caption="HANDLE"),
    "07": dict(src="07_band", labels=[("Gold Band", (0.70, 0.52))], markers=[(0.52, 0.52)]),
    "08": dict(src="08_print", labels=[("Ribbon Print", (0.80, 0.26))], markers=[(0.62, 0.26)]),
    "09": dict(src="09_butt", labels=[("Butt Cap", (0.80, 0.50))], markers=[(0.66, 0.50)]),
    "10": dict(src="10_final", caption="FINAL RENDER"),
}


def font(size, weight=800, width=125):
    f = ImageFont.truetype(FONT, size)
    axes = [a["name"] for a in f.get_variation_axes()]
    vals = {b"Weight": weight, b"Width": width}
    f.set_variation_by_axes([vals[a] for a in axes])
    return f


def soft_shadow(layer, radius=14, strength=0.55):
    """Dark halo under the white items, so they hold on a mid-grey ground too."""
    a = layer.split()[3].filter(ImageFilter.GaussianBlur(radius))
    a = a.point(lambda v: int(v * strength))
    sh = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    sh.putalpha(a)
    return sh


WHITE, INK = (255, 255, 255, 255), (14, 14, 14, 255)
LIGHT_GROUND = 0.36            # mean brightness (0..1) behind an item above which it is drawn in INK


class Marks:
    """The white layer and the dark layer of one frame; each item goes to one of them by what lies behind it."""

    def __init__(self, img):
        self.grey = np.asarray(img.convert("L")).astype(np.float32) / 255.0
        self.white = Image.new("RGBA", img.size, (0, 0, 0, 0))
        self.dark = Image.new("RGBA", img.size, (0, 0, 0, 0))

    def layer(self, box):
        """box: x0, y0, x1, y1 of the item in pixels."""
        h, w = self.grey.shape
        x0, y0, x1, y1 = (int(round(v)) for v in box)
        part = self.grey[max(0, y0):min(h, y1), max(0, x0):min(w, x1)]
        light = part.size and float(part.mean()) > LIGHT_GROUND
        return (self.dark, INK) if light else (self.white, WHITE)

    def text(self, xy, text, f, tracking=0.0):
        """Centred text with optional letter spacing (in em)."""
        probe = ImageDraw.Draw(self.white)
        gap = f.size * tracking
        widths = [probe.textlength(ch, font=f) for ch in text]
        total = sum(widths) + gap * (len(text) - 1)
        layer, ink = self.layer((xy[0] - total / 2, xy[1] - f.size * 0.6, xy[0] + total / 2, xy[1] + f.size * 0.6))
        d = ImageDraw.Draw(layer)
        x = xy[0] - total / 2
        for ch, w in zip(text, widths):
            d.text((x, xy[1]), ch, font=f, fill=ink, anchor="lm")
            x += w + gap

    def ring(self, xy, r, width):
        layer, ink = self.layer((xy[0] - 3 * r, xy[1] - 3 * r, xy[0] + 3 * r, xy[1] + 3 * r))
        ImageDraw.Draw(layer).ellipse((xy[0] - r, xy[1] - r, xy[0] + r, xy[1] + r), outline=ink, width=width)

    def art(self, xy, path, width):
        art = Image.open(path).convert("RGBA")
        art = art.resize((width, round(art.height * width / art.width)), Image.LANCZOS)
        x0, y0 = round(xy[0] - art.width / 2), round(xy[1] - art.height / 2)
        layer, ink = self.layer((x0, y0, x0 + art.width, y0 + art.height))
        flat = Image.new("RGBA", art.size, ink[:3] + (0,))
        flat.putalpha(art.split()[3])
        layer.alpha_composite(flat, (x0, y0))

    def onto(self, img, radius=14, strength=0.55):
        out = img.convert("RGBA")
        out.alpha_composite(soft_shadow(self.white, radius, strength))
        out.alpha_composite(self.white)
        out.alpha_composite(self.dark)
        return out.convert("RGB")


def overlay(spec, img):
    w, h = img.size
    k = w / 4000.0
    m = Marks(img)
    f_label = font(round(44 * k))
    for text, (fx, fy) in spec.get("labels", []):
        m.text((fx * w, fy * h), "\u201c " + text + " \u201d", f_label, 0.01)
    for fx, fy in spec.get("markers", []):
        m.ring((fx * w, fy * h), 14 * k, max(2, round(3 * k)))
    if spec.get("caption"):
        m.text((0.5 * w, 0.967 * h), spec["caption"], font(round(27 * k), 800, 125), 0.06)
    if spec.get("by"):
        text, (fx, fy) = spec["by"]
        m.text((fx * w, fy * h), text, font(round(40 * k), 900, 125), 0.02)
    if spec.get("title"):
        fx, fy = spec["title"]
        m.art((fx * w, fy * h), NAME_ART, round(430 * k))
    return m.onto(img)


def lens(img, bloom=BLOOM, vignette=VIGNETTE):
    """What a real lens adds: a soft glow around the brightest highlights and slightly darker corners."""
    a = np.asarray(img).astype(np.float32) / 255.0
    h, w = a.shape[:2]
    if bloom > 0:
        hot = np.clip((a.max(axis=2) - 0.90) / 0.10, 0.0, 1.0)[..., None] * a
        src = Image.fromarray((hot * 255).astype(np.uint8))
        glow = (np.asarray(src.filter(ImageFilter.GaussianBlur(w / 300.0))).astype(np.float32) * 0.6
                + np.asarray(src.filter(ImageFilter.GaussianBlur(w / 80.0))).astype(np.float32) * 0.4) / 255.0
        a = 1.0 - (1.0 - a) * (1.0 - np.clip(glow * bloom * 4.0, 0.0, 1.0))
    if vignette > 0:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        r2 = ((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2
        a *= (1.0 - vignette * np.clip(r2 / 2.0, 0.0, 1.0) ** 1.5)[..., None]
    return Image.fromarray(np.clip(a * 255.0 + 0.5, 0, 255).astype(np.uint8))


def grain(img, sigma, seed):
    if sigma <= 0:
        return img
    a = np.asarray(img).astype(np.float32)
    rng = np.random.default_rng(seed)
    n = rng.normal(0.0, sigma, a.shape[:2]).astype(np.float32)
    return Image.fromarray(np.clip(a + n[..., None], 0, 255).astype(np.uint8))


def build(num):
    spec = FRAMES[num]
    src = os.path.join(HERE, "renders", spec["src"] + ".png")
    img = Image.open(src).convert("RGB")
    if img.size != (W, H):
        img = img.resize((W, H), Image.LANCZOS)
    img = grain(lens(img), GRAIN, int(num))
    out = overlay(spec, img)
    os.makedirs(os.path.join(HERE, "frames"), exist_ok=True)
    path = os.path.join(HERE, "frames", spec["src"] + ".jpg")
    out.save(path, quality=95, subsampling=0, optimize=True)
    print("frame", num, "->", os.path.relpath(path, HERE), "%.1f MB" % (os.path.getsize(path) / 1e6))
    return out


def cover(frame01):
    """Behance cover: 2134 x 1669 cut from the clean cover render, product centred, with the title."""
    cw, ch = 2134, 1669
    src = Image.open(os.path.join(HERE, "renders", "01_cover.png")).convert("RGB")
    scale = ch / src.height * COVER_ZOOM
    im = src.resize((round(src.width * scale), round(src.height * scale)), Image.LANCZOS)
    cx, cy = round(im.width * COVER_CENTRE[0]), round(im.height * COVER_CENTRE[1])
    box = (cx - cw // 2, cy - ch // 2, cx - cw // 2 + cw, cy - ch // 2 + ch)
    im = grain(lens(im.crop(box)), GRAIN, 99)
    m = Marks(im)
    m.art((cw * COVER_TITLE[0], ch * COVER_TITLE[1]), NAME_ART, 620)
    out = m.onto(im, 18, 0.6)
    path = os.path.join(HERE, "frames", "cover_2134x1669.jpg")
    out.save(path, quality=95, subsampling=0, optimize=True)
    print("cover ->", os.path.relpath(path, HERE), out.size)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    nums = args or sorted(FRAMES)
    first = None
    for n in nums:
        if os.path.exists(os.path.join(HERE, "renders", FRAMES[n]["src"] + ".png")):
            img = build(n)
            if n == "01":
                first = img
        else:
            print("frame", n, "skipped: no render yet")
    if "--cover" in sys.argv:
        cover(first)


if __name__ == "__main__":
    main()
