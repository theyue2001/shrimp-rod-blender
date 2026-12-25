"""Lay the second set out: render (renders2/, from render_set2.py) + a few small words in the corners.

    python make_frames2.py            all frames  -> frames2/NN_name.jpg  (the size of the render)
    python make_frames2.py 01 07      only these numbers
    python make_frames2.py --cover    also writes frames2/cover_2134x1669.jpg, cut out of the render of frame 04
    python make_frames2.py --draft    use the 30 % previews (preview/l_<shot>.png) -> preview/f_NN_name.jpg

The first set (make_frames.py) copied KHIONE: a label in quotes beside the product, a ring on the part, a caption
at the bottom centre.  This one follows the Behance projects with a badge that render_set2.py names: they put
next to nothing on the pictures.  So every frame only has a footer in the two lower corners, small capitals,
letter-spaced:
    left    what the frame shows
    right   its number in the set
Where the product fills the lower left corner (the macros) both stand in the lower right corner.
Frame 01 carries the name instead, in the middle and set exactly as on the cover (the author asked for that on
2026-12-25), with the kind of product and author / year in the lower corners.
Frame 07 (exploded view) names the parts: a hairline from each part to its name on the right.
No rings, no quotes, nothing else in the middle of a picture.  All lettering is one warm white.
The cover is the scale macro (frame 04) cut to the cover shape, with the name in the middle, a little larger than
the footers, and a small YUE. under it: the author picked that picture and likes the lettering small (2026-12-24).
Positions are fractions of the picture (x from the left, y from the top).
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

from make_frames import GRAIN, TITLE, font, grain, lens

HERE = os.path.dirname(os.path.abspath(__file__))
INK = (240, 236, 224, 255)         # warm white
MARGIN = 0.058                     # footer and title: distance from the left and right edge, of the picture width
FOOT_Y = 0.045                     # footer: distance of its middle from the lower edge, of the picture width
BLOOM, VIGNETTE = 0.12, 0.0        # the backdrop already falls off to the corners
TOTAL = 10

# number: (shot, footer text, where: "split" = text left and number right, "right" = both in the right corner)
FRAMES = {
    "01": ("hero", None, "split"),
    "02": ("pattern", "Scale lattice", "right"),
    "03": ("duo", "Emerald / Gold", "split"),
    "04": ("scales", "Scales", "right"),
    "05": ("cage", "Scale frame", "split"),
    "06": ("axis", "Down the axis \u2014 five scales around", "split"),
    "07": ("exploded", "Exploded view", "split"),
    "08": ("band", "Front band", "split"),
    "09": ("butt", "Butt cap", "split"),
    "10": ("final", "Emerald & Gold", "split"),
}
SUBTITLE, AUTHOR = "Shrimp rod handle", "YUE. \u2014 2026"

# 07: part names and where each part is in the picture (x just right of its edge, y of its middle); measured on
# renders2/07_exploded.png (the stack sits left of centre, x0 = -20 mm in render_set2.py, so the names fit beside it)
PARTS = [("Front cone", 0.460, 0.170), ("Gold band", 0.460, 0.2333), ("Scale frame", 0.464, 0.435),
         ("Inner tube", 0.420, 0.665), ("Gold band", 0.460, 0.7734), ("Butt cap", 0.460, 0.8357),
         ("Cap button", 0.444, 0.907)]
PART_TEXT_X = 0.574                # the names start here

# cover: cut out of the render of this frame.  COVER_AT is the point of that render that becomes the middle of the
# cover, where the name stands: the unlit band of an arch, black and even for 80 px around the word (measured on
# renders2/04_scales.png), so small lettering reads there.  COVER_SPAN is the width of the cut, of the render width.
COVER_FROM = "04"
COVER_AT = (0.5536, 0.3629)
COVER_SPAN = 0.893
# The name and, under it, the author: sizes in px on the 2134 px cover.  The author asked for the name "a little
# larger" than the footer lettering (26 px there) with "a small YUE." below.  Both lines stay inside the black band
# with 44 px to spare; a name above about 50 px starts to touch the lit edges.
COVER_NAME, COVER_BY, COVER_GAP = 44, 22, 33       # name size, author size, clear space between the two lines
COVER_AUTHOR = "YUE."
# 01: the handle runs through the middle, so a soft dark patch goes under the name (half width and half height in
# px on the 2800 px frame, strength 0..1).
HERO_DIM = (270, 125, 0.55)
# One clip, the front band, carries the same name on every frame (make_gif.py --name).  A GIF is only 640 to 800 px wide, where the
# cover's proportion leaves "YUE." 7 px high, so there both lines are set NAME_CLIP times larger.
NAME_CLIP = 1.35


def put(layer, xy, text, f, tracking=0.0, anchor="l", fill=INK):
    """Letter-spaced text; xy is the left end, the right end or the middle of the line (anchor l, r, m)."""
    d = ImageDraw.Draw(layer)
    gap = f.size * tracking
    widths = [d.textlength(ch, font=f) for ch in text]
    total = sum(widths) + gap * (len(text) - 1)
    x = xy[0] - {"l": 0.0, "m": total / 2, "r": total}[anchor]
    for ch, w in zip(text, widths):
        d.text((x, xy[1]), ch, font=f, fill=fill, anchor="lm")
        x += w + gap
    return total


def line(layer, a, b, width):
    """A hairline, drawn four times too large and reduced."""
    s = 4
    x0, y0 = min(a[0], b[0]) - 4, min(a[1], b[1]) - 4
    w, h = int(abs(a[0] - b[0]) + 8), int(abs(a[1] - b[1]) + 8)
    tile = Image.new("L", (w * s, h * s), 0)
    ImageDraw.Draw(tile).line(((a[0] - x0) * s, (a[1] - y0) * s, (b[0] - x0) * s, (b[1] - y0) * s), fill=255,
                              width=max(1, round(width * s)))
    paint = Image.new("RGBA", (w, h), INK)
    paint.putalpha(tile.resize((w, h), Image.LANCZOS))
    layer.alpha_composite(paint, (round(x0), round(y0)))


def halo(layer, radius, strength=0.5):
    """Soft dark halo under the lettering, so it holds where the backdrop is at its lightest."""
    a = layer.split()[3].filter(ImageFilter.GaussianBlur(radius)).point(lambda v: int(v * strength))
    sh = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    sh.putalpha(a)
    return sh


def signature(layer, k):
    """The name with the author small under it, the two together in the middle.  k: scale from the 2134 px cover."""
    w, h = layer.size
    h1, h2 = 0.72 * COVER_NAME * k, 0.72 * COVER_BY * k          # capital height of each line
    gap = COVER_GAP * k
    top = h / 2 - (h1 + gap + h2) / 2
    put(layer, (w / 2, top + h1 / 2), TITLE, font(round(COVER_NAME * k), 500, 108), 0.26, "m")
    put(layer, (w / 2, top + h1 + gap + h2 / 2), COVER_AUTHOR, font(round(COVER_BY * k), 500, 108), 0.22, "m")


def dim_middle(img, k):
    """A soft dark patch in the middle of the picture, for lettering that stands on the product."""
    rx, ry, strength = HERO_DIM[0] * k, HERO_DIM[1] * k, HERO_DIM[2]
    cx, cy = img.width / 2, img.height / 2
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=int(255 * strength))
    shade = Image.new("RGBA", img.size, (0, 6, 4, 0))
    shade.putalpha(mask.filter(ImageFilter.GaussianBlur(70 * k)))
    img.alpha_composite(shade)


def name_plate(size):
    """The name in the middle with its dark patch, on a clear sheet the size of one animation frame."""
    w = size[0]
    plate = Image.new("RGBA", size, (0, 0, 0, 0))
    dim_middle(plate, NAME_CLIP * w / 2800.0)
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    signature(layer, NAME_CLIP * w / 2134.0)
    plate.alpha_composite(halo(layer, 12 * w / 2800.0, 0.8))
    plate.alpha_composite(layer)
    return plate


def overlay(num, img):
    w, h = img.size
    k = w / 2800.0
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    small = font(round(34 * k), 500, 108)
    x0, x1, yf = MARGIN * w, (1 - MARGIN) * w, h - FOOT_Y * w
    shot, foot, where = FRAMES[num]
    if num == "01":
        signature(layer, w / 2134.0)        # the same size as on the cover when both are shown at one width
        put(layer, (x0, yf), SUBTITLE.upper(), small, 0.22)
        put(layer, (x1, yf), AUTHOR.upper(), small, 0.22, "r")
    elif where == "right":
        put(layer, (x1, yf), "%s   \u2014   %s / %02d" % (foot.upper(), num, TOTAL), small, 0.22, "r")
    else:
        put(layer, (x0, yf), foot.upper(), small, 0.22)
        put(layer, (x1, yf), "%s / %02d" % (num, TOTAL), small, 0.22, "r")
    if shot == "exploded":
        f = font(round(34 * k), 500, 108)
        for name, px, py in PARTS:
            y = py * h
            line(layer, (px * w + 26 * k, y), (PART_TEXT_X * w - 26 * k, y), 1.6 * k)
            put(layer, (PART_TEXT_X * w, y), name.upper(), f, 0.22)
    out = img.convert("RGBA")
    if num == "01":
        dim_middle(out, k)
    out.alpha_composite(halo(layer, 12 * k))
    out.alpha_composite(layer)
    return out.convert("RGB")


def source(num, draft):
    shot = FRAMES[num][0]
    if draft:
        im = Image.open(os.path.join(HERE, "preview", "l_%s.png" % shot)).convert("RGB")
        return im.resize((round(im.width / 0.3), round(im.height / 0.3)), Image.LANCZOS)    # previews are 30 %
    return Image.open(os.path.join(HERE, "renders2", "%s_%s.png" % (num, shot))).convert("RGB")


def build(num, draft):
    shot = FRAMES[num][0]
    img = grain(lens(source(num, draft), BLOOM, VIGNETTE), GRAIN, 100 + int(num))
    out = overlay(num, img)
    folder = os.path.join(HERE, "preview" if draft else "frames2")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, ("f_%s_%s.jpg" if draft else "%s_%s.jpg") % (num, shot))
    out.save(path, quality=88 if draft else 95, subsampling=0, optimize=True)
    print("frame", num, "->", os.path.relpath(path, HERE), out.size, "%.1f MB" % (os.path.getsize(path) / 1e6))


def cover(draft):
    """Behance cover, 2134 x 1669: frame 04's render cut around COVER_AT; name and author small in the middle."""
    cw, ch = 2134, 1669
    im = source(COVER_FROM, draft)
    w = round(COVER_SPAN * im.width)
    h = round(w * ch / cw)
    x0, y0 = round(COVER_AT[0] * im.width - w / 2), round(COVER_AT[1] * im.height - h / 2)
    if x0 < 0 or y0 < 0 or x0 + w > im.width or y0 + h > im.height:
        raise SystemExit("cover: the cut leaves the render; lower COVER_SPAN or move COVER_AT")
    im = grain(lens(im.crop((x0, y0, x0 + w, y0 + h)).resize((cw, ch), Image.LANCZOS), BLOOM, VIGNETTE), GRAIN, 99)
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    signature(layer, 1.0)
    out = im.convert("RGBA")
    out.alpha_composite(halo(layer, 10))
    out.alpha_composite(layer)
    path = os.path.join(HERE, "preview" if draft else "frames2", "cover_2134x1669.jpg")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    out.convert("RGB").save(path, quality=95, subsampling=0, optimize=True)
    print("cover ->", os.path.relpath(path, HERE), out.size)


def main():
    draft = "--draft" in sys.argv
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    for n in args or sorted(FRAMES):
        shot = FRAMES[n][0]
        have = os.path.join(HERE, "preview", "l_%s.png" % shot) if draft else os.path.join(HERE, "renders2", "%s_%s.png" % (n, shot))
        if os.path.exists(have):
            build(n, draft)
        else:
            print("frame", n, "skipped: no render yet")
    if "--cover" in sys.argv:
        cover(draft)


if __name__ == "__main__":
    main()
