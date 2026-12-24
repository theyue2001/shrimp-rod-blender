"""Sub-pixel boundary points of a soft mask, and fits of lines and rounded rectangles to them."""
import numpy as np
from scipy.optimize import least_squares


def boundary_points(f, thr=0.5):
    """Points where field f (0..1, pixel centres at integer + 0.5) crosses thr, along rows and columns."""
    pts = []
    a = f[:, :-1] - thr; b = f[:, 1:] - thr
    ys, xs = np.where((a * b) < 0)
    t = a[ys, xs] / (a[ys, xs] - b[ys, xs])
    pts.append(np.stack([xs + 0.5 + t, ys + 0.5], 1))
    a = f[:-1, :] - thr; b = f[1:, :] - thr
    ys, xs = np.where((a * b) < 0)
    t = a[ys, xs] / (a[ys, xs] - b[ys, xs])
    pts.append(np.stack([xs + 0.5, ys + 0.5 + t], 1))
    return np.concatenate(pts)


def span(p, origin=0.0, thr=0.5):
    """Where profile p first rises above thr and last falls below it. Pixel k spans k..k+1 and p[k] is
    the value at its centre k + 0.5; the crossings are interpolated between centres. Shifted by origin."""
    k = np.where(p > thr)[0]
    s = k[0] + 0.5 - (p[k[0]] - thr) / (p[k[0]] - p[k[0] - 1])
    e = k[-1] + 0.5 + (p[k[-1]] - thr) / (p[k[-1]] - p[k[-1] + 1])
    return origin + s, origin + e


def rrect_sdf(p, x0, y0, x1, y1, r):
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    hx, hy = (x1 - x0) / 2 - r, (y1 - y0) / 2 - r
    qx = np.abs(p[:, 0] - cx) - hx; qy = np.abs(p[:, 1] - cy) - hy
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r


def fit_rrect(pts, guess):
    res = least_squares(lambda q: rrect_sdf(pts, *q), guess, loss="soft_l1", f_scale=0.5)
    d = rrect_sdf(pts, *res.x)
    return res.x, d


def rrect4_sdf(p, x0, y0, x1, y1, rt, rb):
    """Rounded rectangle with one radius for the two top corners and one for the two bottom corners."""
    cx = (x0 + x1) / 2
    out = np.empty(len(p))
    ax = np.abs(p[:, 0] - cx); hw = (x1 - x0) / 2
    ymid = (y0 + rt + y1 - rb) / 2
    top = p[:, 1] < ymid
    for sel, r, yc, sgn in ((top, rt, y0 + rt, -1), (~top, rb, y1 - rb, 1)):
        qx = ax[sel] - (hw - r); qy = (p[sel, 1] - yc) * sgn
        out[sel] = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r
    return out


def fit_rrect4(pts, guess):
    res = least_squares(lambda q: rrect4_sdf(pts, *q), guess, loss="soft_l1", f_scale=0.5)
    return res.x, rrect4_sdf(pts, *res.x)


def fit_line(pts):
    """Least-squares line through points: (a point on it, unit direction)."""
    c = pts.mean(0); _, _, vt = np.linalg.svd(pts - c)
    return c, vt[0]


def line_error(line, pts):
    """(rms, largest) distance of the points from the line."""
    c, d = line
    r = (pts - c) @ np.array([-d[1], d[0]])
    return float(np.sqrt((r ** 2).mean())), float(np.abs(r).max())


def cross(l1, l2):
    """Intersection of two lines given as (point, direction)."""
    (p, d), (q, e) = l1, l2
    t = np.linalg.solve(np.array([d, -e]).T, q - p)
    return p + t[0] * d


def edge_line(pts, p, q, margin, tol=2.5, rounds=3):
    """Line through the boundary points lying along segment p-q. Points closer than margin to either
    end are left out (corners); the segment is laid on the new line and the band narrowed each round."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    for _ in range(rounds):
        d = (q - p) / np.linalg.norm(q - p); n = np.array([-d[1], d[0]])
        t = (pts - p) @ d; off = (pts - p) @ n
        sel = pts[(t > margin) & (t < np.linalg.norm(q - p) - margin) & (np.abs(off) < tol)]
        line = fit_line(sel)
        c, d = line
        p = c + ((p - c) @ d) * d; q = c + ((q - c) @ d) * d
        tol = max(tol * 0.7, 1.2)
    return line, sel


def flatten(shape, n=16):
    """Points along every sub-path of a shape (curves cut into n chords each)."""
    out = []
    for sub in shape:
        pts = [sub[0][1]]
        for op in sub[1:]:
            if op[0] == "l":
                pts.append(op[1])
            else:
                p0 = np.array(pts[-1]); p1, p2, p3 = (np.array(v) for v in op[1:])
                for u in np.linspace(0, 1, n + 1)[1:]:
                    pts.append(tuple((1 - u) ** 3 * p0 + 3 * (1 - u) ** 2 * u * p1 + 3 * (1 - u) * u * u * p2 + u ** 3 * p3))
        out.append(np.array(pts, float))
    return out


def outline_dist(shape, pts, n=48):
    """Signed distance of points from the outline of a one-piece shape, negative inside.
    Double precision throughout, so that a fit can difference it with small steps."""
    a = flatten(shape, n)[0]
    a = a[np.r_[True, (np.diff(a, axis=0) ** 2).sum(1) > 0]]
    b = np.roll(a, -1, 0)
    if (a[0] == a[-1]).all(): a, b = a[:-1], b[:-1]
    ab = b - a
    p = np.asarray(pts, float)[:, None, :]
    t = np.clip(((p - a) * ab).sum(2) / (ab ** 2).sum(1), 0, 1)
    d = np.sqrt(((p - (a + t[:, :, None] * ab)) ** 2).sum(2)).min(1)
    x, y = p[:, :, 0], p[:, :, 1]
    straddle = (a[:, 1] > y) != (b[:, 1] > y)
    with np.errstate(divide="ignore", invalid="ignore"):
        xi = a[:, 0] + (y - a[:, 1]) * ab[:, 0] / ab[:, 1]
    inside = (straddle & (x < xi)).sum(1) % 2 == 1
    return np.where(inside, -d, d)
