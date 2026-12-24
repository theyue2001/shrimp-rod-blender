"""PRISM hang card: the CMYK picture placed on a PDF page -> layered .ai (PDF-compatible).

usage: build_card.py SOURCE.pdf OUT.ai [--page 1] [--font TTF] [--ref OUT.png] [--debug DIR]

The page keeps the size, the boxes and the picture placement of the source page, and the colours stay
CMYK. Bottom to top:
  plate     the picture with the pieces below taken out (raster: holographic swirls, TITAN logo, black)
  band      four clipping paths (the MONOFILAMENT LINE band and three slashes) over their pastel fill
  slash     parallelogram with a linear gradient (left of the top-right text)
  white     border ring, divider, hang hole, HIGH / PERFORMANCE / MONOFILAMENT
  black     MONOFILAMENT LINE
Both texts are set in a slanted DIN-like font, letter by letter on the letters of the picture.
The positions of the pieces in the picture are written into this file; it fits this picture only.
Run with python -I when the PDF comes from somewhere else."""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import cv2
import pymupdf
from PIL import Image
from scipy import ndimage as ndi
from scipy.optimize import least_squares
import geom, tracelib, typeset, fills
from pdfdraw import Sheet, MM, rrect, polygon, rounded_polygon

ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("out")
ap.add_argument("--page", type=int, default=1)
ap.add_argument("--font", default="C:/Windows/Fonts/bahnschrift.ttf", help="DIN-like variable font (wght, wdth axes)")
ap.add_argument("--ref", default=None, help="write the source picture as an RGB PNG here (for compare.py)")
ap.add_argument("--debug", default=None)
a = ap.parse_args()

# ---- the source page: one CMYK picture -----------------------------------------------------------
doc = pymupdf.open(a.src)
page = doc[a.page - 1]
infos = page.get_image_info(xrefs=True)
assert len(infos) == 1, "expected one picture on the page, found %d" % len(infos)
bbox = pymupdf.Rect(infos[0]["bbox"])
ta, tb, tc, td = infos[0]["transform"][:4]
assert abs(tb) < 1e-6 and abs(tc) < 1e-6 and ta > 0 and td > 0, "the picture is rotated or mirrored"
pix = pymupdf.Pixmap(doc, infos[0]["xref"])
assert pix.n == 4 and not pix.alpha, "expected a CMYK picture"
H, W = pix.height, pix.width
cm = np.frombuffer(pix.samples, np.uint8).reshape(H, W, 4).copy()          # 255 = full ink
rgb = pymupdf.Pixmap(pymupdf.csRGB, pix)
im = np.frombuffer(rgb.samples, np.uint8).reshape(H, W, 3).astype(np.float32) / 255
k_pt = bbox.width / W                                                       # points per picture pixel
assert abs(bbox.height / H / k_pt - 1) < 1e-4
mm_per_px = k_pt / MM
px_box = (-bbox.x0 / k_pt, -bbox.y0 / k_pt, (page.rect.width - bbox.x0) / k_pt, (page.rect.height - bbox.y0) / k_pt)
boxes = {}
for key in ("TrimBox", "BleedBox", "ArtBox"):
    kind, value = doc.xref_get_key(page.xref, key)
    if kind == "array": boxes[key] = value
kind, value = doc.xref_get_key(infos[0]["xref"], "Intent")
intent = value.lstrip("/") if kind == "name" else None                     # rendering intent of the picture
print("page %.2f x %.2f mm; picture %d x %d px placed %.2f x %.2f mm (%.0f ppi); boxes %s; intent %s" %
      (page.rect.width / MM, page.rect.height / MM, W, H, bbox.width / MM, bbox.height / MM, 25.4 / mm_per_px, boxes, intent))
if a.ref:
    os.makedirs(os.path.dirname(os.path.abspath(a.ref)), exist_ok=True)
    pm =page.get_pixmap(matrix=pymupdf.Matrix(W / bbox.width, H / bbox.height), clip=bbox, alpha=False)
    Image.frombytes("RGB", (pm.width, pm.height), pm.samples).resize((W, H)).save(a.ref)

mx, mn = im.max(2), im.min(2)
sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
wf = mx * np.clip((0.55 - sat) / 0.25, 0, 1)             # white: bright and unsaturated
PTS = geom.boundary_points(mx)
WHITE = (0, 0, 0, 0)
BLACK = tuple(float(v) / 255 for v in np.median(cm[:10, :10].reshape(-1, 4), 0))     # the picture's own black
report = {}


def rms_max(d):
    return float(np.sqrt((d ** 2).mean())), float(np.abs(d).max())


def mask_of(shapes, grow=0.0):
    """Pixels whose centre lies inside the shapes, or within grow px of them."""
    m = np.zeros((H, W), np.uint8)
    for sh in shapes:
        layer = np.zeros((H, W), np.uint8)
        cv2.fillPoly(layer, [np.round((p - 0.5) * 16).astype(np.int32) for p in geom.flatten(sh, 24)], 1, shift=4)
        m |= layer                                       # even-odd inside one shape
    m = m.astype(bool)
    if grow > 0: m = ndi.distance_transform_edt(~m) <= grow
    if grow < 0: m = ndi.distance_transform_edt(m) > -grow
    return m


# ---- border ring: two rounded rectangles (top and bottom corners have different radii) --------
lab, _ = ndi.label(mx < 0.5)
outside = lab == lab[2, 2]
ys, xs = np.where(~outside)
g = [xs.min(), ys.min(), xs.max() + 1, ys.max() + 1, 50, 50]
frontier = ndi.binary_dilation(outside, iterations=2) & ndi.binary_dilation(~outside, iterations=2)
q_out, _ = geom.fit_rrect4(PTS[frontier[PTS[:, 1].astype(int).clip(0, H - 1), PTS[:, 0].astype(int).clip(0, W - 1)]], g)
q_out, d_out = geom.fit_rrect4(PTS[np.abs(geom.rrect4_sdf(PTS, *q_out)) < 2.5], q_out)
# inner edge: boundary points 6..14 px inside the outer edge that have darkness further in
sd = geom.rrect4_sdf(PTS, *q_out)
cand = PTS[(sd < -6) & (sd > -14)]
grad = np.stack([geom.rrect4_sdf(cand + [0.5, 0], *q_out) - geom.rrect4_sdf(cand - [0.5, 0], *q_out),
                 geom.rrect4_sdf(cand + [0, 0.5], *q_out) - geom.rrect4_sdf(cand - [0, 0.5], *q_out)], 1)
grad /= np.linalg.norm(grad, axis=1, keepdims=True)
clean = np.ones(len(cand), bool)
for step in (4, 6, 8):
    p = cand - grad * step
    clean &= ndi.map_coordinates(mx, [p[:, 1] - 0.5, p[:, 0] - 0.5], order=1) < 0.3



def inner(s):
    """The inner edge from its four sides; its corners share their centres with the outer ones (a glow
    fills the top-left corner of the picture, so the corners alone do not settle their radius)."""
    side = [s[0] - q_out[0], s[1] - q_out[1], q_out[2] - s[2], q_out[3] - s[3]]
    return [*s, q_out[4] - (side[0] + side[1] + side[2]) / 3, q_out[5] - (side[0] + side[3] + side[2]) / 3]


q_in = inner(least_squares(lambda s: geom.rrect4_sdf(cand[clean], *inner(s)), [q_out[0] + 9.5, q_out[1] + 9.5, q_out[2] - 9.5, q_out[3] - 9.5],
                           loss="soft_l1", f_scale=0.5).x)
d_in = geom.rrect4_sdf(cand[clean], *q_in)
ring =[[rrect(*q_out)[0][0], rrect(*q_in)[0][0]]]
print("border outer x %.2f..%.2f y %.2f..%.2f  radii top %.2f bottom %.2f  (fit rms %.2f max %.2f px)" % (q_out[0], q_out[2], q_out[1], q_out[3], q_out[4], q_out[5], *rms_max(d_out)))
print("border inner x %.2f..%.2f y %.2f..%.2f  radii top %.2f bottom %.2f  (fit rms %.2f max %.2f px)" % (q_in[0], q_in[2], q_in[1], q_in[3], q_in[4], q_in[5], *rms_max(d_in)))
thick = [q_in[0] - q_out[0], q_in[1] - q_out[1], q_out[2] - q_in[2], q_out[3] - q_in[3]]
print("border thickness left %.2f top %.2f right %.2f bottom %.2f px" % tuple(thick))
report["card_mm"] = [round((q_out[2] - q_out[0]) * mm_per_px, 2), round((q_out[3] - q_out[1]) * mm_per_px, 2)]
report["corner_radius_mm"] = dict(top=round(q_out[4] * mm_per_px, 2), bottom=round(q_out[5] * mm_per_px, 2))
report["border_mm"] = dict(zip(("left", "top", "right", "bottom"), (round(v * mm_per_px, 2) for v in thick)))

# ---- divider: a level bar from border to border ----------------------------------------------------
DY0, DY1 = 1300, 1365
tops, bots = [], []
for x in range(int(q_in[0]) + 35, int(q_in[2]) - 35):
    p = mx[DY0:DY1, x]; kk = np.where(p > 0.5)[0]
    if len(kk) and p[:8].max() < 0.3 and p[-8:].max() < 0.3 and kk[-1] - kk[0] < 14:
        s, e = geom.span(p, DY0); tops.append(s); bots.append(e)
dv0, dv1 = float(np.median(tops)), float(np.median(bots))
xl, xr = (q_out[0] + q_in[0]) / 2, (q_out[2] + q_in[2]) / 2               # ends hidden under the ring
divider = polygon([(xl, dv0), (xr, dv0), (xr, dv1), (xl, dv1)])
print("divider y %.2f..%.2f (%.2f px), %d clean columns, spread top %.2f bottom %.2f" % (dv0, dv1, dv1 - dv0, len(tops), np.std(tops), np.std(bots)))
report["divider_mm"] = round((dv1 - dv0) * mm_per_px, 2)

# ---- hang hole: a triangle with rounded corners, mirror-symmetric ------------------------------
HX0, HY0, HX1, HY1 = 320, 80, 700, 225
hf = wf[HY0:HY1, HX0:HX1]
hl, hn = ndi.label(hf > 0.5)
hm = hl == 1 + np.argmax(ndi.sum(hf > 0.5, hl, range(1, hn + 1)))
hp = geom.boundary_points(hf)
hp = hp[ndi.binary_dilation(hm, iterations=2)[hp[:, 1].astype(int).clip(0, HY1 - HY0 - 1), hp[:, 0].astype(int).clip(0, HX1 - HX0 - 1)]] + [HX0, HY0]
apex = hp[hp[:, 1].argmin()]; ybot = hp[:, 1].max()
left = (hp[:, 0] > hp[:, 0].min() + 45) & (hp[:, 0] < apex[0] - 30) & (hp[:, 1] < ybot - 30)
right = (hp[:, 0] < hp[:, 0].max() - 45) & (hp[:, 0] > apex[0] + 30) & (hp[:, 1] < ybot - 30)
cl = np.polyfit(hp[left, 0], hp[left, 1], 1); cr = np.polyfit(hp[right, 0], hp[right, 1], 1)
xa = (cr[1] - cl[1]) / (cl[0] - cr[0])
yb = float(np.median(hp[(hp[:, 1] > ybot - 2) & (np.abs(hp[:, 0] - apex[0]) < 120), 1]))


def hole_shape(q):
    xc, yb, ya, hw, rb, ra = q
    return rounded_polygon([(xc - hw, yb), (xc + hw, yb), (xc, ya)], [rb, rb, ra])


q_hole = least_squares(lambda q: geom.outline_dist(hole_shape(q)[0], hp),
                       [xa, yb, np.polyval(cl, xa), ((yb - cr[1]) / cr[0] - (yb - cl[1]) / cl[0]) / 2, 30.0, 15.0]).x
hole = hole_shape(q_hole)
d_hole = geom.outline_dist(hole[0], hp)
hb = tracelib.bbox(hole[0])
print("hang hole: axis x %.2f, base y %.2f, roof slope %.4f, corner radii base %.2f apex %.2f px; %.2f x %.2f px (fit rms %.2f max %.2f px)" %
      (q_hole[0], q_hole[1], (q_hole[1] - q_hole[2]) / q_hole[3], q_hole[4], q_hole[5], hb[2] - hb[0], hb[3] - hb[1], *rms_max(d_hole)))
print("   roof slopes measured left %.4f right %.4f; axis is %.2f px from the middle of the card" % (cl[0], cr[0], q_hole[0] - (q_out[0] + q_out[2]) / 2))
report["hole_mm"] = dict(width=round((hb[2] - hb[0]) * mm_per_px, 2), height=round((hb[3] - hb[1]) * mm_per_px, 2),
                         radius_base=round(q_hole[4] * mm_per_px, 2), radius_apex=round(q_hole[5] * mm_per_px, 2),
                         off_centre=round((q_hole[0] - (q_out[0] + q_out[2]) / 2) * mm_per_px, 2))


# ---- four-sided pieces: each side a fitted line ----------------------------------------------------
def quad(name, tl, tr, br, bl, margin):
    L, worst = {}, 0.0
    for key, (p, q) in dict(top=(tl, tr), right=(tr, br), bottom=(bl, br), left=(tl, bl)).items():
        L[key], used = geom.edge_line(PTS, p, q, margin)
        worst = max(worst, geom.line_error(L[key], used)[1])
    P = [geom.cross(L["top"], L["left"]), geom.cross(L["top"], L["right"]), geom.cross(L["bottom"], L["right"]), geom.cross(L["bottom"], L["left"])]
    print("%-8s TL %s TR %s BR %s BL %s  (largest edge error %.2f px)" % (name, *(np.round(p, 2) for p in P), worst))
    return P, L


band_c, band_l = quad("band", (66, 1370), (668, 1370), (628, 1451), (26, 1451), 12)
# its left end is cut off by the border: run the slanted side and the bottom on to the middle of the ring
c, d = band_l["left"]; c2, d2 = band_l["bottom"]
band_pts = [band_c[0], band_c[1], band_c[2], c2 + (xl - c2[0]) / d2[0] * d2, c + (xl - c[0]) / d[0] * d]
band = polygon(band_pts)
slashes = []
for i, x in enumerate((631, 660, 689)):
    P, _ = quad("slash %d" % (i + 1), (x + 62, 1371), (x + 78, 1371), (x + 16, 1451), (x, 1451), 3)
    slashes += polygon(P)
gs, _ = quad("gradient", (735, 78), (751, 78), (712, 164), (697, 164), 4)
gslash = polygon(gs)
report["band_mm"] = dict(height=round((band_c[3][1] - band_c[0][1]) * mm_per_px, 2), length_top=round((band_c[1][0] - band_c[0][0]) * mm_per_px, 2))

# gradient: colours along the long axis of the slash (they are constant across it)
g0, g1 = (gs[0] + gs[1]) / 2, (gs[3] + gs[2]) / 2
core = mask_of(gslash, -3)
ys, xs = np.where(core)
t = ((np.stack([xs + 0.5, ys + 0.5], 1) - g0) @ (g1 - g0)) / ((g1 - g0) @ (g1 - g0))
edges = np.linspace(t.min(), t.max(), int(np.linalg.norm(g1 - g0) * (t.max() - t.min()) / 2) + 1)
tb = (edges[:-1] + edges[1:]) / 2
cb = np.array([cm[ys, xs][(t >= lo) & (t <= hi)].mean(0) for lo, hi in zip(edges[:-1], edges[1:])]) / 255


def stops_of(t, c, tol):
    """Fewest points of the colour profile that keep it within tol when joined by straight lines."""
    keep = {0, len(t) - 1}

    def split(i, j):
        if j <= i + 1: return
        u = (t[i + 1:j] - t[i]) / (t[j] - t[i])
        e = np.abs(c[i + 1:j] - (c[i] + (c[j] - c[i]) * u[:, None])).max(1)
        if e.max() > tol:
            m = i + 1 + int(e.argmax()); keep.add(m); split(i, m); split(m, j)
    split(0, len(t) - 1)
    return sorted(keep)


gi = stops_of(tb, cb, 0.02)
g_stops = [float(tb[i]) for i in gi]; g_cols = [tuple(float(v) for v in cb[i]) for i in gi]
print("gradient slash: %d stops along its axis" % len(gi))
for s, c in zip(g_stops, g_cols):
    print("   %.3f  C %3.0f M %3.0f Y %3.0f K %3.0f" % (s, *(v * 100 for v in c)))
report["gradient"] = [dict(at=round(s, 3), cmyk=[round(v * 100) for v in c]) for s, c in zip(g_stops, g_cols)]


# ---- text: slanted DIN-like letters set on the letters of the picture ----------------------------
def strokes(f, size=13):
    """Thin bright strokes of f against their surroundings, 0..1 (takes a broad glow away)."""
    bg = cv2.GaussianBlur(ndi.grey_opening(f, size=(size, size)), (0, 0), 2)
    return np.clip((f - bg) / np.maximum(0.97 - bg, 0.2), 0, 1)


def set_text(name, field, lines, c0, c1):
    """field: the letters as a 0..1 picture-sized array. lines: [(text, first row, last row)], the rows
    bounding one line loosely; c0, c1: the columns that hold the text. Returns one shape per letter and
    a summary."""
    s = float(np.median([typeset.best_shear(field[r0:r1, c0:c1], r1 - 4 - r0) for _, r0, r1 in lines]))
    found = []
    for text, r0, r1 in lines:
        letters = text.replace(" ", "")
        ref = r1 - 4                                               # the row the slant pivots on
        u = typeset.unshear(field[r0:r1, c0:c1], s, ref - r0)
        lab, _ = ndi.label(u > 0.5)
        objs = ndi.find_objects(lab)
        ids = [i for i, sl in enumerate(objs, 1) if (lab[sl] == i).sum() >= 20 and sl[0].start > 1 and sl[0].stop < u.shape[0] - 1
               and sl[1].start > 1 and sl[1].stop < u.shape[1] - 1]
        ids.sort(key=lambda i: objs[i - 1][1].start)
        assert len(ids) == len(letters), "%s %s: %d pieces for %d letters" % (name, text, len(ids), len(letters))
        bx, stems = [], []
        for ch, i in zip(letters, ids):
            sl = objs[i - 1]
            y0, y1, x0, x1 = sl[0].start - 2, sl[0].stop + 2, sl[1].start - 2, sl[1].stop + 2
            piece = np.where(lab[y0:y1, x0:x1] == i, u[y0:y1, x0:x1], 0)
            bx.append(geom.span(piece.max(0), x0 + c0) + geom.span(piece.max(1), y0 + r0))
            if ch == "I":
                mid = piece[(y1 - y0) // 4:-(y1 - y0) // 4]
                stems.append(float(np.median([np.subtract(*geom.span(row)[::-1]) for row in mid if (row > 0.5).any()])))
        flat = [b for ch, b in zip(letters, bx) if ch in "HIEFLMNTPR"]       # flat top and bottom
        found.append(dict(text=letters, boxes=[(b[0], b[1]) for b in bx], ref=ref, stems=stems,
                          cap=float(np.median([b[3] - b[2] for b in flat])), base=float(np.median([b[3] for b in flat]))))
    cap = float(np.median([f["cap"] for f in found])); stem = float(np.median([v for f in found for v in f["stems"]]))
    lb = [(f["text"], f["boxes"]) for f in found]
    face = typeset.Face(a.font, wght=500, wdth=100)
    sy = cap / face.cap; sx = typeset.width_scale(face, lb)
    weight = typeset.weight_for_stem(a.font, stem / cap * sy / sx, weights=range(300, 701, 50))
    weight = typeset.weight_for_stem(a.font, stem / cap * sy / sx, weights=range(max(weight - 45, 300), min(weight + 45, 700) + 1, 5))
    face = typeset.Face(a.font, wght=weight, wdth=100)
    sx = typeset.width_scale(face, lb)
    print("%s: slant %.3f (%.1f deg), cap height %.2f px = %.2f mm, stem %.2f px -> weight %d, width/height %.3f" %
          (name, s, np.degrees(np.arctan(s)), cap, cap * mm_per_px, stem, weight, sx / sy))
    shapes, info = [], []
    for f in found:
        up, (lo, hi) = typeset.place(face, f["text"], f["boxes"], f["base"], sx, sy)
        sh = typeset.shear(up, s, f["ref"])
        shapes += sh
        info.append(dict(text=f["text"], letter_width_scale=[round(lo, 3), round(hi, 3)], mismatch=round(typeset.mismatch(sh, field), 3)))
        print("   %-16s letter widths %.3f..%.3f of the common scale, mismatch %.3f" % (f["text"], lo, hi, info[-1]["mismatch"]))
    return shapes, dict(font=os.path.basename(a.font), weight=weight, slant=round(s, 3), cap_px=round(cap, 2), cap_mm=round(cap * mm_per_px, 2),
                        stem_mm=round(stem * mm_per_px, 2), width_over_height=round(sx / sy, 3), lines=info)


TX0, TY0, TX1, TY1 = 725, 60, 990, 180
top_field = np.zeros((H, W), np.float32)
top_field[TY0:TY1, TX0:TX1] = strokes(wf[TY0:TY1, TX0:TX1])
top_field[mask_of(gslash, 3)] = 0
top_text, report["top_text"] = set_text("top text", top_field, [("HIGH", 72, 106), ("PERFORMANCE", 104, 138), ("MONOFILAMENT", 135, 170)], TX0, TX1)

band_in = mask_of(band, -6)
band_field = (np.clip((0.75 - mx) / 0.5, 0, 1) * band_in).astype(np.float32)
ys = np.where((band_field > 0.5).any(1))[0]
band_text, report["band_text"] = set_text("band text", band_field, [("MONOFILAMENT LINE", ys.min() - 6, ys.max() + 7)],
                                          int(band_c[3][0]), int(band_c[1][0]) + 1)

# ---- fills and the clean plate -----------------------------------------------------------------
cmf = cm.astype(np.float32) / 255
# band and slashes: their own colours run out past their edges, and the band loses its letters
pieces = [band[0]] + slashes
FX0, FY0 = int(min(tracelib.bbox(s)[0] for s in pieces)) - 6, int(min(tracelib.bbox(s)[1] for s in pieces)) - 6
FX1, FY1 = int(max(tracelib.bbox(s)[2] for s in pieces)) + 7, int(max(tracelib.bbox(s)[3] for s in pieces)) + 7
letters_gone = ndi.binary_dilation(band_field > 0.04, iterations=2) | mask_of(band_text, 1.0)
solid = [mask_of([s], -1.0) & ~letters_gone for s in pieces]
whole = np.zeros((H, W), bool)
for m in solid: whole |= m
_, (jy, jx) = ndi.distance_transform_edt(~whole, return_indices=True)
owner = np.zeros((H, W), np.int32)
for i, m in enumerate(solid, 1): owner[m] = i
owner = owner[jy, jx][FY0:FY1, FX0:FX1]
band_fill = np.zeros((FY1 - FY0, FX1 - FX0, 4), np.float32)
for i, m in enumerate(solid, 1):
    part = fills.pushpull(cmf[FY0:FY1, FX0:FX1], m[FY0:FY1, FX0:FX1])
    band_fill[owner == i] = part[owner == i]

# plate: everything that is drawn as a vector piece comes out; each gap takes the colours next to it
gone = mask_of(ring, 2.5) | mask_of(divider, 2.5) | mask_of(hole, 2.5) | mask_of(gslash, 2.5) | mask_of(pieces, 2.5)
# the letters of the picture: the bright strokes that a set letter lies on (the swirl has thin bright streaks too, and they stay)
tl, _ = ndi.label(top_field > 0.5)
under = np.isin(tl, np.unique(tl[mask_of(top_text) & (tl > 0)])) & mask_of(top_text, 4.0)
gone |= mask_of(top_text, 2.0) | ndi.binary_dilation(under, iterations=2)
plate = fills.nearest(cmf, ~gone)
print("plate: %.1f %% of the picture refilled" % (gone.mean() * 100))


def to_img(arr):
    b = (np.clip(arr, 0, 1) * 255 + 0.5).astype(np.uint8)
    return Image.frombytes("CMYK", (b.shape[1], b.shape[0]), b.tobytes())


if a.debug:
    os.makedirs(a.debug, exist_ok=True)
    to_img(plate).convert("RGB").save(os.path.join(a.debug, "plate.png"))
    to_img(band_fill).convert("RGB").save(os.path.join(a.debug, "band_fill.png"))
    Image.fromarray((gone * 255).astype(np.uint8)).save(os.path.join(a.debug, "gone.png"))

# ---- write ---------------------------------------------------------------------------------------
sh = Sheet(a.out, px_box, mm_per_px, intent=intent)
sh.image(to_img(plate), (0, 0, W, H))
sh.image(to_img(band_fill), (FX0, FY0, FX1, FY1), clip=pieces)
sh.gradient(gslash, g0, g1, g_cols, g_stops)
sh.fill(ring, WHITE)
sh.fill(divider, WHITE)
sh.fill(hole, WHITE)
sh.fill(top_text, WHITE, evenodd=False)
sh.fill(band_text, BLACK, evenodd=False)
sh.save(boxes)
names = (("ring", ring), ("divider", divider), ("hole", hole), ("gradient", gslash), ("band+slashes", pieces), ("top text", top_text), ("band text", band_text))
for name, s in names:
    print("%-13s %3d shapes %5d nodes" % (name, len(s), tracelib.node_count(s)))
info = dict(source=os.path.basename(a.src), page=a.page, px_box=[float(v) for v in px_box], mm_per_px=mm_per_px,
            page_mm=[round(page.rect.width / MM, 2), round(page.rect.height / MM, 2)],
            picture_mm=[round(bbox.width / MM, 2), round(bbox.height / MM, 2)], image_ppi=round(25.4 / mm_per_px),
            colour="CMYK", rendering_intent=intent, black_cmyk=[round(v * 100) for v in BLACK], nodes=sum(tracelib.node_count(s) for _, s in names), **report)
json.dump(info, open(os.path.splitext(a.out)[0] + ".json", "w"), indent=1)
print(json.dumps(info, ensure_ascii=False))
