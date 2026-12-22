#!/usr/bin/env python3
"""Flat layout sheet: proposal D (deep green ground, gold ribbons) rearranged for a logo and a product name.

Requested 2026-12-22.  The customer ticked proposal D on blank_proposals.png ("現在我選擇以最下面那個為前面細長竿子
的貼圖"), then sent the drawing of an existing rod, DUALITY 160 ("你可以參考他原本細長竿子的排版，我之後會再提供給你
logo跟產品名稱"), then the TITAN logo ("以上是logo"), then "你先出平面圖給我".  After the first sheet, on the same day:
"空白部位名稱要叫naga 180，LOGO幫我換成符合整體配色的樣式", and after the second sheet, which had the name in a serif
italic: "不用斜體字，你就跟範例一樣就好正體" and "你改完就可以貼了".  After the first renders with the print: "為什麼畫質那麼差?
你要渲染最高品質的" - so the pictures for the render are now made much larger than the sheet needs (see PRINT_SS).

So this script only draws, like make_proposals.py.  Nothing here touches the .blend or the renders.

How the reference rod lays out its butt section, from the handle towards the tip (reference/duality_160_butt_section.png):
colour band | logo | colour band, a short motif, the product name between two thin rings, a long motif, bare blank,
the rings of the joint.  The same order is used here.  The braid of proposal D keeps its total length (it ends where
the 148 mm strip of D ended, give or take one period); two windows are opened in it, one for the logo next to the
handle and one for the product name.  The echoes at the three joints are those of proposal D, unchanged.

The logo is the customer's grey version with its light and dark mapped to gold (LOGO_GOLD); the shapes are untouched.
The product name is NAGA 180 in upright letters built like those of "DUALITY 160" on the reference rod: one stroke
width, rounded rectangles, slashed zero (name_picture; the reference has no N and no G, those two are made to match).

Output (folder layout_d/ next to this file):
  blank_layout_d.png   the sheet to show
  art_d_butt_1.png ..  the print of the butt section without logo and name (ribbons, thin lines, band on the green
                       ground), 181 px per mm, cut into pieces no wider than TILE px (they overlap a little)
  art_d_echo_1..3.png  the braids at the three joints, same resolution
  logo_gold.png        the logo in gold, transparent ground
  name.png             the product name, transparent ground
  layout_d.json        where everything sits, in mm along the rod (tip of the blank at x = 0)

Run with any Python that has numpy and pillow:
  python make_layout_d.py
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_proposals as mp  # noqa: E402

LOGO = os.path.join(HERE, "logo", "titan_logo_grey.png")
REFERENCE = os.path.join(HERE, "reference", "duality_160_butt_section.png")
OUT = os.path.join(HERE, "layout_d")
if not os.path.exists(mp.FONT_BOLD):               # make_proposals.py names the macOS fonts
    mp.FONT_BOLD, mp.FONT_REG = "C:/Windows/Fonts/msjhbd.ttc", "C:/Windows/Fonts/msjh.ttc"

# --- the layout, in mm, measured from the front of the two gold rings at the handle towards the tip ----------
# None of these numbers comes from the customer; they follow the order and rough proportions of the reference rod.
EDGE = mp.FERRULE_RINGS[0][0]         # x = 596.4, front of the two gold rings (model)
GAP_RING = 1.6                        # bare ground next to a ring / band
LINE = 0.35                           # thin gold line
GAP_LOGO = 1.3                        # between the logo and its two lines
LOGO_LENGTH = 17.5                    # the whole logo with its (R) mark; height follows from the artwork
BAND = 2.2                            # wide gold band closing the logo block
SHORT_PERIODS = 4                     # braid between the logo block and the name window
NAME_LENGTH = 32.0                    # window for the product name
LONG_EXTRA_PERIODS = 1                # strip 01 plus this many periods, on the tip side of the name window
NAME_TEXT_HEIGHT = 2.6                # letter height of the product name, about that of the logo
# the product name: words with their gold, top of the letters to their foot.  The second word is the deeper gold,
# like the two-tone "DUALITY 160" of the reference rod.
NAME_WORDS = (("NAGA", ((255, 246, 210), (226, 186, 106))), ("180", ((240, 204, 124), (186, 140, 62))))
# the letters, in units of their height; stroke, corner radius and letter gap are read off "DUALITY" on the reference rod
NAME_STROKE = 0.118
NAME_RADIUS = 0.17
NAME_WIDTH = 1.0                      # N, A, G, 8, 0
NAME_GAP = 0.14
NAME_WORD_GAP = 0.62
# the logo in gold: brightness of the grey version (0..255) -> gold.  118 is the grey of its extruded sides.
LOGO_LUM = (100, 118, 150, 200, 255)
LOGO_GOLD = ((104, 74, 28), (132, 96, 38), (196, 150, 68), (232, 192, 110), (255, 242, 196))

# for render_custom.py --layout: with these the side view of the render shows the ground at about (1, 53, 29) and the
# gold band at about (210, 170, 85); the sheet has (4, 54, 31) and (226, 185, 105).  Found by trial renders, 2026-12-22.
RENDER = {"light": 2.2, "gamma": 0.86, "saturation": 1.15, "value": 1.0}

SS = 2                                # the sheet's copy of the print is composed at twice the resolution of strip 01
# The pictures for the render.  Strip 01 is a crop of the customer's design board, 113 px across the blank (23 px per
# mm); a close render shows 90 to 170 px per mm.  So the strip is enlarged PRINT_SS times before its brightness is
# turned into gold and coverage: the threshold in mp.gold_on_green then draws the ribbon edges at the new resolution,
# sharp instead of enlarged-blurry.  PRINT_SMOOTH (px of strip 01) is a blur after enlarging that takes the pixel
# steps of the strip out of those edges.  The layout is the sheet's, to the pixel (every length times PRINT_SS / SS).
PRINT_SS = 8
PRINT_SMOOTH = 0.375
TILE = 16384                          # widest picture every GPU back end takes (Metal); wider ones are cut in pieces
TILE_OVERLAP = 64                     # px shared by neighbouring pieces, so no seam shows
LOGO_SS = 2                           # the logo picture: this many times logo/titan_logo_grey.png (216 px per mm)
NAME_SIZE = 1024                      # letter height of the name picture in px (394 px per mm)
NAME_AA = 4                           # the letters are drawn this many times larger and averaged down
PERIOD = 115                          # px in strip 01, see make_proposals.py
D_LENGTH = (1395 + mp.EXTRA_PERIODS * PERIOD) * 2 * mp.R_REF_BUTT / 113      # braid of proposal D on the butt section, mm

# printed gold of the lines and the band, top edge to bottom edge of the side view
PRINT_V = (-1.0, -0.45, 0.35, 1.0)
PRINT_C = ((206, 160, 82), (246, 214, 140), (214, 168, 84), (150, 108, 46))

# where things are on the reference crop: columns of the crop, read off the drawing
REF_ZONES = ((3105, 3529, "色環｜logo｜色環"), (2629, 3077, "短圖案"), (1988, 2511, "品名＋規格"),
             (426, 1934, "長圖案"), (136, 188, "節環"))


def enlarge(a, k):
    im = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    return np.asarray(im.resize((im.width * k, im.height * k), Image.BICUBIC)).astype(np.float64)


def resize_float(a, size):
    """float array (h, w) or (h, w, c) -> size (w, h), area-averaged when shrinking"""
    a = np.atleast_3d(a)
    out = [np.asarray(Image.fromarray(a[..., i].astype(np.float32), "F").resize(size, Image.LANCZOS))
           for i in range(a.shape[2])]
    return np.stack(out, axis=-1).astype(np.float64)


def blur(a, sigma):
    """Gaussian blur of one channel (h, w); the edges are repeated."""
    r = int(3.0 * sigma + 1.0)
    g = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    g /= g.sum()
    for axis in (0, 1):
        p = np.pad(a, [(r, r) if k == axis else (0, 0) for k in (0, 1)], mode="edge")
        n = a.shape[axis]
        a = sum(w * (p[i:i + n] if axis == 0 else p[:, i:i + n]) for i, w in enumerate(g))
    return a


def enlarge_smooth(t, k, sigma):
    """One channel (h, w) k times larger: bicubic in floating point, then a blur of sigma px of the original."""
    im = Image.fromarray(t.astype(np.float32))
    return blur(np.asarray(im.resize((im.width * k, im.height * k), Image.BICUBIC)), sigma * k)


def golden(strip):
    """A piece of strip 01 (RGB as drawn) as gold ribbons flat on the ground colour, PRINT_SS times larger (uint8)."""
    t = enlarge_smooth(strip.max(axis=2), PRINT_SS, PRINT_SMOOTH)
    rgb, a = mp.gold_on_green(t[..., None])
    return mp.flat(rgb, a, mp.GREEN).clip(0, 255).astype(np.uint8)


def print_art(parts, strips, width):
    """The print of the butt section for the render, flat on the ground colour (uint8).
    parts: the sheet's layout (kind, from, to) in px of the sheet's copy, counted from the handle end; width: of that copy."""
    k = PRINT_SS // SS
    h, w = strips["long"].shape[0] * PRINT_SS, width * k
    out = np.empty((h, w, 3), dtype=np.uint8)
    out[:] = mp.GREEN.astype(np.uint8)
    v = (np.arange(h) + 0.5) / h * 2.0 - 1.0
    printed = np.stack([np.interp(v, PRINT_V, [c[i] for c in PRINT_C]) for i in range(3)], axis=-1).astype(np.uint8)
    for kind, a0, a1 in parts:
        cols = slice(w - a1 * k, w - a0 * k)
        if kind in ("line", "band"):
            out[:, cols] = printed[:, None, :]
        elif kind in strips:
            out[:, cols] = golden(strips[kind])
    return out


def tiles(width):
    """Column ranges that cut a picture of this width into pieces of at most TILE px, overlapping by TILE_OVERLAP."""
    n = max(1, int(np.ceil((width - TILE_OVERLAP) / float(TILE - TILE_OVERLAP))))
    step = (width - TILE_OVERLAP) / float(n)
    return [(int(round(i * step)), min(width, int(round((i + 1) * step)) + TILE_OVERLAP)) for i in range(n)]


def enlarge_logo(logo, k):
    """RGBA (straight alpha) k times larger with its outline as sharp as before: enlarged bicubic (colour premultiplied),
    then the alpha made k times steeper round its middle."""
    a = logo[..., 3] / 255.0
    size = (logo.shape[1] * k, logo.shape[0] * k)

    def up(c):
        return np.asarray(Image.fromarray(c.astype(np.float32)).resize(size, Image.BICUBIC)).astype(np.float64)
    big = up(a)
    rgb = np.stack([up(logo[..., i] * a) for i in range(3)], axis=-1) / np.maximum(big, 0.05)[..., None]
    return np.dstack([rgb.clip(0, 255), (0.5 + (big - 0.5) * k).clip(0, 1) * 255.0])


def gold_logo(logo):
    """The grey logo (RGBA, straight alpha) with its light and dark mapped to gold."""
    lum = logo[..., :3].mean(axis=2)
    rgb = np.stack([np.interp(lum, LOGO_LUM, [c[i] for c in LOGO_GOLD]) for i in range(3)], axis=-1)
    return np.dstack([rgb, logo[..., 3]])


def name_glyphs(height, aa=NAME_AA):
    """The letters of the product name as masks (float 0..1, height `height`), keyed by character.
    Drawn aa times larger and averaged down, so their edges are smooth.

    Built the way the reference letters are: rings of rounded rectangles of one stroke width, parts cut away, bars added.
    A, 1, 8 and 0 follow the reference ("DUALITY", "180"); N and G are not on it."""
    size = height * aa
    t, r, w = int(round(NAME_STROKE * size)), int(round(NAME_RADIUS * size)), int(round(NAME_WIDTH * size))

    def canvas(width):
        im = Image.new("L", (width, size), 0)
        return im, ImageDraw.Draw(im)

    def ring(box, corners):
        """ring in a canvas of its own (corners: top left, top right, bottom right, bottom left)"""
        im, d = canvas(w)
        x0, y0, x1, y1 = box
        d.rounded_rectangle((x0, y0, x1 - 1, y1 - 1), radius=r, fill=255, corners=corners)
        d.rounded_rectangle((x0 + t, y0 + t, x1 - t - 1, y1 - t - 1), radius=r - t, fill=0, corners=corners)
        return im, d

    out = {}
    # N: two stems and a diagonal of the same thickness
    im, d = canvas(w)
    dx = float(t)
    for _ in range(30):
        dx = t * float(np.hypot(w - dx, size)) / size
    d.rectangle((0, 0, t - 1, size - 1), fill=255)
    d.rectangle((w - t, 0, w - 1, size - 1), fill=255)
    d.polygon([(0, 0), (dx, 0), (w, size), (w - dx, size)], fill=255)
    out["N"] = im
    # A: arch with a flat top and a bar
    im, d = ring((0, 0, w, size + 2 * r + t), (True, True, False, False))
    d.rectangle((t, int(0.52 * size), w - t - 1, int(0.52 * size) + t - 1), fill=255)
    out["A"] = im
    # G: ring open on the right under the top bar, with a bar reaching in at half height
    im, d = ring((0, 0, w, size), (True, False, True, True))
    d.rectangle((w - t, t, w - 1, int(0.50 * size) - 1), fill=0)
    d.rectangle((int(0.46 * w), int(0.50 * size), w - 1, int(0.50 * size) + t - 1), fill=255)
    out["G"] = im
    # 1: stem with a flag cut off level
    f, yb = 0.34 * size, 0.40 * size
    im, d = canvas(int(round(f)) + t)
    d.rectangle((int(round(f)), 0, int(round(f)) + t - 1, size - 1), fill=255)
    d.polygon([(f, 0), (f, t * np.hypot(f, yb) / f), (t * np.hypot(f, yb) / yb, yb), (0, yb)], fill=255)
    out["1"] = im
    # 8: two rings, the upper one a little narrower, sharing the middle bar
    ins, ym = int(round(0.045 * size)), int(round(0.42 * size))
    lower, _ = ring((0, ym, w, size), (True, True, True, True))
    upper, _ = ring((ins, 0, w - ins, ym + t), (True, True, True, True))
    out["8"] = Image.fromarray(np.maximum(np.asarray(lower), np.asarray(upper)))
    # 0: ring with a slash from the lower left to the upper right
    im, d = ring((0, 0, w, size), (True, True, True, True))
    solid, ds = canvas(w)
    ds.rounded_rectangle((0, 0, w - 1, size - 1), radius=r, fill=255)
    p0, p1 = np.array((0.5 * t, size - 0.5 * t)), np.array((w - 0.5 * t, 0.5 * t))
    u = (p1 - p0) / np.linalg.norm(p1 - p0)
    n = np.array((-u[1], u[0])) * 0.42 * t
    slash, dl = canvas(w)
    dl.polygon([tuple(p0 - n), tuple(p0 + n), tuple(p1 + n), tuple(p1 - n)], fill=255)
    out["0"] = Image.fromarray(np.maximum(np.asarray(im), np.minimum(np.asarray(slash), np.asarray(solid))))
    return {ch: np.asarray(m.resize((max(1, int(round(m.width / float(aa)))), height), Image.BOX)).astype(np.float64) / 255.0
            for ch, m in out.items()}


def name_picture(size=NAME_SIZE):
    """The product name as RGBA (straight alpha), cropped to its letters."""
    glyphs = name_glyphs(size)
    gap, word_gap = int(round(NAME_GAP * size)), int(round(NAME_WORD_GAP * size))
    placed, x = [], 0
    for k, (word, _tone) in enumerate(NAME_WORDS):
        for ch in word:
            placed.append((k, glyphs[ch], x))
            x += glyphs[ch].shape[1] + gap
        x += word_gap - gap
    width = x - word_gap
    t = np.linspace(0.0, 1.0, size)[:, None, None]
    rgb, ink = np.zeros((size, width, 3)), np.zeros((size, width))
    for k, g, gx in placed:
        top, foot = NAME_WORDS[k][1]
        cols = slice(gx, gx + g.shape[1])
        rgb[:, cols] = g[..., None] * ((1 - t) * np.array(top, dtype=np.float64) + t * np.array(foot, dtype=np.float64))
        ink[:, cols] = g
    rgb = rgb / np.maximum(ink, 1e-6)[..., None]
    return np.dstack([rgb, ink * 255.0])


def build_print():
    """The print of the butt section, at the sheet's resolution.  Returns rgb, alpha (ground transparent), the same
    with logo and name, zones, px per mm, and what print_art() needs to make the same print larger for the render."""
    art = np.asarray(Image.open(os.path.join(HERE, "blank_pattern_01.png")).convert("RGB")).astype(np.float64)
    long_art, info = mp.add_periods(art, LONG_EXTRA_PERIODS)
    many, _ = mp.add_periods(art, SHORT_PERIODS + 2)
    short_art = many[:, -SHORT_PERIODS * PERIOD:]           # ends as strip 01 ends, at the handle side
    print("[LAYOUT] long braid: strip 01 + %d period(s) of %d px at column %d -> %d px; short braid %d px"
          % (LONG_EXTRA_PERIODS, info[2], info[1], long_art.shape[1], short_art.shape[1]))
    long_rgb, long_a = mp.gold_on_green(enlarge(long_art, SS))
    short_rgb, short_a = mp.gold_on_green(enlarge(short_art, SS))

    h = art.shape[0] * SS
    px_mm = h / (2.0 * mp.R_REF_BUTT)

    def px(mm):
        return int(round(mm * px_mm))

    # walk from the handle (right edge of the picture) towards the tip; positions in px from the right edge
    parts, cur = [], 0
    for kind, size in (("gap", px(GAP_RING)), ("line", px(LINE)), ("gap", px(GAP_LOGO)), ("logo", px(LOGO_LENGTH)),
                       ("gap", px(GAP_LOGO)), ("line", px(LINE)), ("gap", px(GAP_RING)), ("band", px(BAND)),
                       ("short", short_rgb.shape[1]), ("line", px(LINE)), ("name", px(NAME_LENGTH)),
                       ("line", px(LINE)), ("long", long_rgb.shape[1])):
        parts.append((kind, cur, cur + size))
        cur += size
    w = cur
    rgb = np.zeros((h, w, 3))
    alpha = np.zeros((h, w))
    v = (np.arange(h) + 0.5) / h * 2.0 - 1.0
    printed = np.stack([np.interp(v, PRINT_V, [c[i] for c in PRINT_C]) for i in range(3)], axis=-1)
    zones = []
    for kind, a0, a1 in parts:
        cols = slice(w - a1, w - a0)
        if kind in ("line", "band"):
            rgb[:, cols] = printed[:, None, :]
            alpha[:, cols] = 1.0
        elif kind in ("short", "long"):
            rgb[:, cols], alpha[:, cols] = (short_rgb, short_a) if kind == "short" else (long_rgb, long_a)
        if kind != "gap":
            zones.append({"kind": kind, "x0": round(EDGE - a1 / px_mm, 3), "x1": round(EDGE - a0 / px_mm, 3)})

    rgb_l, alpha_l = rgb.copy(), alpha.copy()

    def stamp(pic, kind, length_mm, centre):
        """Lay an RGBA picture on the sheet's copy of the print, in the middle of its zone.
        centre: which height of the picture (0 top .. 1 foot) sits on the axis of the rod."""
        z = next(z for z in zones if z["kind"] == kind)
        _kind, a0, a1 = next(p for p in parts if p[0] == kind)
        r_here = float(mp.radius(0.5 * (z["x0"] + z["x1"])))
        lw = px(length_mm)
        height_mm = length_mm * pic.shape[0] / pic.shape[1]
        lh = int(round(height_mm / (2.0 * r_here) * h))      # the picture height is the local diameter
        la = resize_float(pic[..., 3] / 255.0, (lw, lh))[..., 0].clip(0, 1)
        lrgb = resize_float(pic[..., :3] * pic[..., 3:] / 255.0, (lw, lh)).clip(0, 255)     # premultiplied
        top = int(round(0.5 * h - centre * lh))
        left = w - a1 + (a1 - a0 - lw) // 2
        rgb_l[top:top + lh, left:left + lw] = lrgb + rgb_l[top:top + lh, left:left + lw] * (1 - la[..., None])
        alpha_l[top:top + lh, left:left + lw] = la + alpha_l[top:top + lh, left:left + lw] * (1 - la)
        z.update({"picture_x0": round(EDGE - (w - left) / px_mm, 3), "picture_x1": round(EDGE - (w - left - lw) / px_mm, 3),
                  "height": round(height_mm, 3), "top_v": round(1.0 - 2.0 * top / h, 4),
                  "bottom_v": round(1.0 - 2.0 * (top + lh) / h, 4), "side": "front only"})
        return z, height_mm, 2 * r_here

    # the logo: its length is LOGO_LENGTH, its letters (without the (R) mark) are centred on the axis of the rod
    logo = gold_logo(enlarge_logo(np.asarray(Image.open(LOGO).convert("RGBA")).astype(np.float64), LOGO_SS))
    Image.fromarray(logo.clip(0, 255).round().astype(np.uint8), "RGBA").save(os.path.join(OUT, "logo_gold.png"))
    body = np.where((logo[:, :int(0.90 * logo.shape[1]), 3] > 128).any(axis=1))[0]          # rows of the letters
    z, height_mm, dia = stamp(logo, "logo", LOGO_LENGTH, 0.5 * (body[0] + body[-1] + 1) / logo.shape[0])
    letters = (body[-1] + 1 - body[0]) / logo.shape[0] * height_mm
    z.update({"image": "logo_gold.png", "letter_height": round(letters, 3)})
    print("[LAYOUT] logo %.1f x %.2f mm, letters %.2f mm high, on a blank of diameter %.2f"
          % (LOGO_LENGTH, height_mm, letters, dia))

    # the product name, centred in its window
    name = name_picture()
    Image.fromarray(name.clip(0, 255).round().astype(np.uint8), "RGBA").save(os.path.join(OUT, "name.png"))
    length = NAME_TEXT_HEIGHT * name.shape[1] / name.shape[0]
    z, height_mm, dia = stamp(name, "name", length, 0.5)
    z.update({"image": "name.png", "text": " ".join(word for word, _ in NAME_WORDS),
              "letter_height": NAME_TEXT_HEIGHT})
    print("[LAYOUT] name %.1f x %.2f mm in a window of %.1f mm, on a blank of diameter %.2f"
          % (length, height_mm, z["x1"] - z["x0"], dia))
    return (rgb, alpha), (rgb_l, alpha_l), zones, px_mm, (parts, {"short": short_art, "long": long_art}, w)


def window(xa, xb, placements, dims, mag, half, body, ss=3):
    """Enlarged piece of the blank; under it one row of dimension lines (x0, x1, text)."""
    width = int(round((xb - xa) * mag))
    band = np.tile(mp.BAND, (2 * half, width, 1))
    rgb, alpha = mp.rod_layer(xa, width, half, mag, placements, ss=ss, body=body)
    mp.over(band, rgb, alpha, 0, 0)
    im = Image.fromarray(band.clip(0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    f = mp.font(24)
    y = 2 * half - 26
    col = (150, 152, 158)
    for x0, x1, text in dims:
        p0, p1 = (x0 - xa) * mag, (x1 - xa) * mag
        d.line((p0, y, p1, y), fill=col, width=2)
        d.line((p0, y - 9, p0, y + 9), fill=col, width=2)
        d.line((p1, y - 9, p1, y + 9), fill=col, width=2)
        tw = d.textlength(text, font=f)
        cx = (p0 + p1) / 2
        if tw + 24 < p1 - p0:
            d.rectangle((cx - tw / 2 - 10, y - 15, cx + tw / 2 + 10, y + 15), fill=tuple(int(c) for c in mp.BAND))
            d.text((cx, y), text, font=f, fill=(206, 208, 214), anchor="mm")
    return im


def reference_row():
    ref = Image.open(REFERENCE).convert("RGB")
    im = Image.new("RGB", (ref.width, ref.height + 64), (255, 255, 255))
    im.paste(ref, (0, 0))
    d = ImageDraw.Draw(im)
    f = mp.font(26)
    y = ref.height + 14
    for x0, x1, text in REF_ZONES:
        d.line((x0, y, x1, y), fill=(120, 122, 128), width=2)
        d.line((x0, y - 8, x0, y + 8), fill=(120, 122, 128), width=2)
        d.line((x1, y - 8, x1, y + 8), fill=(120, 122, 128), width=2)
        d.text(((x0 + x1) / 2, y + 28), text, font=f, fill=mp.INK, anchor="mm")
    return im


def main():
    os.makedirs(OUT, exist_ok=True)
    art = np.asarray(Image.open(os.path.join(HERE, "blank_pattern_01.png")).convert("RGB")).astype(np.float64)
    render = np.asarray(Image.open(mp.RENDER).convert("RGB")).astype(np.float64)
    (rgb, alpha), (rgb_l, alpha_l), zones, px_mm, larger = build_print()
    big = print_art(*larger)
    big_px_mm = px_mm * PRINT_SS / SS
    butt_tiles = []
    for k, (c0, c1) in enumerate(tiles(big.shape[1]), 1):
        Image.fromarray(big[:, c0:c1]).save(os.path.join(OUT, "art_d_butt_%d.png" % k))
        butt_tiles.append(("art_d_butt_%d.png" % k, EDGE - (big.shape[1] - c0) / big_px_mm, EDGE - (big.shape[1] - c1) / big_px_mm))
        print("[LAYOUT] art_d_butt_%d.png: columns %d .. %d of %d (%d px high, %.0f px per mm)"
              % (k, c0, c1, big.shape[1], big.shape[0], big_px_mm))

    butt = (rgb_l, EDGE, mp.R_REF_BUTT, alpha_l)
    joints = []
    for k, c in zip((1, 2, 3), mp.JOINTS):                   # the echoes of proposal D, as they were
        e, _ = mp.remove_periods(art, k)
        g, a = mp.gold_on_green(e)
        joints.append((g, c - 1.2, float(mp.radius(c - 1.2)), a))
        Image.fromarray(golden(e)).save(os.path.join(OUT, "art_d_echo_%d.png" % k))      # the same, for the render

    def length_of(p):
        return mp.length_of(p[0], p[2])

    x_tail = EDGE - rgb.shape[1] / px_mm
    for z in zones:
        print("[LAYOUT] %-5s x %.2f .. %.2f  (%.2f mm)" % (z["kind"], z["x0"], z["x1"], z["x1"] - z["x0"]))
    print("[LAYOUT] print on the butt section: x %.2f .. %.2f (%.1f mm); bare ground to the joint ring %.1f mm"
          % (x_tail, EDGE, EDGE - x_tail, x_tail - (mp.JOINTS[0] + 2.7)))
    # layers, bottom first: x range in mm, v range across the side view (-1 foot .. 1 top), which side of the rod
    layers = [{"image": name, "x0": round(xa, 4), "x1": round(xb, 4), "v0": -1.0, "v1": 1.0, "side": "through"}
              for name, xa, xb in butt_tiles]
    layers += [{"image": "art_d_echo_%d.png" % k, "x0": round(p[1] - length_of(p), 3), "x1": p[1],
                "v0": -1.0, "v1": 1.0, "side": "through"} for k, p in enumerate(joints, 1)]
    layers += [{"image": z["image"], "x0": z["picture_x0"], "x1": z["picture_x1"], "v0": z["bottom_v"], "v1": z["top_v"],
                "side": "front"} for z in zones if z["kind"] in ("logo", "name")]
    layout = {"ground_rgb": [int(c) for c in mp.GREEN], "unit": "mm, tip of the blank at x = 0",
              "note": "image paths are relative to this file; side 'through' = projected through the rod, "
                      "'front' = on the camera side only",
              "render": RENDER, "layers": layers, "butt_zones": zones}
    with open(os.path.join(OUT, "layout_d.json"), "w", encoding="utf-8") as fh:
        json.dump(layout, fh, ensure_ascii=False, indent=1)

    def zone(kind, n=0):
        return [z for z in zones if z["kind"] == kind][n]

    logo, name = zone("logo"), zone("name")
    short, long_ = zone("short"), zone("long")
    dims = [(logo["x0"], logo["x1"], "logo %.1f mm" % (logo["x1"] - logo["x0"])),
            (short["x0"], short["x1"], "編織 %.0f mm" % (short["x1"] - short["x0"])),
            (name["x0"], name["x1"], "品名 %.0f mm" % (name["x1"] - name["x0"])),
            (long_["x0"], long_["x1"], "編織＋收尾 %.0f mm" % (long_["x1"] - long_["x0"]))]
    dims_close = dims[:3]
    jdims = [(p[1] - length_of(p), p[1], "%.0f mm" % length_of(p)) for p in joints]

    sections = [(0.0, mp.JOINTS[2] - 1.25), (mp.JOINTS[2] + 2.75, mp.JOINTS[1] - 1.25),
                (mp.JOINTS[1] + 2.75, mp.JOINTS[0] - 1.25)]
    butt_range = (mp.JOINTS[0] + 2.75, EDGE - 0.05)
    slots = [(c + 1.22, c + 1.98) for c in mp.JOINTS] + [(mp.FERRULE_RINGS[0][1] + 0.02, mp.FERRULE_RINGS[1][0] - 0.02)]
    full = mp.overview(render, [butt] + joints, [butt_range] + sections + slots, body=mp.GREEN)

    MAG_BUTT, MAG_CLOSE = 22.0, 42.0
    scale = lambda m: "　放大 %.1f 倍" % (m / mp.FULL_SCALE)            # noqa: E731
    rows = [
        [("整支竿（實際比例）", Image.fromarray(full.clip(0, 255).astype(np.uint8)))],
        [("尾節（握把前面這一節）" + scale(MAG_BUTT),
          window(436.0, 606.0, [butt] + joints, dims, MAG_BUTT, 124, mp.GREEN))],
        [("logo 與品名" + scale(MAG_CLOSE),
          window(512.5, 603.0, [butt], dims_close, MAG_CLOSE, 176, mp.GREEN, ss=2))],
        [(cap + scale(mp.MAG), window(p[1] - length_of(p) - 6.0, p[1] + 7.0, joints, [dm], mp.MAG, 92, mp.GREEN))
         for cap, p, dm in zip(("第一接頭", "第二接頭", "第三接頭（最靠竿尖）"), joints, jdims)],
    ]
    blocks = [
        dict(tag="參考", title="DUALITY 160 的尾節",
             text="從握把往竿尖：色環｜logo｜色環 → 短圖案 → 品名 → 長圖案 → 留白 → 節環。前面幾節是素面，只有色環。",
             rows=[[("你給的圖（盒標 PDF 第 1 頁，160 藍色款）", reference_row())]]),
        dict(tag="D", title="深綠底金紋，照參考稿重排",
             text="從握把往竿尖：金線｜TITAN｜金線＋金環 → 編織 %.0f mm → NAGA 180（%.0f mm）→ 編織＋收尾 %.0f mm → 留白 → 接頭。"
                  % (short["x1"] - short["x0"], name["x1"] - name["x0"], long_["x1"] - long_["x0"]),
             rows=rows),
    ]

    y = 250
    plan = []
    for b in blocks:
        b["y"] = y
        y += 118
        for row in b["rows"]:
            x = mp.MARGIN
            for cap, im in row:
                plan.append((x, y, im, cap))
                x += im.width + 46
            y += max(im.height for _, im in row) + 60
        y += 40
    height = y + 250

    page = Image.new("RGB", (mp.WIDTH, height), mp.PAGE)
    d = ImageDraw.Draw(page)
    d.text((mp.MARGIN, 62), "NAGA 竿身圖案　D 款排版：logo 與品名", font=mp.font(64, True), fill=mp.INK)
    d.text((mp.MARGIN, 152), "平面設計稿，還沒有貼到 3D。圖案是你選的 D 款，排版參考 DUALITY 160。左邊是竿尖，右邊是握把。",
           font=mp.font(32), fill=mp.GREY)
    d.text((mp.WIDTH - mp.MARGIN, 96), "2026-12-22", font=mp.font(32), fill=mp.GREY, anchor="rm")
    for b in blocks:
        y0 = b["y"]
        d.line((mp.MARGIN, y0 - 24, mp.WIDTH - mp.MARGIN, y0 - 24), fill=(180, 182, 188), width=2)
        tw = d.textlength(b["tag"], font=mp.font(56, True))
        d.text((mp.MARGIN, y0 + 40), b["tag"], font=mp.font(56, True), fill=mp.INK, anchor="lm")
        d.text((mp.MARGIN + tw + 26, y0 + 40), b["title"], font=mp.font(44, True), fill=mp.INK, anchor="lm")
        tw2 = d.textlength(b["title"], font=mp.font(44, True))
        d.text((mp.MARGIN + tw + 26 + tw2 + 40, y0 + 42), b["text"], font=mp.font(32), fill=mp.GREY, anchor="lm")
    for x, y0, im, cap in plan:
        d.text((x, y0 - 12), cap, font=mp.font(26), fill=mp.GREY, anchor="ls")
        page.paste(im, (x, y0))
    notes = [
        "logo 改成金色：用你給的灰色版，字面換成淺金、立體側邊換成深金，字形沒有動。長 %.1f mm、字高 %.1f mm。握把側的金環是模型上原有的兩圈實體金環。"
        % (LOGO_LENGTH, logo["letter_height"]),
        "品名 NAGA 180：正體，照 DUALITY 160 的字形做（等粗線條、圓角方框、斜線 0），字高 %.1f mm、長 %.1f mm，NAGA 淺金、180 深一階。logo 和品名只印在竿身正面。"
        % (NAME_TEXT_HEIGHT, name["picture_x1"] - name["picture_x0"]),
        "金線寬 %.2f mm、金環寬 %.1f mm，都是印的。圖案範圍握把前 %.0f mm（原本的 D 款 %.0f mm）。三個接頭的編織（%s）照 D 款沒有動。"
        % (LINE, BAND, EDGE - x_tail, D_LENGTH, " / ".join(dm[2] for dm in jdims)),
    ]
    d.line((mp.MARGIN, height - 250, mp.WIDTH - mp.MARGIN, height - 250), fill=(180, 182, 188), width=2)
    for i, text in enumerate(notes):
        d.text((mp.MARGIN, height - 196 + 54 * i), text, font=mp.font(32), fill=mp.GREY, anchor="lm")
    path = os.path.join(OUT, "blank_layout_d.png")
    page.save(path)
    print("[LAYOUT] sheet %dx%d -> %s" % (mp.WIDTH, height, os.path.relpath(path, HERE)))


if __name__ == "__main__":
    main()
