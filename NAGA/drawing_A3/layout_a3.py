# -*- coding: utf-8 -*-
"""A3 landscape drawing of the NAGA shrimp-rod handle (scale lattice frame), same sheet layout as the earlier
floral handle drawing (../../drawing_A3):

    left column, same scale and same left edge:  main view (all outline dimensions)
                                                  view turned 90 deg, B marks at both ends, junction positions
                                                  section B-B with its caption below
    right, vertically centred:                    large shaded 3D view
    bottom strip:                                 notes and title block

Input : views.json + perspective.png written by extract_views.py (geometry taken from the model mesh)
Output: NAGA蝦竿握把_A3.pdf (+ _preview.png when PyMuPDF is installed)   run: python layout_a3.py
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
OUT = os.path.join(HERE, "NAGA蝦竿握把_A3.pdf")
PREVIEW = os.path.join(HERE, "NAGA蝦竿握把_A3_preview.png")
DRAW_DATE = "2026-12-17"

FONTS = r"C:\Windows\Fonts"
pdfmetrics.registerFont(TTFont("JH", os.path.join(FONTS, "msjh.ttc"), subfontIndex=0))
pdfmetrics.registerFont(TTFont("JHB", os.path.join(FONTS, "msjhbd.ttc"), subfontIndex=0))
pdfmetrics.registerFont(TTFont("Arial", os.path.join(FONTS, "arial.ttf")))
NUM, CJK, CJKB = "Arial", "JH", "JHB"

# ---------------------------------------------------------------- sheet constants (mm on paper)
SHEET_W, SHEET_H = 420.0, 297.0
FRAME = (25.0, 10.0, 410.0, 287.0)          # binding margin 25 on the left, 10 elsewhere
S = 1.5                                     # scale of the three views
SCALE_TXT = "1.5:1"
X_ORG = 48.0                                # paper x of u = 0 (front end of the ferrule) for all three views
YF, YT, YS = 236.0, 166.0, 100.0            # axis heights: main view, 90-deg view, section B-B
ISO_BOX = (266.0, 112.0, 404.0)             # shaded 3D view: x0, y0, x1 (height follows the image aspect)

W_FRAME, W_THICK, W_HOLE, W_THIN, W_FAR, W_HATCH = 0.7, 0.5, 0.35, 0.25, 0.18, 0.18
DIM_FS, TXT_GAP, EXT_OVER = 3.5, 0.8, 2.0
ARROW_L, ARROW_HW = 3.0, 0.45
CHAIN = [7.0, 1.2, 0.6, 1.2]


def fmt(v):
    return ("%.2f" % (v + 1e-9)).rstrip("0").rstrip(".")


c = canvas.Canvas(OUT, pagesize=(SHEET_W * mm, SHEET_H * mm))
c.setTitle("NAGA 蝦竿握把 – A3 工程圖（鱗片鏤空外框）")
c.setSubject("Generated from naga_shrimp_rod.blend")
c.scale(mm, mm)
c.setLineJoin(1)
c.setLineCap(1)
c.setStrokeColorRGB(0, 0, 0)
c.setFillColorRGB(0, 0, 0)


# ---------------------------------------------------------------- primitives
def seg(x1, y1, x2, y2, w=W_THIN, dash=None):
    c.setLineWidth(w)
    c.setDash(dash or [], 0)
    c.line(x1, y1, x2, y2)


def path_of(pts, closed):
    p = c.beginPath()
    p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    if closed:
        p.close()
    return p


def poly(pts, w=W_THICK, closed=False, dash=None):
    if len(pts) < 2:
        return
    c.setLineWidth(w)
    c.setDash(dash or [], 0)
    c.drawPath(path_of(pts, closed), stroke=1, fill=0)


def white(pts):
    c.setFillColorRGB(1, 1, 1)
    c.drawPath(path_of(pts, True), stroke=0, fill=1)
    c.setFillColorRGB(0, 0, 0)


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
    """Horizontal dimension; feats = feature points (x, y) the vertical extension lines start from."""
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
    c.saveState()
    c.clipPath(path_of(loop, True), stroke=0, fill=0)
    xs = [q[0] for q in loop]; ys = [q[1] for q in loop]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    r = math.hypot(max(xs) - min(xs), max(ys) - min(ys)) / 2 + spacing
    a = math.radians(ang_deg)
    dx, dy = math.cos(a), math.sin(a)
    nx, ny = -dy, dx
    k0 = (cx * nx + cy * ny)                               # phase tied to the sheet, so neighbours line up
    k = -r - (k0 % spacing)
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
SG = D["segments_u"]
TOTAL = D["total"]
U_FER0, U_CONE0, U_BAND0, U_GOLD0 = SG["ferrule"][0], SG["cone"][0], SG["cone_band"][0], SG["front_gold"][0]
U_FR0, U_FR1 = SG["frame"]
U_LA0, U_LA1 = SG["lattice"]
U_CAP0, U_CAP1 = SG["cap"]
LAT = D["lattice"]
PRM = D["params"]
LIMB = D["limb"] + [D["frame_profile"]]


def env(u):
    """Outline radius of the handle at u (largest of the left / right limits)."""
    best = 0.0
    for uu in (u - 0.011, u + 0.011):
        for pl in LIMB:
            for (ua, ra), (ub, rb) in zip(pl, pl[1:]):
                if ua <= uu <= ub and ub > ua:
                    best = max(best, ra + (rb - ra) * (uu - ua) / (ub - ua))
    return best


def frame_r(u):
    pl = D["frame_profile"]
    for (ua, ra), (ub, rb) in zip(pl, pl[1:]):
        if ua <= u <= ub:
            return ra + (rb - ra) * (u - ua) / (ub - ua)
    return pl[-1][1]


R_FER = PRM["FERRULE_DIAMETER"] / 2.0
assert abs(env(6.0) - R_FER) < 1e-3
R_BAND = env(0.5 * (U_CAP0 + SG["rear_gold"][0]))
R_MID = D["barrel"]["R_mid"]
R_FR_END = D["barrel"]["R_end"]
assert abs(frame_r(0.5 * (U_FR0 + U_FR1)) - R_MID) < 1e-3
R_BTN = max(p[1] for p in D["profiles"]["CapButton_Gold"]["pts"])
R_TUBE = max(p[1] for p in D["profiles"]["InnerTube"]["pts"])
WALL = PRM["WALL_THICKNESS"]
U_MID = 0.5 * (U_FR0 + U_FR1)
ROW_A, ROW_B = LAT["row_a"], LAT["row_b"]
assert any(abs(u - U_MID) < 1e-6 for u in ROW_B), "expected a B junction at mid length (material on the limb for the diameter)"


def side_view(Y0, view):
    Pp = lambda u, v: (X_ORG + S * u, Y0 + S * v)
    for run in view["far"]:
        poly([Pp(u, v) for u, v in run], W_FAR)
    for u0, u1, v in view["tube"]:
        seg(*Pp(u0, v), *Pp(u1, v), W_THIN)
    for run in view["near"]:
        poly([Pp(u, v) for u, v in run], W_HOLE)
    for run in view["outline"]:
        poly([Pp(u, v) for u, v in run], W_THICK)
    for pl in D["limb"]:
        poly([Pp(u, r) for u, r in pl], W_THICK)
        poly([Pp(u, -r) for u, r in pl], W_THICK)
    for u, r, kind in D["cross"]:
        seg(*Pp(u, -r), *Pp(u, r), W_THIN if kind == "crease" else W_HOLE if kind == "joint" else W_THICK)
    seg(*Pp(-4, 0), *Pp(TOTAL + 4, 0), W_HATCH, CHAIN)
    return Pp


# ================================================================ sheet frame
poly([(0, 0), (SHEET_W, 0), (SHEET_W, SHEET_H), (0, SHEET_H)], W_HATCH, closed=True)
x0, y0, x1, y1 = FRAME
poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], W_FRAME, closed=True)

# shaded 3D view first, so every vector line is drawn over its white background
ix0, iy0, ix1 = ISO_BOX
IW = ix1 - ix0
IH = 0.0
if os.path.exists(PERSP):
    iw, ih = Image.open(PERSP).size
    IH = IW * ih / iw
    c.drawImage(PERSP, ix0, iy0, IW, IH)

# ================================================================ main view (all outline dimensions)
PF = side_view(YF, D["views"]["front"])
X = lambda u: X_ORG + S * u
xl, xe = X(0.0), X(TOTAL)
# above: overall length, then front fittings / frame / rear fittings
Y_TOT, Y_SEG = 276.0, 266.0
hdim(xl, xe, Y_TOT, feats=[PF(0.0, env(0.0)), PF(TOTAL, env(TOTAL))], txt=fmt(TOTAL))
hdim(xl, X(U_FR0), Y_SEG, feats=[PF(U_FR0, env(U_FR0))], txt=fmt(U_FR0))
hdim(X(U_FR0), X(U_FR1), Y_SEG, feats=[PF(U_FR1, env(U_FR1))], txt=fmt(U_FR1 - U_FR0))
hdim(X(U_FR1), xe, Y_SEG, txt=fmt(TOTAL - U_FR1))
# largest diameter, drawn through the view at mid length (a junction of row B lies on the limb there)
xd = X(U_MID)
seg(xd, PF(0, -R_MID)[1], xd, PF(0, R_MID)[1] + 10.5)
arrow(xd, PF(0, R_MID)[1], math.pi / 2); arrow(xd, PF(0, -R_MID)[1], -math.pi / 2)
text(xd - TXT_GAP, PF(0, R_MID)[1] + 5.6, "Ø" + fmt(2 * R_MID), DIM_FS, NUM, "c", 90.0)
# below: chain of all axial lengths. Narrow spans get dots instead of arrow heads.
YB = 209.0
bnd = [0.0, U_CONE0, U_BAND0, U_GOLD0, U_FR0, U_LA0, U_LA1, U_FR1, U_CAP0, TOTAL]
NARROW = 9.0
spans = [S * (b - a) for a, b in zip(bnd, bnd[1:])]
is_dot = [False] * len(bnd)
for i in range(1, len(bnd) - 1):
    is_dot[i] = spans[i - 1] < NARROW or spans[i] < NARROW
for i, u in enumerate(bnd):
    seg(X(u), PF(u, -env(u))[1], X(u), YB - EXT_OVER)
    if is_dot[i]:
        dot(X(u), YB)
seg(xl, YB, xe, YB)
for i, (a, b) in enumerate(zip(bnd, bnd[1:])):
    if spans[i] >= NARROW:
        if not is_dot[i]:
            arrow(X(a), YB, math.pi)
        if not is_dot[i + 1]:
            arrow(X(b), YB, 0.0)
    label = fmt(b - a)
    if c.stringWidth(label, NUM, DIM_FS) + 1.2 <= spans[i]:
        text(0.5 * (X(a) + X(b)), YB + TXT_GAP, label)
    else:                                                    # leader to a shelf on the lower left
        mx = 0.5 * (X(a) + X(b))
        YL = YB - 5.5
        seg(mx, YB, mx - 3.0, YL); seg(mx - 3.0, YL, mx - 11.0, YL)
        text(mx - 7.0, YL + TXT_GAP, label)
# diameters: ferrule on the left, button and cap on the right
u_f = 0.35
vdim(X_ORG - 9.0, PF(0, -R_FER)[1], PF(0, R_FER)[1], feats=[PF(u_f, -R_FER), PF(u_f, R_FER)], txt="Ø" + fmt(2 * R_FER))
XD = xe + 9.0
u_b = TOTAL - 0.3
vdim(XD, PF(0, -R_BTN)[1], PF(0, R_BTN)[1], feats=[PF(u_b, -R_BTN), PF(u_b, R_BTN)], txt="Ø" + fmt(2 * R_BTN))
u_c = U_CAP1 - PRM["CAP_END_RADIUS"]
vdim(XD + 6.5, PF(0, -R_BAND)[1], PF(0, R_BAND)[1], feats=[PF(u_c, -R_BAND), PF(u_c, R_BAND)], txt="Ø" + fmt(2 * R_BAND))

# ================================================================ view turned 90 deg (B marks; junction positions)
PT = side_view(YT, D["views"]["top"])
YT_UP, YT_DN = YT + 24.0, YT - 24.0
GAP = 0.8                                                  # mm (model) between the outline and an extension line
rb = [U_FR0] + ROW_B
for i, (a, b) in enumerate(zip(rb, rb[1:])):
    feats = [PT(b, R_MID + GAP)] + ([PT(a, env(a))] if i == 0 else [])
    hdim(X(a), X(b), YT_UP, feats=feats, txt=fmt(b - a))
text(X(ROW_B[-1]) + 4.0, YT_UP - 1.2, "B 列交點", DIM_FS, CJK, "l")
ra = [U_FR0] + ROW_A
for i, (a, b) in enumerate(zip(ra, ra[1:])):
    feats = [PT(b, -(frame_r(b) + GAP))] + ([PT(a, -env(a))] if i == 0 else [])
    hdim(X(a), X(b), YT_DN, feats=feats, txt=fmt(b - a))
text(X(ROW_A[-1]) + 4.0, YT_DN - 1.2, "A 列交點", DIM_FS, CJK, "l")
# cutting plane B-B through the axis, viewing direction up on this view
cut_mark(xl - 2.5, YT, (-1, 0), (0, 1), "B", (-3.4, -1.2))
cut_mark(xe + 2.5, YT, (1, 0), (0, 1), "B", (3.4, -1.2))

# ================================================================ section B-B
PS = lambda u, z: (X_ORG + S * u, YS + S * z)
for run in D["section"]["beyond"]:
    poly([PS(u, z) for u, z in run], W_FAR)
HATCH = {"FrontCone_Ferrule": (45, 2.2), "ButtCap": (135, 2.2), "InnerTube": (45, 1.3), "ConeLip_Gold": (135, 0.8),
         "FrontBand_Gold": (135, 0.9), "RearBand_Gold": (45, 0.9), "CapButton_Gold": (45, 0.9), "frame": (45, 1.0)}
for name in ["FrontCone_Ferrule", "ButtCap", "InnerTube", "ConeLip_Gold", "FrontBand_Gold", "RearBand_Gold", "CapButton_Gold"]:
    pr = D["profiles"][name]
    up = [PS(u, r) for u, r in pr["pts"]]
    lo = [PS(u, -r) for u, r in pr["pts"]]
    loops = [up, lo] if pr["closed"] else [up + lo[::-1]]
    for lp in loops:
        white(lp)
        hatch(lp, *HATCH[name])
        poly(lp, W_THICK, closed=True)
for lp in D["section"]["frame"]:
    pts = [PS(u, z) for u, z in lp["pts"]]
    white(pts)
    hatch(pts, *HATCH["frame"])
    poly(pts, W_THICK, closed=lp["closed"])
seg(*PS(-4, 0), *PS(TOTAL + 4, 0), W_HATCH, CHAIN)
text(PS(TOTAL / 2, 0)[0], YS - S * R_MID - 12.5, "剖面 B–B", 5.0, CJK, "c")
# wall thickness on the junction cut at mid length
ro = frame_r(U_MID); ri = ro - WALL
xw = X(U_MID)
seg(xw, PS(0, ri)[1] - ARROW_L - 2.0, xw, PS(0, ro)[1] + ARROW_L + 6.5)
arrow(xw, PS(0, ri)[1], math.pi / 2); arrow(xw, PS(0, ro)[1], -math.pi / 2)
text(xw - TXT_GAP, PS(0, ro)[1] + 4.0, fmt(WALL), DIM_FS, NUM, "l", 90.0)
# inner tube call-out
lx, ly = PS(92.0, -0.9)
ky = YS - S * R_MID - 8.0
seg(lx, ly, lx + 14.0, ky); seg(lx + 14.0, ky, lx + 58.0, ky)
dot(lx, ly)
text(lx + 15.0, ky + TXT_GAP, "內管 Ø%s（模型為實心棒）" % fmt(2 * R_TUBE), 3.2, CJK, "l")

# ================================================================ notes (bottom strip, left)
collar = U_LA0 - U_FR0
notes = [
    "1. 單位 mm。尺寸取自 3D 模型 naga_shrimp_rod.blend；模型依參考圖比例估計，未經實物量測，公差、材質、表面處理未定。",
    "2. 握把段總長 %s（前箍至尾蓋鈕），不含竿身。" % fmt(TOTAL),
    "3. 鏤空外框長 %s＝端環 %s＋鱗片鏤空區 %s＋端環 %s；外廓為圓弧桶形 R%d：中央 Ø%s、兩端 Ø%s，壁厚 %s 等厚。" % (
        fmt(U_FR1 - U_FR0), fmt(collar), fmt(U_LA1 - U_LA0), fmt(U_FR1 - U_LA1), round(D["barrel"]["arc_radius"]),
        fmt(2 * R_MID), fmt(2 * R_FR_END), fmt(WALL)),
    "4. 鱗片格紋：周向 %d 片（每片 %s°）× 軸向 %d 排，排距 %s，肋寬 %s，共 %d 個鏤空孔。" % (
        LAT["around"], fmt(LAT["dtheta_deg"]), LAT["columns"], fmt(LAT["pitch"]), fmt(PRM["STRUT_WIDTH"]), LAT["openings"]),
    "5. 肋的交點每 %s° 一列：A 列在 0°、60°…（主視圖中心線），B 列在 30°、90°…；同列間距 %s，兩列錯開 %s。交點尺寸標在弧頂的肋中心線。" % (
        fmt(LAT["dtheta_deg"] / 2), fmt(2 * LAT["pitch"]), fmt(LAT["pitch"])),
    "6. 肋邊圓角：外側 R%s、內側 R%s。尾蓋端部圓角 R%s。金環凸出外框端面 %s（半徑）。" % (
        fmt(PRM["EDGE_FILLET_OUTER"]), fmt(PRM["EDGE_FILLET_INNER"]), fmt(PRM["CAP_END_RADIUS"]), fmt(R_BAND - R_FR_END)),
    "7. 剖面依模型：前箍＋前錐、尾蓋、內管均為實心；前後金環厚 %s。" % fmt(PRM["GOLD_BAND_THICKNESS"]),
]
text(30.0, 57.5, "說明", 4.0, CJKB, "l")
for i, s in enumerate(notes):
    text(30.0, 51.5 - i * 5.0, s, 2.8, CJK, "l")
    assert 30.0 + c.stringWidth(s, CJK, 2.8) < 228.0, "note %d is too long for the strip" % (i + 1)

# ================================================================ title block (180 x 40, bottom right)
TX0, TY0, TX1, TY1 = 230.0, 10.0, 410.0, 50.0
poly([(TX0, TY0), (TX1, TY0), (TX1, TY1), (TX0, TY1)], W_FRAME, closed=True)
for y in (20.0, 30.0, 40.0):
    seg(TX0, y, TX1, y, W_THIN)
for x, ya, yb in ((248.0, TY0, TY1), (290.0, TY0, 40.0), (308.0, TY0, 40.0), (338.0, TY0, TY1), (356.0, TY0, TY1)):
    seg(x, ya, x, yb, W_THIN)
cells = [
    (239.0, 45.0, "名稱", CJK, 3.2), (293.0, 45.0, "NAGA 蝦竿握把（鱗片鏤空外框）", CJKB, 3.8),
    (239.0, 35.0, "比例", CJK, 3.2), (269.0, 35.0, SCALE_TXT, NUM, 3.5),
    (299.0, 35.0, "單位", CJK, 3.2), (323.0, 35.0, "mm", NUM, 3.5),
    (239.0, 25.0, "材料", CJK, 3.2), (299.0, 25.0, "數量", CJK, 3.2),
    (239.0, 15.0, "繪圖", CJK, 3.2), (299.0, 15.0, "審核", CJK, 3.2),
    (347.0, 45.0, "圖號", CJK, 3.2),
    (347.0, 35.0, "日期", CJK, 3.2), (383.0, 35.0, DRAW_DATE, NUM, 3.2),
    (347.0, 25.0, "投影", CJK, 3.2), (372.0, 25.0, "第一角法", CJK, 3.0),
    (347.0, 15.0, "模型", CJK, 3.2), (383.0, 15.0, "naga_shrimp_rod.blend", NUM, 2.6),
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
print("wrote", OUT, "%.0f kB" % (os.path.getsize(OUT) / 1024.0))
print("check: total %s = %s" % (fmt(TOTAL), " + ".join(fmt(b - a) for a, b in zip(bnd, bnd[1:]))),
      "(sum %.4f)" % sum(b - a for a, b in zip(bnd, bnd[1:])))
print("check: diameters ferrule %s, band / cap %s, frame mid %s, frame end %s, button %s, tube %s; wall %s" % (
    fmt(2 * R_FER), fmt(2 * R_BAND), fmt(2 * R_MID), fmt(2 * R_FR_END), fmt(2 * R_BTN), fmt(2 * R_TUBE), fmt(WALL)))
print("check: row A junctions", ROW_A, "row B junctions", ROW_B)
print("check: section loops %d (open %d); iso image %.0f x %.0f mm" % (
    len(D["section"]["frame"]), D["section"]["frame_open"], IW, IH))
try:
    import pymupdf
    doc = pymupdf.open(OUT)
    doc[0].get_pixmap(dpi=150).save(PREVIEW)
    print("wrote", PREVIEW)
except ImportError:
    print("PyMuPDF not installed: no preview image")
