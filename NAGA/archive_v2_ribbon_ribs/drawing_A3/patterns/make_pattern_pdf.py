# -*- coding: utf-8 -*-
"""Print sheet of the blank artwork, layout D, as an A3 PDF (requested 2026-12-24: 「圖案給我 pdf 檔案」).

The artwork is the one of layout_d/ (make_layout_d.py, approved 2026-12-22), placed the way render_custom.py --layout
places it on the 3D model: x along the rod in mm (tip of the blank at x = 0), each picture projected straight through
the rod from the side, so its height follows the local diameter of the tapered blank.  The sheet shows that side view:
  - the whole blank at 0.6:1, where the four printed zones are;
  - the butt section (the piece in front of the handle) at 1:1, actual size, and at 2:1 with its zones dimensioned;
  - logo and product name at 4:1;
  - the braids at the three joints at 2:1.
Rasters (the print, transparent outside the blank) come from the layout pictures; outlines, rings, dimensions and text
are vector.  Diameters and ring positions were read from naga_v2_custom.blend with Blender on 2026-12-24 (BLANK_D,
RINGS below); nothing here changes the .blend, the layout pictures or the renders.

Run with any Python that has numpy, pillow and reportlab (pymupdf for the preview):
  python make_pattern_pdf.py
Output: layout_d/NAGA180竿身圖案_D款.pdf and _preview.png next to it.
"""
import json
import os
import shutil
import sys
import tempfile

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))     # drawlib.py sits in drawing_A3/
sys.path.insert(0, HERE)
from drawlib import Sheet, fmt, CJK, CJKB, NUM, W_THICK, W_MED, W_THIN, W_FINE, CHAIN  # noqa: E402
import make_layout_d as mld                                                              # noqa: E402

Image.MAX_IMAGE_PIXELS = None
LAY_DIR = os.path.join(HERE, "layout_d")
with open(os.path.join(LAY_DIR, "layout_d.json"), encoding="utf-8") as _fh:
    LAY = json.load(_fh)
OUT = os.path.join(LAY_DIR, "NAGA180竿身圖案_D款.pdf")
PREVIEW = OUT[:-4] + "_preview.png"
MODEL = "naga_v2_custom_pD.blend"

# ---- model geometry (naga_v2_custom.blend, read with Blender 2026-12-24): outer diameter of the blank along x
BLANK_D = [(1.0, 1.406), (20, 1.52), (40, 1.64), (60, 1.76), (80, 1.88), (100, 2.0), (120, 2.12), (140, 2.24),
           (160, 2.36), (180, 2.48), (200, 2.6), (220, 2.72), (240, 2.84), (260, 2.96), (280, 3.08), (300, 3.2),
           (320, 3.32), (340, 3.44), (360, 3.56), (380, 3.68), (400, 3.8), (420, 3.92), (440, 4.04), (460, 4.16),
           (480, 4.28), (500, 4.4), (520, 4.52), (540, 4.64), (560, 4.76), (580, 4.88), (601.5, 5.0)]
BX, BD = np.array(BLANK_D).T
X_HANDLE = 600.0                                   # front of the handle (front ferrule, Ø6)
D_FERRULE = 6.0
# gold rings that are parts of the model, not print: (x0, x1, diameter)
RINGS = {"joint3": [(225.8, 228.2, 3.402), (229.0, 229.7, 3.202)],
         "joint2": [(340.8, 343.2, 4.092), (344.0, 344.7, 3.892)],
         "joint1": [(437.8, 440.2, 4.674), (441.0, 441.7, 4.474)],
         "handle": [(596.4, 597.0, 5.52), (598.4, 600.2, 5.84)]}
RING_FILL = (0.93, 0.85, 0.66)
DATUM = RINGS["handle"][0][0]                      # x 596.4: front of the two gold rings in front of the handle

GROUND = tuple(LAY["ground_rgb"])
ZONE = {z["kind"] + ("" if z["kind"] != "line" else str(i)): z for i, z in enumerate(LAY["butt_zones"])}
BUTT = [l for l in LAY["layers"] if l["image"].startswith("art_d_butt")]
ECHO = sorted((l for l in LAY["layers"] if l["image"].startswith("art_d_echo")), key=lambda l: -l["x1"])
X_PRINT0 = min(l["x0"] for l in BUTT)              # tip end of the butt print
TMP = tempfile.mkdtemp(prefix="naga_pattern_pdf_")


def diam(x):
    return np.interp(x, BX, BD)


# ------------------------------------------------------------------------------------------------ rasters
def compose(xa, xb, ppm, name):
    """Side view of the printed blank from xa to xb, ppm pixels per mm both ways, centre line in the middle,
    transparent outside the blank.  Saved as PNG in TMP; returns (path, height in mm of the picture)."""
    W = int(round((xb - xa) * ppm))
    H = 2 * int(np.ceil(float(diam(xb)) * ppm / 2.0)) + 2
    # 1) the print in (x, v) space, v = z / local radius from +1 (row 0) to -1 (row H)
    rect = Image.new("RGBA", (W, H), GROUND + (255,))
    for l in LAY["layers"]:
        lx0, lx1 = max(l["x0"], xa), min(l["x1"], xb)
        if lx1 <= lx0:
            continue
        img = Image.open(os.path.join(LAY_DIR, l["image"])).convert("RGBA")
        iw, ih = img.size
        c0 = (lx0 - l["x0"]) / (l["x1"] - l["x0"]) * iw
        c1 = (lx1 - l["x0"]) / (l["x1"] - l["x0"]) * iw
        px0, px1 = int(round((lx0 - xa) * ppm)), int(round((lx1 - xa) * ppm))
        py0, py1 = int(round((1.0 - l["v1"]) / 2.0 * H)), int(round((1.0 - l["v0"]) / 2.0 * H))
        if px1 <= px0 or py1 <= py0:
            continue
        piece = img.resize((px1 - px0, py1 - py0), Image.LANCZOS, box=(c0, 0, c1, ih))
        rect.alpha_composite(piece, (px0, py0))
    src = np.asarray(rect).astype(np.float32)
    # 2) taper: the column at x shows v = z / r(x); edge pixels get their coverage as alpha
    out = np.zeros((H, W, 4), np.uint8)
    z = (H / 2.0 - (np.arange(H) + 0.5)) / ppm
    for c0 in range(0, W, 2048):
        cols = np.arange(c0, min(W, c0 + 2048))
        r = diam(xa + (cols + 0.5) / ppm) / 2.0
        v = z[:, None] / r[None, :]
        s = (1.0 - v) / 2.0 * H - 0.5
        r0 = np.clip(np.floor(s), 0, H - 2).astype(np.int64)
        t = np.clip(s - r0, 0.0, 1.0)[..., None]
        val = src[r0, cols[None, :]] * (1.0 - t) + src[r0 + 1, cols[None, :]] * t
        cover = np.clip((r[None, :] - np.abs(z[:, None])) * ppm + 0.5, 0.0, 1.0)
        val[..., 3] = 255.0 * cover
        out[:, cols] = np.clip(np.round(val), 0, 255).astype(np.uint8)
    path = os.path.join(TMP, name + ".png")
    Image.fromarray(out, "RGBA").save(path, optimize=False, compress_level=6)
    return path, H / float(ppm)


# ------------------------------------------------------------------------------------------------ views
class View:
    """Model x (mm along the rod) and z (mm up) to paper: X = X0 + (x - xa) * s, Y = Y0 + z * s."""

    def __init__(self, sh, xa, xb, s, X0, Y0):
        self.sh, self.xa, self.xb, self.s, self.X0, self.Y0 = sh, xa, xb, s, X0, Y0

    def P(self, x, z=0.0):
        return self.X0 + (x - self.xa) * self.s, self.Y0 + z * self.s

    def r(self, x):
        return float(diam(x)) / 2.0

    def print_raster(self, ppm, name, xa=None, xb=None):
        xa = self.xa if xa is None else xa
        xb = self.xb if xb is None else xb
        path, h = compose(xa, xb, ppm, name)
        x, y = self.P(xa, -h / 2.0)
        self.sh.c.drawImage(path, x, y, (xb - xa) * self.s, h * self.s, mask="auto")

    def outline(self, xa=None, xb=None, ends=True):
        xa = self.xa if xa is None else xa
        xb = self.xb if xb is None else xb
        xs = [xa] + [x for x in BX if xa < x < xb] + [xb]
        for sgn in (1.0, -1.0):
            self.sh.poly([self.P(x, sgn * self.r(x)) for x in xs], W_MED)
        if ends:
            for x in (xa, xb):
                self.sh.seg(*self.P(x, self.r(x)), *self.P(x, -self.r(x)), W_THIN)

    def ring(self, x0, x1, d):
        pts = [self.P(x0, -d / 2), self.P(x1, -d / 2), self.P(x1, d / 2), self.P(x0, d / 2)]
        c = self.sh.c
        c.setFillColorRGB(*RING_FILL)
        c.drawPath(self.sh._path(pts, True), stroke=0, fill=1)
        c.setFillColorRGB(0, 0, 0)
        self.sh.poly(pts, W_MED, closed=True)

    def rings(self, key):
        for x0, x1, d in RINGS[key]:
            if self.xa - 0.01 <= x0 and x1 <= self.xb + 3.0:
                self.ring(x0, x1, d)

    def handle_stub(self, length):
        """The front ferrule of the handle (Ø6), cut off with a break line."""
        xa, xb, h = X_HANDLE, X_HANDLE + length, D_FERRULE / 2.0
        self.sh.poly([self.P(xb, h), self.P(xa, h), self.P(xa, -h), self.P(xb, -h)], W_MED)
        n = 8                                                  # freehand-style break line
        pts = [self.P(xb + (0.6 / self.s if k % 2 else 0.0), h - 2 * h * k / n) for k in range(n + 1)]
        self.sh.poly(pts, W_THIN)
        x, y = self.P(xa + length / 2.0, -h)
        self.sh.text(x, y - 3.4, "握把", 2.6, CJK, "c")

    def centre(self, xa=None, xb=None):
        xa = (self.xa if xa is None else xa) - 2.0 / self.s
        xb = (self.xb if xb is None else xb) + 2.0 / self.s
        self.sh.seg(*self.P(xa), *self.P(xb), W_FINE, CHAIN)

    def label(self, title, scale, dx=0.0, dy=0.0):
        x, y = self.X0 + dx, self.Y0 + dy
        self.sh.text(x, y, title, 3.4, CJKB, "l")
        font = NUM if all(ord(ch) < 128 for ch in scale) else CJK
        self.sh.text(x + self.sh.width(title, 3.4, CJKB) + 3.0, y, scale, 3.2, font, "l")


def main():
    sh = Sheet(OUT, title="NAGA 180 竿身圖案 D 款", subject="blank artwork, layout D, side view")
    c = sh.c
    sh.text(30, 277, "NAGA 180 竿身圖案（D 款）", 6.0, CJKB, "l")
    sh.text(30, 270.5, "側視圖：左邊竿尖、右邊握把。2026-12-22 確認的 D 款排版，"
                       "放在 3D 模型上的位置與大小（模型 %s）。" % MODEL, 3.0, CJK, "l")

    # ---- A: whole blank, 0.6:1 -------------------------------------------------------------------------------
    A = View(sh, 0.0, X_HANDLE, 0.6, 35.0, 252.0)
    A.label("整支竿身", "0.6 : 1", 0.0, 9.0)
    A.print_raster(16, "whole", 1.0, X_HANDLE)
    A.outline(1.0, X_HANDLE, ends=False)
    sh.poly([A.P(1.0, A.r(1.0)), A.P(0.0, 0.0), A.P(1.0, -A.r(1.0))], W_MED)
    for key in ("joint3", "joint2", "joint1", "handle"):
        A.rings(key)
    A.handle_stub(12.0)
    zones = [("第三接頭 編織 %s" % fmt(ECHO[2]["x1"] - ECHO[2]["x0"]), ECHO[2]["x0"], ECHO[2]["x1"]),
             ("第二接頭 編織 %s" % fmt(ECHO[1]["x1"] - ECHO[1]["x0"]), ECHO[1]["x0"], ECHO[1]["x1"]),
             ("第一接頭 編織 %s" % fmt(ECHO[0]["x1"] - ECHO[0]["x0"]), ECHO[0]["x0"], ECHO[0]["x1"]),
             ("尾節 %s" % fmt(DATUM - X_PRINT0), X_PRINT0, DATUM)]
    for txt, x0, x1 in zones:
        xa_, y_ = A.P(x0, -A.r(x0))[0], A.Y0 - 4.0
        xb_ = A.P(x1)[0]
        sh.seg(xa_, y_, xb_, y_, W_THIN)
        sh.seg(xa_, y_ - 0.8, xa_, y_ + 0.8, W_THIN)
        sh.seg(xb_, y_ - 0.8, xb_, y_ + 0.8, W_THIN)
        sh.text(0.5 * (xa_ + xb_), y_ - 4.0, txt, 2.8, CJK, "c")
    sh.text(*A.P(0.0, 0.0)[:1], A.Y0 + 3.5, "竿尖", 2.6, CJK, "c")

    # ---- B: butt section, 1:1 --------------------------------------------------------------------------------
    B = View(sh, X_PRINT0 - 1.0, X_HANDLE, 1.0, 35.0, 226.0)
    B.label("尾節", "1 : 1（實際尺寸，請以 100% 列印）", 0.0, 8.0)
    B.print_raster(60, "butt_1to1")
    B.outline()
    B.rings("handle")
    B.handle_stub(6.0)
    B.centre()
    xa_, xb_ = B.P(X_PRINT0)[0], B.P(DATUM)[0]
    sh.hdim(xa_, xb_, B.Y0 - 7.5, [(xa_, B.P(X_PRINT0, -B.r(X_PRINT0))[1]), (xb_, B.P(DATUM, -B.r(DATUM))[1])],
            fmt(DATUM - X_PRINT0))

    # ---- C: butt section, 2:1, zones -------------------------------------------------------------------------
    C = View(sh, X_PRINT0 - 1.5, X_HANDLE, 2.0, 50.0, 196.0)
    C.label("尾節　印刷區分段", "2 : 1", -15.0, 17.5)
    C.print_raster(100, "butt_2to1")
    C.outline()
    C.rings("handle")
    C.handle_stub(6.0)
    C.centre()
    z = ZONE
    bounds = [X_PRINT0, z["long"]["x1"], z["short"]["x0"], z["short"]["x1"], z["band"]["x1"], DATUM]
    names = ["長編織", "品名區", "短編織", "金環", "logo 區"]
    xs = [C.P(x)[0] for x in bounds]
    yb = C.Y0 - 11.0
    sh.chain_dims(xs, yb, [C.P(x, -C.r(x))[1] for x in bounds],
                  [fmt(b - a) for a, b in zip(bounds, bounds[1:])], narrow=9.0, shelf_dx=-9.0, shelf_dy=-5.0)
    for nm, a, b in zip(names, bounds, bounds[1:]):
        if nm == "金環":
            continue
        sh.text(0.5 * (C.P(a)[0] + C.P(b)[0]), yb - 4.2, nm, 2.6, CJK, "c")
    ya = C.Y0 + 12.0
    sh.hdim(C.P(X_PRINT0)[0], C.P(DATUM)[0], ya,
            [(C.P(X_PRINT0)[0], C.P(X_PRINT0, C.r(X_PRINT0))[1]), (C.P(DATUM)[0], C.P(DATUM, C.r(DATUM))[1])],
            "")
    sh.text(0.5 * (C.P(X_PRINT0)[0] + C.P(DATUM)[0]), ya + 0.8,
            "印刷區 %s（到握把前金環前緣）" % fmt(DATUM - X_PRINT0), 3.5, CJK, "c")
    sh.leader(*C.P(X_PRINT0 + 3.0, C.r(X_PRINT0 + 3.0)), C.P(X_PRINT0 + 3.0)[0] + 3.0, C.Y0 + 6.5, 12.0,
              "Ø" + fmt(2 * C.r(X_PRINT0)), 2.8, NUM)
    sh.leader(*C.P(DATUM - 3.0, C.r(DATUM - 3.0)), C.P(DATUM - 3.0)[0] - 24.0, C.Y0 + 6.5, 12.0,
              "Ø" + fmt(2 * C.r(DATUM)), 2.8, NUM)

    # ---- D: logo and product name, 4:1 -----------------------------------------------------------------------
    xa_d = z["long"]["x1"] - 2.0
    D = View(sh, xa_d, X_HANDLE, 4.0, 40.0, 150.0)
    D.label("logo 與品名", "4 : 1", -10.0, 19.0)
    D.print_raster(160, "logo_4to1")
    D.outline()
    D.rings("handle")
    D.handle_stub(4.0)
    D.centre()
    nm_, lg_ = z["name"], z["logo"]
    bounds = [z["long"]["x1"], z["short"]["x0"], z["short"]["x1"], z["band"]["x1"],
              lg_["picture_x0"], lg_["picture_x1"], DATUM]
    xs = [D.P(x)[0] for x in bounds]
    sh.chain_dims(xs, D.Y0 - 18.0, [D.P(x, -D.r(x))[1] for x in bounds],
                  [fmt(b - a) for a, b in zip(bounds, bounds[1:])], narrow=9.0, shelf_dx=-9.0, shelf_dy=-5.0)
    up = [nm_["x0"], nm_["picture_x0"], nm_["picture_x1"]]
    sh.chain_dims([D.P(x)[0] for x in up], D.Y0 + 14.0, [D.P(x, D.r(x))[1] for x in up],
                  [fmt(b - a) for a, b in zip(up, up[1:])])
    sh.text(D.P(0.5 * (nm_["picture_x0"] + nm_["picture_x1"]))[0], D.Y0 + 18.5,
            "NAGA 180：字長 %s、字高 %s（只印正面）" % (fmt(nm_["picture_x1"] - nm_["picture_x0"]),
                                               fmt(nm_["letter_height"])), 2.8, CJK, "c")
    sh.leader(*D.P(lg_["picture_x0"] + 2.0, lg_["top_v"] * D.r(lg_["picture_x0"]) - 0.3),
              D.P(lg_["picture_x0"])[0] - 2.0, D.Y0 + 15.0, 44.0,
              "TITAN 字高 %s，含 ® 高 %s（只印正面）" % (fmt(lg_["letter_height"]), fmt(lg_["height"])), 2.8, CJK)
    sh.leader(*D.P(z["line2"]["x0"] + 0.18, -1.6), D.P(z["line2"]["x0"])[0] + 5.0, D.Y0 - 13.8, 18.0,
              "金線 %s" % fmt(z["line2"]["x1"] - z["line2"]["x0"]), 2.8, CJK)

    # ---- E: the three joints, 2:1 ----------------------------------------------------------------------------
    X = 35.0
    titles = ("第一接頭（靠握把）", "第二接頭", "第三接頭（最靠竿尖）")
    for k, (l, key) in enumerate(zip(ECHO, ("joint1", "joint2", "joint3"))):
        x_end = RINGS[key][-1][1]
        E = View(sh, l["x0"] - 2.0, x_end + 0.6, 2.0, X, 110.0)
        E.label(titles[k], "2 : 1", 0.0, 9.0)
        E.print_raster(100, "joint%d" % (k + 1))
        E.outline()
        E.rings(key)
        E.centre()
        xa_, xb_ = E.P(l["x0"])[0], E.P(l["x1"])[0]
        sh.hdim(xa_, xb_, E.Y0 - 9.0, [(xa_, E.P(l["x0"], -E.r(l["x0"]))[1]), (xb_, E.P(l["x1"], -E.r(l["x1"]))[1])],
                fmt(l["x1"] - l["x0"]))
        X += (x_end + 0.6 - l["x0"] + 2.0) * 2.0 + 14.0

    # ---- colour swatches -------------------------------------------------------------------------------------
    band = (228, 188, 108)                          # gold lines and band of the print, sampled from art_d_butt_2.png
    sw = [("底色（深綠）", GROUND), ("金線、金環、編織", band),
          ("TITAN 字面", mld.LOGO_GOLD[3]), ("TITAN 側邊", mld.LOGO_GOLD[1]),
          ("NAGA（上→下漸層）", mld.NAME_WORDS[0][1][0], mld.NAME_WORDS[0][1][1]),
          ("180（上→下漸層）", mld.NAME_WORDS[1][1][0], mld.NAME_WORDS[1][1][1])]
    sh.text(236, 92, "色票（sRGB，印刷以打樣為準）", 3.2, CJKB, "l")
    for i, item in enumerate(sw):
        x0, y0 = 236 + (i % 2) * 87, 82 - (i // 2) * 10
        cols = item[1:]
        for j, rgb in enumerate(cols):
            c.setFillColorRGB(*[v / 255.0 for v in rgb])
            c.rect(x0 + j * 7.0, y0, 7.0, 6.0, stroke=0, fill=1)
        c.setFillColorRGB(0, 0, 0)
        sh.poly([(x0, y0), (x0 + 7.0 * len(cols), y0), (x0 + 7.0 * len(cols), y0 + 6.0), (x0, y0 + 6.0)],
                W_FINE, closed=True)
        tx = x0 + 7.0 * len(cols) + 2.0
        sh.text(tx, y0 + 3.4, item[0], 2.6, CJK, "l")
        sh.text(tx, y0 + 0.3, "  ".join("%d/%d/%d #%02X%02X%02X" % (tuple(v) + tuple(v)) for v in cols), 2.2, NUM, "l")

    # ---- notes and title block -------------------------------------------------------------------------------
    sh.notes([
        "1. 單位 mm。側視圖，左邊竿尖、右邊握把。位置與竿徑取自 3D 模型 %s。" % MODEL,
        "2. 尾節以握把前方金環前緣為基準；三個接頭的編織都收在該接頭節環的前緣。",
        "3. 竿身是錐形，圖案高度跟著竿徑走（尾節印刷區 Ø%s → Ø%s）。"
        % (fmt(float(diam(X_PRINT0))), fmt(float(diam(DATUM)))),
        "4. 編織、金線、金環是從側面穿透投影：正面、背面看到同一個圖。TITAN 與 NAGA 180 只印正面。",
        "5. 本圖定義的是「從正側面看到的樣子」，不是包覆一圈的展開圖；展開稿要依印刷方式換算。",
        "6. 淺金色框是零件（握把前方兩道金環、各接頭節環），不是印刷。",
        "7. 分段長度、logo 長 17.5、品名字高 2.6 是依 DUALITY 160 的比例訂的，不是客戶指定的數字。",
        "8. 編織取自 D 款點陣圖放大，放大到 4 倍以上邊緣會略軟；正式製版建議重繪成向量檔。",
    ], x=30.0, y_head=92.0, x_max=228.0, size=2.7, pitch=5.2)
    sh.title_block("NAGA 180 竿身圖案（D 款）", "0.6:1 - 4:1", "2026-12-24", MODEL)
    sh.save(preview_png=PREVIEW, dpi=150)
    print("[PDF] %s  %.1f MB" % (os.path.relpath(OUT, HERE), os.path.getsize(OUT) / 1e6))
    print("check: butt print %.3f mm (x %.3f .. %.3f), diameters %.3f .. %.3f; joints %s"
          % (DATUM - X_PRINT0, X_PRINT0, DATUM, float(diam(X_PRINT0)), float(diam(DATUM)),
             ", ".join("%.3f" % (l["x1"] - l["x0"]) for l in ECHO)))


if __name__ == "__main__":
    try:
        main()
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
