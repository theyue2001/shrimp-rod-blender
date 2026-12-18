# -*- coding: utf-8 -*-
"""A3 landscape drawing of the 123 mm shrimp-rod handle, laid out like the user's reference drawing
(reference/image4_factory_drawing_123mm.jpg):

    left column, same scale and same left edge:  main view (all outline dimensions)
                                                  view turned 90 deg, B marks at both ends
                                                  section B-B with its caption below
    right, vertically centred:                    large shaded 3D view
    bottom strip (below what the reference photo shows): notes and title block

Input : views.json + perspective.png written by extract_views.py (geometry taken from the model mesh)
Output: 蝦竿握把_123mm_A3.pdf   (run with the system Python: python layout_a3.py)
Every dimension value is computed from views.json.
"""
import json, math, os
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(HERE, "views.json"), encoding="utf-8"))
PERSP = os.path.join(HERE, "perspective.png")
OUT = os.path.join(HERE, "蝦竿握把_123mm_A3.pdf")

FONTS = r"C:\Windows\Fonts"
pdfmetrics.registerFont(TTFont("JH", os.path.join(FONTS, "msjh.ttc"), subfontIndex=0))
pdfmetrics.registerFont(TTFont("JHB", os.path.join(FONTS, "msjhbd.ttc"), subfontIndex=0))
pdfmetrics.registerFont(TTFont("Arial", os.path.join(FONTS, "arial.ttf")))
NUM, CJK, CJKB = "Arial", "JH", "JHB"

# ---------------------------------------------------------------- sheet constants (mm on paper)
SHEET_W, SHEET_H = 420.0, 297.0
FRAME = (25.0, 10.0, 410.0, 287.0)          # binding margin 25 on the left, 10 elsewhere
S = 1.5                                     # scale of the three views (reference: views fill ~45 % of the sheet width)
SCALE_TXT = "1.5:1"
X_ORG = 52.0                                # paper x of u = 0 (left end of the handle) for all three views
YF, YT, YS = 236.0, 166.0, 100.0            # axis heights: main view, 90-deg view, section B-B
ISO_BOX = (262.0, 112.0, 404.0)             # shaded 3D view: x0, y0, x1 (height follows the image aspect)

W_FRAME, W_THICK, W_HOLE, W_THIN, W_HATCH = 0.7, 0.5, 0.35, 0.25, 0.18
DIM_FS, TXT_GAP, EXT_OVER = 3.5, 0.8, 2.0
ARROW_L, ARROW_HW = 3.0, 0.45
CHAIN = [7.0, 1.2, 0.6, 1.2]


def fmt(v):
    s = "%.1f" % (round(v + 1e-9, 1))
    return s[:-2] if s.endswith(".0") else s


c = canvas.Canvas(OUT, pagesize=(SHEET_W * mm, SHEET_H * mm))
c.setTitle("蝦竿握把 123 mm – A3 工程圖（4／3 交錯花紋）")
c.setSubject("Generated from shrimp_rod_handle123.blend")
c.scale(mm, mm)
c.setLineJoin(1)
c.setStrokeColorRGB(0, 0, 0)
c.setFillColorRGB(0, 0, 0)


# ---------------------------------------------------------------- primitives
def seg(x1, y1, x2, y2, w=W_THIN, dash=None):
    c.setLineWidth(w)
    c.setDash(dash or [], 0)
    c.line(x1, y1, x2, y2)


def poly(pts, w=W_THICK, closed=False, dash=None):
    if len(pts) < 2:
        return
    p = c.beginPath()
    p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    if closed:
        p.close()
    c.setLineWidth(w)
    c.setDash(dash or [], 0)
    c.drawPath(p, stroke=1, fill=0)


def arrow(x, y, ang):
    """Filled arrow head with its tip at (x, y), pointing in direction ang (radians)."""
    bx, by = x - ARROW_L * math.cos(ang), y - ARROW_L * math.sin(ang)
    nx, ny = -math.sin(ang) * ARROW_HW, math.cos(ang) * ARROW_HW
    p = c.beginPath()
    p.moveTo(x, y); p.lineTo(bx + nx, by + ny); p.lineTo(bx - nx, by - ny); p.close()
    c.setDash([], 0)
    c.drawPath(p, stroke=0, fill=1)


def dot(x, y, r=0.45):
    c.circle(x, y, r, stroke=0, fill=1)


def text(x, y, s, size=DIM_FS, font=NUM, anchor="c", rot=0.0):
    c.saveState()
    c.translate(x, y)
    c.rotate(rot)
    c.setFont(font, size)
    w = c.stringWidth(s, font, size)
    c.drawString({"l": 0.0, "c": -w / 2.0, "r": -w}[anchor], 0.0, s)
    c.restoreState()


def hdim(xa, xb, y, feats=(), txt="", tx=None, arrows="in"):
    """Horizontal dimension; feats = feature points (x, y) the vertical extension lines start from.
    arrows: "in" (heads inside the span), "none" (terminators drawn by the caller)."""
    for xf, yf in feats:
        d = 1.0 if y > yf else -1.0
        seg(xf, yf, xf, y + d * EXT_OVER)
    x1, x2 = min(xa, xb), max(xa, xb)
    seg(x1, y, x2, y)
    if arrows == "in":
        arrow(x1, y, math.pi); arrow(x2, y, 0.0)
    if txt:
        text((x1 + x2) / 2.0 if tx is None else tx, y + TXT_GAP, txt)


def vdim(x, ya, yb, feats=(), txt="", ty=None):
    """Vertical dimension; text rotated, on the left of the line."""
    for xf, yf in feats:
        d = 1.0 if x > xf else -1.0
        seg(xf, yf, x + d * EXT_OVER, yf)
    y1, y2 = min(ya, yb), max(ya, yb)
    seg(x, y1, x, y2); arrow(x, y1, -math.pi / 2); arrow(x, y2, math.pi / 2)
    if txt:
        text(x - TXT_GAP, (y1 + y2) / 2.0 if ty is None else ty, txt, DIM_FS, NUM, "c", 90.0)


def hatch(loop, ang_deg, spacing, w=W_HATCH):
    p = c.beginPath()
    p.moveTo(*loop[0])
    for q in loop[1:]:
        p.lineTo(*q)
    p.close()
    c.saveState()
    c.clipPath(p, stroke=0, fill=0)
    xs = [q[0] for q in loop]; ys = [q[1] for q in loop]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    r = math.hypot(max(xs) - min(xs), max(ys) - min(ys)) / 2 + spacing
    a = math.radians(ang_deg)
    dx, dy = math.cos(a), math.sin(a)
    nx, ny = -dy, dx
    k = -r
    c.setLineWidth(w); c.setDash([], 0)
    while k <= r:
        ox, oy = cx + nx * k, cy + ny * k
        c.line(ox - dx * r, oy - dy * r, ox + dx * r, oy + dy * r)
        k += spacing
    c.restoreState()


def cut_mark(x, y, stroke_dir, arrow_dir, letter, letter_off):
    """Thick section stroke from (x, y) along stroke_dir (5 mm); arrow at its outer end along arrow_dir."""
    ex, ey = x + 5.0 * stroke_dir[0], y + 5.0 * stroke_dir[1]
    seg(x, y, ex, ey, 0.9)
    ax_, ay_ = ex + 6.0 * arrow_dir[0], ey + 6.0 * arrow_dir[1]
    seg(ex, ey, ax_, ay_, W_THIN)
    arrow(ax_, ay_, math.atan2(arrow_dir[1], arrow_dir[0]))
    text(ax_ + letter_off[0], ay_ + letter_off[1], letter, 5.0, NUM, "c")


# ---------------------------------------------------------------- geometry helpers from the model data
prof = D["profiles"]
VISIBLE = ["TaperedConnection", "DecorativeTube", "RearShoulder", "RearGoldRing", "EndCap"]
segs = D["segments_u"]
lay = D["layout"]
U_CONE0, U_TUBE0 = segs["cone"][0], segs["tube"][0]
U_TUBE1, U_RING0, U_CAP0, U_END = segs["tube"][1], segs["rear_ring"][0], segs["cap"][0], segs["cap"][1]
TOTAL = U_END - U_CONE0
R_CONE0 = prof["TaperedConnection"][0][1]
R_TUBE_END = prof["DecorativeTube"][0][1]
R_RING = D["knurl"]["r"]
R_CAP = prof["EndCap"][0][1]
R_LINER = prof["GoldLiner"][0][1]
FLO0, FLO1 = D["floral_u"]
rows = {}
for u, th, k, i in D["flowers"]:
    rows.setdefault(k, []).append((u, th))
for k in rows:
    rows[k].sort()
ROW_FRONT = [u for u, th in rows[0]]     # row facing the main view (model angle 0)
ROW4 = [u for u, th in rows[2]]          # 4-flower row seen above the axis in the 90-deg view (120 deg)
ROW3 = [u for u, th in rows[1]]          # 3-flower row seen below the axis in the 90-deg view (60 deg)
assert len(ROW_FRONT) == 4 and len(ROW4) == 4 and len(ROW3) == 3, "expected the 4 / 3 alternating pattern"


def r_tube(u):
    pts = [(p[0], p[1]) for p in prof["DecorativeTube"]]
    for (u0, r0), (u1, r1) in zip(pts, pts[1:]):
        if u0 <= u <= u1:
            return r0 + (r1 - r0) * (u - u0) / (u1 - u0)
    return pts[-1][1]


U_MID = 0.5 * (U_TUBE0 + U_TUBE1)
R_MID = r_tube(U_MID)
half = 0.5 * (U_TUBE1 - U_TUBE0)
sag = R_MID - R_TUBE_END
BARREL_R = (half * half + sag * sag) / (2.0 * sag)
WALL = prof["DecorativeTube"][0][1] - prof["DecorativeTube"][0][2]


def side_view(Y0, holes, knurl_vals):
    P = lambda u, v: (X_ORG + S * u, Y0 + S * v)
    for name in VISIBLE:
        pts = [(p[0], p[1]) for p in prof[name]]
        poly([P(u, r) for u, r in pts], W_THICK)
        poly([P(u, -r) for u, r in pts], W_THICK)
        for u, r in (pts[0], pts[-1]):
            if r > 0.01:
                seg(*P(u, -r), *P(u, r), W_THICK)
    k = D["knurl"]
    for v in knurl_vals:
        seg(*P(k["u0"], v), *P(k["u1"], v), W_HATCH)
    for run in holes:
        poly([P(u, v) for u, v in run], W_HOLE)
    seg(*P(-4, 0), *P(TOTAL + 4, 0), W_HATCH, CHAIN)
    return P


# ================================================================ sheet frame
poly([(0, 0), (SHEET_W, 0), (SHEET_W, SHEET_H), (0, SHEET_H)], W_HATCH, closed=True)
x0, y0, x1, y1 = FRAME
poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], W_FRAME, closed=True)

# shaded 3D view first, so every vector line is drawn over its white background
iw, ih = Image.open(PERSP).size
ix0, iy0, ix1 = ISO_BOX
IW = ix1 - ix0
IH = IW * ih / iw
c.drawImage(PERSP, ix0, iy0, IW, IH)

# ================================================================ main view (all outline dimensions, as in the reference)
PF = side_view(YF, D["front_holes"], D["knurl"]["front"])
xl, xt0, xt1, xr0, xc0, xe = (PF(u, 0)[0] for u in (U_CONE0, U_TUBE0, U_TUBE1, U_RING0, U_CAP0, U_END))
# above: overall length, then cone / tube / rear end
Y_TOT, Y_SEG = 276.0, 266.0
hdim(xl, xe, Y_TOT, feats=[PF(U_CONE0, R_CONE0), PF(U_END, 0.0)], txt=fmt(TOTAL))
hdim(xl, xt0, Y_SEG, feats=[PF(U_TUBE0, R_TUBE_END)], txt=fmt(U_TUBE0 - U_CONE0))
hdim(xt0, xt1, Y_SEG, feats=[PF(U_TUBE1, R_TUBE_END)], txt=fmt(U_TUBE1 - U_TUBE0))
hdim(xt1, xe, Y_SEG, txt=fmt(U_END - U_TUBE1))
# largest diameter, drawn through the view like the reference: in the clear lane between two flowers
fr = D["front_holes"]
u_a = max(p[0] for run in fr for p in run if p[0] < 0.5 * (ROW_FRONT[1] + ROW3[1]) and abs(p[1]) < 4.0)
u_b = min(p[0] for run in fr for p in run if p[0] > u_a + 0.3 and abs(p[0] - ROW3[1]) < 5.2)
u_d = 0.5 * (u_a + u_b)
assert u_b - u_a > 0.8, "no clear lane for the diameter dimension"
r_d = r_tube(u_d)
xd = PF(u_d, 0)[0]
seg(xd, PF(0, -r_d)[1], xd, PF(0, r_d)[1] + 10.5)
arrow(xd, PF(0, r_d)[1], math.pi / 2); arrow(xd, PF(0, -r_d)[1], -math.pi / 2)
text(xd - TXT_GAP, PF(0, r_d)[1] + 5.6, "Ø" + fmt(2 * r_d), DIM_FS, NUM, "c", 90.0)
# below: floral region inside the tube, then the rear parts
left_tip = min((p for run in fr for p in run), key=lambda p: p[0])
right_tip = max((p for run in fr for p in run), key=lambda p: p[0])
YB = 209.0
xf0, xf1 = PF(FLO0, 0)[0], PF(FLO1, 0)[0]
hdim(xt0, xf0, YB, feats=[PF(U_TUBE0, -R_TUBE_END), PF(FLO0, -abs(left_tip[1]))], txt=fmt(FLO0 - U_TUBE0))
hdim(xf0, xf1, YB, feats=[PF(FLO1, -abs(right_tip[1]))], txt=fmt(FLO1 - FLO0))
hdim(xf1, xt1, YB, feats=[PF(U_TUBE1, -R_TUBE_END)], txt=fmt(U_TUBE1 - FLO1))
# rear chain 3.9 / 1.3 / 1.9: spans too short for inside arrows -> dots on the shared extension lines
for xq, rq in ((xr0, R_RING), (xc0, R_RING)):
    seg(xq, PF(0, -rq)[1], xq, YB - EXT_OVER)
seg(xe, PF(U_END, 0)[1], xe, YB - EXT_OVER)
seg(xt1, YB, xe + ARROW_L + 3.0, YB)
dot(xr0, YB); dot(xc0, YB)
arrow(xe, YB, math.pi)
text((xt1 + xr0) / 2, YB + TXT_GAP, fmt(U_RING0 - U_TUBE1))
YL = YB - 5.5
m1, m2 = (xr0 + xc0) / 2, (xc0 + xe) / 2
seg(m1, YB, m1 - 3.0, YL); seg(m1 - 3.0, YL, m1 - 11.0, YL)
text(m1 - 7.0, YL + TXT_GAP, fmt(U_CAP0 - U_RING0))
seg(m2, YB, m2 + 3.0, YL); seg(m2 + 3.0, YL, m2 + 11.0, YL)
text(m2 + 7.0, YL + TXT_GAP, fmt(U_END - U_CAP0))
# diameters: cone start on the left, rear parts on the right
vdim(X_ORG - 9.0, PF(0, -R_CONE0)[1], PF(0, R_CONE0)[1], feats=[PF(0, -R_CONE0), PF(0, R_CONE0)],
     txt="Ø" + fmt(2 * R_CONE0))
XD = xe + 7.5
vdim(XD, PF(0, -R_CAP)[1], PF(0, R_CAP)[1], feats=[PF(U_CAP0, -R_CAP), PF(U_CAP0, R_CAP)], txt="Ø" + fmt(2 * R_CAP))
vdim(XD + 6.5, PF(0, -R_RING)[1], PF(0, R_RING)[1], feats=[PF(U_CAP0, -R_RING), PF(U_CAP0, R_RING)],
     txt="Ø" + fmt(2 * R_RING))
vdim(XD + 13.0, PF(0, -R_TUBE_END)[1], PF(0, R_TUBE_END)[1],
     feats=[PF(U_TUBE1, -R_TUBE_END), PF(U_TUBE1, R_TUBE_END)], txt="Ø" + fmt(2 * R_TUBE_END))

# ================================================================ view turned 90 deg (B marks; flower positions)
PT = side_view(YT, D["top_holes"], D["knurl"]["top"])
th = D["top_holes"]


def flower_edge(uc, sign):
    """Outermost offset of one flower's outline in this view (sign +1 above / -1 below the axis)."""
    vals = [p[1] for run in th for p in run if abs(p[0] - uc) < 5.2 and sign * p[1] > 0.5]
    return max(vals) if sign > 0 else min(vals)


YT_UP, YT_DN = YT + 24.0, YT - 24.0
hdim(xt0, PT(ROW4[0], 0)[0], YT_UP,
     feats=[PT(U_TUBE0, R_TUBE_END), (PT(ROW4[0], 0)[0], PT(0, flower_edge(ROW4[0], 1))[1] + 1.0)],
     txt=fmt(ROW4[0] - U_TUBE0))
for a, b in zip(ROW4, ROW4[1:]):
    hdim(PT(a, 0)[0], PT(b, 0)[0], YT_UP, feats=[(PT(b, 0)[0], PT(0, flower_edge(b, 1))[1] + 1.0)], txt=fmt(b - a))
text(PT(ROW4[-1], 0)[0] + 4.0, YT_UP - 1.2, "4 朵列", DIM_FS, CJK, "l")
hdim(xt0, PT(ROW3[0], 0)[0], YT_DN,
     feats=[PT(U_TUBE0, -R_TUBE_END), (PT(ROW3[0], 0)[0], PT(0, flower_edge(ROW3[0], -1))[1] - 1.0)],
     txt=fmt(ROW3[0] - U_TUBE0))
for a, b in zip(ROW3, ROW3[1:]):
    hdim(PT(a, 0)[0], PT(b, 0)[0], YT_DN, feats=[(PT(b, 0)[0], PT(0, flower_edge(b, -1))[1] - 1.0)], txt=fmt(b - a))
text(PT(ROW3[-1], 0)[0] + 4.0, YT_DN - 1.2, "3 朵列", DIM_FS, CJK, "l")
# cutting plane B-B through the axis, viewing direction up on this view (as in the reference)
cut_mark(xl - 2.5, YT, (-1, 0), (0, 1), "B", (-3.4, -1.2))
cut_mark(xe + 2.5, YT, (1, 0), (0, 1), "B", (3.4, -1.2))

# ================================================================ section B-B
PS = lambda u, z: (X_ORG + S * u, YS + S * z)
HATCH = {"TaperedConnection": (45, 2.2), "DecorativeTube": (135, 1.1), "GoldLiner": (45, 3.2),
         "RearShoulder": (135, 1.8), "RearGoldRing": (45, 1.0), "EndCap": (135, 1.4)}
for name in ["GoldLiner", "TaperedConnection", "DecorativeTube", "RearShoulder", "RearGoldRing", "EndCap"]:
    for lp in D["section"][name]["loops"]:
        pts = [PS(u, z) for u, z in lp["pts"]]
        hatch(pts, *HATCH[name])
        poly(pts, W_THICK, closed=lp["closed"])
seg(*PS(-4, 0), *PS(TOTAL + 4, 0), W_HATCH, CHAIN)
text(PS(TOTAL / 2, 0)[0], YS - S * R_MID - 12.5, "剖面 B–B", 5.0, CJK, "c")
# wall thickness on a solid stretch of the upper wall (between two petal gaps)
uw = 0.5 * (ROW3[0] + ROW4[1])
ro = r_tube(uw); ri = ro - WALL
xw = PS(uw, 0)[0]
seg(xw, PS(0, ri)[1] - ARROW_L - 2.0, xw, PS(0, ro)[1] + ARROW_L + 6.5)
arrow(xw, PS(0, ri)[1], math.pi / 2); arrow(xw, PS(0, ro)[1], -math.pi / 2)
text(xw - TXT_GAP, PS(0, ro)[1] + 4.0, fmt(WALL), DIM_FS, NUM, "l", 90.0)
# liner call-out
lx, ly = PS(100.0, -2.5)
ky = YS - S * R_MID - 8.0
seg(lx, ly, lx + 12.0, ky); seg(lx + 12.0, ky, lx + 50.0, ky)
dot(lx, ly)
text(lx + 13.0, ky + TXT_GAP, "金色內襯 Ø%s（模型為實心）" % fmt(2 * R_LINER), 3.2, CJK, "l")

# ================================================================ notes (bottom strip, left)
n_flowers = len(D["flowers"])
nrows = int(lay["rows"])
det = D["detail"]["loops"]
f_len = max(p[0] for lp in det for p in lp) - min(p[0] for lp in det for p in lp)
f_wid = max(p[1] for lp in det for p in lp) - min(p[1] for lp in det for p in lp)
notes = [
    "1. 單位 mm。公差、材質、表面處理未定。",
    "2. 握把段總長 %s（不含前端細竿），依 3D 模型 shrimp_rod_handle123.blend 繪製。" % fmt(TOTAL),
    "3. 花紋 %d 列 × %d°，%d 朵列與 %d 朵列交錯，共 %d 朵、%d 個花瓣貫穿孔；" % (
        nrows, 360 // nrows, lay["per_row"], lay["per_row_alt"], n_flowers, n_flowers * int(D["params"]["PETAL_COUNT"])),
    "    花紋區 %s 置中於 %s 管段，軸向節距 %s。" % (fmt(FLO1 - FLO0), fmt(U_TUBE1 - U_TUBE0), fmt(lay["pitch"])),
    "4. 花形 %d 瓣：外形 %s（軸向）× %s（周向），花瓣長 %s、寬 %s。" % (
        D["params"]["PETAL_COUNT"], fmt(f_len), fmt(f_wid), fmt(D["params"]["PETAL_LENGTH"]),
        fmt(D["params"]["PETAL_WIDTH"])),
    "5. 管段外廓為圓弧桶形 R%d：中央 Ø%s、兩端 Ø%s；壁厚 %s 等厚。" % (
        round(BARREL_R), fmt(2 * R_MID), fmt(2 * R_TUBE_END), fmt(WALL)),
    "6. 尾端滾花環：直紋 %d 齒，齒深 %s。" % (D["params"]["REAR_KNURL_COUNT"], fmt(D["params"]["REAR_KNURL_DEPTH"])),
    "7. 剖面依模型：錐段、尾肩、滾花環、尾蓋、金色內襯均為實心。",
]
text(30.0, 57.5, "說明", 4.0, CJKB, "l")
for i, s in enumerate(notes):
    text(30.0, 51.5 - i * 5.0, s, 3.0, CJK, "l")

# ================================================================ title block (180 x 40, bottom right)
TX0, TY0, TX1, TY1 = 230.0, 10.0, 410.0, 50.0
poly([(TX0, TY0), (TX1, TY0), (TX1, TY1), (TX0, TY1)], W_FRAME, closed=True)
for y in (20.0, 30.0, 40.0):
    seg(TX0, y, TX1, y, W_THIN)
for x, ya, yb in ((248.0, TY0, TY1), (290.0, TY0, 40.0), (308.0, TY0, 40.0), (338.0, TY0, TY1), (356.0, TY0, TY1)):
    seg(x, ya, x, yb, W_THIN)
cells = [
    (239.0, 45.0, "名稱", CJK, 3.2), (293.0, 45.0, "蝦竿握把（4／3 交錯花紋）", CJKB, 3.8),
    (239.0, 35.0, "比例", CJK, 3.2), (269.0, 35.0, SCALE_TXT, NUM, 3.5),
    (299.0, 35.0, "單位", CJK, 3.2), (323.0, 35.0, "mm", NUM, 3.5),
    (239.0, 25.0, "材料", CJK, 3.2), (299.0, 25.0, "數量", CJK, 3.2),
    (239.0, 15.0, "繪圖", CJK, 3.2), (299.0, 15.0, "審核", CJK, 3.2),
    (347.0, 45.0, "圖號", CJK, 3.2),
    (347.0, 35.0, "日期", CJK, 3.2), (383.0, 35.0, "2026-12-07", NUM, 3.2),
    (347.0, 25.0, "投影", CJK, 3.2), (372.0, 25.0, "第一角法", CJK, 3.0),
    (347.0, 15.0, "模型", CJK, 3.2), (383.0, 15.0, "shrimp_rod_handle123.blend", NUM, 2.4),
]
for x, y, s, f, fs in cells:
    text(x, y - fs * 0.35, s, fs, f, "c")
# first-angle projection symbol: truncated cone (narrow end left), concentric circles on the right
sx, sy = 386.0, 25.0
poly([(sx, sy - 1.6), (sx + 7.0, sy - 3.0), (sx + 7.0, sy + 3.0), (sx, sy + 1.6)], W_THIN, closed=True)
c.setLineWidth(W_THIN); c.setDash([], 0)
c.circle(sx + 15.0, sy, 3.0, stroke=1, fill=0)
c.circle(sx + 15.0, sy, 1.6, stroke=1, fill=0)
seg(sx - 1.5, sy, sx + 19.5, sy, W_HATCH, [2.0, 0.6, 0.4, 0.6])

c.showPage()
c.save()
print("wrote", OUT)
print("check: total %.3f, cone %.3f, tube %.3f, rear %.3f, floral %.3f..%.3f, pitch %.4f, barrel R %.1f, wall %.3f"
      % (TOTAL, U_TUBE0 - U_CONE0, U_TUBE1 - U_TUBE0, U_END - U_TUBE1, FLO0, FLO1, lay["pitch"], BARREL_R, WALL))
print("check: through-diameter at u=%.2f (lane %.2f..%.2f) D%.3f; cone D%.3f, tube end D%.3f, ring D%.3f, cap D%.3f"
      % (u_d, u_a, u_b, 2 * r_d, 2 * R_CONE0, 2 * R_TUBE_END, 2 * R_RING, 2 * R_CAP))
print("check: iso image %.0f x %.0f mm at (%.0f, %.0f)" % (IW, IH, ix0, iy0))
