# -*- coding: utf-8 -*-
"""Flat (unwrapped) print of the blank artwork, layout D, at 1:1 on A4 landscape
(requested 2026-12-24: 「我要平面圖，可以拿去影印的」).

make_pattern_pdf.py draws the side view.  This sheet is the wrap itself: each printed zone of the blank cut along the
back and laid flat, so a print of it at 100 % wraps once round the rod.
  - across the strip: x along the rod in mm (tip of the blank on the left);
  - up the strip: arc length round the rod, front (the camera side, azimuth 0) on the centre line, the +z side up,
    the back on the top and bottom edges, which meet as the seam.  Height = pi x local diameter.
The picture follows render_custom.py --layout exactly, so the wrap looks like the 3D model and the renders:
  - "through" pictures (braid, gold lines): the model projects them through the rod from the side, v = z / r, so the
    point at azimuth phi shows picture row v = sin(phi), on the front and the back alike;
  - "front" pictures (TITAN, NAGA 180): same v, on the front half only (cos(phi) > 0).
The blank is a cone, so each strip is a trapezoid.  Its true development is a flat sector; at this taper (about
0.2 degrees) the two differ by less than 0.05 mm.  Every strip has 1 mm bleed (the picture carried on) and crop marks.
Diameters come from make_pattern_pdf.BLANK_D (read from naga_v2_custom.blend); nothing else is changed.

Run with any Python that has numpy, pillow and reportlab (pymupdf for the preview):
  python make_flat_pdf.py
Output: layout_d/NAGA180竿身圖案_D款_展開圖1比1.pdf and _preview.png next to it.
"""
import os
import shutil
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))     # drawlib.py sits in drawing_A3/
sys.path.insert(0, HERE)
import make_pattern_pdf as mpp                                                     # noqa: E402
from drawlib import Sheet, fmt, CJK, CJKB, NUM, W_THIN, W_FINE                     # noqa: E402

OUT = os.path.join(mpp.LAY_DIR, "NAGA180竿身圖案_D款_展開圖1比1.pdf")
PREVIEW = OUT[:-4] + "_preview.png"
PPM = 48                 # raster pixels per mm, about 1220 dpi
V_ROWS = 2048            # rows of the side-view picture, v = +1 .. -1
BLEED = 1.0              # picture carried on past the trim line, mm
GAP = BLEED + 1.0        # crop marks start this far outside the trim line
MARK = 4.0               # length of a crop mark
diam = mpp.diam


def half(x):
    """Half the circumference at x: the trim line is at +-half(x) from the front centre line."""
    return np.pi * float(diam(x)) / 2.0


# ------------------------------------------------------------------------------------------------ raster
def side_layers(xa, W, side):
    """Layers of one side ("through" on the ground colour, "front" on transparent) in (x, v) space:
    W columns PPM per mm from xa, V_ROWS rows from v = +1 (row 0) to v = -1."""
    base = mpp.GROUND + (255,) if side == "through" else (0, 0, 0, 0)
    rect = Image.new("RGBA", (W, V_ROWS), base)
    xb = xa + W / float(PPM)
    for l in mpp.LAY["layers"]:
        lx0, lx1 = max(l["x0"], xa), min(l["x1"], xb)
        if l["side"] != side or lx1 <= lx0:
            continue
        img = Image.open(os.path.join(mpp.LAY_DIR, l["image"])).convert("RGBA")
        iw, ih = img.size
        c0 = (lx0 - l["x0"]) / (l["x1"] - l["x0"]) * iw
        c1 = (lx1 - l["x0"]) / (l["x1"] - l["x0"]) * iw
        px0, px1 = int(round((lx0 - xa) * PPM)), int(round((lx1 - xa) * PPM))
        py0, py1 = int(round((1.0 - l["v1"]) / 2.0 * V_ROWS)), int(round((1.0 - l["v0"]) / 2.0 * V_ROWS))
        if px1 <= px0 or py1 <= py0:
            continue
        piece = img.resize((px1 - px0, py1 - py0), Image.LANCZOS, box=(c0, 0, c1, ih))
        rect.alpha_composite(piece, (px0, py0))
    return np.asarray(rect)


def unwrap(xa, xb, name):
    """The wrap from xa to xb (bleed included).  Columns PPM per mm from xa; rows = arc length s round the rod,
    front in the middle, +z side up; transparent outside the bleed line.  Saved as PNG in mpp.TMP.
    Returns (path, width mm, height mm, RGBA array)."""
    W = int(round((xb - xa) * PPM))
    thr = side_layers(xa, W, "through")
    fr = side_layers(xa, W, "front")
    H = 2 * int(np.ceil((half(xb) + BLEED) * PPM)) + 2
    s = (H / 2.0 - (np.arange(H) + 0.5)) / PPM
    out = np.zeros((H, W, 4), np.uint8)
    for c0 in range(0, W, 1024):
        cols = np.arange(c0, min(W, c0 + 1024))
        r = diam(xa + (cols + 0.5) / PPM) / 2.0
        phi = s[:, None] / r[None, :]
        row = (1.0 - np.sin(phi)) / 2.0 * V_ROWS - 0.5           # picture row of v = sin(phi)
        r0 = np.clip(np.floor(row), 0, V_ROWS - 2).astype(np.int64)
        t = np.clip(row - r0, 0.0, 1.0)[..., None]
        cc = np.broadcast_to(cols[None, :], r0.shape)
        thr0, thr1 = thr[r0, cc, :3].astype(np.float32), thr[r0 + 1, cc, :3].astype(np.float32)
        back = thr0 * (1.0 - t) + thr1 * t
        f0, f1 = fr[r0, cc].astype(np.float32), fr[r0 + 1, cc].astype(np.float32)
        f0[..., :3] *= f0[..., 3:4] / 255.0                       # premultiplied, so edges do not go dark
        f1[..., :3] *= f1[..., 3:4] / 255.0
        front = (f0 * (1.0 - t) + f1 * t) * (np.cos(phi) > 0.0)[..., None]
        rgb = front[..., :3] + back * (1.0 - front[..., 3:4] / 255.0)
        cover = np.clip((np.pi * r[None, :] + BLEED - np.abs(s[:, None])) * PPM + 0.5, 0.0, 1.0)
        out[:, cols, :3] = np.clip(np.round(rgb), 0, 255).astype(np.uint8)
        out[:, cols, 3] = np.round(255.0 * cover).astype(np.uint8)
    path = os.path.join(mpp.TMP, name + ".png")
    Image.fromarray(out, "RGBA").save(path, compress_level=6)
    return path, W / float(PPM), H / float(PPM), out


# ------------------------------------------------------------------------------------------------ sheet
class Strip:
    """One printed zone x0..x1 of the rod at 1:1: paper X = X0 + (x - x0), paper Y = Yc + s."""

    def __init__(self, sh, x0, x1, X0, Yc, name):
        self.sh, self.x0, self.x1, self.X0, self.Yc = sh, x0, x1, X0, Yc
        path, w, h, self.pix = unwrap(x0 - BLEED, x1 + BLEED, name)
        sh.c.drawImage(path, X0 - BLEED, Yc - h / 2.0, w, h, mask="auto")
        self.crop_marks()
        self.front_marks()

    def X(self, x):
        return self.X0 + (x - self.x0)

    def crop_marks(self):
        sh = self.sh
        for x, out in ((self.x0, -1.0), (self.x1, 1.0)):
            X, hh = self.X(x), half(x)
            for sg in (1.0, -1.0):
                sh.seg(X, self.Yc + sg * (hh + GAP), X, self.Yc + sg * (hh + GAP + MARK), W_FINE)
                sh.seg(X + out * GAP, self.Yc + sg * hh, X + out * (GAP + MARK), self.Yc + sg * hh, W_FINE)

    def front_marks(self):
        """Small filled triangles pointing at the front centre line, outside both ends."""
        c = self.sh.c
        for X, d in ((self.X(self.x0) - GAP, 1.0), (self.X(self.x1) + GAP, -1.0)):
            p = c.beginPath()
            p.moveTo(X, self.Yc)
            p.lineTo(X - d * 1.8, self.Yc + 0.9)
            p.lineTo(X - d * 1.8, self.Yc - 0.9)
            p.close()
            c.drawPath(p, stroke=0, fill=1)

    def length_dim(self, below=8.0):
        sh = self.sh
        xa, xb = self.X(self.x0), self.X(self.x1)
        ya, yb = self.Yc - half(self.x0) - GAP, self.Yc - half(self.x1) - GAP
        sh.hdim(xa, xb, self.Yc - half(self.x1) - below, [(xa, ya), (xb, yb)], fmt(self.x1 - self.x0))

    def title(self, name, sub, dy=4.5):
        x = self.X(self.x0) - BLEED
        y = self.Yc + half(self.x1) + GAP + MARK + dy
        self.sh.text(x, y + 3.6, name, 3.0, CJKB, "l")
        self.sh.text(x, y, sub, 2.6, CJK, "l")


def circ(x):
    return fmt(np.pi * float(diam(x)))


def main():
    sh = Sheet(OUT, title="NAGA 180 竿身圖案 D 款 展開圖 1:1", subject="blank artwork, layout D, unwrapped, 1:1",
               size=(297.0, 210.0), frame=(10.0, 10.0, 287.0, 200.0))
    sh.text(15, 191, "NAGA 180 竿身圖案（D 款）展開圖　1 : 1", 5.5, CJKB, "l")
    sh.text(15, 184.5, "列印時選「實際大小」或縮放 100%，不要選「符合頁面」。"
                       "印好後量下方比例尺，應剛好 100 mm。", 3.0, CJKB, "l")

    # ---- butt section ----------------------------------------------------------------------------------------
    x0, x1 = mpp.X_PRINT0, mpp.DATUM
    B = Strip(sh, x0, x1, 76.0, 148.0, "butt")
    z = mpp.ZONE
    bounds = [x0, z["long"]["x1"], z["short"]["x0"], z["short"]["x1"], z["band"]["x1"], x1]
    names = ["長編織", "品名區", "短編織", "金環", "logo 區"]
    yc = B.Yc + half(x1) + GAP + 6.0
    xs = [B.X(x) for x in bounds]
    sh.chain_dims(xs, yc, [B.Yc + half(x) + GAP for x in bounds],
                  [fmt(b - a) for a, b in zip(bounds, bounds[1:])], narrow=9.0, shelf_dx=9.0, shelf_dy=4.5)
    for nm, a, b in zip(names, bounds, bounds[1:]):
        if nm != "金環":
            sh.text(0.5 * (B.X(a) + B.X(b)), yc + 9.5, nm, 2.6, CJK, "c")
    sh.text(15, yc + 14.0, "尾節（接握把的那一段）", 3.0, CJKB, "l")
    B.length_dim()
    for x, X in ((x0, B.X(x0) - GAP - 7.0), (x1, B.X(x1) + GAP + 7.0)):
        sh.vdim(X, B.Yc - half(x), B.Yc + half(x), [(B.X(x) + (-GAP if x == x0 else GAP), B.Yc + half(x)),
                                                     (B.X(x) + (-GAP if x == x0 else GAP), B.Yc - half(x))],
                circ(x))
    sh.text(B.X(x0) - GAP - 12.0, B.Yc - 1.0, "竿尖側", 2.8, CJK, "r")
    sh.text(B.X(x0) - GAP - 12.0, B.Yc - 4.6, "Ø" + fmt(float(diam(x0))), 2.6, NUM, "r")
    sh.text(B.X(x1) + GAP + 9.0, B.Yc - 1.0, "握把側", 2.8, CJK, "l")
    sh.text(B.X(x1) + GAP + 9.0, B.Yc - 4.6, "Ø" + fmt(float(diam(x1))), 2.6, NUM, "l")

    # ---- the three joints, tip side on the left as on the rod ------------------------------------------------
    titles = {"art_d_echo_3.png": "第三接頭（最靠竿尖）", "art_d_echo_2.png": "第二接頭",
              "art_d_echo_1.png": "第一接頭（靠握把）"}
    X = 76.0
    for l in sorted(mpp.ECHO, key=lambda l: l["x0"]):
        J = Strip(sh, l["x0"], l["x1"], X, 104.0, os.path.splitext(l["image"])[0])
        J.title(titles[l["image"]], "周長 %s → %s（Ø%s → Ø%s）" % (circ(l["x0"]), circ(l["x1"]),
                                                               fmt(float(diam(l["x0"]))), fmt(float(diam(l["x1"])))))
        J.length_dim()
        X += (l["x1"] - l["x0"]) + 22.0

    # ---- scale bar ---------------------------------------------------------------------------------------------
    sx, sy = 20.0, 79.0
    sh.seg(sx, sy, sx + 100.0, sy, W_THIN)
    for k in range(11):
        tl = 3.0 if k % 5 == 0 else 1.6
        sh.seg(sx + 10.0 * k, sy, sx + 10.0 * k, sy + tl, W_THIN)
        if k % 5 == 0:
            sh.text(sx + 10.0 * k, sy - 3.6, str(10 * k), 2.6, NUM, "c")
    sh.text(sx + 106.0, sy + 0.2, "比例尺 100 mm：印好後量這條，不是 100 mm 就重印（選實際大小）。", 2.8, CJK, "l")

    # ---- notes -------------------------------------------------------------------------------------------------
    sh.notes([
        "1. 單位 mm，全部 1:1。橫向是竿長（左竿尖、右握把），直向是繞竿一圈的周長（π × 竿徑，竿徑取自 3D 模型 %s）。"
        % mpp.MODEL,
        "2. 兩端的小三角形指著正面中線，TITAN 與 NAGA 180 只印在正面。上下兩條裁切邊在背面接成接縫。",
        "3. 四角短線是裁切記號。裁切線外留 1 mm 出血（圖案延續），裁偏一點也不會露白。",
        "4. 竿身是錐形，所以展開是梯形。真正的錐面展開是很淺的扇形，跟梯形差不到 0.05 mm。",
        "5. 換算方式跟 3D 模型的貼法相同：包回竿上，從正面看就是渲染圖的樣子。",
        "6. 編織在竿子上緣、下緣（離正面 90°）會被拉長，這是側面圖換算成一圈的結果，從正面看不出來。",
        "7. 接頭金環與握把前金環是另外的零件，不在圖上。每一段的右端接到金環前緣。",
        "8. 顏色是 sRGB（色票見 D 款圖案 PDF），印刷顏色以打樣為準。紙或貼紙有厚度，接縫可能要微調。",
    ], x=15.0, y_head=68.0, x_max=282.0, size=2.6, pitch=4.6)
    sh.text(15, 14, "模型 %s　D 款（2026-12-22 確認）　2026-12-24　A4 橫式" % mpp.MODEL, 2.6, CJK, "l")
    sh.save(preview_png=PREVIEW, dpi=150)
    print("[PDF] %s  %.1f MB" % (os.path.relpath(OUT, HERE), os.path.getsize(OUT) / 1e6))
    print("check: butt %.3f mm, circumference %s .. %s; joints %s"
          % (x1 - x0, circ(x0), circ(x1),
             ", ".join("%.3f mm %s..%s" % (l["x1"] - l["x0"], circ(l["x0"]), circ(l["x1"]))
                       for l in sorted(mpp.ECHO, key=lambda l: l["x0"]))))


if __name__ == "__main__":
    try:
        main()
    finally:
        shutil.rmtree(mpp.TMP, ignore_errors=True)
