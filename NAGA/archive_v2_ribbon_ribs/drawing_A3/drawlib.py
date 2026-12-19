# -*- coding: utf-8 -*-
"""Drawing-sheet primitives for A3 engineering drawings with reportlab (paper units = mm).

Master copy: skill a3-three-view-drawing, scripts/drawlib.py; keep a copy next to the drawing scripts.

    from drawlib import Sheet, fmt
    sh = Sheet("out.pdf", title="...")            # A3 landscape, sheet border + drawing frame
    sh.hdim(...); sh.vdim(...); sh.chain_dims(...); sh.hatch(...); sh.notes(...); sh.title_block(...)
    sh.save(preview_png="out_preview.png")        # preview needs PyMuPDF

Line widths (mm): FRAME 0.7, THICK 0.5 (visible outline), MED 0.35, THIN 0.25, FINE 0.18, HAIR 0.13.
Fonts: Microsoft JhengHei for CJK text, Arial for numbers (Windows font folder).
"""
import math
import os
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

FONTS = r"C:\Windows\Fonts"


def _first(*paths):
    for p in paths:
        if os.path.exists(p):
            return p
    raise FileNotFoundError(paths)


# Windows: Microsoft JhengHei + Arial.  macOS fallback: STHeiti (Light / Medium) + Arial.
_CJK = _first(os.path.join(FONTS, "msjh.ttc"), "/System/Library/Fonts/STHeiti Light.ttc")
_CJKB = _first(os.path.join(FONTS, "msjhbd.ttc"), "/System/Library/Fonts/STHeiti Medium.ttc")
_ARIAL = _first(os.path.join(FONTS, "arial.ttf"), "/System/Library/Fonts/Supplemental/Arial.ttf", "/Library/Fonts/Arial.ttf")
pdfmetrics.registerFont(TTFont("JH", _CJK, subfontIndex=0))
pdfmetrics.registerFont(TTFont("JHB", _CJKB, subfontIndex=0))
pdfmetrics.registerFont(TTFont("Arial", _ARIAL))
NUM, CJK, CJKB = "Arial", "JH", "JHB"

W_FRAME, W_THICK, W_MED, W_THIN, W_FINE, W_HAIR = 0.7, 0.5, 0.35, 0.25, 0.18, 0.13
CHAIN = [7.0, 1.2, 0.6, 1.2]                 # centre line dash pattern
PHANTOM = [7.0, 1.0, 0.5, 1.0, 0.5, 1.0]     # imaginary (phantom) line
DIM_FS, TXT_GAP, EXT_OVER = 3.5, 0.8, 2.0
ARROW_L, ARROW_HW = 3.0, 0.45


def fmt(v):
    """Dimension text: up to 2 decimals, no trailing zeros."""
    return ("%.2f" % (v + 1e-9)).rstrip("0").rstrip(".")


class Sheet:
    def __init__(self, path, title="", subject="", size=(420.0, 297.0), frame=(25.0, 10.0, 410.0, 287.0)):
        self.path = path
        self.W, self.H = size
        self.c = c = canvas.Canvas(path, pagesize=(self.W * mm, self.H * mm))
        c.setTitle(title)
        c.setSubject(subject)
        c.scale(mm, mm)
        c.setLineJoin(1)
        c.setLineCap(1)
        c.setStrokeColorRGB(0, 0, 0)
        c.setFillColorRGB(0, 0, 0)
        self.poly([(0, 0), (self.W, 0), (self.W, self.H), (0, self.H)], W_FINE, closed=True)
        x0, y0, x1, y1 = frame
        self.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], W_FRAME, closed=True)

    # ------------------------------------------------------------ primitives
    def seg(self, x1, y1, x2, y2, w=W_THIN, dash=None):
        self.c.setLineWidth(w)
        self.c.setDash(dash or [], 0)
        self.c.line(x1, y1, x2, y2)

    def _path(self, pts, closed):
        p = self.c.beginPath()
        p.moveTo(*pts[0])
        for q in pts[1:]:
            p.lineTo(*q)
        if closed:
            p.close()
        return p

    def poly(self, pts, w=W_THICK, closed=False, dash=None):
        if len(pts) < 2:
            return
        self.c.setLineWidth(w)
        self.c.setDash(dash or [], 0)
        self.c.drawPath(self._path(pts, closed), stroke=1, fill=0)

    def polys(self, plines, to_paper, w):
        """Many model polylines at once; to_paper(u, v) -> paper (x, y)."""
        for pl in plines:
            self.poly([to_paper(u, v) for u, v in pl], w)

    def white(self, pts):
        self.c.setFillColorRGB(1, 1, 1)
        self.c.drawPath(self._path(pts, True), stroke=0, fill=1)
        self.c.setFillColorRGB(0, 0, 0)

    def arrow(self, x, y, ang):
        """Filled arrow head with its tip at (x, y), pointing along ang (radians)."""
        bx, by = x - ARROW_L * math.cos(ang), y - ARROW_L * math.sin(ang)
        nx, ny = -math.sin(ang) * ARROW_HW, math.cos(ang) * ARROW_HW
        p = self.c.beginPath()
        p.moveTo(x, y)
        p.lineTo(bx + nx, by + ny)
        p.lineTo(bx - nx, by - ny)
        p.close()
        self.c.setDash([], 0)
        self.c.drawPath(p, stroke=0, fill=1)

    def dot(self, x, y, r=0.45):
        self.c.circle(x, y, r, stroke=0, fill=1)

    def text(self, x, y, s, size=DIM_FS, font=NUM, anchor="c", rot=0.0):
        c = self.c
        c.saveState()
        c.translate(x, y)
        c.rotate(rot)
        c.setFont(font, size)
        w = c.stringWidth(s, font, size)
        c.drawString({"l": 0.0, "c": -w / 2.0, "r": -w}[anchor], 0.0, s)
        c.restoreState()

    def width(self, s, size=DIM_FS, font=NUM):
        return self.c.stringWidth(s, font, size)

    def image(self, path, x0, y0, width):
        from PIL import Image
        iw, ih = Image.open(path).size
        h = width * ih / iw
        self.c.drawImage(path, x0, y0, width, h)
        return h

    # ------------------------------------------------------------ dimensions
    def hdim(self, xa, xb, y, feats=(), txt="", tx=None):
        """Horizontal dimension at height y; feats = points (x, y) the extension lines start from."""
        for xf, yf in feats:
            d = 1.0 if y > yf else -1.0
            self.seg(xf, yf, xf, y + d * EXT_OVER)
        x1, x2 = min(xa, xb), max(xa, xb)
        self.seg(x1, y, x2, y)
        self.arrow(x1, y, math.pi)
        self.arrow(x2, y, 0.0)
        if txt:
            self.text((x1 + x2) / 2.0 if tx is None else tx, y + TXT_GAP, txt)

    def vdim(self, x, ya, yb, feats=(), txt="", ty=None):
        """Vertical dimension at x; text rotated, on the left of the line."""
        for xf, yf in feats:
            d = 1.0 if x > xf else -1.0
            self.seg(xf, yf, x + d * EXT_OVER, yf)
        y1, y2 = min(ya, yb), max(ya, yb)
        self.seg(x, y1, x, y2)
        self.arrow(x, y1, -math.pi / 2)
        self.arrow(x, y2, math.pi / 2)
        if txt:
            self.text(x - TXT_GAP, (y1 + y2) / 2.0 if ty is None else ty, txt, DIM_FS, NUM, "c", 90.0)

    def chain_dims(self, xs, y, feat_y, labels, narrow=9.0, shelf_dx=-11.0, shelf_dy=-5.5):
        """Chain of lengths along one line.  xs: paper x of the boundaries; feat_y[i] = paper y where the
        extension line of boundary i starts.  Spans narrower than `narrow` get dots instead of arrow heads, and
        a label that does not fit goes on a leader to a shelf (shelf_dx / shelf_dy from the span centre)."""
        spans = [b - a for a, b in zip(xs, xs[1:])]
        is_dot = [False] * len(xs)
        for i in range(1, len(xs) - 1):
            is_dot[i] = spans[i - 1] < narrow or spans[i] < narrow
        for i, x in enumerate(xs):
            fy = feat_y[i]
            self.seg(x, fy, x, y + (-EXT_OVER if fy > y else EXT_OVER))
            if is_dot[i]:
                self.dot(x, y)
        self.seg(xs[0], y, xs[-1], y)
        for i, (a, b) in enumerate(zip(xs, xs[1:])):
            if spans[i] >= narrow:
                if not is_dot[i]:
                    self.arrow(a, y, math.pi)
                if not is_dot[i + 1]:
                    self.arrow(b, y, 0.0)
            label = labels[i]
            if self.width(label) + 1.2 <= spans[i]:
                self.text(0.5 * (a + b), y + TXT_GAP, label)
            else:                                            # leader to a shelf
                mx = 0.5 * (a + b)
                yl = y + shelf_dy
                self.seg(mx, y, mx - 3.0, yl)
                self.seg(mx - 3.0, yl, mx + shelf_dx, yl)
                self.text(mx + shelf_dx / 2.0 - 1.5, yl + TXT_GAP, label)

    def leader(self, x, y, x_knee, y_knee, length, label, size=3.2, font=CJK):
        """Dot on the feature, line to a knee, shelf to the right with the label on it."""
        self.dot(x, y)
        self.seg(x, y, x_knee, y_knee)
        self.seg(x_knee, y_knee, x_knee + length, y_knee)
        self.text(x_knee + 1.0, y_knee + TXT_GAP, label, size, font, "l")

    # ------------------------------------------------------------ sections
    def hatch(self, loop, ang_deg, spacing, w=W_FINE):
        """45-degree style hatching clipped to a closed loop; the phase is tied to the sheet so neighbouring
        loops of the same part line up."""
        c = self.c
        c.saveState()
        c.clipPath(self._path(loop, True), stroke=0, fill=0)
        xs = [q[0] for q in loop]
        ys = [q[1] for q in loop]
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        r = math.hypot(max(xs) - min(xs), max(ys) - min(ys)) / 2 + spacing
        a = math.radians(ang_deg)
        dx, dy = math.cos(a), math.sin(a)
        nx, ny = -dy, dx
        k = -r - ((cx * nx + cy * ny) % spacing)
        c.setLineWidth(w)
        c.setDash([], 0)
        while k <= r:
            ox, oy = cx + nx * k, cy + ny * k
            c.line(ox - dx * r, oy - dy * r, ox + dx * r, oy + dy * r)
            k += spacing
        c.restoreState()

    def section_fill(self, loop, ang_deg, spacing, w=W_THICK):
        self.white(loop)
        self.hatch(loop, ang_deg, spacing)
        self.poly(loop, w, closed=True)

    def cut_mark(self, x, y, stroke_dir, arrow_dir, letter, letter_off):
        """Thick stroke of a cutting plane (5 mm along stroke_dir) with the viewing arrow at its outer end."""
        ex, ey = x + 5.0 * stroke_dir[0], y + 5.0 * stroke_dir[1]
        self.seg(x, y, ex, ey, 0.9)
        ax_, ay_ = ex + 6.0 * arrow_dir[0], ey + 6.0 * arrow_dir[1]
        self.seg(ex, ey, ax_, ay_, W_THIN)
        self.arrow(ax_, ay_, math.atan2(arrow_dir[1], arrow_dir[0]))
        self.text(ax_ + letter_off[0], ay_ + letter_off[1], letter, 5.0, NUM, "c")

    # ------------------------------------------------------------ notes and title block
    def notes(self, lines, x=30.0, y_head=57.5, x_max=228.0, size=2.8, pitch=5.0, head="說明"):
        self.text(x, y_head, head, 4.0, CJKB, "l")
        for i, s in enumerate(lines):
            self.text(x, y_head - 6.0 - i * pitch, s, size, CJK, "l")
            if x + self.width(s, size, CJK) > x_max:
                raise ValueError("note %d is %.1f mm too long: %s" % (i + 1, x + self.width(s, size, CJK) - x_max, s))

    def title_block(self, name, scale, date, model, x0=230.0, y0=10.0, x1=410.0, y1=50.0):
        """180 x 40 block: 名稱 / 比例 單位 / 材料 數量 / 繪圖 審核 on the left; 圖號 日期 投影 模型 on the right.
        材料、數量、繪圖、審核、圖號 stay empty for the factory."""
        self.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], W_FRAME, closed=True)
        for y in (y0 + 10, y0 + 20, y0 + 30):
            self.seg(x0, y, x1, y, W_THIN)
        cols = (x0 + 18, x0 + 60, x0 + 78, x0 + 108, x0 + 126)
        for x, ya, yb in ((cols[0], y0, y1), (cols[1], y0, y0 + 30), (cols[2], y0, y0 + 30), (cols[3], y0, y1), (cols[4], y0, y1)):
            self.seg(x, ya, x, yb, W_THIN)
        cells = [
            (x0 + 9, y0 + 35, "名稱", CJK, 3.2), (x0 + 63, y0 + 35, name, CJKB, 3.8),
            (x0 + 9, y0 + 25, "比例", CJK, 3.2), (x0 + 39, y0 + 25, scale, NUM, 3.5),
            (x0 + 69, y0 + 25, "單位", CJK, 3.2), (x0 + 93, y0 + 25, "mm", NUM, 3.5),
            (x0 + 9, y0 + 15, "材料", CJK, 3.2), (x0 + 69, y0 + 15, "數量", CJK, 3.2),
            (x0 + 9, y0 + 5, "繪圖", CJK, 3.2), (x0 + 69, y0 + 5, "審核", CJK, 3.2),
            (x0 + 117, y0 + 35, "圖號", CJK, 3.2),
            (x0 + 117, y0 + 25, "日期", CJK, 3.2), (x0 + 153, y0 + 25, date, NUM, 3.2),
            (x0 + 117, y0 + 15, "投影", CJK, 3.2), (x0 + 142, y0 + 15, "第一角法", CJK, 3.0),
            (x0 + 117, y0 + 5, "模型", CJK, 3.2), (x0 + 153, y0 + 5, model, NUM, 2.6),
        ]
        for x, y, s, f, fs in cells:
            self.text(x, y - fs * 0.35, s, fs, f, "c")
        if self.width(name, 3.8, CJKB) > (cols[3] - cols[0]) - 4:
            raise ValueError("title too long for the block: " + name)
        self.first_angle_symbol(x0 + 156, y0 + 15)

    def first_angle_symbol(self, sx, sy):
        """Truncated cone (narrow end left) and its end view (two circles) on the right."""
        self.poly([(sx, sy - 1.6), (sx + 7.0, sy - 3.0), (sx + 7.0, sy + 3.0), (sx, sy + 1.6)], W_THIN, closed=True)
        self.c.setLineWidth(W_THIN)
        self.c.setDash([], 0)
        self.c.circle(sx + 15.0, sy, 3.0, stroke=1, fill=0)
        self.c.circle(sx + 15.0, sy, 1.6, stroke=1, fill=0)
        self.seg(sx - 1.5, sy, sx + 19.5, sy, W_FINE, [2.0, 0.6, 0.4, 0.6])

    def save(self, preview_png=None, dpi=150):
        self.c.showPage()
        self.c.save()
        if preview_png:
            try:
                import pymupdf
            except ImportError:
                return None
            doc = pymupdf.open(self.path)
            doc[0].get_pixmap(dpi=dpi).save(preview_png)
            return preview_png
        return None
