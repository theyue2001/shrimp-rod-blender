"""Sub-pixel boundary points of a soft mask and a rounded-rectangle fit."""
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
