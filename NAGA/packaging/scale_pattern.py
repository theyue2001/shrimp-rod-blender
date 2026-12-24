"""Scale pattern for the centre strip of the NAGA packaging (second visual), as a CMYK raster.

render(width_mm, height_mm, dpi, scales, glyph_shadows) returns a uint8 array
(rows, columns, 4) with ink values 0..255, ready for a DeviceCMYK image.

The shapes were measured on the customer's mock-up (strip 196 px wide), so profile
points are kept in mock-up pixels and converted with MOCK. A scale is a leaf with its
point down; the centre column and the two edge columns overlap like roof tiles, every
scale lying on the one below it.

Needs numpy, scipy and pillow.
"""
import numpy as np
from scipy import ndimage as ndi
from scipy.interpolate import splprep, splev
from PIL import Image, ImageDraw, ImageFilter

MOCK = 65.0 / 196.0                             # mm per mock-up pixel
PAD = 6.0                                       # mm drawn beyond the strip on every side, cropped at the end

def ink(c, m, y, k): return np.array([c, m, y, k], dtype=np.float32) / 100.0
# Values chosen so that Japan Color 2001 Coated (the profile of the original artwork) shows
# the colours measured on the mock-up; total ink stays under 300 %.
L_RIM, L_NEAR, L_FAR = ink(80, 30, 78, 70), ink(80, 29, 73, 80), ink(83, 42, 74, 79)        # scales behind the letters
LB_RIM, LB_NEAR, LB_FAR = ink(67, 6, 66, 85), ink(85, 45, 84, 75), ink(86, 23, 66, 88)     # the tall scale behind the label
O_RIM = ink(84, 44, 88, 54)
S_RIM_HI, S_RIM, S_NEAR, S_FACE, S_FAR = ink(72, 28, 83, 32), ink(75, 35, 83, 40), ink(85, 50, 91, 39), ink(75, 25, 83, 45), ink(89, 59, 96, 53)   # small scales
E_RIM, E_GAP, E_BAND, E_NEAR, E_FAR = ink(81, 47, 90, 19), ink(79, 43, 92, 60), ink(84, 43, 93, 55), ink(62, 6, 67, 79), ink(68, 19, 68, 84)
LINE = ink(57, 18, 61, 39)
SHADOW = ink(93, 39, 68, 90)
G_HI, G_MID, G_LO, G_DK = ink(0, 7, 32, 0), ink(11, 24, 57, 0), ink(36, 52, 86, 0), ink(25, 44, 77, 65)

# Right half of each scale's lower edge, from the point outwards: (across, up) in mock-up px.
PROFILES = {
    "letter": [(0, 0), (20, 5), (35, 10), (44, 15), (55, 21), (67, 30), (78, 41), (86, 53), (92, 63), (96, 71), (100, 82), (103, 96)],
    "ogee":   [(0, 0), (10, 12), (20, 23), (30, 29), (45, 36), (58, 43), (70, 52), (78, 60), (86, 70), (92, 82), (97, 96), (100, 112)],
    "label":  [(0, 0), (8, 16), (15, 26), (25, 36), (35, 43), (50, 51), (60, 56), (70, 63), (78, 70), (86, 80), (92, 91), (97, 104), (100, 118)],
    "small":  [(0, 0), (8, 10), (20, 21), (30, 29), (45, 39), (55, 47), (64, 56), (72, 67), (80, 80), (88, 96), (95, 114)],
    "edge":   [(0, 0), (13, 9), (26, 16), (38, 26), (45, 32), (53, 43), (60, 52), (70, 63), (80, 75), (90, 90), (98, 110)],
    "edge_top": [(0, 0), (13, 12), (23, 25), (32, 36), (43, 43), (60, 52), (72, 61), (80, 71), (88, 84), (94, 100), (98, 120)],
}
# Each scale, from the inner side of its gold edge inwards (mm): colour stops, then fine
# light lines as (distance, width, strength); gold = width of the gold edge. fade = (from, to) mm from the centre line: nearer than that
# the gold edge sinks into shadow, as it does under the letters of the mock-up.
STYLES = {
    "letter": dict(stops=[(0, L_RIM), (2.6, L_RIM), (3.0, L_NEAR), (12.0, L_FAR)], lines=[(3.3, 0.22, 0.30), (5.5, 0.20, 0.15)], gold=0.5, fade=(7.5, 12.5)),
    "ogee":   dict(stops=[(0, O_RIM), (2.6, O_RIM), (3.0, L_NEAR), (12.0, L_FAR)], lines=[(3.3, 0.22, 0.40), (5.5, 0.20, 0.20)], gold=0.55, fade=None),
    "label":  dict(stops=[(0, LB_RIM), (2.6, LB_RIM), (3.0, LB_NEAR), (14.0, LB_FAR)], lines=[(3.3, 0.22, 0.30), (5.6, 0.20, 0.15)], gold=0.5, fade=None),
    "small":  dict(stops=[(0, S_RIM_HI), (2.5, S_RIM), (2.9, S_RIM), (3.5, S_NEAR), (5.6, S_NEAR), (6.2, S_FACE), (10.0, S_FACE), (20.0, S_FAR)],
                   lines=[(3.3, 0.33, 0.90)], gold=0.7, fade=None),
    "edge":   dict(stops=[(0, E_RIM), (2.3, E_RIM), (2.5, E_GAP), (2.9, E_GAP), (3.6, E_BAND), (6.4, E_BAND), (7.6, E_NEAR), (12.0, E_NEAR), (24.0, E_FAR)],
                   lines=[(3.3, 0.33, 1.00), (7.3, 0.45, 0.60)], gold=0.7, fade=None),
}
STYLES["edge_top"] = STYLES["edge"]
GOLD_KEEPS = 0.7                                # share of the tone map that the gold edges ignore: they stay bright in the shade

def outline(kind, n=160):
    """Smooth curve through a profile: (n, 2) array of (across, up) in mm."""
    pts = np.array(PROFILES[kind], dtype=float) * MOCK
    u = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
    tck, _ = splprep(pts.T, u=u, s=len(pts) * 0.04, k=3)
    return np.array(splev(np.linspace(0, u[-1], n), tck)).T

OUTLINES = {k: outline(k) for k in PROFILES}

def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)

def mix(a, b, t): return a + (b - a) * t[..., None]

def blur(a, sigma_px):
    """Gaussian blur of a 0..1 array (8-bit is enough for shadows)."""
    im = Image.fromarray(np.round(np.clip(a, 0, 1) * 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(sigma_px)), dtype=np.float32) / 255

def shift_down(a, n):
    if n <= 0: return a
    out = np.empty_like(a); out[n:] = a[:-n]; out[:n] = a[0]
    return out

# ------------------------------------------------------------------ one scale
def scale_polygon(kind, tx, ty, up):
    """Outline of a scale with its point at (tx, ty), mm, y down. Above the measured profile
    the sides run on outwards, so that no rim shows along a vertical side."""
    prof = OUTLINES[kind]
    top = ty - up - 20.0
    wide, hi = prof[-1, 0] + 15.0, ty - prof[-1, 1] - 10.0
    return ([(tx - wide, top), (tx - wide, hi)] + [(tx - d, ty - v) for d, v in prof[::-1]]
            + [(tx + d, ty - v) for d, v in prof[1:]] + [(tx + wide, hi), (tx + wide, top)])

def draw_scale(C, G, P, kind, tx, ty, up, shadow=1.0, tone=0.0):
    st = STYLES[kind]; WG = st["gold"]
    r0 = max(0, int((ty - up + PAD) * P)); r1 = min(C.shape[0], int((ty + 16.0 + PAD) * P) + 1)
    if r1 <= r0: return
    h, w = r1 - r0, C.shape[1]
    px = lambda x, y, ss=1: ((x + PAD) * P * ss, ((y + PAD) * P - r0) * ss)
    poly = scale_polygon(kind, tx, ty, up)
    im = Image.new("L", (w * 2, h * 2), 0)
    ImageDraw.Draw(im).polygon([px(x, y, 2) for x, y in poly], fill=255)
    M = np.asarray(im.resize((w, h), Image.BOX), dtype=np.float32) / 255
    region = C[r0:r1]

    # shadow on whatever lies below: a tight dark one under the edge and a wide soft one
    for dy, sg, al in ((1.5, 1.1, 0.80), (4.2, 4.0, 0.62)):
        sh = blur(shift_down(M, int(round(dy * P))), sg * P) * (al * shadow)
        region[:] = mix(region, SHADOW, sh)

    idx = M > 0.004
    dist = (ndi.distance_transform_edt(M > 0.5).astype(np.float32) - 0.5) / P
    d = np.maximum(dist[idx], 0.0)
    xs = (np.broadcast_to(np.arange(w, dtype=np.float32), (h, w))[idx] + 0.5) / P - PAD
    e = 0.7 / P
    band = lambda a, b: smooth(a - e, a + e, d) * (1 - smooth(b - e, b + e, d))
    line = lambda at, wd: smooth(at - wd / 2 - e, at - wd / 2 + e, d) * (1 - smooth(at + wd / 2 - e, at + wd / 2 + e, d))
    dim = np.zeros_like(d) if st["fade"] is None else 1 - smooth(st["fade"][0], st["fade"][1], np.abs(xs - tx))

    at = np.array([v for v, _ in st["stops"]]) + WG; cols = np.array([c_ for _, c_ in st["stops"]])
    col = np.stack([np.interp(d, at, cols[:, k]) for k in range(4)], axis=1).astype(np.float32)
    col = mix(col, cols[-1], 0.6 * dim * (1 - smooth(at[1], at[2] + 0.4, d)))          # the rim sinks with the gold

    for pos, wd, strength in st["lines"]:
        col = mix(col, LINE, strength * line(WG + pos, wd) * (1 - 0.6 * dim))

    u = np.clip(d / WG, 0, 1)                                 # across the gold edge, outside to inside
    gold = mix(G_DK, G_LO, smooth(0.0, 0.16, u))
    gold = mix(gold, G_HI, smooth(0.12, 0.40, u))
    gold = mix(gold, G_MID, smooth(0.62, 0.86, u))
    gold = mix(gold, G_LO, smooth(0.86, 1.0, u) * 0.6)
    gold = mix(gold, mix(G_DK, cols[-1], np.full_like(d, 0.55)), 0.9 * dim)
    gm = 1 - smooth(WG - e, WG + e, d)
    col = mix(col, gold, gm)

    if tone: col = mix(col, SHADOW, np.full_like(d, tone))
    region[idx] = mix(region[idx], col, M[idx])
    g = G[r0:r1]; g[idx] += (gm * (1 - dim) - g[idx]) * M[idx]          # where gold edges show

# ------------------------------------------------------------------ the strip
def render(width, height, dpi, scales, glyph_shadows=(), tone=None, log=None):
    """scales: dicts with kind, x, y (the point, mm from the strip's top-left), optional
    up (how far the body reaches above the point), shadow (strength of the shadow it
    casts), tone (0..1, how far the whole scale sinks into the dark). Drawn lowest first.
    glyph_shadows: (contours, strength); contours are (n, 2) arrays in mm, filled even-odd.
    tone: optional 2-D array 0..1 laid over the whole strip, how far each place sinks into
    the dark (the broad light and shade of the mock-up)."""
    P = dpi / 25.4
    rows, cols = int(round((height + 2 * PAD) * P)), int(round((width + 2 * PAD) * P))
    C = np.empty((rows, cols, 4), dtype=np.float32); C[:] = L_FAR
    G = np.zeros((rows, cols), dtype=np.float32)
    for i, s in enumerate(sorted(scales, key=lambda s: -s["y"])):
        draw_scale(C, G, P, s["kind"], s["x"], s["y"], s.get("up", 62.0), s.get("shadow", 1.0), s.get("tone", 0.0))
        if log: log("scale %d/%d" % (i + 1, len(scales)))

    # the top band lies over the strip: a short shadow below it
    yy = (np.arange(rows, dtype=np.float32) + 0.5) / P - PAD
    C[:] = mix(C, SHADOW, np.broadcast_to((0.55 * (1 - smooth(0.0, 3.0, yy)))[:, None], (rows, cols)))

    for contours, strength in glyph_shadows:
        pts = np.vstack(contours)
        r0 = max(0, int((pts[:, 1].min() + PAD - 5) * P)); r1 = min(rows, int((pts[:, 1].max() + PAD + 6) * P))
        acc = np.zeros((r1 - r0, cols), dtype=bool)
        for p in contours:
            im = Image.new("1", (cols, r1 - r0), 0)
            ImageDraw.Draw(im).polygon([((x + PAD) * P, (y + PAD) * P - r0) for x, y in p], fill=1)
            acc ^= np.asarray(im, dtype=bool)
        m = acc.astype(np.float32)
        for dx, dy, sg, al in ((0.25, 0.45, 0.35, 0.75), (0.5, 1.1, 1.3, 0.55)):
            sh = blur(np.roll(shift_down(m, int(round(dy * P))), int(round(dx * P)), axis=1), sg * P) * (al * strength)
            C[r0:r1] = mix(C[r0:r1], SHADOW, sh)

    a, b = int(round(PAD * P)), int(round(PAD * P))
    out = C[a:a + int(round(height * P)), b:b + int(round(width * P))]
    if tone is not None:
        t = Image.fromarray(np.asarray(tone, dtype=np.float32), mode="F").resize((out.shape[1], out.shape[0]), Image.BICUBIC)
        out = mix(out, SHADOW, np.clip(np.asarray(t), 0.0, 1.0) * (1 - GOLD_KEEPS * G[a:a + out.shape[0], b:b + out.shape[1]]))
    return np.round(np.clip(out, 0, 1) * 255).astype(np.uint8)
