# -*- coding: utf-8 -*-
"""Visible lines of Blender meshes for engineering drawings (orthographic views, sections, shaded 3D view).

Runs inside Blender (bpy, bmesh, mathutils, numpy).  Master copy: skill a3-three-view-drawing, scripts/mesh_lines.py;
keep a copy next to the drawing scripts of each project so the project does not depend on the skill folder.

Conventions
  * every function takes x0 and returns x - x0, so all views of a part share the axial paper coordinate u
  * a view is (v, w): v = unit vector from the part towards the viewer, w = paper up;  paper = (u, p . w)
  * first-angle projection: main view seen from -Y (v = (0, -1, 0), w = +Z), the view from above (v = +Z, w = +Y)
    is placed below it

Lines of one mesh (line_segments + visible + polylines)
  feature edges  mesh edges whose two faces meet at more than `crease_deg` (ridges, rims, steps, open borders)
                 and that have at least one face turned towards the viewer
  contours       on the smooth surfaces: zero set of (corner normal . v), interpolated inside the triangles;
                 corner normals already respect sharp edges, so a contour stops where a facet ends
  visibility     one ray per segment midpoint towards the viewer against BVH trees of all occluders; the origin
                 is lifted a few microns along the normal of its front faces so it does not hit its own faces.
                 `limit` stops the rays at a cutting plane (lines seen behind a section)
Turned parts (lathe_profile + lathe_envelope)
  the generating (u, r) profile is read back from the first meridian of the lathe mesh; the side-view outline
  is the upper envelope of all profiles, with cross lines where it steps, has a corner or changes part.
"""
import math
import numpy as np
import bpy
import bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view


# ------------------------------------------------------------------ basic arrays
def world_co(ob, x0=0.0):
    me = ob.data
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    M = np.array(ob.matrix_world)
    V = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    V[:, 0] -= x0
    return V


def loop_triangles(ob):
    me = ob.data
    me.calc_loop_triangles()
    n = len(me.loop_triangles)
    tv = np.empty(n * 3, dtype=np.int32)
    tl = np.empty(n * 3, dtype=np.int32)
    tp = np.empty(n, dtype=np.int32)
    me.loop_triangles.foreach_get("vertices", tv)
    me.loop_triangles.foreach_get("loops", tl)
    me.loop_triangles.foreach_get("polygon_index", tp)
    return tv.reshape(-1, 3), tl.reshape(-1, 3), tp


def bvh_of(objs, x0=0.0):
    vs, ts, off = [], [], 0
    for ob in objs:
        V = world_co(ob, x0)
        tv, _, _ = loop_triangles(ob)
        vs.append(V)
        ts.append(tv + off)
        off += len(V)
    return BVHTree.FromPolygons(np.concatenate(vs).tolist(), np.concatenate(ts).tolist(), all_triangles=True)


def _unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=1), 1e-12)[:, None]


def mesh_data(ob, x0=0.0):
    """World-space arrays of a mesh object: vertices, polygon normals, edges with their faces, corner normals,
    loop triangles."""
    me = ob.data
    V = world_co(ob, x0)
    Nm = np.linalg.inv(np.array(ob.matrix_world)[:3, :3]).T      # normal matrix
    npoly = len(me.polygons)
    pn = np.empty(npoly * 3)
    me.polygons.foreach_get("normal", pn)
    PN = _unit(pn.reshape(-1, 3) @ Nm.T)
    lt = np.empty(npoly, dtype=np.int32)
    me.polygons.foreach_get("loop_total", lt)
    nl = len(me.loops)
    le = np.empty(nl, dtype=np.int32)
    me.loops.foreach_get("edge_index", le)
    lp = np.repeat(np.arange(npoly, dtype=np.int64), lt)
    ne = len(me.edges)
    ev = np.empty(ne * 2, dtype=np.int32)
    me.edges.foreach_get("vertices", ev)
    order = np.argsort(le, kind="stable")
    les, lps = le[order], lp[order]
    first = np.searchsorted(les, np.arange(ne))
    cnt = np.bincount(le, minlength=ne)
    EF = np.full((ne, 2), -1, dtype=np.int64)
    EF[cnt >= 1, 0] = lps[first[cnt >= 1]]
    EF[cnt >= 2, 1] = lps[first[cnt >= 2] + 1]
    cn = np.empty(nl * 3, dtype=np.float32)
    me.corner_normals.foreach_get("vector", cn)
    CN = _unit(cn.reshape(-1, 3).astype(float) @ Nm.T)
    tv, tl, tp = loop_triangles(ob)
    return {"V": V, "PN": PN, "EV": ev.reshape(-1, 2).astype(np.int64), "EF": EF, "non_manifold": int((cnt > 2).sum()),
            "CN": CN, "TV": tv, "TL": tl, "TP": tp}


# ------------------------------------------------------------------ candidate lines of one view
def line_segments(md, v, crease_deg=12.0, groups=None):
    """Feature edges with a front face + contour pieces of the smooth surfaces.

    groups: optional surface label per polygon (e.g. outer skin / opening wall / bore).  An edge between two
    groups is always a feature, however flat: the edge of a window where a steep facet runs into the wall at a
    few degrees is still the edge of the window.
    Returns P (points, 3D), S (segments, index pairs into P), kind (0 feature edge, 1 contour),
    F (the two polygons of a feature edge / the polygon of a contour piece and -1), L (unit lift normal)."""
    v = np.asarray(v, dtype=float)
    V, PN, EV, EF = md["V"], md["PN"], md["EV"], md["EF"]
    f0, f1 = EF[:, 0], EF[:, 1]
    has1 = f1 >= 0
    n0 = PN[f0]
    n1 = np.where(has1[:, None], PN[np.maximum(f1, 0)], n0)
    feat = ~has1 | ((n0 * n1).sum(1) < math.cos(math.radians(crease_deg)))
    if groups is not None:
        feat |= has1 & (groups[f0] != groups[np.maximum(f1, 0)])
    front = PN @ v > 1e-9
    fr0 = front[f0]
    fr1 = has1 & front[np.maximum(f1, 0)]
    E = np.nonzero(feat & (fr0 | fr1))[0]
    lift_e = _unit(n0[E] * fr0[E, None] + n1[E] * fr1[E, None])
    # contours: per triangle, corner normal . v changes sign
    TV, TL, TP, CN = md["TV"], md["TL"], md["TP"], md["CN"]
    g = CN[TL] @ v
    g[np.abs(g) < 1e-9] = 1e-9
    sg = g > 0
    mixed = sg.any(1) & ~sg.all(1)
    T, TLm, G, sg = TV[mixed], TL[mixed], g[mixed], sg[mixed]
    m = len(T)
    if m:
        lone = (sg == (sg.sum(1) == 1)[:, None]).argmax(1)            # the corner alone on its side
        ar = np.arange(m)
        k0, k1, k2 = lone, (lone + 1) % 3, (lone + 2) % 3
        pts, nrm = [], []
        for kb in (k1, k2):
            t = (G[ar, k0] / (G[ar, k0] - G[ar, kb]))[:, None]
            pts.append(V[T[ar, k0]] + t * (V[T[ar, kb]] - V[T[ar, k0]]))
            nrm.append(CN[TLm[ar, k0]] + t * (CN[TLm[ar, kb]] - CN[TLm[ar, k0]]))
        Pc = np.concatenate(pts)
        Nc = _unit(np.concatenate(nrm))
        key = np.round(Pc * 1e5).astype(np.int64)                     # same point from both triangles of an edge
        _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
        inv = inv.ravel()
        Pc, Nc = Pc[first], Nc[first]
        Sc = np.stack([inv[:m], inv[m:]], axis=1)
        ok = Sc[:, 0] != Sc[:, 1]
        Sc = Sc[ok]
        Lc = _unit(Nc[Sc[:, 0]] + Nc[Sc[:, 1]])
        Fc = np.stack([TP[mixed][ok].astype(np.int64), np.full(len(Sc), -1, dtype=np.int64)], axis=1)
        Sc = Sc + len(V)
    else:
        Pc = np.zeros((0, 3)); Sc = np.zeros((0, 2), dtype=np.int64); Lc = np.zeros((0, 3)); Fc = np.zeros((0, 2), dtype=np.int64)
    P = np.concatenate([V, Pc])
    S = np.concatenate([EV[E], Sc]).astype(np.int64)
    kind = np.concatenate([np.zeros(len(E), dtype=np.int8), np.ones(len(Sc), dtype=np.int8)])
    F = np.concatenate([EF[E], Fc]).astype(np.int64)
    L = np.concatenate([lift_e, Lc])
    return {"P": P, "S": S, "kind": kind, "F": F, "L": L, "n_feature": len(E), "n_contour": len(Sc)}


def split(P, S, max_len):
    """Cut segments longer than max_len into equal pieces, so visibility is decided piece by piece (a lathe mesh
    has one quad over the whole length of a cylinder).  End points keep their index, so chains still join.
    Returns P2 (P + new points), S2 (pieces), parent (segment of each piece)."""
    A, B = P[S[:, 0]], P[S[:, 1]]
    n = np.maximum(1, np.ceil(np.linalg.norm(B - A, axis=1) / max_len).astype(np.int64))
    reps = n - 1
    off = np.cumsum(reps) - reps
    sid = np.repeat(np.arange(len(S)), reps)
    k = np.arange(reps.sum()) - off[sid] + 1                           # 1 .. n-1
    Pin = A[sid] + (k / n[sid])[:, None] * (B[sid] - A[sid])
    parent = np.repeat(np.arange(len(S)), n)
    j = np.arange(n.sum()) - (np.cumsum(n) - n)[parent]

    def node(m):
        return np.where(m == 0, S[parent, 0], np.where(m == n[parent], S[parent, 1], len(P) + off[parent] + m - 1))
    return np.concatenate([P, Pin]), np.stack([node(j), node(j + 1)], axis=1), parent


def visible(P, S, L, v, trees, eps=0.004, skip=0.004, limit=None):
    """True for segments whose midpoint sees the viewer.  limit: per-segment ray length (None = unlimited).
    Split long segments first (split()), a segment is judged by its midpoint only."""
    v = np.asarray(v, dtype=float)
    mid = 0.5 * (P[S[:, 0]] + P[S[:, 1]])
    O = mid + L * eps + v * skip
    vv = Vector(v)
    out = np.zeros(len(S), dtype=bool)
    lim = np.full(len(S), 1.0e6) if limit is None else np.asarray(limit, dtype=float) - skip
    for i in range(len(S)):
        d = float(lim[i])
        if d <= 0.0:
            continue
        o = Vector(O[i])
        for t in trees:
            if t.ray_cast(o, vv, d)[0] is not None:
                break
        else:
            out[i] = True
    return out


# ------------------------------------------------------------------ polylines
def chain(S):
    """Chains of segments (index pairs) -> list of index lists.  Every segment is used exactly once; a chain
    runs between ends / junctions (points where 1 or 3+ segments meet), so branches reach their junction.
    A closed loop repeats its first index.  (Walking over visited *points* instead of segments drops the last
    segment of every branch that runs into a junction: a gap at each crossing.)"""
    if len(S) == 0:
        return []
    used, inv = np.unique(S, return_inverse=True)
    S2 = inv.reshape(-1, 2)
    n = len(used)
    adj = [[] for _ in range(n)]
    for k, (a, b) in enumerate(S2.tolist()):
        if a != b:
            adj[a].append((b, k))
            adj[b].append((a, k))
    deg = [len(x) for x in adj]
    done = np.zeros(len(S2), dtype=bool)

    def free_edge(p):
        for q, k in adj[p]:
            if not done[k]:
                return q, k
        return None
    out = []
    for s in [i for i in range(n) if deg[i] not in (0, 2)] + [i for i in range(n) if deg[i] == 2]:
        while True:
            nxt = free_edge(s)
            if nxt is None:
                break
            ch = [s]
            while nxt is not None:
                q, k = nxt
                done[k] = True
                ch.append(q)
                if deg[q] != 2:
                    break
                nxt = free_edge(q)
            out.append([int(used[i]) for i in ch])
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
        Ln = math.hypot(d0[0], d0[1])
        q = pts[a + 1:b] - pts[a]
        d = np.hypot(q[:, 0], q[:, 1]) if Ln < 1e-12 else np.abs(q[:, 0] * d0[1] - q[:, 1] * d0[0]) / Ln
        i = int(d.argmax())
        if d[i] > tol:
            k = a + 1 + i
            keep[k] = True
            stack.append((a, k))
            stack.append((k, b))
    return pts[keep]


def polylines(P2, S, tol=0.004, min_len=0.05, ndigits=4):
    """Chain segments, simplify (tol in model mm); P2 = paper coordinates.  Isolated pieces (both ends free)
    shorter than min_len are dropped: specks where the visibility flickers.  Short pieces between junctions stay."""
    if len(S) == 0:
        return []
    deg = np.bincount(S.ravel(), minlength=len(P2))
    out = []
    for ch in chain(S):
        pl = P2[ch]
        if len(pl) < 2:
            continue
        if deg[ch[0]] == 1 and deg[ch[-1]] == 1 and float(np.hypot(*np.diff(pl, axis=0).T).sum()) < min_len:
            continue
        out.append(np.round(rdp(pl, tol), ndigits).tolist())
    return out


def outline(P2, S, u0, u1, step=0.01, close_width=0.25, close_depth=0.05):
    """Upper and lower envelope (in paper v) of the visible segments over u0..u1 = the thick outline of a part.
    Where one line passes behind another, the visible run can stop one mesh segment short, which leaves a notch
    narrower than close_width in the envelope: notches less deep than ... are closed (morphological closing)."""
    nfb = int(round((u1 - u0) / step)) + 1
    SA, SB = P2[S[:, 0]], P2[S[:, 1]]
    kc = max(1, int(round(close_width / step)))
    res = []
    for sgn in (1.0, -1.0):
        ha, hb = sgn * SA[:, 1], sgn * SB[:, 1]
        n = np.ceil(np.maximum(np.abs(SB[:, 0] - SA[:, 0]), np.abs(hb - ha)) / step).astype(np.int64) + 2
        rep = np.repeat(np.arange(len(SA)), n)
        t = (np.arange(n.sum()) - (np.cumsum(n) - n)[rep]) / (n[rep] - 1.0)
        uu = SA[rep, 0] + t * (SB[rep, 0] - SA[rep, 0])
        hh = ha[rep] + t * (hb[rep] - ha[rep])
        b = np.clip(np.round((uu - u0) / step).astype(np.int64), 0, nfb - 1)
        env = np.full(nfb, -np.inf)
        np.maximum.at(env, b, hh)
        good = np.isfinite(env)
        env = np.interp(np.arange(nfb), np.nonzero(good)[0], env[good])
        win = np.lib.stride_tricks.sliding_window_view
        dil = win(np.pad(env, kc, mode="edge"), 2 * kc + 1).max(1)
        clo = win(np.pad(dil, kc, mode="edge"), 2 * kc + 1).min(1)
        inner = (np.arange(nfb) > 2 * kc) & (np.arange(nfb) < nfb - 2 * kc)
        env = np.where(inner & (clo - env > close_depth), clo, env)
        pl = np.stack([u0 + step * np.arange(nfb), sgn * env], axis=1)
        res.append(np.round(rdp(pl, 0.004), 4).tolist())
    return res


# ------------------------------------------------------------------ sections
def section_loops(ob, plane_co, plane_no, w, x0=0.0, tol=0.003):
    """Cut a mesh with a plane (bmesh bisect, the object is not changed); loops in paper (u, p . w)."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.transform(ob.matrix_world)
    res = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-6,
                                 plane_co=plane_co, plane_no=plane_no)
    cut = [e for e in res["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
    adj = {}
    for e in cut:
        a, b = e.verts
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    w = Vector(w)
    used, loops, n_open = set(), [], 0
    for s in list(adj):
        if s in used:
            continue
        ch = [s]
        used.add(s)
        prev, cur = None, s
        while True:
            nxt = [q for q in adj[cur] if q is not prev and q not in used]
            if not nxt:
                break
            prev, cur = cur, nxt[0]
            used.add(cur)
            ch.append(cur)
        closed = s in adj[cur] and len(ch) >= 3
        n_open += 0 if closed else 1
        pl = np.array([[q.co.x - x0, q.co.dot(w)] for q in ch])
        if closed:
            pl = np.vstack([pl, pl[:1]])
        loops.append({"closed": closed, "pts": np.round(rdp(pl, tol), 4).tolist()})
    bm.free()
    return loops, n_open


# ------------------------------------------------------------------ turned parts
def lathe_profile(ob, x0=0.0):
    """(u, r) polyline of a lathe mesh, read from its first meridian (angle 0: y = -r, z = 0; the generators
    store the vertices ring by ring, so the order along the profile is kept)."""
    V = world_co(ob, x0)
    sel = (np.abs(V[:, 2]) < 1e-5) & (V[:, 1] <= 1e-6)
    pts = [(float(x), float(max(-y, 0.0))) for x, y, z in V[sel]]
    out = [pts[0]]
    for p in pts[1:]:
        if math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > 1e-6:
            out.append(p)
    closed = out[0][1] > 1e-6 and out[-1][1] > 1e-6
    return out, closed


def _upper_r(poly, x):
    best = None
    n = len(poly)
    for i in range(n):
        (xa, ra), (xb, rb) = poly[i], poly[(i + 1) % n]
        if (xa - x) * (xb - x) < 0.0:
            r = ra + (rb - ra) * (x - xa) / (xb - xa)
            if best is None or r > best:
                best = r
    return best


def lathe_envelope(parts, no_limb=(), crease_deg=25.0, groove_merge=0.2):
    """Side-view outline of turned parts.  parts: {name: closed (u, r) polygon}; open profiles that start and
    end on the axis are closed by the axis.  no_limb: parts that only bound the envelope (their outline is drawn
    from the mesh), no limb line and no cross line between two of them.
    Returns limb polylines [(u, r)] and cross lines (u, r, kind) with kind end / step / joint / crease."""
    bx = sorted(x for poly in parts.values() for x, r in poly)
    brk = [bx[0]]
    for x in bx[1:]:
        if x - brk[-1] > 2e-4:
            brk.append(x)
    pieces = []
    for xa, xb in zip(brk, brk[1:]):
        w = xb - xa
        x1, x2 = xa + 0.05 * w, xb - 0.05 * w
        lines = {}
        for name, poly in parts.items():
            r1, r2 = _upper_r(poly, x1), _upper_r(poly, x2)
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
        else:
            (a0, a1), (b0, b1) = lines[na], lines[nb]
            t = (a0 - b0) / ((a0 - b0) - (a1 - b1))
            xm = xa + t * w
            rm = a0 + (a1 - a0) * t
            pieces.append((na, xa, a0, xm, rm))
            pieces.append((nb, xm, rm, xb, b1))
    limb, cross, cur = [], [], None
    for i, (name, xa, ra, xb, rb) in enumerate(pieces):
        prev = pieces[i - 1] if i else None
        if prev is None or abs(prev[3] - xa) > 1e-3:
            cross.append((xa, ra, "end"))
            cur = None
        else:
            pn, _, _, pxb, prb = prev
            if abs(prb - ra) > 1e-4:
                if not (pn in no_limb and name in no_limb):
                    cross.append((xa, max(prb, ra), "step"))
                cur = None
            else:
                a1 = math.atan2(prb - prev[2], pxb - prev[1])
                a2 = math.atan2(rb - ra, xb - xa)
                if pn != name:
                    cross.append((xa, ra, "joint"))
                    cur = None
                elif abs(a2 - a1) > math.radians(crease_deg) and name not in no_limb:
                    cross.append((xa, ra, "crease"))
        if name in no_limb:
            cur = None
        else:
            if cur is None:
                cur = [(xa, ra)]
                limb.append(cur)
            cur.append((xb, rb))
        if i == len(pieces) - 1 or abs(pieces[i + 1][1] - xb) > 1e-3:
            cross.append((xb, rb, "end"))
    cross.sort()
    keep, i = [], 0                                    # a V groove gives three creases close together: keep the bottom
    while i < len(cross):
        j = i
        while (j + 1 < len(cross) and cross[j + 1][0] - cross[j][0] < groove_merge
               and cross[j + 1][2] == "crease" and cross[i][2] == "crease"):
            j += 1
        grp = cross[i:j + 1]
        keep += [min(grp, key=lambda c: c[1])] if len(grp) >= 3 else grp
        i = j + 1
    cross = [c for c in keep if c[1] > 0.05]
    return ([[[round(u, 5), round(r, 5)] for u, r in pl] for pl in limb],
            [[round(u, 5), round(r, 5), k] for u, r, k in cross])


# ------------------------------------------------------------------ shaded 3D view
def shaded_view(objs, out_png, axis_p0, axis_p1, res=(2700, 1800), view_dir=(-0.55, -0.80, 0.42), axis_angle_deg=30.0,
                samples=96, freestyle=True, crease_deg=140.0, line_px=3.5, fill=0.88, grey=(0.50, 0.52, 0.58)):
    """Grey part with black Freestyle edges on white, every other mesh / light / text hidden.  The camera looks
    along -view_dir and is rolled so the axis p0 -> p1 runs at axis_angle_deg on the image (counter-clockwise
    from +x).  Changes the open scene: run it last and never save the .blend afterwards."""
    sc = bpy.context.scene
    keep = {o.name for o in objs}
    for o in sc.objects:
        if o.type == "MESH":
            o.hide_render = o.name not in keep
        elif o.type in ("LIGHT", "FONT", "CURVE"):
            o.hide_render = True
    mat = bpy.data.materials.new("DRW_Grey")
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*grey, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.55
    vl = sc.view_layers[0]
    vl.material_override = mat
    world = bpy.data.worlds.new("DRW_World")
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (1, 1, 1, 1)
    lp = world.node_tree.nodes.new("ShaderNodeLightPath")       # white behind the part, dimmer sky for the lighting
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
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.device = "CPU"
    sc.render.film_transparent = False
    try:
        sc.view_settings.view_transform = "Standard"
    except TypeError:
        pass
    sc.view_settings.look = "None"
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.use_freestyle = freestyle
    if freestyle:
        sc.render.line_thickness_mode = "ABSOLUTE"
        sc.render.line_thickness = 1.0
        vl.use_freestyle = True
        fs = vl.freestyle_settings
        fs.crease_angle = math.radians(crease_deg)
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
        ls.linestyle.thickness = line_px
    p0, p1 = Vector(axis_p0), Vector(axis_p1)
    target = (p0 + p1) / 2.0
    d = Vector(view_dir).normalized()
    cd = bpy.data.cameras.new("DRW_Cam")
    cd.lens = 85.0
    cd.sensor_fit = "AUTO"
    cd.clip_start = 1.0
    cd.clip_end = 100000.0
    cd.dof.use_dof = False
    cam = bpy.data.objects.new("DRW_Cam", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam

    def place(dist, roll):
        eye = target + d * dist
        f = (target - eye).normalized()
        r = f.cross(Vector((0, 0, 1))).normalized()
        up = r.cross(f)
        rot = Matrix((r, up, -f)).transposed() @ Matrix.Rotation(roll, 3, "Z")
        cam.matrix_world = Matrix.Translation(eye) @ rot.to_4x4()
        bpy.context.view_layer.update()

    def axis_angle():
        a = world_to_camera_view(sc, cam, p0)
        b = world_to_camera_view(sc, cam, p1)
        return math.atan2((b.y - a.y) * res[1], (b.x - a.x) * res[0])

    def wrap(a):
        return (a + math.pi) % (2 * math.pi) - math.pi

    roll, dist = 0.0, 600.0
    place(dist, roll)
    for _ in range(6):                                           # rolling the camera by +a turns the image by -a
        roll += wrap(axis_angle() - math.radians(axis_angle_deg))
        place(dist, roll)
    samples_pts = []
    for ob in objs:
        V = world_co(ob)
        samples_pts += [Vector(p) for p in V[::max(1, len(V) // 600)]]
    for _ in range(8):
        place(dist, roll)
        pts = [world_to_camera_view(sc, cam, p) for p in samples_pts]
        span = max(max(p.x for p in pts) - min(p.x for p in pts), max(p.y for p in pts) - min(p.y for p in pts))
        dist *= span / fill
    place(dist, roll)
    pts = [world_to_camera_view(sc, cam, p) for p in samples_pts]
    cd.shift_x = ((max(p.x for p in pts) + min(p.x for p in pts)) / 2 - 0.5) * (res[0] / max(res))
    cd.shift_y = ((max(p.y for p in pts) + min(p.y for p in pts)) / 2 - 0.5) * (res[1] / max(res))
    sd = bpy.data.lights.new("DRW_Sun", "SUN")
    sd.energy = 1.6
    sd.angle = math.radians(25.0)
    sun = bpy.data.objects.new("DRW_Sun", sd)
    sc.collection.objects.link(sun)
    sun.matrix_world = cam.matrix_world @ Matrix.Rotation(math.radians(-35.0), 4, "X") @ Matrix.Rotation(math.radians(-25.0), 4, "Y")
    sc.render.filepath = out_png
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    bpy.ops.render.render(write_still=True)
    return {"distance": dist, "roll_deg": math.degrees(roll), "axis_angle_deg": math.degrees(axis_angle())}
