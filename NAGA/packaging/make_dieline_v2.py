"""Draw the NAGA packaging dieline, second visual: deep green ground, scale pattern,
gold lettering, after the customer's mock-up.

usage: make_dieline_v2.py OUT.ai [--top 30] [--window 120] [--bottom 30] [--dpi 600]
                          [--tone FILE] [--embed-profile] [--logo-from FILE]

Sizes are in mm. Overall 500 high, centre strip 65, side panels 34.42 (as in the first
version); --top, --window and --bottom are the heights of the top band, the white
window and the TITAN band. The scale pattern between the top band and the window is a
CMYK picture made by scale_pattern.py at --dpi; the bands, the lettering and the
dieline are vector. The TITAN logo (and, with --embed-profile, the colour profile
Japan Color 2001 Coated) is taken from the first version's file.

Lettering is drawn as outlines (Palatino, Hiragino Mincho from macOS), so the file
carries no fonts. Needs reportlab, fonttools, pymupdf, numpy, scipy and pillow.
"""
import argparse, os, re, tempfile
import numpy as np
from PIL import Image
from reportlab import rl_config
from reportlab.pdfgen import canvas
from reportlab.lib.colors import CMYKColor
from reportlab.lib.utils import ImageReader
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen
import pymupdf as fitz
import scale_pattern

HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("--top", type=float, default=30.0)
ap.add_argument("--window", type=float, default=120.0)
ap.add_argument("--bottom", type=float, default=30.0)
ap.add_argument("--side-above-window", type=float, default=31.4,
                help="how far above the window the dark side blocks start")
ap.add_argument("--dpi", type=int, default=600, help="resolution of the scale pattern")
ap.add_argument("--tone", default=os.path.join(HERE, "tone_map.png"),
                help="grey picture laid over the strip: white = sunk into the dark (skipped if the file is missing)")
ap.add_argument("--embed-profile", action="store_true",
                help="mark every colour with the print profile (Japan Color 2001 Coated) instead of plain CMYK")
ap.add_argument("--logo-from", default=os.path.join(HERE, "NAGA蝦竿包裝_高50_中間6.5.ai"))
ap.add_argument("--tagline", default="本格な蝦釣竿である")
ap.add_argument("--title", default="蝦專門")
ap.add_argument("--subtitle", default="釣りロッド")
a = ap.parse_args()

MM = 72 / 25.4
H, WC, WS, MG = 500.0, 65.0, 34.42, 10.0
W = WC + 2 * WS
TOP, WIN, BOT = a.top, a.window, a.bottom
ART0, ART1 = TOP, H - BOT - WIN                 # the patterned strip runs between these
SIDE_TOP = ART1 - a.side_above_window
SX0, SX1, CX = WS, WS + WC, WS + WC / 2

def K(c, m, y, k): return CMYKColor(c / 100, m / 100, y / 100, k / 100)
DEEP = K(95, 41, 75, 84)                        # bands and side blocks
GLOW = K(83, 42, 74, 79)                        # a little lighter behind the lettering of the top band
SHADOW = K(93, 39, 68, 90)
GOLD_HI, GOLD_MID, GOLD_LO, GOLD_EDGE = K(2, 5, 31, 0), K(11, 23, 47, 0), K(23, 39, 63, 3), K(30, 45, 75, 50)
BEVEL_HI, BEVEL_LO = K(0, 4, 22, 0), K(36, 49, 75, 18)   # lit and shaded edges of the raised lettering
RED = K(0, 100, 100, 0)
NONZERO = 1

# ------------------------------------------------------------------ lettering
class Pen(BasePen):
    def __init__(self, gs): super().__init__(gs); self.ops = []
    def _moveTo(self, p): self.ops.append(("m", p))
    def _lineTo(self, p): self.ops.append(("l", p))
    def _curveToOne(self, p1, p2, p3): self.ops.append(("c", p1, p2, p3))
    def _closePath(self): self.ops.append(("h",))
    def _endPath(self): self.ops.append(("h",))

class Face:
    def __init__(self, path, index):
        self.f = TTFont(path, fontNumber=index, lazy=True)
        self.gs = self.f.getGlyphSet(); self.cmap = self.f.getBestCmap()
        self.upm = self.f["head"].unitsPerEm; self.hmtx = self.f["hmtx"]
        self.kern = {}
        if "kern" in self.f:
            for t in self.f["kern"].kernTables:
                self.kern.update(getattr(t, "kernTable", {}))
        self.cap = max(p[1] for op in self.glyph("H") for p in op[1:]) if ord("H") in self.cmap else self.upm * 0.7

    def glyph(self, ch):
        pen = Pen(self.gs); self.gs[self.cmap[ord(ch)]].draw(pen); return pen.ops

    def run(self, text, em, tracking=0.0):
        """Outlines of a line of text in mm, origin at the left end of the baseline, y up.
        Returns (ops, (x0, y0, x1, y1))."""
        k = em / self.upm; x = 0.0; ops = []; prev = None
        xs, ys = [], []
        for ch in text:
            g = self.cmap[ord(ch)]
            if prev: x += self.kern.get((prev, g), 0) * k
            for op in self.glyph(ch):
                pts = tuple((x + px * k, py * k) for px, py in op[1:])
                ops.append((op[0],) + pts)
                xs += [p[0] for p in pts]; ys += [p[1] for p in pts]
            x += self.hmtx[g][0] * k + tracking * em; prev = g
        return ops, (min(xs), min(ys), max(xs), max(ys))

    def em_for_cap(self, cap_mm): return cap_mm * self.upm / self.cap

PAL, PALB = Face("/System/Library/Fonts/Palatino.ttc", 0), Face("/System/Library/Fonts/Palatino.ttc", 2)
MIN = Face("/System/Library/Fonts/ヒラギノ明朝 ProN.ttc", 2)      # W6

def fitted(face, s, em, width=None, share=1.0, tracking=0.0):
    """A line of text as outlines. With `width` it is brought to that width: `share` of the
    difference by letter-spacing, the rest by stretching sideways."""
    ops, bb = face.run(s, em, tracking)
    if width is None: return ops, bb
    w0 = bb[2] - bb[0]
    if len(s) > 1 and share:
        wide = face.run(s, em, tracking + 0.1)[1]
        tracking += (width - w0) * share * 0.1 / ((wide[2] - wide[0]) - w0)
        ops, bb = face.run(s, em, tracking); w0 = bb[2] - bb[0]
    k = width / w0
    if abs(k - 1) > 1e-4:
        ops = [(op[0],) + tuple((x * k, y) for x, y in op[1:]) for op in ops]; bb = (bb[0] * k, bb[1], bb[2] * k, bb[3])
    return ops, bb

def path_from(c, ops, ox, oy):
    """Glyph outlines (y up) placed with their origin at (ox, oy) on the y-down sheet."""
    p = c.beginPath()
    for op in ops:
        if op[0] == "m": p.moveTo(ox + op[1][0], oy - op[1][1])
        elif op[0] == "l": p.lineTo(ox + op[1][0], oy - op[1][1])
        elif op[0] == "c": p.curveTo(*[v for q in op[1:] for v in (ox + q[0], oy - q[1])])
        else: p.close()
    return p

def contours(ops, bb, cx, base, n=10):
    """The same placement as gold(), as closed polylines (for the soft shadows in the pattern)."""
    ox = cx - (bb[0] + bb[2]) / 2; out = []; cur = []
    for op in ops:
        if op[0] == "m": cur = [(ox + op[1][0], base - op[1][1])]
        elif op[0] == "l": cur.append((ox + op[1][0], base - op[1][1]))
        elif op[0] == "c":
            p0 = np.array(cur[-1]); q = [np.array((ox + v[0], base - v[1])) for v in op[1:]]
            for t in np.linspace(0, 1, n + 1)[1:]:
                cur.append(tuple((1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * q[0] + 3 * (1 - t) * t * t * q[1] + t ** 3 * q[2]))
        else:
            if len(cur) > 2: out.append(np.array(cur))
            cur = []
    return out

def gold(c, ops, bb, cx, base, shadow=0.35, edge=0.05, bevel=0.0, bold=0.0):
    """Centre a run of outlines on cx with its baseline at `base`: shadow, gold gradient, fine
    edge. With `bevel` (mm) the lettering looks raised: lit upper-left edges, shaded lower-right.
    `bold` (mm) thickens every stroke by that much on either side."""
    ox = cx - (bb[0] + bb[2]) / 2
    if shadow:
        c.saveState(); c.setFillColor(SHADOW); c.setFillAlpha(0.6)
        c.drawPath(path_from(c, ops, ox + shadow * 0.8, base + shadow), stroke=0, fill=1, fillMode=NONZERO)
        c.restoreState()
    if bold:
        c.saveState(); c.setStrokeColor(GOLD_MID); c.setLineWidth(2 * bold); c.setLineJoin(1)
        c.drawPath(path_from(c, ops, ox, base), stroke=1, fill=0); c.restoreState()
    c.saveState()
    c.clipPath(path_from(c, ops, ox, base), stroke=0, fill=0, fillMode=NONZERO)
    if bevel:
        box = (ox + bb[0] - 1, base - bb[3] - 1, bb[2] - bb[0] + 2, bb[3] - bb[1] + 2)
        c.setFillColor(BEVEL_HI); c.rect(*box, stroke=0, fill=1)
        c.clipPath(path_from(c, ops, ox + bevel, base + bevel), stroke=0, fill=0, fillMode=NONZERO)
        c.setFillColor(BEVEL_LO); c.rect(*box, stroke=0, fill=1)
        c.clipPath(path_from(c, ops, ox - bevel * 0.8, base - bevel * 0.8), stroke=0, fill=0, fillMode=NONZERO)
    c.linearGradient(0, base - bb[3], 0, base - bb[1], [GOLD_HI, GOLD_MID, GOLD_MID, GOLD_LO], [0, 0.3, 0.75, 1])
    c.restoreState()
    if edge:
        c.saveState(); c.setStrokeColor(GOLD_EDGE); c.setLineWidth(edge); c.setStrokeAlpha(0.7)
        c.drawPath(path_from(c, ops, ox, base), stroke=1, fill=0)
        c.restoreState()
    return ox + bb[0], ox + bb[2]

def gold_line(c, x0, x1, y, w):
    c.saveState(); p = c.beginPath(); p.rect(x0, y - w / 2, x1 - x0, w)
    c.clipPath(p, stroke=0, fill=0); c.linearGradient(x0, 0, x1, 0, [GOLD_LO, GOLD_HI, GOLD_LO], [0, 0.5, 1]); c.restoreState()

# ------------------------------------------------------------------ strip: layout taken from the mock-up
U = WC / 65.0
MOCK_TOP, MOCK_LEN = 447.0, 981.0               # the strip's art area in the mock-up, px
def ym(px):
    """Height in the mock-up (px) -> mm below the top of the art area. Positions follow the
    art area's length; the shapes themselves keep their proportions."""
    return (px - MOCK_TOP) * (ART1 - ART0) / MOCK_LEN

scales = []
def centre(kind, tip, up=62.0, **kw): scales.append(dict(kind=kind, x=WC / 2, y=ym(tip), up=up, **kw))
def edges(kind, tip, **kw):
    for x in (0.0, WC): scales.append(dict(kind=kind, x=x, y=ym(tip), **kw))
edges("edge_top", 525); centre("small", 526); edges("edge_top", 597)
centre("letter", 669); edges("edge", 713)                                # N
centre("letter", 784); edges("edge", 827)                                # A
centre("letter", 898); edges("edge", 938)                                # G
centre("ogee", 1033); edges("edge", 1056)                                # A
centre("small", 1109); edges("edge", 1137)
centre("label", 1401, up=112.0); edges("edge", 1407)
centre("small", 1468)

# lettering on the strip, sizes and places as measured on the mock-up:
# (outlines, box, centre x, baseline, shadow strength, edge width, bevel, bold), sheet mm
text = []
def put(face, s, base, cap=None, em=None, width=None, share=1.0, tracking=0.0, strength=1.0, edge=0.05, bevel=0.0, bold=0.0):
    ops, bb = fitted(face, s, face.em_for_cap(cap * U) if cap else em * U, width and width * U, share, tracking)
    text.append((ops, bb, CX, ART0 + base, strength, edge, bevel * U, bold * U))
for ch, base, width in (("N", 632.0, 20.6), ("A", 740.0, 23.4), ("G", 856.0, 20.9), ("A", 967.0, 23.4)):
    put(PALB, ch, ym(base), cap=20.2, width=width, edge=0.06, bevel=0.30)
put(MIN, a.tagline, ym(1142.3), em=3.95, width=35.8, strength=0.7, edge=0)
put(MIN, a.title, ym(1182.5), em=10.7, width=34.8, share=0.35, bevel=0.14, bold=0.10)
put(MIN, a.subtitle, ym(1208.7), em=6.0, width=29.4, strength=0.8, edge=0)
put(PALB, "180 UL", ym(1286.0), cap=9.3, width=47.4, share=0.25, bevel=0.14, bold=0.07)
put(PALB, "H-72", ym(1330.0), cap=6.95, width=23.5, share=0.25, bevel=0.11, bold=0.05)
YD = ART0 + ym(1229.0)                                                   # the divider with its diamond

BLEED = 0.4                                      # the pattern runs this far up under the top band
shadows = [([p - [SX0, ART0 - BLEED] for p in contours(ops, bb, cx, base)], st) for ops, bb, cx, base, st, *_ in text]
for s_ in scales: s_["y"] += BLEED
tone = None
if a.tone and os.path.exists(a.tone):
    tone = np.asarray(Image.open(a.tone).convert("L"), dtype=np.float32) / 255.0
art = scale_pattern.render(WC, ART1 - ART0 + BLEED, a.dpi, scales, shadows, tone)

# ------------------------------------------------------------------ sheet
rl_config.useA85 = 0
fd, tmp = tempfile.mkstemp(suffix=".pdf"); os.close(fd)
c = canvas.Canvas(tmp, pagesize=((W + 2 * MG) * MM, (H + 2 * MG) * MM), pageCompression=1)
c.setTitle(""); c.setAuthor(""); c.setCreator(""); c.setProducer("")
c.translate(MG * MM, (MG + H) * MM); c.scale(MM, -MM)            # mm, origin at the dieline's top-left, y down

c.setFillColor(DEEP)                             # dark behind the seam between the strip and the side blocks
c.rect(SX0 - 0.2, SIDE_TOP, WC + 0.4, ART1 - SIDE_TOP - 0.2, stroke=0, fill=1)
c.saveState(); c.translate(SX0, ART1); c.scale(1, -1)
c.drawImage(ImageReader(Image.fromarray(art, mode="CMYK")), 0, 0, WC, ART1 - ART0 + BLEED)
c.restoreState()

# plain colour blocks (kept as simple rectangles so the dieline tools can measure them)
c.setFillColor(DEEP)
c.rect(0, 0, W, TOP, stroke=0, fill=1)
c.rect(0, H - BOT, W, BOT, stroke=0, fill=1)
c.rect(0, SIDE_TOP, WS, H - SIDE_TOP, stroke=0, fill=1)
c.rect(SX1, SIDE_TOP, WS, H - SIDE_TOP, stroke=0, fill=1)
c.saveState(); p = c.beginPath(); p.rect(0, 0, W, TOP); c.clipPath(p, stroke=0, fill=0)
c.radialGradient(W / 2, TOP / 2, W * 0.52, [GLOW, DEEP], [0, 1]); c.restoreState()

# top band: the mock-up's lettering at nine tenths, centred in the band
ks = min(1.0, TOP / 30.0)
y0 = TOP / 2 - 9.75 * ks                          # top of the capitals of the first line
ops, bb = fitted(PAL, "SPECIAL", PAL.em_for_cap(7.5 * ks), 57.0 * ks, share=0.5)
gold(c, ops, bb, W / 2, y0 + 7.5 * ks, bevel=0.11 * ks, bold=0.08 * ks)
gold_line(c, W / 2 - 27.5 * ks, W / 2 + 27.5 * ks, y0 + 11.6 * ks, 0.3)
ops, bb = fitted(PALB, "Perfect Fishing Rod", PALB.em_for_cap(3.9 * ks), 46.0 * ks)
gold(c, ops, bb, W / 2, y0 + 19.5 * ks, shadow=0.2)

# lettering on the strip (its soft shadows are part of the pattern picture)
for ops, bb, cx, base, _, edge, bevel, bold in text:
    gold(c, ops, bb, cx, base, shadow=0, edge=edge, bevel=bevel, bold=bold)
gold_line(c, CX - 21 * U, CX - 2.6, YD, 0.16); gold_line(c, CX + 2.6, CX + 21 * U, YD, 0.16)
c.saveState(); c.translate(CX, YD); c.rotate(45); c.setStrokeColor(GOLD_MID); c.setLineWidth(0.22)
c.rect(-1.05, -1.05, 2.1, 2.1, stroke=1, fill=0); c.setFillColor(GOLD_HI); c.rect(-0.38, -0.38, 0.76, 0.76, stroke=0, fill=1)
c.restoreState()

# dieline
c.setStrokeColor(RED); c.setLineWidth(1 / MM); c.rect(0, 0, W, H, stroke=1, fill=0)
c.showPage(); c.save()

# TITAN logo: the gold raster with its soft mask, from the first version's file
doc = fitz.open(tmp); page = doc[0]
src = fitz.open(a.logo_from)
logo = [i for i in src[0].get_images(full=True) if (i[2], i[3]) == (3774, 708)]
assert len(logo) == 1 and logo[0][1], "TITAN logo with its mask not found in " + a.logo_from
pix = fitz.Pixmap(fitz.Pixmap(src, logo[0][0]), fitz.Pixmap(src, logo[0][1]))
lw = 50.0 * U; lh = lw * 708 / 3774
lx, ly = MG + W / 2 - lw / 2, MG + H - BOT / 2 - lh / 2
page.insert_image(fitz.Rect(lx * MM, ly * MM, (lx + lw) * MM, (ly + lh) * MM), pixmap=pix)

# Colours: the ink values are chosen for the print profile of the original artwork (Japan
# Color 2001 Coated) and written as plain CMYK. --embed-profile marks them with that profile,
# as the first version's file does: Illustrator then shows them right whatever its settings,
# but macOS Preview shows marked dark colours greyer than plain ones. Previews are made from
# an embedded copy, which MuPDF shows the way Illustrator does.
if a.embed_profile:
    icc = {int(m.group(1)) for x in range(1, src.xref_length()) for m in re.finditer(r"/ICCBased (\d+) 0 R", src.xref_object(x, compressed=True))}
    assert len(icc) == 1, "expected one colour profile in " + a.logo_from
    px = doc.get_new_xref(); doc.update_object(px, "<</N 4/Alternate/DeviceCMYK>>"); doc.update_stream(px, src.xref_stream(icc.pop()))
    cs = doc.get_new_xref(); doc.update_object(cs, "[/ICCBased %d 0 R]" % px)
    doc.xref_set_key(page.xref, "Resources/ColorSpace", "<</CS0 %d 0 R>>" % cs)
    four = rb"(?<![\w.])((?:\d*\.?\d+\s+){4})"
    for x in page.get_contents():                                  # fills and strokes
        data = re.sub(four + rb"k(?=\s)", rb"/CS0 cs \1scn", doc.xref_stream(x))
        doc.update_stream(x, re.sub(four + rb"K(?=\s)", rb"/CS0 CS \1SCN", data))
    for m in re.finditer(r"(\d+) 0 R", doc.xref_get_key(page.xref, "Resources/Shading")[1]):      # gradients
        doc.xref_set_key(int(m.group(1)), "ColorSpace", "%d 0 R" % cs)
    for img in page.get_images(full=True):                         # the pattern and the logo (which brought its own copy of the profile)
        kind, val = doc.xref_get_key(img[0], "ColorSpace")
        if val == "/DeviceCMYK" or (kind == "xref" and doc.xref_object(int(val.split()[0]), compressed=True).startswith("[/ICCBased")):
            doc.xref_set_key(img[0], "ColorSpace", "%d 0 R" % cs)
else:                                                              # the logo brought the profile along: plain CMYK like the rest
    for img in page.get_images(full=True):
        if doc.xref_get_key(img[0], "ColorSpace")[0] == "xref": doc.xref_set_key(img[0], "ColorSpace", "/DeviceCMYK")
doc.set_metadata({})
doc.xref_set_key(page.xref, "Resources/Font", "null")      # reportlab's unused default font entry: all lettering is outlines
doc.save(a.out, garbage=4, deflate=True)
os.remove(tmp)
print("wrote %s  | dieline %.2f x %.0f mm, strip %.0f, top %.0f, window %.0f, bottom %.0f, art area %.0f..%.0f, pattern %d x %d px"
      % (a.out, W, H, WC, TOP, WIN, BOT, ART0, ART1, art.shape[1], art.shape[0]))
