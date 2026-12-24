"""Small drawing layer over reportlab: source-pixel coordinates in, PDF points out."""
import io
import numpy as np
from PIL import Image
from reportlab.pdfgen import canvas
from reportlab.lib.colors import Color
from reportlab.lib.utils import ImageReader
import pymupdf

MM = 72 / 25.4
KAPPA = 0.5522847498


class Sheet:
    """A one-page PDF whose content is given in source-image pixels.

    px_box = (x0, y0, x1, y1) is the part of the source image that the page shows;
    mm_per_px sets the printed size."""

    def __init__(self, path, px_box, mm_per_px):
        self.path = path
        self.x0, self.y0, self.x1, self.y1 = px_box
        self.k = mm_per_px * MM
        self.w = (self.x1 - self.x0) * self.k
        self.h = (self.y1 - self.y0) * self.k
        self.c = canvas.Canvas(path, pagesize=(self.w, self.h), pageCompression=0)
        self.c.setTitle(""); self.c.setAuthor(""); self.c.setCreator(""); self.c.setProducer("")

    def X(self, x): return (x - self.x0) * self.k
    def Y(self, y): return self.h - (y - self.y0) * self.k
    def P(self, p): return self.X(p[0]), self.Y(p[1])

    # ---- paths -------------------------------------------------------------------------
    def _path(self, shapes):
        p = self.c.beginPath()
        for shape in shapes:
            for sub in shape:
                for op in sub:
                    if op[0] == "m": p.moveTo(*self.P(op[1]))
                    elif op[0] == "l": p.lineTo(*self.P(op[1]))
                    else: p.curveTo(*self.P(op[1]), *self.P(op[2]), *self.P(op[3]))
                p.close()
        return p

    def fill(self, shapes, rgb, separate=True, evenodd=True):
        """Fill shapes. separate=True writes one compound path per shape (one per letter).
        Traced shapes use the even-odd rule; font outlines need the non-zero rule."""
        self.c.setFillColor(Color(*rgb))
        for group in ([[s] for s in shapes] if separate else [shapes]):
            self.c.drawPath(self._path(group), stroke=0, fill=1, fillMode=0 if evenodd else 1)

    def gradient(self, shapes, p0, p1, colors, stops):
        """Fill all shapes together with one linear gradient running from p0 to p1 (source pixels)."""
        self.c.saveState()
        self.c.clipPath(self._path(shapes), stroke=0, fill=0, fillMode=0)
        self.c.linearGradient(*self.P(p0), *self.P(p1), [Color(*c) for c in colors], stops, extend=True)
        self.c.restoreState()

    def image(self, img, px_box, clip=None):
        """Place a PIL image over px_box = (x0, y0, x1, y1). An alpha channel becomes a soft mask.
        clip: shapes that bound it."""
        x0, y0, x1, y1 = px_box
        self.c.saveState()
        if clip is not None:
            self.c.clipPath(self._path(clip), stroke=0, fill=0, fillMode=0)
        buf = io.BytesIO(); img.save(buf, "PNG"); buf.seek(0)
        self.c.drawImage(ImageReader(buf), self.X(x0), self.Y(y1), (x1 - x0) * self.k, (y1 - y0) * self.k,
                         mask="auto" if img.mode in ("RGBA", "LA") else None)
        self.c.restoreState()

    def save(self):
        self.c.showPage(); self.c.save()
        doc = pymupdf.open(self.path)
        page = doc[0]
        # reportlab opens every page by selecting Helvetica; nothing here is text, so drop the font
        for xref in page.get_contents():
            doc.update_stream(xref, doc.xref_stream(xref).replace(b"BT /F1 12 Tf 14.4 TL ET", b""))
        doc.xref_set_key(page.xref, "Resources/Font", "null")
        for xref in range(1, doc.xref_length()):          # ask viewers to smooth enlarged images
            if doc.xref_get_key(xref, "Subtype")[1] == "/Image":
                doc.xref_set_key(xref, "Interpolate", "true")
        data = doc.tobytes(garbage=4, deflate=True)
        doc.close()
        with open(self.path, "wb") as f:
            f.write(data)
        if self.path.lower().endswith(".ai"):             # the same bytes again under the .pdf extension
            with open(self.path[:-3] + ".pdf", "wb") as f:
                f.write(data)


# ---- shape builders (source pixels); each returns a list holding one shape ----------------
def rrect(x0, y0, x1, y1, rt, rb=None):
    """Rounded rectangle, radius rt at the two top corners and rb at the two bottom ones."""
    rb = rt if rb is None else rb
    kt, kb = rt * (1 - KAPPA), rb * (1 - KAPPA)
    return [[[("m", (x0 + rt, y0)), ("l", (x1 - rt, y0)),
             ("c", (x1 - kt, y0), (x1, y0 + kt), (x1, y0 + rt)), ("l", (x1, y1 - rb)),
             ("c", (x1, y1 - kb), (x1 - kb, y1), (x1 - rb, y1)), ("l", (x0 + rb, y1)),
             ("c", (x0 + kb, y1), (x0, y1 - kb), (x0, y1 - rb)), ("l", (x0, y0 + rt)),
             ("c", (x0, y0 + kt), (x0 + kt, y0), (x0 + rt, y0))]]]


def inset(q, d):
    """Shrink a fitted (x0, y0, x1, y1, rt, rb) rounded rectangle by d on every side."""
    x0, y0, x1, y1, rt, rb = q
    return rrect(x0 + d, y0 + d, x1 - d, y1 - d, max(rt - d, 0), max(rb - d, 0))


def polygon(pts):
    return [[[("m", tuple(pts[0]))] + [("l", tuple(p)) for p in pts[1:]]]]


def circle(cx, cy, r):
    k = r * KAPPA
    return [[[("m", (cx + r, cy)),
             ("c", (cx + r, cy + k), (cx + k, cy + r), (cx, cy + r)),
             ("c", (cx - k, cy + r), (cx - r, cy + k), (cx - r, cy)),
             ("c", (cx - r, cy - k), (cx - k, cy - r), (cx, cy - r)),
             ("c", (cx + k, cy - r), (cx + r, cy - k), (cx + r, cy))]]]


def render(pdf_path, px_w, px_h, alpha=False):
    """Render page 1 to an RGB(A) numpy array of the given pixel size."""
    doc = pymupdf.open(pdf_path)
    page = doc[0]
    m = pymupdf.Matrix(px_w / page.rect.width, px_h / page.rect.height)
    pix = page.get_pixmap(matrix=m, alpha=alpha)
    arr = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width, pix.n).copy()
    doc.close()
    return arr
