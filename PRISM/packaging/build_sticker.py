"""PRISM spec sticker (No. #1.0 / DIA. / TEST): PNG artwork -> vector .ai (PDF-compatible).

usage: build_sticker.py SOURCE.png OUT.ai [--width-mm 40] [--margin-mm 3]

Everything is redrawn as vector except the soft gloss highlight inside the black panel:
  rim      rounded rectangle fitted to the alpha edge, grey-to-white steps measured from the picture
  panel    black rounded rectangle fitted to the black area
  gloss    the highlight of the picture as a white image with a soft mask, clipped by a vector path
  text     outlines traced from the picture (potrace on a 6x enlargement); one compound path per glyph
  #1.0     one linear gradient over the four glyphs, stops sampled from the picture
  rules    two rectangles
"""
import argparse, json, os
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
import geom, tracelib
from pdfdraw import Sheet, rrect, inset, polygon

ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("out")
ap.add_argument("--width-mm", type=float, default=40.0, help="printed width of the sticker (outer edge)")
ap.add_argument("--margin-mm", type=float, default=3.0)
ap.add_argument("--scale", type=int, default=6, help="enlargement used for tracing")
ap.add_argument("--opttol", type=float, default=1.0, help="potrace curve-joining tolerance; larger = fewer nodes")
ap.add_argument("--blur", type=float, default=0.5, help="smoothing before tracing, in source pixels")
a = ap.parse_args()

im = np.array(Image.open(a.src).convert("RGBA")).astype(np.float32) / 255
rgb, al = im[..., :3], im[..., 3]
H, W = al.shape
lum, mx, mn = rgb.mean(2), rgb.max(2), rgb.min(2)
sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
yy, xx = np.mgrid[0:H, 0:W]
centres = np.stack([xx.ravel() + 0.5, yy.ravel() + 0.5], 1)

# ---- frame: outer edge and black panel ---------------------------------------------------
ys, xs = np.where(al > 0.5)
g0 = [xs.min(), ys.min(), xs.max() + 1, ys.max() + 1, 0.3 * (ys.max() - ys.min()), 0.3 * (ys.max() - ys.min())]
outer, d = geom.fit_rrect4(geom.boundary_points(al), g0)
print("outer  x0 y0 x1 y1 rt rb =", np.round(outer, 2), " rms %.2f max %.2f px" % (np.sqrt((d ** 2).mean()), np.abs(d).max()))

dark = (al > 0.5) & (lum < 0.5)
lab, n = ndi.label(dark)
panel_mask = ndi.binary_fill_holes(lab == 1 + np.argmax(ndi.sum(dark, lab, range(1, n + 1))))
edge = ndi.binary_dilation(panel_mask, iterations=3) & ~ndi.binary_erosion(panel_mask, iterations=3)
f = np.where(edge, 1 - lum, panel_mask.astype(np.float32)); f[al < 0.5] = 0
panel, d = geom.fit_rrect4(geom.boundary_points(f), [outer[0] + 15, outer[1] + 15, outer[2] - 15, outer[3] - 15, outer[4] - 15, outer[5] - 15])
print("panel  x0 y0 x1 y1 rt rb =", np.round(panel, 2), " rms %.2f max %.2f px" % (np.sqrt((d ** 2).mean()), np.abs(d).max()))
sd_outer = geom.rrect4_sdf(centres, *outer).reshape(H, W)      # < 0 inside
sd_panel = geom.rrect4_sdf(centres, *panel).reshape(H, W)

# rim shading: mean brightness by distance from the outer edge, one step per pixel
rim = []
for k in range(0, 10):
    m = (sd_outer < -k) & (sd_outer >= -k - 1) & (sd_panel > 2) & (al > 0.98)
    rim.append(float(lum[m].mean()))
white_at = next(k for k, v in enumerate(rim) if v > 0.965)
rim = [round(v, 3) for v in rim[:white_at]]
print("rim greys by px from the edge:", rim, "-> white from", white_at, "px")

# ---- what lies on the panel: glyphs, rules, gloss ------------------------------------------
bright = (mx > 0.5) & (sd_panel < -4)
lab, n = ndi.label(bright)
kind = np.zeros(n + 1, np.uint8)                      # 1 white glyph, 2 gradient glyph, 3 rule, 4 gloss
rules = []
for i, sl in enumerate(ndi.find_objects(lab), 1):
    m = lab[sl] == i
    h, w = m.shape
    if sd_panel[sl][m].max() > -40 and (mx[sl][m] > 0.9).mean() < 0.5:
        kind[i] = 4                                   # near the edge and soft; a glyph near the edge is solid white
    elif (w < 25 and h > 150) or (h < 20 and w > 400):
        kind[i] = 3; rules.append(sl)
    elif sat[sl][m].mean() > 0.3:
        kind[i] = 2
    else:
        kind[i] = 1
print("components: white %d, gradient %d, rules %d, gloss %d" % tuple((kind == k).sum() for k in (1, 2, 3, 4)))
# every pixel takes the kind of the nearest component (so soft edges go with their glyph)
dist, (iy, ix) = ndi.distance_transform_edt(lab == 0, return_indices=True)
near = kind[lab[iy, ix]]
near[dist > 8] = 0


def field(k):
    return np.where(near == k, mx, 0)


def crop_trace(k, **kw):
    m = near == k
    ys, xs = np.where(m)
    y0, y1, x0, x1 = ys.min() - 2, ys.max() + 3, xs.min() - 2, xs.max() + 3
    return tracelib.trace(field(k)[y0:y1, x0:x1], scale=a.scale, origin=(x0, y0), opttol=a.opttol, blur=a.blur, **kw)


white = crop_trace(1)
grad = crop_trace(2)
print("traced: white %d shapes / %d nodes, gradient %d shapes / %d nodes" % (len(white), tracelib.node_count(white), len(grad), tracelib.node_count(grad)))

# rules -> rectangles (edge = half brightness, averaged along the rule)
rule_rects = []
for sl in rules:
    y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
    sub = mx[y0 - 3:y1 + 3, x0 - 3:x1 + 3]
    px = sub[3:-3].mean(0); py = sub[:, 3:-3].mean(1)

    def ends(p, o):
        i = np.where(p > 0.5)[0]
        s = i[0] - (p[i[0]] - 0.5) / (p[i[0]] - p[i[0] - 1])
        e = i[-1] + 1 + (p[i[-1]] - 0.5) / (p[i[-1]] - p[i[-1] + 1])
        return o + s, o + e
    rx0, rx1 = ends(px, x0 - 3); ry0, ry1 = ends(py, y0 - 3)
    rule_rects.append((rx0, ry0, rx1, ry1))
    print("rule  x %.2f..%.2f  y %.2f..%.2f  (%.2f x %.2f px)" % (rx0, rx1, ry0, ry1, rx1 - rx0, ry1 - ry0))

# ---- gradient of the '#1.0' glyphs ---------------------------------------------------------
m = (near == 2) & (mx > 0.97) & (ndi.binary_erosion(near == 2, iterations=4))
gx, gy, gc = xx[m] + 0.5, yy[m] + 0.5, rgb[m]
best = None
for ang in np.arange(-30, 31, 1.0):                   # direction of the gradient, degrees from horizontal
    t = gx * np.cos(np.radians(ang)) + gy * np.sin(np.radians(ang))
    bins = np.linspace(t.min(), t.max(), 41)
    idx = np.clip(np.digitize(t, bins) - 1, 0, 39)
    res = 0.0
    for b in range(40):
        s = gc[idx == b]
        if len(s) > 5: res += ((s - s.mean(0)) ** 2).sum()
    if best is None or res < best[0]: best = (res, ang)
ang = best[1]
ca, sa = np.cos(np.radians(ang)), np.sin(np.radians(ang))
t = gx * ca + gy * sa
t0, t1 = t.min(), t.max()
u = (t - t0) / (t1 - t0)
NS = 9
stops = np.linspace(0, 1, NS)
cols = []
for s in stops:
    w = np.exp(-0.5 * ((u - s) / 0.03) ** 2)
    cols.append((gc * w[:, None]).sum(0) / w.sum())
cols = np.clip(np.array(cols), 0, 1)
# a stop is dropped when the two around it already give its colour within 2 %
keep = list(range(NS))
changed = True
while changed and len(keep) > 2:
    changed = False
    for j in range(1, len(keep) - 1):
        i0, i1, i2 = keep[j - 1], keep[j], keep[j + 1]
        mid = cols[i0] + (cols[i2] - cols[i0]) * (stops[i1] - stops[i0]) / (stops[i2] - stops[i0])
        if np.abs(mid - cols[i1]).max() < 0.02:
            keep.pop(j); changed = True; break
stops, cols = stops[keep], cols[keep]
cxm, cym = gx.mean(), gy.mean()
gp0 = (cxm + (t0 - (cxm * ca + cym * sa)) * ca, cym + (t0 - (cxm * ca + cym * sa)) * sa)
gp1 = (cxm + (t1 - (cxm * ca + cym * sa)) * ca, cym + (t1 - (cxm * ca + cym * sa)) * sa)
print("gradient: %.0f deg, %d stops:" % (ang, len(stops)), [(round(float(s), 3), tuple(int(round(v * 255)) for v in c)) for s, c in zip(stops, cols)])

# ---- gloss: the highlight as white with a soft mask ------------------------------------------
GLOSS_INSET = 16.1
gl = np.where((near == 0) | (near == 4), mx, 0)
gl[sd_panel > -GLOSS_INSET + 1.5] = 0
gl = np.clip((gl - 2 / 255) / (1 - 2 / 255), 0, 1)
gx0, gy0, gx1, gy1 = int(panel[0]), int(panel[1]), int(np.ceil(panel[2])), int(np.ceil(panel[3]))
alpha = gl[gy0:gy1, gx0:gx1]
tint = np.where(alpha[..., None] > 0.05, rgb[gy0:gy1, gx0:gx1] / np.maximum(mx[gy0:gy1, gx0:gx1, None], 1e-3), 1.0)
print("gloss: tint min", np.round(tint[alpha > 0.2].min(0), 3), " max alpha %.2f" % alpha.max())
gloss = Image.fromarray(np.dstack([np.full(alpha.shape + (3,), 255, np.uint8), (alpha * 255 + 0.5).astype(np.uint8)]), "RGBA")

# ---- write -----------------------------------------------------------------------------------
mm_per_px = a.width_mm / (outer[2] - outer[0])
mpx = a.margin_mm / mm_per_px
box = (outer[0] - mpx, outer[1] - mpx, outer[2] + mpx, outer[3] + mpx)
sh = Sheet(a.out, box, mm_per_px)
for k, v in enumerate(rim):
    sh.fill(inset(outer, k), (v, v, v))
sh.fill(inset(outer, len(rim)), (1, 1, 1))
sh.fill(rrect(*panel), (0, 0, 0))
sh.image(gloss, (gx0, gy0, gx1, gy1), clip=inset(panel, GLOSS_INSET))
sh.fill(white, (1, 1, 1))
sh.gradient(grad, gp0, gp1, [tuple(c) for c in cols], [float(s) for s in stops])
for x0, y0, x1, y1 in rule_rects:
    sh.fill(polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]), (1, 1, 1))
sh.save()
info = dict(source=os.path.basename(a.src), px_box=[float(v) for v in box], mm_per_px=mm_per_px,
            page_mm=[round(sh.w / 72 * 25.4, 3), round(sh.h / 72 * 25.4, 3)],
            sticker_mm=[round((outer[2] - outer[0]) * mm_per_px, 3), round((outer[3] - outer[1]) * mm_per_px, 3)],
            corner_radius_mm=[round(outer[4] * mm_per_px, 3), round(outer[5] * mm_per_px, 3)],
            nodes=tracelib.node_count(white) + tracelib.node_count(grad))
json.dump(info, open(os.path.splitext(a.out)[0] + ".json", "w"), indent=1)
print(json.dumps(info, ensure_ascii=False))
