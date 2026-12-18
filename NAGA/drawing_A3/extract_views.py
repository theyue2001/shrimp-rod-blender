# -*- coding: utf-8 -*-
"""Extract drawing geometry of the NAGA handle from ../naga_shrimp_rod.blend.

Run headless (reads the .blend, never saves it):
    blender -b --factory-startup ../naga_shrimp_rod.blend --python extract_views.py
    (add  -- --no-render  to skip the shaded 3D view)
Writes, next to this script:
    views.json        outline of the turned parts, visible edges of the scale lattice (main view / view turned 90 deg),
                      B-B section loops (plane y = 0) with the lattice seen behind the cut
    perspective.png   shaded grey with black Freestyle edges on white (handle only)

Model axes: rod along +X, camera-facing side -Y, up +Z.  u = x - X0 (X0 = front end of the ferrule).
Main view : seen from -Y, paper (u, z).
90 deg    : seen from +Z, paper (u, y)  (first-angle projection: placed below the main view).
Section   : cutting plane y = 0, seen from -Y, paper (u, z).

Where the lines come from
  turned parts   the (x, r) profile is read back from the first meridian of each lathe mesh; in a side view only
                 the largest radius at each x is visible, so the outline is the upper envelope of all profiles and
                 a cross line is drawn where that envelope jumps, has a corner, or changes part.
  scale lattice  occluding contours of the frame mesh: zero set of (shading normal . view direction), interpolated
                 inside the triangles, then a ray is cast from every contour point towards the viewer (BVH of the
                 frame and the inner tube) and only the unobstructed runs are kept.
  section        bmesh.ops.bisect_plane on the frame mesh; profile polygons for the turned parts.
"""
import bpy, bmesh, json, math, os, sys, time
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
GEN = os.path.join(ROOT, "naga_rod_generator.py")
OUT_JSON = os.path.join(HERE, "views.json")
OUT_PNG = os.path.join(HERE, "perspective.png")
PERSP_RES = (2700, 1800)
PRE = "NG_A_"
T0 = time.time()

# generator functions only (main() does not run: no RUN_CONFIG, __name__ != "__main__")
gen = {"__name__": "naga_rod_generator_lib"}
exec(compile(open(GEN, encoding="utf-8").read(), GEN, "exec"), gen)
P = dict(gen["PARAMS"])
seg = gen["rod_layout"](P)
R_outer, R_mid, R_end, rho = gen["barrel_functions"](P, seg)

LATHE = ["FrontCone_Ferrule", "ConeLip_Gold", "FrontBand_Gold", "InnerTube", "RearBand_Gold", "ButtCap", "CapButton_Gold"]
OUTER = ["FrontCone_Ferrule", "ConeLip_Gold", "FrontBand_Gold", "RearBand_Gold", "ButtCap", "CapButton_Gold"]
FRAME = "ScaleFrame"
HANDLE = LATHE + [FRAME]


def log(*a):
    print("[EXTRACT %5.1fs]" % (time.time() - T0), *a)
    sys.stdout.flush()


def obj(suffix):
    return bpy.data.objects[PRE + suffix]


def world_co(ob):
    me = ob.data
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    M = np.array(ob.matrix_world)
    return co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]


def triangles(ob):
    me = ob.data
    me.calc_loop_triangles()
    t = np.empty(len(me.loop_triangles) * 3, dtype=np.int32)
    me.loop_triangles.foreach_get("vertices", t)
    return t.reshape(-1, 3)


X0 = float(world_co(obj("FrontCone_Ferrule"))[:, 0].min())
assert abs(X0 - seg["ferrule"][0]) < 1e-3, "the saved model does not match the generator defaults"


# ------------------------------------------------------------------ profiles of the turned parts
def lathe_profile(ob):
    """(u, r) polyline of a lathe mesh, read from its first meridian (vertices are stored ring by ring)."""
    V = world_co(ob)
    sel = (np.abs(V[:, 2]) < 1e-5) & (V[:, 1] <= 1e-6)
    pts = [(float(x) - X0, float(max(-y, 0.0))) for x, y, z in V[sel]]
    out = [pts[0]]
    for p in pts[1:]:
        if math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > 1e-6:
            out.append(p)
    closed = out[0][1] > 1e-6 and out[-1][1] > 1e-6
    return out, closed


profiles = {}
for name in LATHE:
    pts, closed = lathe_profile(obj(name))
    profiles[name] = {"pts": [[round(u, 5), round(r, 5)] for u, r in pts], "closed": closed}
    log("profile %-18s %3d pts closed=%s u=%.3f..%.3f rmax=%.3f" % (
        name, len(pts), closed, min(p[0] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)))

# ------------------------------------------------------------------ frame mesh
frame = obj(FRAME)
FV = world_co(frame)
FT = triangles(frame)
me = frame.data
nl = len(me.loops)
lv = np.empty(nl, dtype=np.int32)
me.loops.foreach_get("vertex_index", lv)
cn = np.empty(nl * 3, dtype=np.float32)
me.corner_normals.foreach_get("vector", cn)
FN = np.zeros((len(FV), 3))
FN[lv] = cn.reshape(nl, 3)                                   # custom normals were set per vertex
Rm = np.array(frame.matrix_world)[:3, :3]
FN = FN @ np.linalg.inv(Rm)                                  # (R^-1)^T applied to row vectors
FN /= np.maximum(np.linalg.norm(FN, axis=1), 1e-12)[:, None]
fr = np.hypot(FV[:, 1], FV[:, 2])
UF0, UF1 = float(FV[:, 0].min()) - X0, float(FV[:, 0].max()) - X0
assert abs(UF0 - (seg["frame"][0] - X0)) < 1e-3 and abs(UF1 - (seg["frame"][1] - X0)) < 1e-3
assert abs(fr.max() - R_mid) < 1e-3, "frame radius differs from the generator defaults"
# sanity of the shading normals: on the untouched outer surface they must be radial
top = fr > R_outer(FV[:, 0]) - 1e-4
rad = np.stack([np.zeros(top.sum()), FV[top, 1] / fr[top], FV[top, 2] / fr[top]], axis=1)
dev = float(np.degrees(np.arccos(np.clip((FN[top] * rad).sum(1), -1, 1))).max())
log("frame: %d verts, %d tris, u %.3f..%.3f, r %.3f..%.3f, normal deviation on the outer face %.2f deg" % (
    len(FV), len(FT), UF0, UF1, fr.min(), fr.max(), dev))
assert dev < 3.0, "custom normals not available"

c_o = P["EDGE_FILLET_OUTER"]


def frame_r(x):
    """Outer radius of the frame including the rounded end edges (generator formula; checked against the mesh)."""
    x = np.asarray(x, dtype=float)
    s = np.clip(np.minimum(x - seg["frame"][0], seg["frame"][1] - x), 0.0, c_o)
    q = c_o - s
    return R_outer(x) - (c_o - np.sqrt(np.maximum(c_o * c_o - q * q, 0.0)))


over = float((fr - frame_r(FV[:, 0])).max())
assert over < 2e-3, "frame mesh sticks out of the analytic profile by %.4f" % over
xs = np.concatenate([seg["frame"][0] + c_o * (1 - np.cos(np.radians(np.linspace(0, 90, 7)))),
                     np.linspace(seg["frame"][0] + c_o, seg["frame"][1] - c_o, 181)[1:-1],
                     seg["frame"][1] - c_o * (1 - np.cos(np.radians(np.linspace(90, 0, 7))))])
frame_profile = [[round(float(x) - X0, 5), round(float(r), 5)] for x, r in zip(xs, frame_r(xs))]


# ------------------------------------------------------------------ outline of the turned parts (upper envelope)
def polygon(name):
    return [tuple(p) for p in profiles[name]["pts"]]          # open profiles start / end on the axis: closing edge = axis


ENV_PARTS = {n: polygon(n) for n in OUTER}
ENV_PARTS["__frame__"] = [(frame_profile[0][0], 0.0)] + [tuple(p) for p in frame_profile] + [(frame_profile[-1][0], 0.0)]


def upper_r(poly, x):
    best = None
    n = len(poly)
    for i in range(n):
        (xa, ra), (xb, rb) = poly[i], poly[(i + 1) % n]
        if (xa - x) * (xb - x) < 0.0:
            r = ra + (rb - ra) * (x - xa) / (xb - xa)
            if best is None or r > best:
                best = r
    return best


bx = sorted(x for poly in ENV_PARTS.values() for x, r in poly)
brk = [bx[0]]
for x in bx[1:]:
    if x - brk[-1] > 2e-4:
        brk.append(x)
pieces = []                                                   # (part, ua, ra, ub, rb), envelope is linear inside
for xa, xb in zip(brk, brk[1:]):
    w = xb - xa
    x1, x2 = xa + 0.05 * w, xb - 0.05 * w
    lines = {}
    for name, poly in ENV_PARTS.items():
        r1, r2 = upper_r(poly, x1), upper_r(poly, x2)
        if r1 is None or r2 is None:
            continue
        k = (r2 - r1) / (x2 - x1)
        lines[name] = (r1 - k * (x1 - xa), r2 + k * (xb - x2))
    if not lines:
        continue
    na = max(lines, key=lambda n: lines[n][0])
    nb = max(lines, key=lambda n: lines[n][1])
    if na == nb:
        pieces.append((na, xa, lines[na][0], xb, lines[na][1]))
    else:                                                     # the two straight lines cross inside the interval
        (a0, a1), (b0, b1) = lines[na], lines[nb]
        t = (a0 - b0) / ((a0 - b0) - (a1 - b1))
        xm = xa + t * w
        rm = a0 + (a1 - a0) * t
        pieces.append((na, xa, a0, xm, rm))
        pieces.append((nb, xm, rm, xb, b1))

limb, cross = [], []                                          # limb polylines [(u, r)], cross lines (u, r, kind)
cur = None
for i, (name, xa, ra, xb, rb) in enumerate(pieces):
    prev = pieces[i - 1] if i else None
    if prev is None or abs(prev[3] - xa) > 1e-3:
        cross.append((xa, ra, "end"))
        cur = None
    else:
        pn, _, _, pxb, prb = prev
        if abs(prb - ra) > 1e-4:
            if not (pn == "__frame__" and name == "__frame__"):
                cross.append((xa, max(prb, ra), "step"))
            cur = None
        else:
            a1 = math.atan2(prb - prev[2], pxb - prev[1])
            a2 = math.atan2(rb - ra, xb - xa)
            if pn != name:
                cross.append((xa, ra, "joint"))
                cur = None
            elif abs(a2 - a1) > math.radians(25.0) and name != "__frame__":
                cross.append((xa, ra, "crease"))
    if name == "__frame__":
        cur = None
    else:
        if cur is None:
            cur = [(xa, ra)]
            limb.append(cur)
        cur.append((xb, rb))
    if i == len(pieces) - 1 or abs(pieces[i + 1][1] - xb) > 1e-3:
        cross.append((xb, rb, "end"))
# a V groove gives three creases 0.15 apart: keep the bottom one only
cross.sort()
keep, i = [], 0
while i < len(cross):
    j = i
    while j + 1 < len(cross) and cross[j + 1][0] - cross[j][0] < 0.2 and cross[j + 1][2] == "crease" and cross[i][2] == "crease":
        j += 1
    grp = cross[i:j + 1]
    if len(grp) >= 3:
        keep.append(min(grp, key=lambda c: c[1]))
    else:
        keep += grp
    i = j + 1
cross = [c for c in keep if c[1] > 0.05]
limb_out = [[[round(u, 5), round(r, 5)] for u, r in pl] for pl in limb]
cross_out = [[round(u, 5), round(r, 5), k] for u, r, k in cross]
log("envelope: %d pieces, %d limb polylines, %d cross lines" % (len(pieces), len(limb), len(cross)))
for c in cross_out:
    log("   cross u=%8.3f r=%.3f %s" % tuple(c))


# ------------------------------------------------------------------ occluders
def bvh_of(names):
    vs, ts, off = [], [], 0
    for n in names:
        V = world_co(obj(n))
        vs.append(V)
        ts.append(triangles(obj(n)) + off)
        off += len(V)
    return BVHTree.FromPolygons(np.concatenate(vs).tolist(), np.concatenate(ts).tolist(), all_triangles=True)


BVH_FRAME = BVHTree.FromPolygons(FV.tolist(), FT.tolist(), all_triangles=True)
BVH_TUBE = bvh_of(["InnerTube"])
BVH_FIT = bvh_of(OUTER)
log("BVH trees ready")


def unobstructed(Pts, Nrm, v, trees, eps=0.02, limit=None, skip=0.0):
    """True where a ray from the point (lifted eps along its normal) towards the viewer hits nothing.
    skip: the first `skip` mm of the ray are not tested.  A contour point sits on a rounded strut edge and the
    ray leaves it tangentially; near the round end of an opening it runs along the faceted fillet at a grazing
    angle and would report a false hit against the facets of its own edge."""
    out = np.zeros(len(Pts), dtype=bool)
    vv = Vector(v)
    O = Pts + Nrm * eps + np.asarray(v, dtype=float) * skip
    for i in range(len(Pts)):
        d = 1.0e6 if limit is None else float(limit[i]) - skip
        if d <= 0.0:
            continue
        o = Vector(O[i])
        for t in trees:
            if t.ray_cast(o, vv, d)[0] is not None:
                break
        else:
            out[i] = True
    return out


# ------------------------------------------------------------------ occluding contours of the frame
def contours(v):
    """Zero set of N.v on the frame mesh: unique points (on mesh edges), their normals, segments."""
    g = FN @ np.asarray(v, dtype=float)
    g[np.abs(g) < 1e-7] = 1e-7
    gt = g[FT]
    sg = gt > 0
    mixed = sg.any(1) & ~sg.all(1)
    T, sg = FT[mixed], sg[mixed]
    m = len(T)
    odd_pos = sg.sum(1) == 1
    k = (sg == odd_pos[:, None]).argmax(1)                    # the vertex on its own side
    ar = np.arange(m)
    a, b, c = T[ar, k], T[ar, (k + 1) % 3], T[ar, (k + 2) % 3]
    nv = len(FV)
    key = np.concatenate([np.minimum(a, b).astype(np.int64) * nv + np.maximum(a, b),
                          np.minimum(a, c).astype(np.int64) * nv + np.maximum(a, c)])
    uniq, first, inv = np.unique(key, return_index=True, return_inverse=True)
    ia = np.concatenate([a, a])[first]
    ib = np.concatenate([b, c])[first]
    t = (g[ia] / (g[ia] - g[ib]))[:, None]
    Pts = FV[ia] + t * (FV[ib] - FV[ia])
    Nrm = FN[ia] + t * (FN[ib] - FN[ia])
    Nrm /= np.maximum(np.linalg.norm(Nrm, axis=1), 1e-12)[:, None]
    segs = np.stack([inv[:m], inv[m:]], axis=1)
    return Pts, Nrm, segs


def chain(npts, segs):
    nb = [[] for _ in range(npts)]
    for a, b in segs.tolist():
        if a != b:
            nb[a].append(b)
            nb[b].append(a)
    seen = np.zeros(npts, dtype=bool)
    out = []
    order = sorted(range(npts), key=lambda i: len(nb[i]))    # open ends first
    for s in order:
        if seen[s] or not nb[s]:
            continue
        ch = [s]
        seen[s] = True
        prev, cur = -1, s
        while True:
            nxt = [n for n in nb[cur] if n != prev and not seen[n]]
            if not nxt:
                if len(ch) > 2 and s in nb[cur]:
                    ch.append(s)                              # closed loop
                break
            prev, cur = cur, nxt[0]
            seen[cur] = True
            ch.append(cur)
        out.append(ch)
    return out


def rdp(pts, tol):
    n = len(pts)
    if n < 3:
        return pts
    keep = np.zeros(n, dtype=bool)
    keep[0] = keep[-1] = True
    stack = [(0, n - 1)]
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        d0 = pts[b] - pts[a]
        L = math.hypot(d0[0], d0[1])
        q = pts[a + 1:b] - pts[a]
        d = np.hypot(q[:, 0], q[:, 1]) if L < 1e-12 else np.abs(q[:, 0] * d0[1] - q[:, 1] * d0[0]) / L
        i = int(d.argmax())
        if d[i] > tol:
            kk = a + 1 + i
            keep[kk] = True
            stack.append((a, kk))
            stack.append((kk, b))
    return pts[keep]


def runs_of(chains, ok, cls, paper, min_len=0.3):
    """Split chains into runs of consecutive points that are ok and of one class; return {class: [polyline]}."""
    out = {}
    for ch in chains:
        cur, cur_c = [], None
        for i in ch + [None]:
            good = i is not None and ok[i]
            c = cls[i] if good else None
            if good and (cur_c is None or c == cur_c):
                cur.append(i)
                cur_c = c
                continue
            if len(cur) >= 2:
                pl = paper[cur]
                length = float(np.hypot(*np.diff(pl, axis=0).T).sum())
                if length > min_len:
                    out.setdefault(cur_c, []).append(np.round(rdp(pl, 0.004), 4).tolist())
            cur, cur_c = ([i], c) if good else ([], None)
    return out


SKIP = 0.5
for a_ in sys.argv:
    if a_.startswith("--skip="):
        SKIP = float(a_.split("=", 1)[1])
VIEWS = {"front": {"v": (0.0, -1.0, 0.0), "w": (0.0, 0.0, 1.0)},      # v towards the viewer, w = paper up
         "top": {"v": (0.0, 0.0, 1.0), "w": (0.0, 1.0, 0.0)}}
views = {}
for vname, vw in VIEWS.items():
    v, w = np.array(vw["v"]), np.array(vw["w"])
    Pts, Nrm, segs = contours(v)
    ok = unobstructed(Pts, Nrm, v, [BVH_FRAME, BVH_TUBE], skip=SKIP)
    depth = Pts @ v
    cls = np.where(depth > -0.02, "near", "far")
    paper = np.stack([Pts[:, 0] - X0, Pts @ w], axis=1)
    # outline of the whole frame (drawn with the thick line): upper envelope of all visible contour segments,
    # rasterised every 0.01 mm of u.  Where one contour passes behind another the visible run stops up to one
    # mesh segment short, which leaves a notch narrower than 0.5 mm in the envelope: those are closed.
    FB, KC = 0.01, 25
    nfb = int(round((UF1 - UF0) / FB)) + 1
    sv = ok[segs[:, 0]] & ok[segs[:, 1]]
    SA, SB = paper[segs[sv, 0]], paper[segs[sv, 1]]
    outline = []
    for sgn in (1.0, -1.0):
        ha, hb = sgn * SA[:, 1], sgn * SB[:, 1]
        n = np.ceil(np.maximum(np.abs(SB[:, 0] - SA[:, 0]), np.abs(hb - ha)) / FB).astype(np.int64) + 2
        rep = np.repeat(np.arange(len(SA)), n)
        t = (np.arange(n.sum()) - (np.cumsum(n) - n)[rep]) / (n[rep] - 1.0)
        uu = SA[rep, 0] + t * (SB[rep, 0] - SA[rep, 0])
        hh = ha[rep] + t * (hb[rep] - ha[rep])
        b = np.clip(np.round((uu - UF0) / FB).astype(np.int64), 0, nfb - 1)
        env = np.full(nfb, -np.inf)
        np.maximum.at(env, b, hh)
        good = np.isfinite(env)
        env = np.interp(np.arange(nfb), np.nonzero(good)[0], env[good])
        win = np.lib.stride_tricks.sliding_window_view
        dil = win(np.pad(env, KC, mode="edge"), 2 * KC + 1).max(1)
        clo = win(np.pad(dil, KC, mode="edge"), 2 * KC + 1).min(1)
        inner = (np.arange(nfb) > 2 * KC) & (np.arange(nfb) < nfb - 2 * KC)
        env = np.where(inner & (clo - env > 0.05), clo, env)
        pl = np.stack([UF0 + FB * np.arange(nfb), sgn * env], axis=1)
        outline.append(np.round(rdp(pl, 0.004), 4).tolist())
    chs = chain(len(Pts), segs)
    rr = runs_of(chs, ok, cls, paper)
    # inner tube: its two limb lines, seen through the openings
    tp = profiles["InnerTube"]["pts"]
    rt = max(p[1] for p in tp)
    ut = np.arange(min(p[0] for p in tp), max(p[0] for p in tp) + 1e-9, 0.04)
    tube = []
    for sgn in (1.0, -1.0):
        TP = np.stack([ut + X0, sgn * rt * w[1] + 0 * ut, sgn * rt * w[2] + 0 * ut], axis=1)
        TN = np.tile(sgn * w, (len(ut), 1))
        okt = unobstructed(TP, TN, v, [BVH_FRAME, BVH_FIT], eps=0.03)
        i = 0
        while i < len(ut):
            if not okt[i]:
                i += 1
                continue
            j = i
            while j + 1 < len(ut) and okt[j + 1]:
                j += 1
            if j > i:
                tube.append([round(float(ut[i]), 4), round(float(ut[j]), 4), sgn * rt])
            i = j + 1
    views[vname] = {"outline": outline, "near": rr.get("near", []), "far": rr.get("far", []), "tube": tube}
    log("view %-5s contour pts %d, segments %d, chains %d, visible pts %d -> outline %d polylines, near runs %d (%d pts), far runs %d (%d pts), tube pieces %d" % (
        vname, len(Pts), len(segs), len(chs), int(ok.sum()), len(outline), len(rr.get("near", [])),
        sum(len(r) for r in rr.get("near", [])), len(rr.get("far", [])), sum(len(r) for r in rr.get("far", [])), len(tube)))

# ------------------------------------------------------------------ section B-B (plane y = 0, seen from -Y)
bm = bmesh.new()
bm.from_mesh(frame.data)
bm.transform(frame.matrix_world)
res = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-6,
                             plane_co=(0.0, 0.0, 0.0), plane_no=(0.0, 1.0, 0.0))
cut = [e for e in res["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
adj = {}
for e in cut:
    a, b = e.verts
    adj.setdefault(a, []).append(b)
    adj.setdefault(b, []).append(a)
used, sec_loops, n_open = set(), [], 0
for s in list(adj):
    if s in used:
        continue
    ch = [s]
    used.add(s)
    prev, cur = None, s
    while True:
        nxt = [n for n in adj[cur] if n is not prev and n not in used]
        if not nxt:
            break
        prev, cur = cur, nxt[0]
        used.add(cur)
        ch.append(cur)
    closed = s in adj[cur] and len(ch) >= 3
    n_open += 0 if closed else 1
    pl = np.array([[q.co.x - X0, q.co.z] for q in ch])
    if closed:
        pl = np.vstack([pl, pl[:1]])
    sec_loops.append({"closed": closed, "pts": np.round(rdp(pl, 0.003), 4).tolist()})
bm.free()
log("section: frame loops %d (open %d)" % (len(sec_loops), n_open))

v = np.array(VIEWS["front"]["v"])
w = np.array(VIEWS["front"]["w"])
Pts, Nrm, segs = contours(v)
behind = Pts[:, 1] > 0.01                                        # far half only
lim = np.where(behind, Pts[:, 1] - 0.03, 0.0)                    # the ray stops at the cutting plane
ok = unobstructed(Pts, Nrm, v, [BVH_FRAME, BVH_TUBE, BVH_FIT], limit=lim, skip=SKIP) & behind
paper = np.stack([Pts[:, 0] - X0, Pts @ w], axis=1)
rr = runs_of(chain(len(Pts), segs), ok, np.full(len(Pts), "beyond"), paper)
beyond = rr.get("beyond", [])
log("section: lattice behind the cut %d runs (%d pts)" % (len(beyond), sum(len(r) for r in beyond)))

# ------------------------------------------------------------------ lattice layout (same code that built the frame)
cols, pitch, depth_a, dth = gen["scale_arcs"](P, seg)
xl0, xl1 = seg["lattice"]
ncol = int(P["SCALE_COLUMNS"])
# junction rows every dth / 2: row A = the row facing the main view (phase), row B = half a scale further
row_a = [round(xl0 - X0 + (j + 1) * pitch, 4) for j in range(0, ncol - 1, 2)]
row_b = [round(xl0 - X0 + j * pitch, 4) for j in range(2, ncol, 2)]
assert abs(P["PATTERN_PHASE"]) < 1e-9 and P["SCALE_DIRECTION"] >= 0 and abs(P["SCALE_OVERLAP"] - 1.0) < 1e-9

data = {
    "source": bpy.data.filepath,
    "X0": X0,
    "segments_u": {k: [round(v_[0] - X0, 4), round(v_[1] - X0, 4)] for k, v_ in seg.items() if isinstance(v_, tuple) and k != "blank"},
    "total": round(seg["total"] - X0, 4),
    "profiles": profiles,
    "frame_profile": frame_profile,
    "limb": limb_out,
    "cross": cross_out,
    "views": views,
    "section": {"frame": sec_loops, "frame_open": n_open, "beyond": beyond},
    "lattice": {"pitch": round(pitch, 5), "arc_depth": round(depth_a, 5), "dtheta_deg": round(math.degrees(dth), 4),
                "row_a": row_a, "row_b": row_b, "columns": ncol, "around": int(P["SCALES_AROUND"]),
                "openings": int(P["SCALES_AROUND"]) * (ncol + 1)},
    "barrel": {"R_mid": R_mid, "R_end": R_end, "arc_radius": rho},
    "params": {k: P[k] for k in ("OUTER_DIAMETER", "BARREL_END_DIAMETER", "WALL_THICKNESS", "FRAME_LENGTH", "COLLAR_WIDTH",
                                 "SCALES_AROUND", "SCALE_COLUMNS", "STRUT_WIDTH", "JUNCTION_BLEND", "EDGE_FILLET_OUTER",
                                 "EDGE_FILLET_INNER", "INNER_TUBE_DIAMETER", "BAND_PROUD", "FRONT_GOLD_WIDTH",
                                 "REAR_GOLD_WIDTH", "GOLD_BAND_THICKNESS", "CONE_BAND_LENGTH", "CONE_LENGTH",
                                 "FERRULE_LENGTH", "FERRULE_DIAMETER", "CAP_LENGTH", "CAP_END_RADIUS", "CAP_BUTTON_DIAMETER")},
}
with open(OUT_JSON, "w", encoding="utf-8") as fh:
    json.dump(data, fh)
log("wrote", OUT_JSON, "%.1f kB" % (os.path.getsize(OUT_JSON) / 1024.0))
if "--no-render" in sys.argv:
    raise SystemExit(0)

# ------------------------------------------------------------------ shaded 3D view (grey, black Freestyle edges)
sc = bpy.context.scene
handle_names = {PRE + n for n in HANDLE}
for o in sc.objects:
    if o.type == "MESH":
        o.hide_render = o.name not in handle_names
    elif o.type in ("LIGHT", "FONT", "CURVE"):
        o.hide_render = True
grey = bpy.data.materials.new("DRW_Grey")
grey.use_nodes = True
bsdf = next(n for n in grey.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
bsdf.inputs["Base Color"].default_value = (0.50, 0.52, 0.58, 1.0)
bsdf.inputs["Metallic"].default_value = 0.0
bsdf.inputs["Roughness"].default_value = 0.55
vl = sc.view_layers[0]
vl.material_override = grey
world = bpy.data.worlds.new("DRW_World")
world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs["Color"].default_value = (1, 1, 1, 1)
# pure white behind the part for the camera, a dimmer sky for lighting so the body reads mid-grey
lp = world.node_tree.nodes.new("ShaderNodeLightPath")
mad = world.node_tree.nodes.new("ShaderNodeMath")
mad.operation = "MULTIPLY_ADD"
mad.inputs[1].default_value = 0.62
mad.inputs[2].default_value = 0.38
world.node_tree.links.new(lp.outputs["Is Camera Ray"], mad.inputs[0])
world.node_tree.links.new(mad.outputs[0], bg.inputs["Strength"])
sc.world = world
try:
    sc.render.engine = "CYCLES"
except TypeError as exc:
    print("engine:", exc)
sc.cycles.samples = 96
sc.cycles.use_denoising = True
sc.cycles.device = "CPU"
sc.render.film_transparent = False
try:
    sc.view_settings.view_transform = "Standard"
except TypeError:
    pass
sc.view_settings.look = "None"
sc.render.resolution_x, sc.render.resolution_y = PERSP_RES
sc.render.resolution_percentage = 100
USE_FS = "--no-freestyle" not in sys.argv
sc.render.use_freestyle = USE_FS
if USE_FS:
    sc.render.line_thickness_mode = "ABSOLUTE"
    sc.render.line_thickness = 1.0
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    fs.crease_angle = math.radians(140.0)
    fs.use_smoothness = True
    fs.use_culling = True
    ls = fs.linesets[0] if len(fs.linesets) else fs.linesets.new("Lines")
    ls.select_by_visibility = True
    ls.visibility = "VISIBLE"
    ls.select_by_edge_types = True
    ls.select_silhouette = True
    ls.select_border = True
    ls.select_crease = True
    ls.select_external_contour = True
    ls.linestyle.color = (0.0, 0.0, 0.0)
    ls.linestyle.thickness = 3.5

# camera: from the ferrule side, in front and above; handle runs lower-left -> upper-right on the image
TOTAL = seg["total"] - X0
target = Vector((X0 + TOTAL / 2.0, 0.0, 0.0))
d = Vector((-0.55, -0.80, 0.42)).normalized()
cam_data = bpy.data.cameras.new("DRW_Cam")
cam_data.lens = 85.0
cam_data.sensor_fit = "AUTO"
cam_data.clip_start = 1.0
cam_data.clip_end = 100000.0
cam_data.dof.use_dof = False
cam = bpy.data.objects.new("DRW_Cam", cam_data)
sc.collection.objects.link(cam)
sc.camera = cam
TARGET_ANGLE = math.radians(30.0)       # image angle of the rod axis (from +image-x, counter-clockwise)


def place(dist, roll):
    eye = target + d * dist
    f = (target - eye).normalized()
    r = f.cross(Vector((0, 0, 1))).normalized()
    up = r.cross(f)
    rot = Matrix((r, up, -f)).transposed()               # camera looks down its -Z
    rot = rot @ Matrix.Rotation(roll, 3, "Z")
    cam.matrix_world = Matrix.Translation(eye) @ rot.to_4x4()
    bpy.context.view_layer.update()


def axis_angle_on_image():
    a = world_to_camera_view(sc, cam, Vector((X0, 0, 0)))
    b = world_to_camera_view(sc, cam, Vector((X0 + TOTAL, 0, 0)))
    ax = (b.x - a.x) * PERSP_RES[0]
    ay = (b.y - a.y) * PERSP_RES[1]
    return math.atan2(ay, ax)


def wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


roll = 0.0
place(600.0, roll)
for _ in range(6):                       # rolling the camera by +a turns the image content by -a
    roll += wrap(axis_angle_on_image() - TARGET_ANGLE)
    place(600.0, roll)
samples = []
for name in OUTER + [FRAME]:
    V = world_co(obj(name))
    step = max(1, len(V) // 600)
    samples += [Vector(p) for p in V[::step]]
dist = 600.0
for _ in range(8):
    place(dist, roll)
    pts = [world_to_camera_view(sc, cam, p) for p in samples]
    xs_ = [p.x for p in pts]
    ys_ = [p.y for p in pts]
    span = max(max(xs_) - min(xs_), max(ys_) - min(ys_))
    dist *= span / 0.88
place(dist, roll)
pts = [world_to_camera_view(sc, cam, p) for p in samples]
cam_data.shift_x = ((max(p.x for p in pts) + min(p.x for p in pts)) / 2 - 0.5) * (PERSP_RES[0] / max(PERSP_RES))
cam_data.shift_y = ((max(p.y for p in pts) + min(p.y for p in pts)) / 2 - 0.5) * (PERSP_RES[1] / max(PERSP_RES))
sun_data = bpy.data.lights.new("DRW_Sun", "SUN")
sun_data.energy = 1.6
sun_data.angle = math.radians(25.0)
sun = bpy.data.objects.new("DRW_Sun", sun_data)
sc.collection.objects.link(sun)
sun.matrix_world = cam.matrix_world @ Matrix.Rotation(math.radians(-35.0), 4, "X") @ Matrix.Rotation(math.radians(-25.0), 4, "Y")
log("camera dist %.1f roll %.1f deg, axis angle %.1f deg, freestyle %s" % (
    dist, math.degrees(roll), math.degrees(axis_angle_on_image()), USE_FS))
sc.render.filepath = OUT_PNG
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
bpy.ops.render.render(write_still=True)
log("wrote", OUT_PNG)
