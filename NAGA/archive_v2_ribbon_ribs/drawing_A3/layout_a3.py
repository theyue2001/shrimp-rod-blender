# -*- coding: utf-8 -*-
"""A3 landscape drawing of the NAGA shrimp-rod handle, scale frame version 2, ribbon ribs (same sheet layout as the earlier
handle drawings):

    left column, same scale and same left edge:  main view (all outline dimensions)
                                                  view turned 90 deg, B marks at both ends, junction positions
                                                  section B-B with its caption below
    right, vertically centred:                    large shaded 3D view
    bottom strip:                                 notes and title block

Model : naga_v2_custom.blend = the v2 generator with the dimensions of build_params.py (cone 40,
        ferrule dia 6, frame dia 16 / 19 / 16, inner tube to the front end; user decisions 2026-12-19)
Input : views.json + perspective.png written by extract_views.py (geometry taken from the model mesh)
Output: NAGA蝦竿握把_v2_A3.pdf (+ _preview.png when PyMuPDF is installed)   run: python layout_a3.py
Every dimension value is computed from views.json.
"""
import json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from drawlib import (Sheet, fmt, NUM, CJK, W_THICK, W_MED, W_THIN, W_FINE, W_HAIR, CHAIN,  # noqa: E402
                     DIM_FS, TXT_GAP, ARROW_L)

D = json.load(open(os.path.join(HERE, "views.json"), encoding="utf-8"))
PERSP = os.path.join(HERE, "perspective.png")
OUT = os.path.join(HERE, "NAGA蝦竿握把_v2_A3.pdf")
PREVIEW = os.path.join(HERE, "NAGA蝦竿握把_v2_A3_preview.png")
DRAW_DATE = "2026-12-19"

S = 1.5                                     # scale of the three views
SCALE_TXT = "1.5:1"
X_ORG = 42.0                                # paper x of u = 0 (front end of the ferrule) for all three views
YF, YT, YS = 236.0, 166.0, 100.0            # axis heights: main view, 90-deg view, section B-B
ISO_BOX = (314.0, 118.0, 407.0)             # shaded 3D view: x0, y0, x1 (height follows the image aspect)
# line weights of the frame lines (see extract_views.py for the classes)
FRAME_W = [("far", W_HAIR), ("edge", W_FINE), ("ridge", W_HAIR), ("contour", W_MED), ("rim", W_MED)]

SG = D["segments_u"]
TOTAL = D["total"]
U_CONE0, U_BAND0, U_GOLD0 = SG["cone"][0], SG["cone_band"][0], SG["front_gold"][0]
U_FR0, U_FR1 = SG["frame"]
U_LA0, U_LA1 = SG["lattice"]
U_CAP0, U_CAP1 = SG["cap"]
LAT = D["lattice"]
PRM = D["params"]
BAR = D["barrel"]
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


def outline_at(view, u, sgn):
    """Height of the drawn frame outline (upper sgn = 1 / lower -1) at u."""
    pl = D["views"][view]["outline"][0 if sgn > 0 else 1]
    for (ua, va), (ub, vb) in zip(pl, pl[1:]):
        if ua <= u <= ub and ub > ua:
            return va + (vb - va) * (u - ua) / (ub - ua)
    raise ValueError(u)


R_FER = PRM["FERRULE_DIAMETER"] / 2.0
assert abs(env(6.0) - R_FER) < 1e-3
R_BAND = env(0.5 * (U_CAP0 + SG["rear_gold"][0]))
R_MID, R_FR_END = BAR["R_mid"], BAR["R_end"]
R_BTN = max(p[1] for p in D["profiles"]["CapButton_Gold"]["pts"])
R_TUBE = max(p[1] for p in D["profiles"]["InnerTube"]["pts"])
U_TUBE0 = min(p[0] for p in D["profiles"]["InnerTube"]["pts"])
U_TUBE1 = max(p[0] for p in D["profiles"]["InnerTube"]["pts"])
assert D["profiles"]["FrontCone_Ferrule"]["closed"] and abs(U_TUBE0) < 1e-3, "the tube must reach the front end through a bore"
R_BORE, R_SEAT = BAR["r_lattice_bore"], BAR["r_seat"]
U_MID = 0.5 * (U_FR0 + U_FR1)
ROW_A, ROW_B = LAT["row_a"], LAT["row_b"]

sh = Sheet(OUT, title="NAGA 蝦竿握把 – A3 工程圖（鱗片鏤空外框 第二版）", subject="Generated from naga_v2_custom.blend")
X = lambda u: X_ORG + S * u

# shaded 3D view first, so every vector line is drawn over its white background
IW = ISO_BOX[2] - ISO_BOX[0]
IH = sh.image(PERSP, ISO_BOX[0], ISO_BOX[1], IW) if os.path.exists(PERSP) else 0.0


def side_view(Y0, view):
    Pp = lambda u, v: (X_ORG + S * u, Y0 + S * v)
    V = D["views"][view]
    sh.polys(V["tube"], Pp, W_THIN)
    for cls, w in FRAME_W:
        sh.polys(V[cls], Pp, w)
    sh.polys(V["outline"], Pp, W_THICK)
    for pl in D["limb"]:
        sh.poly([Pp(u, r) for u, r in pl], W_THICK)
        sh.poly([Pp(u, -r) for u, r in pl], W_THICK)
    for u, r, kind in D["cross"]:
        sh.seg(*Pp(u, -r), *Pp(u, r), W_THIN if kind == "crease" else W_MED if kind == "joint" else W_THICK)
    sh.seg(*Pp(-4, 0), *Pp(TOTAL + 4, 0), W_FINE, CHAIN)
    return Pp


# ================================================================ main view (all outline dimensions)
PF = side_view(YF, "front")
xl, xe = X(0.0), X(TOTAL)
Y_TOT, Y_SEG = 276.0, 266.0
sh.hdim(xl, xe, Y_TOT, feats=[PF(0.0, env(0.0)), PF(TOTAL, env(TOTAL))], txt=fmt(TOTAL))
sh.hdim(xl, X(U_FR0), Y_SEG, feats=[PF(U_FR0, env(U_FR0))], txt=fmt(U_FR0))
sh.hdim(X(U_FR0), X(U_FR1), Y_SEG, feats=[PF(U_FR1, env(U_FR1))], txt=fmt(U_FR1 - U_FR0))
sh.hdim(X(U_FR1), xe, Y_SEG, txt=fmt(TOTAL - U_FR1))
# largest diameter (envelope of the scale junctions): where the outline of the main view comes closest to it,
# nearest to mid length (the main view is symmetric top / bottom)
top = [p for p in D["views"]["front"]["outline"][0] if U_LA0 + 6.0 < p[0] < U_LA1 - 6.0]
hmax = max(p[1] for p in top)
U_D18 = min((p[0] for p in top if p[1] > hmax - 0.005), key=lambda u: abs(u - U_MID))
gap_mid = R_MID - min(outline_at("front", U_D18, 1), -outline_at("front", U_D18, -1))
xd = X(U_D18)
sh.seg(xd, PF(0, -R_MID)[1], xd, PF(0, R_MID)[1] + 10.5)
sh.arrow(xd, PF(0, R_MID)[1], math.pi / 2)
sh.arrow(xd, PF(0, -R_MID)[1], -math.pi / 2)
sh.text(xd - TXT_GAP, PF(0, R_MID)[1] + 5.6, "Ø" + fmt(2 * R_MID), DIM_FS, NUM, "c", 90.0)
# diameter at both ends of the frame: leaders to the two end corners (the bands next to them are larger)
END_TXT = "外框端 Ø" + fmt(2 * R_FR_END)
END_W = sh.width(END_TXT, 3.2, CJK) + 2.0
for u_end, sgn in ((U_FR0, 1.0), (U_FR1, -1.0)):
    fx, fy = PF(u_end, R_FR_END)
    kx, ky = fx + sgn * 6.0, fy + 8.0
    sh.seg(fx, fy, kx, ky)
    sh.arrow(fx, fy, math.atan2(fy - ky, fx - kx))
    sh.seg(kx, ky, kx + sgn * END_W, ky)
    sh.text(kx + sgn * 1.0, ky + TXT_GAP, END_TXT, 3.2, CJK, "l" if sgn > 0 else "r")
# below: chain of all axial lengths
YB = 209.0
bnd = [0.0, U_CONE0, U_BAND0, U_GOLD0, U_FR0, U_LA0, U_LA1, U_FR1, U_CAP0, TOTAL]
sh.chain_dims([X(u) for u in bnd], YB, [PF(u, -env(u))[1] for u in bnd], [fmt(b - a) for a, b in zip(bnd, bnd[1:])])
# diameters: ferrule on the left, button and cap on the right
u_f = 0.35
sh.vdim(X_ORG - 9.0, PF(0, -R_FER)[1], PF(0, R_FER)[1], feats=[PF(u_f, -R_FER), PF(u_f, R_FER)], txt="Ø" + fmt(2 * R_FER))
XD = xe + 9.0
u_b = TOTAL - 0.3
sh.vdim(XD, PF(0, -R_BTN)[1], PF(0, R_BTN)[1], feats=[PF(u_b, -R_BTN), PF(u_b, R_BTN)], txt="Ø" + fmt(2 * R_BTN))
u_c = U_CAP1 - PRM["CAP_END_RADIUS"]
sh.vdim(XD + 6.5, PF(0, -R_BAND)[1], PF(0, R_BAND)[1], feats=[PF(u_c, -R_BAND), PF(u_c, R_BAND)], txt="Ø" + fmt(2 * R_BAND))

# ================================================================ view turned 90 deg (B marks; junction positions)
PT = side_view(YT, "top")
YT_UP, YT_DN = YT + 24.0, YT - 24.0
GAP = 0.8                                                  # mm (model) between the outline and an extension line
(ang_b, vb), (ang_a, va) = LAT["top_row_b"], LAT["top_row_a"]
assert vb > 0 > va, "row B is expected above the axis in the view from +Z"
rb = [U_FR0] + ROW_B
sh.chain_dims([X(u) for u in rb], YT_UP, [PT(rb[0], env(rb[0]))[1]] + [PT(u, R_MID + GAP)[1] for u in rb[1:]],
              [fmt(b - a) for a, b in zip(rb, rb[1:])], shelf_dy=5.5)
sh.text(X(rb[-1]) + 4.0, YT_UP - 1.2, "B 列交點（%s°）" % fmt(ang_b), DIM_FS, CJK, "l")
ra = [U_FR0] + [u for u in ROW_A if u > U_FR0 + 1e-6]
sh.chain_dims([X(u) for u in ra], YT_DN, [PT(ra[0], -env(ra[0]))[1]] + [PT(u, -(R_MID + GAP))[1] for u in ra[1:]],
              [fmt(b - a) for a, b in zip(ra, ra[1:])])
sh.text(X(ra[-1]) + 4.0, YT_DN - 1.2, "A 列交點（%s°）" % fmt(ang_a), DIM_FS, CJK, "l")
sh.cut_mark(xl - 2.5, YT, (-1, 0), (0, 1), "B", (-3.4, -1.2))
sh.cut_mark(xe + 2.5, YT, (1, 0), (0, 1), "B", (3.4, -1.2))

# ================================================================ section B-B
PS = lambda u, z: (X_ORG + S * u, YS + S * z)
sh.polys(D["section"]["beyond"], PS, W_HAIR)
HATCH = {"FrontCone_Ferrule": (45, 2.2), "ButtCap": (135, 2.2), "InnerTube": (45, 1.3), "ConeLip_Gold": (135, 0.8),
         "FrontBand_Gold": (135, 0.9), "RearBand_Gold": (45, 0.9), "CapButton_Gold": (45, 0.9), "frame": (45, 1.0)}
for name in ["FrontCone_Ferrule", "ButtCap", "InnerTube", "ConeLip_Gold", "FrontBand_Gold", "RearBand_Gold", "CapButton_Gold"]:
    pr = D["profiles"][name]
    up = [PS(u, r) for u, r in pr["pts"]]
    lo = [PS(u, -r) for u, r in pr["pts"]]
    for lp in ([up, lo] if pr["closed"] else [up + lo[::-1]]):
        sh.section_fill(lp, *HATCH[name])
for lp in D["section"]["frame"]:
    sh.section_fill([PS(u, z) for u, z in lp["pts"]], *HATCH["frame"])
sh.seg(*PS(-4, 0), *PS(TOTAL + 4, 0), W_FINE, CHAIN)
sh.text(PS(TOTAL / 2, 0)[0], YS - S * R_MID - 12.5, "剖面 B–B", 5.0, CJK, "c")
lx, ly = PS(U_FR0 + 65.9, -0.9)
sh.leader(lx, ly, lx + 14.0, YS - S * R_MID - 8.0, 44.0, "內管 Ø%s（模型為實心棒）" % fmt(2 * R_TUBE))

# ================================================================ notes (bottom strip, left)
collar = U_LA0 - U_FR0
front, rear = U_FR0, TOTAL - U_FR1
notes = [
    "1. 單位 mm。尺寸取自 3D 模型 naga_v2_custom.blend（外框第二版：帶狀肋）；未經實物量測，公差、材質、表面處理未定。",
    "2. 指定尺寸（2026-12-19）：前錐長 %s、前箍 Ø%s、內管延伸至前端、外框長 %s、外框中央 Ø%s、兩端 Ø%s；其餘依參考圖比例估計。" % (
        fmt(U_BAND0 - U_CONE0), fmt(2 * R_FER), fmt(U_FR1 - U_FR0), fmt(2 * R_MID), fmt(2 * R_FR_END)),
    "3. 握把段總長 %s（前箍至尾蓋鈕，不含竿身）＝前段 %s＋外框 %s＋後金環與尾蓋 %s。外框外廓為圓弧桶形 R%d，最大外徑在鱗片交點處。" % (
        fmt(TOTAL), fmt(front), fmt(U_FR1 - U_FR0), fmt(rear), round(BAR["arc_radius"])),
    "4. 外框長 %s＝端環 %s＋鱗片鏤空區 %s＋端環 %s。內孔：鏤空區 Ø%s；兩端配合孔 Ø%s 深 %s。金環、前錐大端、尾蓋 Ø%s。" % (
        fmt(U_FR1 - U_FR0), fmt(collar), fmt(U_LA1 - U_LA0), fmt(U_FR1 - U_LA1), fmt(2 * R_BORE), fmt(2 * R_SEAT),
        fmt(PRM["SEAT_DEPTH"]), fmt(2 * R_BAND)),
    "5. 鱗片：周向 %d 片（每片 %s°）× 軸向 %d 排，排距 %s；側邊與軸線夾 %s°，弧頂中心線 R%s；共 %d 個鏤空孔。" % (
        LAT["around"], fmt(LAT["dtheta_deg"]), LAT["columns"], fmt(LAT["pitch"]), fmt(LAT["flank_angle_deg"]),
        fmt(LAT["tip_radius"]), LAT["openings"]),
    "6. 交點：A 列在 0°、%s°…（主視圖中心線），B 列在 %s°、%s°…；角度自主視方向往上量。肋高（交點處）%s。" % (
        fmt(LAT["dtheta_deg"]), fmt(LAT["dtheta_deg"] / 2), fmt(1.5 * LAT["dtheta_deg"]), fmt(R_MID - R_BORE)),
    "7. 肋斷面：肋頂平面寬 %s；兩側斜面下降 %s（凹側即孔的圓端側，水平寬 %s；凸側 %s），斜面以下為垂直壁到內孔。" % (
        fmt(LAT["land_width"]), fmt(LAT["bevel_depth"]), fmt(LAT["bevel_inner"]), fmt(LAT["bevel_outer"])),
    "8. 端環朝鏤空區的邊為斜面：水平寬 %s、下降 %s。稜線均為銳邊。" % (fmt(LAT["bevel_collar"]), fmt(LAT["bevel_depth"])),
    "9. 內管 Ø%s 自握把前端（u＝%s）貫穿前箍、前錐至 u＝%s，前箍＋前錐有 Ø%s 通孔；尾蓋、內管為實心；前後金環厚 %s。" % (
        fmt(2 * R_TUBE), fmt(U_TUBE0), fmt(U_TUBE1), fmt(2 * R_TUBE), fmt(PRM["GOLD_BAND_THICKNESS"])),
]
sh.notes(notes, pitch=4.6)
sh.title_block("NAGA 蝦竿握把（鱗片鏤空外框 第二版）", SCALE_TXT, DRAW_DATE, "naga_v2_custom.blend")
sh.save(PREVIEW)

print("wrote", OUT, "%.0f kB" % (os.path.getsize(OUT) / 1024.0))
print("check: total %s = %s (sum %.4f)" % (fmt(TOTAL), " + ".join(fmt(b - a) for a, b in zip(bnd, bnd[1:])),
                                           sum(b - a for a, b in zip(bnd, bnd[1:]))))
print("check: diameters ferrule %s, band / cap %s, frame mid %s, frame end %s, button %s, tube %s, bore %s, seat %s" % (
    fmt(2 * R_FER), fmt(2 * R_BAND), fmt(2 * R_MID), fmt(2 * R_FR_END), fmt(2 * R_BTN), fmt(2 * R_TUBE), fmt(2 * R_BORE),
    fmt(2 * R_SEAT)))
print("check: Ø%s drawn at u = %.2f, where the main-view outline is %.3f below R %s" % (
    fmt(2 * R_MID), U_D18, gap_mid, fmt(R_MID)))
print("check: row A", ROW_A, "row B", ROW_B)
print("check: section loops %d (open %d); iso image %.0f x %.0f mm" % (
    len(D["section"]["frame"]), D["section"]["frame_open"], IW, IH))
