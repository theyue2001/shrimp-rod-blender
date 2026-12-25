"""Lay the Behance frames out: render + small labels in the manner of the KHIONE project.

    python make_frames.py            all frames  -> frames/NN_name.jpg  (4000 x 2250)
    python make_frames.py 01 08      only these numbers
    python make_frames.py --cover    also writes frames/cover_2134x1669.jpg (Behance cover size) from render 01

What is drawn (sizes and places measured on the ten KHIONE frames, 4000 px wide):
  label    “ Text ” in a wide extra-bold face, cap height about 30 px, no leader line.  It stands in the empty
           black beside the product: on KHIONE at x 0.15 or 0.85, about half way up
  marker   a thin ring on the part the label names, on the same horizontal line as the label, at the edge of the
           part that faces the label.  29 px across where the frame shows whole parts (05, 06), 63 px on the
           close-ups (07 to 09); the line is 4 px.  From the ring to the label there are 270 to 370 px of black
  caption  small capitals at the bottom centre (05, 06, 10)
  cover    the project name at the top centre, a label left and right of the product, the author's mark at the
           bottom centre
A light film grain goes over the whole picture, as on the reference, after a faint lens glow and vignette.  Texts
and positions are in FRAMES below; positions are fractions of the picture (x from the left, y from the top) and
mean the centre of the item.
Every item is white with a soft dark halo.  KHIONE is white throughout; here an item turns near-black, without the
halo, only where the picture behind it is so light that white would be the weaker of the two (see LIGHT_GROUND).

The rods lie at a slant in 05, 06 and 08, so a label cannot stand left and right of them as on KHIONE.  It stands
where a horizontal line from the named part runs into empty black: left of the corner where each scale frame
begins (05, 06), right of the blank below the braid (08).
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

Image.MAX_IMAGE_PIXELS = None
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "assets", "fonts", "Archivo-VF.ttf")          # SIL OFL, see assets/fonts/OFL.txt
W, H = 4000, 2250
GRAIN = 2.4                    # standard deviation of the grain in 8-bit steps; 0 turns it off
BLOOM = 0.16                   # glow around the brightest highlights (0 turns it off)
VIGNETTE = 0.10                # darkening of the corners (0 turns it off)

TITLE = "LADON"                # the project name on the cover (the user asked on 2026-12-24 for a new, dragon name)
TITLE_FACE = dict(weight=500, width=125, tracking=0.30)     # the same family as the labels, lighter and spaced out
TITLE_SIZE = 92                # font size on the 4000 px frame; the cap height is 0.7 of it

COVER_ZOOM = 1.04              # Behance cover: how much tighter than the full frame height
COVER_CENTRE = (0.55, 0.50)    # its centre in the cover render (x from the left, y from the top)
COVER_TITLE = (0.5, 0.105)     # the name on it
COVER_TITLE_SIZE = 132

RING, RING_CLOSE_UP, RING_LINE = 29, 63, 4        # outer diameters and line width in px on the 4000 px frame

# markers: (x, y) for the small ring, (x, y, diameter) for another size
FRAMES = {
    "01": dict(src="01_cover", title=(0.5, 0.093), by=("YUE.", (0.5, 0.945)),
               labels=[("2026", (0.15, 0.5)), ("SHRIMP ROD", (0.85, 0.5))]),
    "02": dict(src="02_pattern", labels=[("Scale Pattern", (0.85, 0.80))]),
    "03": dict(src="03_sunframe", labels=[("Scale Frame", (0.15, 0.15))]),
    "04": dict(src="04_lean", labels=[("Scale Frame", (0.85, 0.45))]),
    "05": dict(src="05_pair", labels=[("Emerald Frame", (0.2124, 0.3084)), ("Gold Frame", (0.2629, 0.6658))],
               markers=[(0.3763, 0.3084), (0.4138, 0.6658)], caption="HANDLE"),
    "06": dict(src="06_exploded", labels=[("Emerald Frame", (0.1599, 0.3529)), ("Gold Frame", (0.2036, 0.6289))],
               markers=[(0.3363, 0.3529), (0.3670, 0.6289)], caption="HANDLE"),
    "07": dict(src="07_band", labels=[("Gold Band", (0.53, 0.53))], markers=[(0.372, 0.53, RING_CLOSE_UP)]),
    "08": dict(src="08_print", labels=[("Ribbon Print", (0.76, 0.52))], markers=[(0.555, 0.52, RING_CLOSE_UP)]),
    "09": dict(src="09_butt", labels=[("Butt Cap", (0.79, 0.535))], markers=[(0.632, 0.535, RING_CLOSE_UP)]),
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
# Brightness (0..1, display values) behind an item above which it is drawn in INK.  0.46 is where white and INK
# give the same contrast ratio; the sunlit floor of 01 and 03 is 0.37, so everything on it stays white.  The
# darkest seventh of the ground decides: a ring half on a gold part and half on the black beside it stays white.
LIGHT_GROUND = 0.46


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
        light = part.size and float(np.percentile(part, 15)) > LIGHT_GROUND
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

    def ring(self, xy, dia, width):
        """dia: outer diameter.  Drawn four times too large and reduced, for a smooth line.
        The ground is judged on twice the ring's size, so that the black beside a part's edge counts."""
        layer, ink = self.layer((xy[0] - dia, xy[1] - dia, xy[0] + dia, xy[1] + dia))
        s, n = 4, int(dia) + 6
        tile = Image.new("L", (n * s, n * s), 0)
        c, r = n * s / 2.0, dia * s / 2.0
        ImageDraw.Draw(tile).ellipse((c - r, c - r, c + r, c + r), outline=255, width=round(width * s))
        paint = Image.new("RGBA", (n, n), ink)
        paint.putalpha(tile.resize((n, n), Image.LANCZOS))
        layer.alpha_composite(paint, (round(xy[0] - n / 2), round(xy[1] - n / 2)))

    def onto(self, img, radius=14, strength=0.55):
        out = img.convert("RGBA")
        out.alpha_composite(soft_shadow(self.white, radius, strength))
        out.alpha_composite(self.white)
        out.alpha_composite(self.dark)
        return out.convert("RGB")


def title(m, xy, size):
    m.text(xy, TITLE, font(round(size), TITLE_FACE["weight"], TITLE_FACE["width"]), TITLE_FACE["tracking"])


def overlay(spec, img):
    w, h = img.size
    k = w / 4000.0
    m = Marks(img)
    f_label = font(round(44 * k))
    for text, (fx, fy) in spec.get("labels", []):
        m.text((fx * w, fy * h), "\u201c " + text + " \u201d", f_label, 0.01)
    for fx, fy, *dia in spec.get("markers", []):
        m.ring((fx * w, fy * h), (dia[0] if dia else RING) * k, RING_LINE * k)
    if spec.get("caption"):
        m.text((0.5 * w, 0.967 * h), spec["caption"], font(round(27 * k), 800, 125), 0.06)
    if spec.get("by"):
        text, (fx, fy) = spec["by"]
        m.text((fx * w, fy * h), text, font(round(40 * k), 900, 125), 0.02)
    if spec.get("title"):
        fx, fy = spec["title"]
        title(m, (fx * w, fy * h), TITLE_SIZE * k)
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


def cover():
    """Behance cover: 2134 x 1669 cut from the clean cover render, product centred, with the title."""
    cw, ch = 2134, 1669
    src = Image.open(os.path.join(HERE, "renders", "01_cover.png")).convert("RGB")
    scale = ch / src.height * COVER_ZOOM
    im = src.resize((round(src.width * scale), round(src.height * scale)), Image.LANCZOS)
    cx, cy = round(im.width * COVER_CENTRE[0]), round(im.height * COVER_CENTRE[1])
    box = (cx - cw // 2, cy - ch // 2, cx - cw // 2 + cw, cy - ch // 2 + ch)
    if box[0] < 0 or box[1] < 0 or box[2] > im.width or box[3] > im.height:
        raise SystemExit("cover: COVER_ZOOM and COVER_CENTRE put the cut outside the render")
    im = grain(lens(im.crop(box)), GRAIN, 99)
    m = Marks(im)
    title(m, (cw * COVER_TITLE[0], ch * COVER_TITLE[1]), COVER_TITLE_SIZE)
    out = m.onto(im, 18, 0.6)
    os.makedirs(os.path.join(HERE, "frames"), exist_ok=True)
    path = os.path.join(HERE, "frames", "cover_2134x1669.jpg")
    out.save(path, quality=95, subsampling=0, optimize=True)
    print("cover ->", os.path.relpath(path, HERE), out.size)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    for n in args or sorted(FRAMES):
        if os.path.exists(os.path.join(HERE, "renders", FRAMES[n]["src"] + ".png")):
            build(n)
        else:
            print("frame", n, "skipped: no render yet")
    if "--cover" in sys.argv:
        cover()


if __name__ == "__main__":
    main()
