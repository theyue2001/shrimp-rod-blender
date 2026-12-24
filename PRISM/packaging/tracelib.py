"""Trace a soft coverage field (0..1) into Bezier outlines with potrace."""
import numpy as np
import cv2
import potrace


def trace(field, scale=4, thr=0.5, turd=None, alphamax=1.0, opttol=0.2, origin=(0.0, 0.0), blur=0.0):
    """field: 2-D float array, 1 = inside. Returns a list of shapes; each shape is a list of closed
    sub-paths (outer contour first, then its holes); a sub-path is [("m", p), ("l", p) | ("c", p1, p2, p3), ...]
    in source-pixel coordinates (pixel k spans k..k+1), shifted by origin."""
    f = field.astype(np.float32)
    if scale != 1:
        f = cv2.resize(f, (f.shape[1] * scale, f.shape[0] * scale), interpolation=cv2.INTER_CUBIC)
    if blur:
        f = cv2.GaussianBlur(f, (0, 0), blur * scale)
    bm = potrace.Bitmap(f <= thr)          # potracer fills the False pixels
    if turd is None:
        turd = 2 * scale * scale
    plist = bm.trace(turdsize=turd, alphamax=alphamax, opticurve=True, opttolerance=opttol)
    ox, oy = origin
    P = lambda p: (p.x / scale + ox, p.y / scale + oy)
    outers, holes = [], []
    for curve in plist:
        sub = [("m", P(curve.start_point))]
        pts = [P(curve.start_point)]
        for s in curve.segments:
            if s.is_corner:
                sub.append(("l", P(s.c))); sub.append(("l", P(s.end_point))); pts += [P(s.c), P(s.end_point)]
            else:
                sub.append(("c", P(s.c1), P(s.c2), P(s.end_point))); pts.append(P(s.end_point))
        area = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts))) / 2
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        (outers if area > 0 else holes).append((sub, abs(area), (min(xs), min(ys), max(xs), max(ys))))
    # a hole belongs to the smallest outer contour whose box contains it
    shapes = [[o[0]] for o in outers]
    for sub, area, b in holes:
        best = None
        for i, (_, oa, ob) in enumerate(outers):
            if oa > area and ob[0] <= b[0] and ob[1] <= b[1] and ob[2] >= b[2] and ob[3] >= b[3]:
                if best is None or oa < outers[best][1]: best = i
        if best is not None:
            shapes[best].append(sub)
    order = sorted(range(len(shapes)), key=lambda i: (outers[i][2][0], outers[i][2][1]))
    shapes = [shapes[i] for i in order]
    return shapes


def bbox(shape):
    xs, ys = [], []
    for sub in shape:
        for op in sub:
            for p in op[1:]:
                xs.append(p[0]); ys.append(p[1])
    return min(xs), min(ys), max(xs), max(ys)


def node_count(shapes):
    return sum(len(sub) for sh in shapes for sub in sh)
