"""PRISM round label: PNG artwork -> layered .ai (PDF-compatible), vector where the picture allows it.

usage: build_label.py SOURCE.png OUT.ai [--ring-mm 60] [--debug DIR]

Bottom to top:
  plate     the picture with the pieces below taken out and the gaps filled in (raster: holographic
            swirls, rings, shrimp, TITAN logo)
  PRISM     traced outline of the five letters used as a clipping path over their holographic fill
  TM        white outlines
  tagline   white outlines (PREMIUM SHRIMP NYLON LINE)
  60M       traced badge outline clipping its holographic fill, black outlines for the text
  icons     white outlines: four icons, their captions, three rules
"""
import argparse, json, os
import numpy as np
import cv2
from PIL import Image
from scipy import ndimage as ndi
from scipy.optimize import least_squares
import geom, tracelib, typeset
from pdfdraw import Sheet, polygon

ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("out")
ap.add_argument("--ring-mm", type=float, default=60.0, help="printed diameter of the outer ring")
ap.add_argument("--scale", type=int, default=6, help="enlargement used for tracing")
ap.add_argument("--small-thr", type=float, default=0.42, help="edge level for the small white pieces (keeps thin tips)")
ap.add_argument("--small-blur", type=float, default=0.45, help="smoothing of the small white pieces before tracing, source px")
ap.add_argument("--small-opttol", type=float, default=0.4)
ap.add_argument("--caption-font", default="C:/Windows/Fonts/bahnschrift.ttf",
                help="DIN-like variable font for the icon captions; 'none' keeps the traced letters")
ap.add_argument("--debug", default=None)
a = ap.parse_args()

im = np.array(Image.open(a.src).convert("RGB")).astype(np.float32) / 255
H, W = im.shape[:2]
mx, mn = im.max(2), im.min(2)
sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
yy, xx = np.mgrid[0:H, 0:W]

# ---- outer ring (sets the printed size) ------------------------------------------------------
pts = []
for th in np.linspace(0, 2 * np.pi, 720, endpoint=False):
    r = np.arange(0.35 * W, 0.56 * W, 0.25)
    x = W / 2 + r * np.cos(th); y = H / 2 + r * np.sin(th)
    ok = (x >= 0.5) & (x < W - 0.5) & (y >= 0.5) & (y < H - 0.5)
    v = np.zeros_like(r); v[ok] = ndi.map_coordinates(mx, [y[ok] - 0.5, x[ok] - 0.5], order=1)
    i = np.where(v > 0.5)[0]
    if len(i): pts.append((x[i[-1]], y[i[-1]]))
pts = np.array(pts)
ring = least_squares(lambda q: np.hypot(pts[:, 0] - q[0], pts[:, 1] - q[1]) - q[2], [W / 2, H / 2, 0.48 * W]).x
dev = np.hypot(pts[:, 0] - ring[0], pts[:, 1] - ring[1]) - ring[2]
print("outer ring: centre %.1f, %.1f  radius %.1f px  out of round %+.1f / %+.1f px" % (ring[0], ring[1], ring[2], dev.min(), dev.max()))
mm_per_px = a.ring_mm / (2 * ring[2])

# ---- pick the pieces ---------------------------------------------------------------------------
# white pieces are found on a "white" field (bright and unsaturated), so that letters standing on a
# coloured glow come apart from it; the PRISM letters (pastel) are found on brightness alone
wf = mx * np.clip((0.55 - sat) / 0.25, 0, 1)
KINDS = {"prism": 1, "tm": 2, "tagline": 3, "icons": 4}


def tag_line(x):                                     # centre line of the tagline (it rises to the right)
    return 596.0 - 0.0532 * (x - 225.0)


def pick(field, rule):
    """Label field > 0.5, give each component the kind that rule returns, and spread the kinds over
    the soft edges (nearest component within 6 px)."""
    lab, n = ndi.label(field > 0.5)
    kind = np.zeros(n + 1, np.uint8)
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        m = lab[sl] == i
        kind[i] = rule(sl[1].start, sl[0].start, sl[1].stop, sl[0].stop, int(m.sum()))
    dist, (iy, ix) = ndi.distance_transform_edt(lab == 0, return_indices=True)
    near_id = lab[iy, ix]
    near_id[dist > 6] = 0
    return kind[near_id], kind, lab, near_id


def rule_prism(x0, y0, x1, y1, area):
    return KINDS["prism"] if area > 4000 and x0 >= 100 and x1 <= 1075 and y0 >= 415 and y1 <= 630 else 0


def rule_white(x0, y0, x1, y1, area):
    cxm, cym = (x0 + x1) / 2, (y0 + y1) / 2
    if x0 >= 1058 and x1 <= 1120 and y0 >= 408 and y1 <= 448:
        return KINDS["tm"]
    if area < 700 and 205 <= x0 and x1 <= 1012 and abs(cym - tag_line(cxm)) < 14:
        return KINDS["tagline"]
    if x0 >= 272 and x1 <= 992 and y0 >= 856 and y1 <= 1014 and area >= 12:
        return KINDS["icons"]
    return 0


near_p, kp, _, _ = pick(mx, rule_prism)
near_w, kw, lab_w, id_w = pick(wf, rule_white)
near = np.where(near_p > 0, near_p, near_w)
print("components:", {k: int((kp == v).sum() + (kw == v).sum()) for k, v in KINDS.items()})


def traced(k, skip=()):
    m = (near == k) & ~np.isin(id_w, list(skip)) if skip else near == k
    ys, xs = np.where(m)
    y0, y1, x0, x1 = max(ys.min() - 3, 0), ys.max() + 4, max(xs.min() - 3, 0), xs.max() + 4
    if k == KINDS["prism"]:
        return tracelib.trace(np.where(m, mx, 0)[y0:y1, x0:x1], scale=a.scale, origin=(x0, y0))
    return tracelib.trace(np.where(m, wf, 0)[y0:y1, x0:x1], scale=a.scale, origin=(x0, y0),
                          thr=a.small_thr, blur=a.small_blur, opttol=a.small_opttol)


prism = traced(KINDS["prism"])
tm = traced(KINDS["tm"])
tagline = traced(KINDS["tagline"])

# ---- icon row: rules -> rectangles, captions -> set in a DIN-like font, icons -> traced ----------
CAPTIONS = [["HIGH", "STRENGTH"], ["ABRASION", "RESISTANT"], ["LOW", "MEMORY"], ["EXCELLENT", "KNOT", "STRENGTH"]]
objs_w = ndi.find_objects(lab_w)


def soft_box(i):
    """Sub-pixel box of component i of the white field: where its outline crosses half brightness."""
    sl = objs_w[i - 1]
    y0, y1, x0, x1 = sl[0].start - 2, sl[0].stop + 2, sl[1].start - 2, sl[1].stop + 2
    f = np.where(id_w[y0:y1, x0:x1] == i, wf[y0:y1, x0:x1], 0)

    def ends(p, o):
        k = np.where(p > 0.5)[0]
        s = k[0] - (p[k[0]] - 0.5) / (p[k[0]] - p[k[0] - 1])
        e = k[-1] + 1 + (p[k[-1]] - 0.5) / (p[k[-1]] - p[k[-1] + 1])
        return o + s, o + e
    bx0, bx1 = ends(f.max(0), x0); by0, by1 = ends(f.max(1), y0)
    return bx0, by0, bx1, by1


icon_ids = [i for i in range(1, len(kw)) if kw[i] == KINDS["icons"]]
box = {i: soft_box(i) for i in icon_ids}
rule_ids = sorted((i for i in icon_ids if box[i][3] - box[i][1] > 60 and box[i][2] - box[i][0] < 14), key=lambda i: box[i][0])
rule_rects = [box[i] for i in rule_ids]
caption_ids, caption_shapes, caption_info = [], [], []
if a.caption_font.lower() != "none":
    bounds = [0] + [(box[i][0] + box[i][2]) / 2 for i in rule_ids] + [W]
    lines = []
    for c in range(len(bounds) - 1):
        ids = [i for i in icon_ids if i not in rule_ids and bounds[c] < (box[i][0] + box[i][2]) / 2 < bounds[c + 1]]
        main = max(ids, key=lambda i: (box[i][2] - box[i][0]) * (box[i][3] - box[i][1]))       # the icon itself
        letters = sorted((i for i in ids if box[i][1] > box[main][3] - 2), key=lambda i: (box[i][1] + box[i][3]) / 2)
        rows = [[letters[0]]]
        for i in letters[1:]:
            if (box[i][1] + box[i][3]) / 2 - (box[rows[-1][-1]][1] + box[rows[-1][-1]][3]) / 2 > 8: rows.append([])
            rows[-1].append(i)
        assert [len(r) for r in rows] == [len(t) for t in CAPTIONS[c]], "caption letters of column %d: %s" % (c + 1, [len(r) for r in rows])
        for r, text in zip(rows, CAPTIONS[c]):
            lines.append((text, sorted(r, key=lambda i: box[i][0])))
    cap_px = float(np.median([np.median([box[i][3] for i in r]) - np.median([box[i][1] for i in r]) for _, r in lines]))

    def stem_width(i):
        """Width of a vertical stroke at half brightness, median over the middle rows of the letter."""
        sl = objs_w[i - 1]
        y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start - 3, sl[1].stop + 3
        out = []
        for y in range(y0 + (y1 - y0) // 5, y1 - (y1 - y0) // 5):
            p = np.where(id_w[y, x0:x1] == i, wf[y, x0:x1], 0); k = np.where(p > 0.5)[0]
            if len(k):
                out.append(k[-1] + (p[k[-1]] - 0.5) / (p[k[-1]] - p[k[-1] + 1]) - (k[0] - (p[k[0]] - 0.5) / (p[k[0]] - p[k[0] - 1])))
        return float(np.median(out))
    stem = float(np.median([stem_width(i) for text, r in lines for ch, i in zip(text, r) if ch == "I"]))
    lb = [(text, [(box[i][0], box[i][2]) for i in r]) for text, r in lines]
    sy = cap_px / typeset.Face(a.caption_font, wght=500, wdth=100).cap
    sx = typeset.width_scale(typeset.Face(a.caption_font, wght=500, wdth=100), lb)
    weight = typeset.weight_for_stem(a.caption_font, stem / cap_px * sy / sx)
    face = typeset.Face(a.caption_font, wght=weight, wdth=100)
    sx = typeset.width_scale(face, lb)
    print("captions: cap height %.2f px = %.3f mm, stem %.2f px -> weight %d, width/height %.3f" % (cap_px, cap_px * mm_per_px, stem, weight, sx / sy))
    for (text, r), (_, boxes) in zip(lines, lb):
        base = float(np.median([box[i][3] for i in r]))
        shapes, (lo, hi) = typeset.place(face, text, boxes, base, sx, sy)
        caption_shapes += shapes; caption_ids += r
        caption_info.append(dict(text=text, letter_width_scale=[round(lo, 3), round(hi, 3)], mismatch=round(typeset.mismatch(shapes, wf), 3)))
        print("  %-9s letter widths %.3f..%.3f of the common scale, mismatch %.3f" % (text, lo, hi, caption_info[-1]["mismatch"]))
    caption_info = dict(font=os.path.basename(a.caption_font), weight=weight, cap_px=round(cap_px, 2), width_over_height=round(sx / sy, 3), lines=caption_info)
icons = traced(KINDS["icons"], skip=rule_ids + caption_ids)

# badge: a pastel parallelogram whose right end runs under the inner ring. Three straight sides are
# fitted as lines, the right side as a circular arc; the corners are their intersections.
BX0, BY0, BX1, BY1 = 740, 620, W, 880
pastel = np.zeros((H, W), bool)
pastel[BY0:BY1, BX0:BX1] = ((mx > 0.72) & (sat < 0.5))[BY0:BY1, BX0:BX1]
op = ndi.binary_opening(pastel, iterations=4)
bl, bn = ndi.label(op)
bm = ndi.binary_fill_holes(bl == 1 + np.argmax(ndi.sum(op, bl, range(1, bn + 1))))
edge_pts = geom.boundary_points(cv2.GaussianBlur(bm.astype(np.float32), (0, 0), 1.0))
ssum, sdif = edge_pts[:, 0] + edge_pts[:, 1], edge_pts[:, 0] - edge_pts[:, 1]
corner = {"tl": edge_pts[ssum.argmin()], "br": edge_pts[ssum.argmax()], "bl": edge_pts[sdif.argmin()], "tr": edge_pts[sdif.argmax()]}


def side_points(p, q, margin=10):
    d = (q - p) / np.linalg.norm(q - p); nrm = np.array([-d[1], d[0]])
    t = (edge_pts - p) @ d; off = (edge_pts - p) @ nrm
    return edge_pts[(t > margin) & (t < np.linalg.norm(q - p) - margin) & (np.abs(off) < 5)]


def fit_line(pts):
    c = pts.mean(0); _, _, vt = np.linalg.svd(pts - c)
    return c, vt[0]


def cross(l1, l2):
    (p, d), (q, e) = l1, l2
    t = np.linalg.solve(np.array([d, -e]).T, q - p)
    return p + t[0] * d


L_top = fit_line(side_points(corner["tl"], corner["tr"]))
L_bot = fit_line(side_points(corner["bl"], corner["br"]))
L_left = fit_line(side_points(corner["tl"], corner["bl"]))
rp = side_points(corner["tr"], corner["br"], margin=6)
arc = least_squares(lambda q: np.hypot(rp[:, 0] - q[0], rp[:, 1] - q[1]) - q[2], [ring[0], ring[1], ring[2] - 30]).x


def line_circle(line, near_pt):
    p, d = line
    f = p - arc[:2]; b = f @ d; c = f @ f - arc[2] ** 2
    ts = [-b + s * np.sqrt(b * b - c) for s in (1, -1)]
    cands = [p + t * d for t in ts]
    return min(cands, key=lambda v: np.linalg.norm(v - near_pt))


TL, BL = cross(L_top, L_left), cross(L_bot, L_left)
TR, BR = line_circle(L_top, corner["tr"]), line_circle(L_bot, corner["br"])
a0 = np.arctan2(TR[1] - arc[1], TR[0] - arc[0]); a1 = np.arctan2(BR[1] - arc[1], BR[0] - arc[0])
kk = 4 / 3 * np.tan((a1 - a0) / 4) * arc[2]
c1 = TR + kk * np.array([-np.sin(a0), np.cos(a0)]); c2 = BR - kk * np.array([-np.sin(a1), np.cos(a1)])
badge = [[[("m", tuple(TL)), ("l", tuple(TR)), ("c", tuple(c1), tuple(c2), tuple(BR)), ("l", tuple(BL))]]]
print("badge corners TL %s TR %s BR %s BL %s; right side: arc r %.1f px about %.1f, %.1f" %
      (np.round(TL, 1), np.round(TR, 1), np.round(BR, 1), np.round(BL, 1), arc[2], arc[0], arc[1]))
# the fitted outline as a mask (the picked pastel area has rounded-off corners and reaches into the ring)
angs = np.linspace(a0, a1, 40)
outline = np.array([TL, TR] + [arc[:2] + arc[2] * np.array([np.cos(t), np.sin(t)]) for t in angs] + [BR, BL])
bmask = np.zeros((H, W), np.uint8)
cv2.fillPoly(bmask, [np.round((outline - 0.5) * 16).astype(np.int32)], 1, shift=4)
bmask = bmask.astype(bool)
ys, xs = np.where(bmask)
by0, by1, bx0, bx1 = ys.min() - 8, ys.max() + 9, xs.min() - 8, min(xs.max() + 9, W)
binner = ndi.binary_erosion(bmask, iterations=5)
tfield = np.where(binner, 1 - mx, 0)
btext = tracelib.trace(tfield[by0:by1, bx0:bx1], scale=a.scale, origin=(bx0, by0))
for name, s in (("prism", prism), ("tm", tm), ("tagline", tagline), ("icons", icons), ("captions", caption_shapes), ("badge", badge), ("60M", btext)):
    print("%-8s %3d shapes %5d nodes" % (name, len(s), tracelib.node_count(s)))


# ---- fills and the clean plate -----------------------------------------------------------------
def pushpull(img, known):
    """Fill the unknown pixels smoothly from the known ones (image pyramid, then a little diffusion)."""
    c = img * known[..., None]; w = known.astype(np.float32)
    levels = []
    while min(c.shape[:2]) > 2:
        levels.append((c, w))
        size = ((c.shape[1] + 1) // 2, (c.shape[0] + 1) // 2)
        c = cv2.resize(c, size, interpolation=cv2.INTER_AREA); w = cv2.resize(w, size, interpolation=cv2.INTER_AREA)
    up = c / np.maximum(w[..., None], 1e-6)
    for c, w in reversed(levels):
        up = cv2.resize(up, (c.shape[1], c.shape[0]), interpolation=cv2.INTER_LINEAR)
        k = np.clip(w * 4, 0, 1)[..., None]
        up = np.where(w[..., None] > 1e-6, c / np.maximum(w[..., None], 1e-6), up) * k + up * (1 - k)
    out = np.where(known[..., None], img, up)
    for _ in range(40):
        out = np.where(known[..., None], img, cv2.GaussianBlur(out, (0, 0), 1.5))
    return out


def bled(solid, x0, y0, x1, y1, grow=6):
    """Picture crop in which every pixel outside `solid` takes the colour of the nearest solid pixel,
    so that the clipping path alone makes the edge."""
    s = solid[y0:y1, x0:x1]
    _, (jy, jx) = ndi.distance_transform_edt(~s, return_indices=True)
    return im[y0:y1, x0:x1][jy, jx]


# PRISM fill
pm = near == KINDS["prism"]
solid = ndi.binary_erosion(pm & (mx > 0.82), iterations=1)
ys, xs = np.where(pm)
px0, py0, px1, py1 = xs.min() - 4, ys.min() - 4, xs.max() + 5, ys.max() + 5
prism_fill = bled(solid, px0, py0, px1, py1)

# badge fill: the pastel ground without the black text
bsolid = binner & (mx > 0.6) & ~ndi.binary_dilation(binner & (mx < 0.6), iterations=3)
badge_plain = pushpull(im[by0:by1, bx0:bx1], bsolid[by0:by1, bx0:bx1])

# plate: take the pieces out
hole = np.zeros((H, W), bool)
for k in (KINDS["prism"], KINDS["tm"], KINDS["tagline"], KINDS["icons"]):
    hole |= ndi.binary_dilation((near == k) & ((mx if k == KINDS["prism"] else wf) > 0.05), iterations=4)
hole |= ndi.binary_dilation(bmask, iterations=4) & (np.hypot(xx + 0.5 - arc[0], yy + 0.5 - arc[1]) < arc[2] + 0.5)
plate = pushpull(im, ~hole)
# stray lines along the edge of the picture (screen-capture border)
edge_rows = [y for y in list(range(0, 6)) + list(range(H - 6, H)) if im[y].mean() > 0.02]
edge_cols = [x for x in list(range(0, 6)) + list(range(W - 6, W)) if im[:, x].mean() > 0.02]
plate[edge_rows] = 0; plate[:, edge_cols] = 0
print("plate: %.1f %% of the picture refilled; border lines cleared: rows %s cols %s" % (hole.mean() * 100, edge_rows, edge_cols))


def to_img(arr):
    return Image.fromarray((np.clip(arr, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB")


if a.debug:
    os.makedirs(a.debug, exist_ok=True)
    to_img(plate).save(os.path.join(a.debug, "plate.png"))
    to_img(prism_fill).save(os.path.join(a.debug, "prism_fill.png"))
    to_img(badge_plain).save(os.path.join(a.debug, "badge_fill.png"))
    pal = np.array([[0, 0, 0], [255, 80, 80], [80, 255, 80], [80, 160, 255], [255, 255, 80], [255, 80, 255]], np.uint8)
    vis = pal[near]; vis[bmask & (near == 0)] = pal[5]
    Image.fromarray(vis).save(os.path.join(a.debug, "kinds.png"))

# ---- write ---------------------------------------------------------------------------------------
sh = Sheet(a.out, (0, 0, W, H), mm_per_px)
sh.image(to_img(plate), (0, 0, W, H))
sh.image(to_img(prism_fill), (px0, py0, px1, py1), clip=prism)
sh.fill(tm, (1, 1, 1))
sh.fill(tagline, (1, 1, 1))
sh.image(to_img(badge_plain), (bx0, by0, bx1, by1), clip=badge)
sh.fill(btext, (0, 0, 0))
sh.fill(icons, (1, 1, 1))
sh.fill(caption_shapes, (1, 1, 1), evenodd=False)
for x0, y0, x1, y1 in rule_rects:
    sh.fill(polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]), (1, 1, 1))
sh.save()
info = dict(source=os.path.basename(a.src), px_box=[0, 0, W, H], mm_per_px=mm_per_px,
            page_mm=[round(W * mm_per_px, 3), round(H * mm_per_px, 3)], ring_mm=a.ring_mm,
            ring_centre_mm=[round(ring[0] * mm_per_px, 3), round(ring[1] * mm_per_px, 3)],
            ring_out_of_round_mm=[round(float(dev.min()) * mm_per_px, 3), round(float(dev.max()) * mm_per_px, 3)],
            image_ppi=round(25.4 / mm_per_px),
            captions=caption_info,
            nodes=sum(tracelib.node_count(s) for s in (prism, tm, tagline, icons, caption_shapes, badge, btext)))
json.dump(info, open(os.path.splitext(a.out)[0] + ".json", "w"), indent=1)
print(json.dumps(info, ensure_ascii=False))
