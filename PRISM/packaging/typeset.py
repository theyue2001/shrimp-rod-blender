"""Set a line of capitals in a font so that it lands on the letters found in a picture.

The picture's captions are DIN-like; Bahnschrift (shipped with Windows) is the stand-in. One weight
(from the stem width), one cap height and one horizontal scale serve all lines; every letter is centred
on the letter it replaces, so the spacing of the picture is kept."""
import numpy as np
import cv2
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools.pens.basePen import BasePen


class _Pen(BasePen):
    def __init__(self, gs): super().__init__(gs); self.subs = []
    def _moveTo(self, p): self.subs.append([("m", p)])
    def _lineTo(self, p): self.subs[-1].append(("l", p))
    def _curveToOne(self, a, b, c): self.subs[-1].append(("c", a, b, c))
    def _closePath(self): pass
    def _endPath(self): pass


class Face:
    _cache = {}

    def __init__(self, path, **axes):
        key = (path, tuple(sorted(axes.items())))
        if key not in Face._cache:
            f = TTFont(path)
            if axes:
                f = instancer.instantiateVariableFont(f, axes, overlap=instancer.OverlapMode.REMOVE)
            Face._cache[key] = f
        self.f = Face._cache[key]
        self.gs = self.f.getGlyphSet(); self.cmap = self.f.getBestCmap()
        self.cap = self.f["OS/2"].sCapHeight

    def glyph(self, ch):
        """(sub-paths in font units with y up, advance, xmin, xmax)"""
        name = self.cmap[ord(ch)]
        pen = _Pen(self.gs); self.gs[name].draw(pen)
        xs = [p[0] for sub in pen.subs for op in sub for p in op[1:]]
        return pen.subs, self.f["hmtx"][name][0], min(xs), max(xs)


def place(face, text, boxes, base, sx, sy, give=(0.90, 1.06)):
    """One shape per letter, in picture pixels. Each letter is centred on its box (left, right) in the
    picture and takes that box's width, so the spacing of the picture is kept. The horizontal scale of
    a letter stays within give[0]..give[1] of the common scale sx; the letter I always uses sx (its
    box is set by its ends, not its stem). sy scales font units to pixels vertically."""
    shapes, scales = [], []
    for ch, (bx0, bx1) in zip(text, boxes):
        subs, _, gx0, gx1 = face.glyph(ch)
        s = sx if ch == "I" else float(np.clip((bx1 - bx0) / (gx1 - gx0), give[0] * sx, give[1] * sx))
        ox = (bx0 + bx1) / 2 - s * (gx0 + gx1) / 2
        T = lambda p: (ox + s * p[0], base - sy * p[1])
        shapes.append([[(op[0],) + tuple(T(p) for p in op[1:]) for op in sub] for sub in subs])
        scales.append(s / sx)
    return shapes, (min(scales), max(scales))


def width_scale(face, lines):
    """Least-squares horizontal scale (pixels per font unit) over all letters; lines = [(text, boxes)]."""
    num = den = 0.0
    for text, boxes in lines:
        for ch, (bx0, bx1) in zip(text, boxes):
            _, _, gx0, gx1 = face.glyph(ch)
            num += (gx1 - gx0) * (bx1 - bx0); den += (gx1 - gx0) ** 2
    return num / den


def weight_for_stem(font_path, stem_over_cap, width=100, weights=range(300, 701, 5)):
    """Weight whose capital I is as wide, relative to the cap height, as the stems in the picture."""
    best = None
    for wg in weights:
        face = Face(font_path, wght=wg, wdth=width)
        _, _, gx0, gx1 = face.glyph("I")
        d = abs((gx1 - gx0) / face.cap - stem_over_cap)
        if best is None or d < best[0]: best = (d, wg)
    return best[1]


def raster(shapes, x0, y0, w, h, ss=8, n=12):
    """Coverage (0..1) of shapes over the window, by filling flattened outlines at ss times the size."""
    canvas = np.zeros((h * ss, w * ss), np.uint8)
    for shape in shapes:
        polys = []
        for sub in shape:
            pts = [sub[0][1]]
            for op in sub[1:]:
                if op[0] == "l":
                    pts.append(op[1])
                else:
                    p0 = np.array(pts[-1]); p1, p2, p3 = (np.array(v) for v in op[1:])
                    for t in np.linspace(0, 1, n + 1)[1:]:
                        pts.append(tuple((1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t * t * p2 + t ** 3 * p3))
            polys.append(np.round((np.array(pts) - (x0, y0)) * ss).astype(np.int32))
        layer = np.zeros_like(canvas)
        cv2.fillPoly(layer, polys, 1)                       # even-odd inside one letter: counters stay open
        canvas |= layer
    return cv2.resize(canvas.astype(np.float32), (w, h), interpolation=cv2.INTER_AREA)


def mismatch(shapes, field):
    """Sum of absolute coverage differences between the shapes and the picture, relative to the ink."""
    xs = [p[0] for sh in shapes for sub in sh for op in sub for p in op[1:]]
    ys = [p[1] for sh in shapes for sub in sh for op in sub for p in op[1:]]
    x0, y0, x1, y1 = int(min(xs)) - 6, int(min(ys)) - 6, int(max(xs)) + 7, int(max(ys)) + 7
    target = field[y0:y1, x0:x1]
    return float(np.abs(raster(shapes, x0, y0, x1 - x0, y1 - y0) - target).sum() / max(target.sum(), 1e-6))


# ---- slanted text: stand the picture upright, set upright letters, lean them back ----------------
def unshear(field, s, base):
    """Slide the rows of field sideways so that strokes leaning s px to the right per px of height
    stand upright. Row base (pixel k spans k..k+1) stays where it is."""
    M = np.float32([[1, s, s * (0.5 - base)], [0, 1, 0]])
    return cv2.warpAffine(field, M, (field.shape[1], field.shape[0]), flags=cv2.INTER_CUBIC)


def best_shear(field, base, lo=0.0, hi=0.6, step=0.005):
    """The lean at which the upright stems of field line up best (sharpest column profile)."""
    best = None
    for s in np.arange(lo, hi, step):
        m = float((np.diff(unshear(field, s, base).sum(0)) ** 2).sum())
        if best is None or m > best[0]: best = (m, float(s))
    return best[1]


def shear(shapes, s, base):
    """Lean upright shapes s px to the right per px of height; the line y = base stays where it is."""
    return [[[(op[0],) + tuple((p[0] + s * (base - p[1]), p[1]) for p in op[1:]) for op in sub] for sub in sh] for sh in shapes]
