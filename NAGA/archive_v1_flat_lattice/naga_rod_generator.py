# -*- coding: utf-8 -*-
"""
naga_rod_generator.py
=====================
Parametric model of the "NAGA" shrimp rod (reference board: reference/naga_reference.jpg).

  * open-work handle frame: a snake-scale lattice (anodised emerald) around a thin champagne-gold inner tube
  * black / gold end fittings, glossy black front cone + ferrule, rounded black butt cap
  * dark-green pearl blank with gold joint rings and a gold "NAGA" mark

Blender 5.2 LTS / bpy.   Units: 1 Blender unit = 1 millimetre (scene displays mm).
Axis: rod along +X, tip at x = 0, butt at x = total length.  Camera-facing side = -Y, up = +Z.

HOW TO RUN
  * Blender > Text Editor > open this file > Run Script          (rebuilds everything named NG_*)
  * Blender MCP (execute_blender_code):
        ns = {"RUN_CONFIG": {"save": r"...\\naga_shrimp_rod.blend"}}
        p = r"...\\NAGA\\naga_rod_generator.py"
        exec(compile(open(p, encoding="utf-8").read(), p, "exec"), ns)
  * Headless:  blender -b --python naga_rod_generator.py -- --save out.blend --render hero=hero.png

RUN_CONFIG keys (all optional)
  params       dict of PARAMS overrides
  variant_b    True (default) also builds the second colourway (gold frame / emerald tube), hidden, 30 mm below
  clear_scene  True removes every other object of the scene first (default cube, camera, light)
  save         path of the .blend to write
  render       {"hero": path, "side": path, "detail": path, "full": path, "variants": path}
  samples      Cycles samples (default 256);  scale: resolution multiplier (default 1.0)
  report       path of a JSON validation report

How the scale lattice is made (no Boolean):
  every scale is an arc on the unrolled tube, u = u_j + a * (1 - |t|^p), theta = theta_c + t * dtheta / 2.
  Column j+1 is turned half a scale, so the two arcs that start at one point leave from the tip of the
  arc before them (X junction).  A distance field to all arcs (smooth minimum = filleted junctions) is
  sampled on a (u, theta) grid, cut at the strut edge and at the fillet steps, and mapped onto the
  barrel-shaped outer and inner surfaces.  The result is one closed manifold shell.
"""
import bpy, bmesh, math, os, sys, json, time
import numpy as np
from mathutils import Vector, kdtree

# =============================================================================== PARAMETERS
PARAMS = {
    # ---- handle frame: tube stock (same provisional inputs as the earlier floral handle) -----
    "OUTER_DIAMETER": 18.0,            # mm at mid-length
    "BARREL_END_DIAMETER": 17.0,       # mm at both ends of the frame (image: nearly straight, slightly cigar shaped)
    "WALL_THICKNESS": 1.5,             # mm radial thickness of the struts
    "FRAME_LENGTH": 90.0,              # mm collar + lattice + collar
    "COLLAR_WIDTH": 3.0,               # mm solid ring at each end of the frame
    # ---- scale lattice (image-derived) --------------------------------------------------------
    "SCALES_AROUND": 6,                # scales around the circumference (junction rows every 30 deg in the image)
    "SCALE_COLUMNS": 12,               # arc columns along the lattice -> 6 junctions on the centre line (side views of the board)
    "SCALE_ARC_EXPONENT": 2.0,         # arc profile (1 - |t|^p)^(1/q) : p = 2 parabola (round tip), p = 1 straight chevron
    "SCALE_ARC_ROUNDNESS": 1.35,       # q above: 1 = struts leave a junction at an angle, 2 (with p = 2) = half ellipse, tangent start
    "SCALE_OVERLAP": 1.0,              # arc depth / column pitch. 1 = next column starts exactly at the tip
    "SCALE_DIRECTION": 1,              # +1 round ends point to the butt, -1 to the tip
    "PATTERN_PHASE": 0.0,              # deg, turns the lattice about the rod axis (0 = junction row faces the camera)
    "STRUT_WIDTH": 1.7,                # mm
    "JUNCTION_BLEND": 0.35,            # mm smooth-minimum radius: fillet webs where struts meet
    "EDGE_FILLET_OUTER": 0.35,         # mm rounded strut edge, outer surface
    "EDGE_FILLET_INNER": 0.25,         # mm rounded strut edge, inner surface
    "FILLET_STEPS": 4,                 # facets across the edge fillet
    "GRID_STEP": 0.18,                 # mm sampling step of the lattice mesh
    # ---- inner tube -------------------------------------------------------------------------
    "INNER_TUBE_DIAMETER": 4.0,        # mm thin tube seen through the lattice
    # ---- end fittings (image-derived) -------------------------------------------------------
    "BAND_PROUD": 0.2,                 # mm the gold bands / black fittings stand proud of the frame end radius
    "FRONT_GOLD_WIDTH": 4.5,
    "REAR_GOLD_WIDTH": 5.0,
    "GOLD_BAND_THICKNESS": 1.0,
    "CONE_BAND_LENGTH": 2.6,           # mm black cylinder between the cone and the front gold band
    "CONE_LENGTH": 7.0,                # mm black cone
    "CONE_LIP_LENGTH": 2.2,            # mm gold lip ring at the foot of the cone
    "FERRULE_LENGTH": 12.0,            # mm glossy black ferrule in front of the cone
    "FERRULE_DIAMETER": 9.4,
    "CAP_LENGTH": 8.0,                 # mm black butt cap
    "CAP_END_RADIUS": 3.0,             # mm rounded edge of the cap
    "CAP_BUTTON_DIAMETER": 10.4,       # mm gold button on the end face (0 = none)
    # ---- blank (image proportions only; total rod length is NOT confirmed) -------------------
    "BLANK_LENGTH": 600.0,             # mm tip to ferrule
    "BLANK_BUTT_DIAMETER": 7.8,
    "BLANK_TIP_DIAMETER": 1.4,
    "JOINT_RING_POSITIONS": (161.0, 258.0, 373.0),   # mm in front of the ferrule
    "JOINT_RING_WIDTH": 2.4,
    "FERRULE_RING_WIDTHS": (0.6, 1.8), # two gold rings on the blank right before the ferrule
    # ---- logo -------------------------------------------------------------------------------
    "LOGO_TEXT": "NAGA",               # "" = no mark
    "LOGO_FONT": r"C:\Windows\Fonts\timesi.ttf",
    "LOGO_CAP_HEIGHT": 3.0,            # mm
    "LOGO_TRACKING": 1.12,
    "LOGO_OFFSET": 40.0,               # mm between the end of the text and the ferrule
    "LOGO_EMBLEM": True,               # simplified serpent glyph in front of the text (stand-in for the dragon artwork)
    # ---- colourway ----------------------------------------------------------------------------
    "COLORWAY": "green_gold",          # "green_gold" = emerald frame / gold tube,  "gold_green" = gold frame / emerald tube
    # ---- mesh resolution ----------------------------------------------------------------------
    "SEGMENTS_HANDLE": 128,
    "SEGMENTS_BLANK": 48,
}

GEN_TAG = "NG"            # everything generated lives in collections / datablocks named NG_*


# =============================================================================== small helpers
def srgb(r, g, b, a=1.0):
    def f(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (f(r), f(g), f(b), a)


def log(*a):
    print("[NG]", *a)


def clear_generated():
    def kill_collection(col):
        for child in list(col.children):
            kill_collection(child)
        for ob in list(col.objects):
            bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.collections.remove(col)
    for name in [c.name for c in bpy.data.collections if c.name.startswith(GEN_TAG + "_")]:
        col = bpy.data.collections.get(name)
        if col is not None:
            kill_collection(col)
    for coll_name in ("materials", "node_groups", "meshes", "curves", "lights", "cameras"):
        coll = getattr(bpy.data, coll_name)
        for idb in list(coll):
            if idb.name.startswith(GEN_TAG + "_") and (idb.users == 0 or coll_name == "materials"):
                coll.remove(idb)
    try:
        bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=False, do_recursive=True)
    except Exception:
        pass


def new_collection(name, parent=None):
    col = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(col)
    return col


def finish_bmesh(bm, smooth=True, sharp_angle=32.0):
    if smooth:
        thr = math.radians(sharp_angle)
        for f in bm.faces:
            f.smooth = True
        for e in bm.edges:
            if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > thr:
                e.smooth = False
    else:
        for f in bm.faces:
            f.smooth = False


def mesh_object(name, bm, col, mat=None, parent=None, smooth=True, sharp_angle=32.0):
    finish_bmesh(bm, smooth, sharp_angle)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.update()
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    if mat is not None:
        me.materials.append(mat)
    if parent is not None:
        ob.parent = parent
    return ob


def ring_vert(bm, x, r, a):
    return bm.verts.new((x, -r * math.cos(a), r * math.sin(a)))


def lathe_bmesh(profile, segments, closed=False):
    """Revolve (x, r) points about the X axis. r == 0 gives a pole vertex. closed=True joins last to first."""
    bm = bmesh.new()
    rings = []
    for x, r in profile:
        if r < 1e-6:
            rings.append([bm.verts.new((x, 0.0, 0.0))])
        else:
            rings.append([ring_vert(bm, x, r, 2 * math.pi * k / segments) for k in range(segments)])
    n = len(rings)
    for i, j in [(i, (i + 1) % n) for i in range(n if closed else n - 1)]:
        A, B = rings[i], rings[j]
        if len(A) == 1 and len(B) == 1:
            continue
        for k in range(segments):
            k1 = (k + 1) % segments
            if len(A) == 1:
                bm.faces.new((A[0], B[k1], B[k]))
            elif len(B) == 1:
                bm.faces.new((A[k], A[k1], B[0]))
            else:
                bm.faces.new((A[k], A[k1], B[k1], B[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def round_corners(pts, radii, nseg=5):
    """Fillet the corners of an (x, r) polyline. radii[i] belongs to pts[i]; first / last point are kept."""
    out = []
    n = len(pts)
    for i, p in enumerate(pts):
        r = radii[i] if i < len(radii) else 0.0
        if r <= 1e-6 or i == 0 or i == n - 1:
            out.append((p[0], p[1]))
            continue
        P, A, B = Vector(p), Vector(pts[i - 1]), Vector(pts[i + 1])
        d1, d2 = A - P, B - P
        l1, l2 = d1.length, d2.length
        if l1 < 1e-9 or l2 < 1e-9:
            out.append((p[0], p[1]))
            continue
        d1 /= l1
        d2 /= l2
        ang = math.acos(max(-1.0, min(1.0, d1.dot(d2))))
        if ang < 1e-3 or abs(math.pi - ang) < 1e-3:
            out.append((p[0], p[1]))
            continue
        t = r / math.tan(ang / 2.0)
        tmax = 0.48 * min(l1, l2)
        if t > tmax:
            t = tmax
            r = t * math.tan(ang / 2.0)
        T1, T2 = P + d1 * t, P + d2 * t
        C = P + (d1 + d2).normalized() * (r / math.sin(ang / 2.0))
        a1 = math.atan2(T1.y - C.y, T1.x - C.x)
        da = math.atan2(T2.y - C.y, T2.x - C.x) - a1
        while da > math.pi:
            da -= 2 * math.pi
        while da < -math.pi:
            da += 2 * math.pi
        for k in range(nseg + 1):
            a = a1 + da * k / nseg
            out.append((C.x + r * math.cos(a), max(C.y + r * math.sin(a), 0.0)))
    return out


def ring_profile(x0, x1, r_in, r_out, fillet=0.2, groove_at=None, groove_depth=0.12, groove_width=0.3):
    """Closed annulus profile (use with lathe closed=True); optional fine V groove on the outer face."""
    pts = [(x0, r_in), (x0, r_out)]
    rad = [0.0, fillet]
    if groove_at is not None:
        pts += [(groove_at - groove_width / 2, r_out), (groove_at, r_out - groove_depth), (groove_at + groove_width / 2, r_out)]
        rad += [0.0, 0.0, 0.0]
    pts += [(x1, r_out), (x1, r_in)]
    rad += [fillet, 0.0]
    return round_corners(pts, rad, 4)


# =============================================================================== materials
def _set(node, key, val):
    if key in node.inputs:
        node.inputs[key].default_value = val


def principled(name, base, metallic=1.0, roughness=0.3, coat=0.0, coat_rough=0.05, extra=None):
    mat = bpy.data.materials.new(name)
    try:
        mat.use_nodes = True
    except Exception:
        pass
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (400, 0)
    b = nt.nodes.new("ShaderNodeBsdfPrincipled"); b.location = (0, 0)
    nt.links.new(b.outputs[0], out.inputs[0])
    _set(b, "Base Color", base)
    _set(b, "Metallic", metallic)
    _set(b, "Roughness", roughness)
    _set(b, "Coat Weight", coat)
    _set(b, "Coat Roughness", coat_rough)
    for k, v in (extra or {}).items():
        _set(b, k, v)
    mat.diffuse_color = base
    mat.metallic = metallic
    mat.roughness = roughness
    return mat


def blank_material(name):
    """Deep green pearl with soft marbled streaks along the blank, under a clear coat."""
    mat = principled(name, srgb(8, 46, 30), metallic=0.75, roughness=0.28, coat=1.0, coat_rough=0.03)
    nt = mat.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-1000, 0)
    mp = nt.nodes.new("ShaderNodeMapping"); mp.location = (-800, 0)
    mp.inputs["Scale"].default_value = (0.05, 0.45, 0.45)
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.location = (-600, 0)
    _set(nz, "Scale", 1.6); _set(nz, "Detail", 6.0); _set(nz, "Roughness", 0.62); _set(nz, "Distortion", 1.1)
    cr = nt.nodes.new("ShaderNodeValToRGB"); cr.location = (-380, 0)
    els = cr.color_ramp.elements
    els[0].position = 0.36; els[0].color = srgb(3, 16, 11)
    els[1].position = 0.74; els[1].color = srgb(26, 132, 82)
    mid = els.new(0.56); mid.color = srgb(6, 44, 28)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    nt.links.new(nz.outputs[0], cr.inputs["Fac"])
    nt.links.new(cr.outputs["Color"], b.inputs["Base Color"])
    return mat


def floor_material(name):
    mat = principled(name, (0.012, 0.009, 0.006, 1.0), metallic=0.0, roughness=0.22)
    nt = mat.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-900, -200)
    mp = nt.nodes.new("ShaderNodeMapping"); mp.location = (-720, -200)
    mp.inputs["Scale"].default_value = (0.004, 0.05, 0.05)
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.location = (-540, -200)
    _set(nz, "Scale", 1.0); _set(nz, "Detail", 8.0); _set(nz, "Roughness", 0.7)
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.location = (-340, -200)
    mr.inputs["To Min"].default_value = 0.12; mr.inputs["To Max"].default_value = 0.30
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    nt.links.new(nz.outputs[0], mr.inputs["Value"])
    nt.links.new(mr.outputs[0], b.inputs["Roughness"])
    return mat


def make_materials(P):
    M = {}
    M["emerald"] = principled(GEN_TAG + "_EmeraldAnodised", srgb(10, 96, 62), 1.0, 0.40)
    M["emerald_tube"] = principled(GEN_TAG + "_EmeraldTube", srgb(10, 104, 66), 1.0, 0.24)
    M["gold"] = principled(GEN_TAG + "_ChampagneGold", srgb(226, 178, 104), 1.0, 0.27)
    M["gold_frame"] = principled(GEN_TAG + "_ChampagneGoldSatin", srgb(224, 176, 104), 1.0, 0.36)
    M["gold_tube"] = principled(GEN_TAG + "_ChampagneGoldTube", srgb(232, 170, 74), 1.0, 0.20)
    M["black"] = principled(GEN_TAG + "_GlossBlack", (0.004, 0.004, 0.004, 1.0), 0.0, 0.07, coat=1.0, coat_rough=0.03)
    M["blank"] = blank_material(GEN_TAG + "_BlankPearlGreen")
    M["logo"] = principled(GEN_TAG + "_LogoGold", srgb(236, 194, 120), 1.0, 0.24)
    M["floor"] = floor_material(GEN_TAG + "_Floor")
    return M


# =============================================================================== rod layout
def rod_layout(P):
    seg = {}
    x = P["BLANK_LENGTH"]
    seg["blank"] = (0.0, x)
    seg["ferrule"] = (x, x + P["FERRULE_LENGTH"]); x = seg["ferrule"][1]
    seg["cone"] = (x, x + P["CONE_LENGTH"]); x = seg["cone"][1]
    seg["cone_band"] = (x, x + P["CONE_BAND_LENGTH"]); x = seg["cone_band"][1]
    seg["front_gold"] = (x, x + P["FRONT_GOLD_WIDTH"]); x = seg["front_gold"][1]
    seg["frame"] = (x, x + P["FRAME_LENGTH"]); x = seg["frame"][1]
    seg["rear_gold"] = (x, x + P["REAR_GOLD_WIDTH"]); x = seg["rear_gold"][1]
    seg["cap"] = (x, x + P["CAP_LENGTH"]); x = seg["cap"][1]
    seg["total"] = x + (0.45 if P["CAP_BUTTON_DIAMETER"] > 0 else 0.0)
    seg["lattice"] = (seg["frame"][0] + P["COLLAR_WIDTH"], seg["frame"][1] - P["COLLAR_WIDTH"])
    return seg


def barrel_functions(P, seg):
    """Outer radius of the frame along x: circular arc through end / mid / end diameters."""
    xa, xb = seg["frame"]
    R_mid = P["OUTER_DIAMETER"] / 2.0
    R_end = min(P["BARREL_END_DIAMETER"] / 2.0 if P["BARREL_END_DIAMETER"] > 0 else R_mid, R_mid)
    sag = R_mid - R_end
    xm, half = 0.5 * (xa + xb), 0.5 * (xb - xa)
    rho = (half * half + sag * sag) / (2.0 * sag) if sag > 1e-9 else None

    def R_outer(x):
        if rho is None:
            return R_mid + 0.0 * np.asarray(x, dtype=float)
        dx = np.clip(np.asarray(x, dtype=float) - xm, -half, half)
        return R_mid - (rho - np.sqrt(rho * rho - dx * dx))
    return R_outer, R_mid, R_end, rho


# =============================================================================== scale lattice
def scale_arcs(P, seg, nseg=48):
    """Centre lines of all scale arcs: list of columns, each (u[nseg+1], [theta arrays of the arcs in the column])."""
    N, ncol = int(P["SCALES_AROUND"]), int(P["SCALE_COLUMNS"])
    xl0, xl1 = seg["lattice"]
    pu = (xl1 - xl0) / ncol
    a = pu * P["SCALE_OVERLAP"]
    dth = 2 * math.pi / N
    t = np.linspace(-1.0, 1.0, nseg + 1)
    f = (1.0 - np.abs(t) ** P["SCALE_ARC_EXPONENT"]) ** (1.0 / max(P.get("SCALE_ARC_ROUNDNESS", 1.0), 0.2))
    phase = math.radians(P["PATTERN_PHASE"]) % dth
    cols = []
    for j in range(ncol):
        u = (xl0 + j * pu + a * f) if P["SCALE_DIRECTION"] >= 0 else (xl1 - j * pu - a * f)
        centres = [phase + (i + 0.5 * (j % 2)) * dth for i in range(N)]
        cols.append((u, centres, t * dth / 2.0))
    return cols, pu, a, dth


def frame_field(P, seg, R_outer):
    """Signed depth s (mm, > 0 inside the metal) on a (u, theta) grid; theta spans one full turn + seam column."""
    N = int(P["SCALES_AROUND"])
    xf0, xf1 = seg["frame"]
    wc = P["COLLAR_WIDTH"]
    w2 = P["STRUT_WIDTH"] / 2.0
    k = max(P["JUNCTION_BLEND"], 1e-3)
    h = P["GRID_STEP"]
    cols, pu, a, dth = scale_arcs(P, seg)
    m = max(8, int(round(P["OUTER_DIAMETER"] / 2.0 * dth / h)))      # grid columns per scale
    nth = N * m
    pad = 2 * h
    nu = int(math.ceil((xf1 - xf0 + 2 * pad) / h)) + 1
    us = xf0 - pad + h * np.arange(nu)
    th = (2 * math.pi / nth) * np.arange(m)                         # one sector, the field repeats every dth
    Rrow = R_outer(us)
    reach = w2 + 8 * k + 1.0
    g_str = np.full((nu, m), 1e3)
    CH = 16
    for r0 in range(0, nu, CH):
        r1 = min(nu, r0 + CH)
        ulo, uhi = us[r0], us[r1 - 1]
        AU, AT = [], []
        for (u_arc, centres, th_rel) in cols:
            if u_arc.max() < ulo - reach or u_arc.min() > uhi + reach:
                continue
            c0 = centres[0] % dth                                   # periodic images around the sector
            for i in range(-2, 3):
                AU.append(u_arc)
                AT.append(c0 + i * dth + th_rel)
        if not AU:
            continue
        AU, AT = np.stack(AU), np.stack(AT)                         # (na, nseg + 1)
        Rr = Rrow[r0:r1][:, None, None, None]
        px = us[r0:r1][:, None, None, None]
        py = Rr * th[None, :, None, None]
        ax, bx = AU[None, None, :, :-1], AU[None, None, :, 1:]
        ay, by = Rr * AT[None, None, :, :-1], Rr * AT[None, None, :, 1:]
        dx, dy = bx - ax, by - ay
        tt = np.clip(((px - ax) * dx + (py - ay) * dy) / np.maximum(dx * dx + dy * dy, 1e-12), 0.0, 1.0)
        ex, ey = px - ax - tt * dx, py - ay - tt * dy
        d = np.sqrt((ex * ex + ey * ey).min(axis=3))                # distance to every arc  (nr, m, na)
        x = -(d - w2) / k
        mx = x.max(axis=2)
        g_str[r0:r1] = -k * (mx + np.log(np.exp(x - mx[..., None]).sum(axis=2)))
    U2 = us[:, None]
    g_cf = U2 - (xf0 + wc) + 0.0 * g_str
    g_cr = (xf1 - wc) - U2 + 0.0 * g_str
    g = -k * np.logaddexp(np.logaddexp(-g_str / k, -g_cf / k), -g_cr / k)
    g = np.maximum(g, np.maximum(xf0 - U2, U2 - xf1))
    s = np.tile(-g, (1, N))
    s = np.concatenate([s, s[:, :1]], axis=1)                       # seam column (theta = 2 pi)
    return us, nth, s, {"pitch": pu, "arc_depth": a, "dtheta": dth, "grid": (nu, nth)}


def build_frame_mesh(P, seg, R_outer, name):
    """Closed manifold mesh of the open-work frame (outer + inner surface + radial walls)."""
    t0 = time.time()
    us, nth, s, info = frame_field(P, seg, R_outer)
    nu = len(us)
    h = P["GRID_STEP"]
    c_o, c_i = P["EDGE_FILLET_OUTER"], P["EDGE_FILLET_INNER"]
    c_top = max(c_o, c_i, 1e-3)
    nlev = max(1, int(P["FILLET_STEPS"]))
    levels = [c_top * (1.0 - math.cos(math.radians(90.0 * i / nlev))) for i in range(1, nlev + 1)]
    s_raw = s[:, :-1].copy()                                        # untouched field, used for the shading normals
    for L in [0.0] + levels:                                        # keep grid values off the cut levels (no slivers)
        near = np.abs(s - L) < 0.006
        s[near] = L
    s00, s10, s11, s01 = s[:-1, :-1], s[1:, :-1], s[1:, 1:], s[:-1, 1:]
    smax = np.maximum(np.maximum(s00, s10), np.maximum(s11, s01))
    smin = np.minimum(np.minimum(s00, s10), np.minimum(s11, s01))
    keep = smax > 0.0
    tri = keep & (smin < c_top)
    quad = keep & ~tri
    vid = np.arange(nu * (nth + 1)).reshape(nu, nth + 1)
    v00, v10, v11, v01 = vid[:-1, :-1], vid[1:, :-1], vid[1:, 1:], vid[:-1, 1:]
    quads = np.stack([v00[quad], v10[quad], v11[quad], v01[quad]], axis=1)
    kk, ll = np.nonzero(tri)
    flip = ((kk + ll) % 2 == 1)[:, None]                            # alternate the diagonal
    a_, b_, c_, d_ = v00[tri][:, None], v10[tri][:, None], v11[tri][:, None], v01[tri][:, None]
    t1 = np.where(flip, np.hstack([a_, b_, d_]), np.hstack([a_, b_, c_]))
    t2 = np.where(flip, np.hstack([b_, c_, d_]), np.hstack([a_, c_, d_]))
    used = np.unique(np.concatenate([quads.ravel(), t1.ravel(), t2.ravel()]))
    remap = np.full(nu * (nth + 1), -1, dtype=np.int64)
    remap[used] = np.arange(len(used))
    K, Lc = np.divmod(used, nth + 1)
    co = np.stack([us[K], Lc * h, s[K, Lc]], axis=1)
    faces = remap[quads].tolist() + remap[t1].tolist() + remap[t2].tolist()
    tmp = bpy.data.meshes.new(GEN_TAG + "_tmp_field")
    tmp.from_pydata(co.tolist(), [], faces)
    tmp.update()
    bm = bmesh.new()
    bm.from_mesh(tmp)
    for i, L in enumerate([0.0] + levels):                          # cut along the strut edge and the fillet steps
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-6, plane_co=(0.0, 0.0, L), plane_no=(0.0, 0.0, 1.0),
                               clear_inner=(i == 0), clear_outer=False)
    big = [f for f in bm.faces if len(f.verts) > 4]
    if big:
        bmesh.ops.triangulate(bm, faces=big)
    bm.to_mesh(tmp)
    bm.free()
    nv = len(tmp.vertices)
    co = np.empty(nv * 3)
    tmp.vertices.foreach_get("co", co)
    co = co.reshape(nv, 3)
    npoly = len(tmp.polygons)
    ls = np.empty(npoly, dtype=np.int32); lt = np.empty(npoly, dtype=np.int32)
    tmp.polygons.foreach_get("loop_start", ls); tmp.polygons.foreach_get("loop_total", lt)
    nl = len(tmp.loops)
    lv = np.empty(nl, dtype=np.int32)
    tmp.loops.foreach_get("vertex_index", lv)
    bpy.data.meshes.remove(tmp)
    # ---- weld the seam column (theta = 2 pi) onto theta = 0
    y_seam = nth * h
    seam = np.nonzero(co[:, 1] > y_seam - 1e-5)[0]
    twin = np.nonzero(co[:, 1] < 1e-5)[0]
    kd = kdtree.KDTree(len(twin))
    for n_, vi in enumerate(twin):
        kd.insert((co[vi, 0], co[vi, 2], 0.0), int(vi))
    kd.balance()
    vmap = np.arange(nv)
    worst = 0.0
    for vi in seam:
        _, idx, dist = kd.find((co[vi, 0], co[vi, 2], 0.0))
        vmap[vi] = idx
        worst = max(worst, dist)
    lv = vmap[lv]
    used = np.unique(lv)
    comp = np.full(nv, -1, dtype=np.int64)
    comp[used] = np.arange(len(used))
    lv = comp[lv]
    co = co[used]
    nv = len(used)
    # ---- boundary edges (directed as in the outer faces)
    nxt = np.arange(nl) + 1
    nxt[ls + lt - 1] = ls
    ea, eb = lv, lv[nxt]
    key = np.minimum(ea, eb).astype(np.int64) * nv + np.maximum(ea, eb)
    uniq, inv, cnt = np.unique(key, return_inverse=True, return_counts=True)
    bnd = cnt[inv] == 1
    ba, bb = ea[bnd], eb[bnd]
    nb = len(ba)
    # ---- map to 3D
    u = co[:, 0]
    theta = co[:, 1] / h * (2 * math.pi / nth)
    sv = np.maximum(co[:, 2], 0.0)

    def drop(c):
        if c <= 1e-6:
            return np.zeros_like(sv)
        q = c - np.minimum(sv, c)
        return c - np.sqrt(np.maximum(c * c - q * q, 0.0))
    Ro = R_outer(u)
    r_out = Ro - drop(c_o)
    r_in = Ro - P["WALL_THICKNESS"] + drop(c_i)
    cs, sn = np.cos(theta), np.sin(theta)
    V = np.concatenate([np.stack([u, -r_out * cs, r_out * sn], axis=1),
                        np.stack([u, -r_in * cs, r_in * sn], axis=1)])
    # ---- analytic shading normals: radial on the faces, turning to the in-plane edge normal across the fillet
    dth_g = 2 * math.pi / nth
    ds_du = np.gradient(s_raw, h, axis=0)
    ds_dt = (np.roll(s_raw, -1, axis=1) - np.roll(s_raw, 1, axis=1)) / (2 * dth_g)
    fu = np.clip((u - us[0]) / h, 0.0, nu - 1 - 1e-9)
    i0 = fu.astype(np.int64); wa = fu - i0
    ft = (co[:, 1] / h) % nth
    j0 = np.floor(ft).astype(np.int64) % nth; wb = ft - np.floor(ft); j1 = (j0 + 1) % nth

    def samp(G):
        return (G[i0, j0] * (1 - wa) * (1 - wb) + G[i0 + 1, j0] * wa * (1 - wb)
                + G[i0, j1] * (1 - wa) * wb + G[i0 + 1, j1] * wa * wb)
    gu, gt = samp(ds_du), samp(ds_dt) / Ro
    gl = np.maximum(np.sqrt(gu * gu + gt * gt), 1e-9)
    mu_, mt_ = -gu / gl, -gt / gl                                   # in-plane direction pointing out of the metal
    slope = (R_outer(u + 0.01) - R_outer(u - 0.01)) / 0.02
    sl = np.sqrt(1.0 + slope * slope)
    zero = np.zeros_like(u)
    e_r = np.stack([-slope / sl, -cs / sl, sn / sl], axis=1)
    m_ = np.stack([mu_, mt_ * sn, mt_ * cs], axis=1)

    def fillet_cos(c):
        return (1.0 - np.minimum(sv, c) / c) if c > 1e-6 else zero
    co_o, co_i = fillet_cos(c_o), fillet_cos(c_i)
    n_out = np.sqrt(np.maximum(1 - co_o ** 2, 0.0))[:, None] * e_r + co_o[:, None] * m_
    n_in = -np.sqrt(np.maximum(1 - co_i ** 2, 0.0))[:, None] * e_r + co_i[:, None] * m_
    NRM = np.concatenate([n_out, n_in])
    NRM /= np.maximum(np.linalg.norm(NRM, axis=1), 1e-9)[:, None]
    pidx = np.repeat(np.arange(npoly), lt)
    rev = ls[pidx] + lt[pidx] - 1 - (np.arange(nl) - ls[pidx])
    walls = np.stack([bb, ba, ba + nv, bb + nv], axis=1).ravel()
    loops = np.concatenate([lv, lv[rev] + nv, walls]).astype(np.int32)
    starts = np.concatenate([ls, ls + nl, 2 * nl + 4 * np.arange(nb)]).astype(np.int32)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V)); me.loops.add(len(loops)); me.polygons.add(len(starts))
    me.vertices.foreach_set("co", V.ravel())
    me.loops.foreach_set("vertex_index", loops)
    me.polygons.foreach_set("loop_start", starts)
    me.update(calc_edges=True)
    me.validate(verbose=False)
    try:
        me.shade_smooth()
    except Exception:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    if len(me.vertices) == len(NRM):                                # validate() removed nothing
        try:
            me.normals_split_custom_set_from_vertices(NRM.tolist())
        except Exception as ex:
            log("custom normals skipped:", ex)
    info.update({"verts": len(me.vertices), "faces": len(me.polygons), "seam_weld_error": float(worst),
                 "build_seconds": round(time.time() - t0, 2)})
    log("frame mesh: %d verts, %d faces, %.1fs" % (info["verts"], info["faces"], info["build_seconds"]))
    return me, info


# =============================================================================== logo decals
def _wrap_bmesh(bm, x_right, height, r_func, lift, a_centre=0.0, step=0.2):
    """Scale a flat XY bmesh to `height`, put its right edge at x_right and bend it round the blank."""
    xs = [v.co.x for v in bm.verts]; ys = [v.co.y for v in bm.verts]
    x1, y0, y1 = max(xs), min(ys), max(ys)
    sc = height / max(y1 - y0, 1e-9)
    ym = 0.5 * (y0 + y1)
    for v in bm.verts:
        v.co = ((v.co.x - x1) * sc, (v.co.y - ym) * sc, 0.0)
    y = -height / 2.0 + step
    while y < height / 2.0 - 1e-6:
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-6, plane_co=(0.0, y, 0.0), plane_no=(0.0, 1.0, 0.0))
        y += step
    x_left = x_right + min(v.co.x for v in bm.verts)
    for v in bm.verts:
        x = x_right + v.co.x
        r = float(r_func(x)) + lift
        a = a_centre + v.co.y / r
        v.co = (x, -r * math.cos(a), r * math.sin(a))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return x_left


def text_bmesh(body, font_path, tracking):
    cu = bpy.data.curves.new(GEN_TAG + "_tmp_text", "FONT")
    cu.body = body
    cu.space_character = tracking
    if font_path and os.path.exists(font_path):
        try:
            cu.font = bpy.data.fonts.load(font_path, check_existing=True)
        except Exception as ex:
            log("font not loaded:", ex)
    ob = bpy.data.objects.new(GEN_TAG + "_tmp_text", cu)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bm = bmesh.new()
    bm.from_mesh(me)
    bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.curves.remove(cu)
    bpy.data.meshes.remove(me)
    return bm


def serpent_bmesh():
    """Simplified rearing-serpent glyph (flat, XY, height 1). Stand-in for the dragon artwork of the reference."""
    ctrl = [(0.30, 0.23), (0.15, 0.25), (0.04, 0.15), (0.12, 0.03), (0.36, 0.00), (0.68, 0.05), (0.86, 0.22),
            (0.66, 0.40), (0.32, 0.47), (0.14, 0.64), (0.26, 0.83), (0.50, 0.90), (0.70, 0.84)]
    pts = []
    c = [ctrl[0]] + ctrl + [ctrl[-1]]
    for i in range(1, len(c) - 2):
        p0, p1, p2, p3 = (Vector(c[i - 1]), Vector(c[i]), Vector(c[i + 1]), Vector(c[i + 2]))
        for k in range(12):
            t = k / 12.0
            pts.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t * t * t))
    pts.append(Vector(ctrl[-1]))
    n = len(pts)
    bm = bmesh.new()
    left, right = [], []
    for i, p in enumerate(pts):
        q = i / (n - 1.0)
        tan = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        nor = Vector((-tan.y, tan.x))
        w = 0.006 + 0.070 * math.sin(math.pi * min(q / 0.7, 1.0) * 0.5) ** 0.9 * (1.0 - 0.40 * max(q - 0.7, 0.0) / 0.3)
        left.append(bm.verts.new((p.x + nor.x * w, p.y + nor.y * w, 0.0)))
        right.append(bm.verts.new((p.x - nor.x * w, p.y - nor.y * w, 0.0)))
    for i in range(n - 1):
        bm.faces.new((right[i], right[i + 1], left[i + 1], left[i]))
    tan = (pts[-1] - pts[-3]).normalized()
    nor = Vector((-tan.y, tan.x))
    e = pts[-1]
    head = [e - tan * 0.04 + nor * 0.045, e + tan * 0.03 + nor * 0.095, e + tan * 0.14 + nor * 0.085,
            e + tan * 0.30 + nor * 0.015, e + tan * 0.30 - nor * 0.015, e + tan * 0.14 - nor * 0.085,
            e + tan * 0.03 - nor * 0.095, e - tan * 0.04 - nor * 0.045]
    bm.faces.new([bm.verts.new((p.x, p.y, 0.0)) for p in head])
    tip = e + tan * 0.29
    for sgn in (1.0, -1.0):                                         # forked tongue
        d = (tan + nor * 0.45 * sgn).normalized()
        k = Vector((-d.y, d.x))
        bm.faces.new([bm.verts.new((p.x, p.y, 0.0)) for p in (tip + k * 0.012, tip + d * 0.15, tip - k * 0.012)])
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        if f.normal.z < 0:
            f.normal_flip()
    return bm


# =============================================================================== the rod
def build_rod(P, M, tag, colorway, z_offset=0.0, frame_mesh=None):
    seg = rod_layout(P)
    R_outer, R_mid, R_end, rho = barrel_functions(P, seg)
    label = "GreenGold" if colorway == "green_gold" else "GoldGreen"
    col = new_collection("%s_Rod_%s_%s" % (GEN_TAG, tag, label))
    c_blank = new_collection(col.name + "_Blank", col)
    c_handle = new_collection(col.name + "_Handle", col)
    root = bpy.data.objects.new(col.name + "_root", None)
    root.empty_display_type = "ARROWS"; root.empty_display_size = 12.0
    root.location = (0.0, 0.0, z_offset)
    col.objects.link(root)
    pre = "%s_%s_" % (GEN_TAG, tag)
    SH, SB = int(P["SEGMENTS_HANDLE"]), int(P["SEGMENTS_BLANK"])
    mat_frame = M["emerald"] if colorway == "green_gold" else M["gold_frame"]
    mat_tube = M["gold_tube"] if colorway == "green_gold" else M["emerald_tube"]
    objs = {}

    def add(key, name, bm, c, mat, **kw):
        objs[key] = mesh_object(pre + name, bm, c, mat, root, **kw)
        return objs[key]

    # ---------------- blank ----------------
    xb = seg["blank"][1]
    r_t, r_b = P["BLANK_TIP_DIAMETER"] / 2.0, P["BLANK_BUTT_DIAMETER"] / 2.0

    def blank_r(x):
        return r_t + (r_b - r_t) * min(max(x / xb, 0.0), 1.0)
    prof = [(0.0, 0.0), (0.12, r_t * 0.55), (0.45, r_t * 0.9), (1.0, blank_r(1.0))]
    x = 20.0
    while x < xb - 1.0:
        prof.append((x, blank_r(x))); x += 20.0
    prof += [(xb + 1.5, r_b), (xb + 1.5, 0.0)]
    add("blank", "Blank", lathe_bmesh(prof, SB), c_blank, M["blank"])
    w = P["JOINT_RING_WIDTH"]
    for n, pos in enumerate(P["JOINT_RING_POSITIONS"]):
        xr = xb - pos
        rr = blank_r(xr)
        add("joint_%d" % n, "JointRing_%d" % n,
            lathe_bmesh(ring_profile(xr - w / 2, xr + w / 2, rr - 0.2, rr + 0.32, 0.12), SB, closed=True), c_blank, M["gold"])
        add("joint_%db" % n, "JointRing_%d_thin" % n,
            lathe_bmesh(ring_profile(xr + w / 2 + 0.8, xr + w / 2 + 1.5, rr - 0.2, rr + 0.22, 0.08), SB, closed=True), c_blank, M["gold"])
    wa, wb_ = P["FERRULE_RING_WIDTHS"]
    add("fring_a", "FerruleRing_thin", lathe_bmesh(ring_profile(xb - wb_ - 1.2 - wa, xb - wb_ - 1.2, r_b - 0.2, r_b + 0.26, 0.08), SB, closed=True), c_blank, M["gold"])
    add("fring_b", "FerruleRing_wide", lathe_bmesh(ring_profile(xb - wb_ + 0.2, xb + 0.2, r_b - 0.2, r_b + 0.42, 0.12), SB, closed=True), c_blank, M["gold"])
    # ---------------- logo ----------------
    if P["LOGO_TEXT"]:
        try:
            bm = text_bmesh(P["LOGO_TEXT"], P["LOGO_FONT"], P["LOGO_TRACKING"])
            x_left = _wrap_bmesh(bm, xb - P["LOGO_OFFSET"], P["LOGO_CAP_HEIGHT"], blank_r, 0.03)
            add("logo", "LogoText", bm, c_blank, M["logo"])
            if P["LOGO_EMBLEM"]:
                bm = serpent_bmesh()
                _wrap_bmesh(bm, x_left - 0.6 * P["LOGO_CAP_HEIGHT"], 1.55 * P["LOGO_CAP_HEIGHT"], blank_r, 0.03, step=0.15)
                add("emblem", "LogoEmblem", bm, c_blank, M["logo"])
        except Exception as ex:
            log("logo skipped:", ex)
    # ---------------- front: ferrule + cone (black), gold lip, gold band ----------------
    xfe0, xfe1 = seg["ferrule"]
    xc0, xc1 = seg["cone"]
    xcb0, xcb1 = seg["cone_band"]
    xg0, xg1 = seg["front_gold"]
    xf0, xf1 = seg["frame"]
    xh0, xh1 = seg["rear_gold"]
    xe0, xe1 = seg["cap"]
    r_f = P["FERRULE_DIAMETER"] / 2.0
    R_b = R_end + P["BAND_PROUD"]
    gt = P["GOLD_BAND_THICKNESS"]
    r_core = R_b - gt - 0.04
    r_sp = R_end - P["WALL_THICKNESS"] - 0.05
    pts = [(xfe0, 0.0), (xfe0, r_f), (xc0, r_f), (xc1, R_b), (xcb1, R_b), (xcb1, r_core), (xg1, r_core),
           (xg1, r_sp), (xg1 + 2.0, r_sp), (xg1 + 2.0, 0.0)]
    rad = [0.0, 0.35, 1.2, 0.7, 0.15, 0.0, 0.0, 0.0, 0.0, 0.0]
    add("front", "FrontCone_Ferrule", lathe_bmesh(round_corners(pts, rad, 6), SH), c_handle, M["black"])

    def cone_r(x):
        return r_f + (R_b - r_f) * (x - xc0) / (xc1 - xc0)
    xa_, xb2 = xc0 - 0.5, xc0 + P["CONE_LIP_LENGTH"]
    lip = round_corners([(xa_, r_f - 0.3), (xa_, r_f + 0.30), (xb2, cone_r(xb2) + 0.26), (xb2, cone_r(xb2) - 0.4)],
                        [0.0, 0.14, 0.14, 0.0], 4)
    add("lip", "ConeLip_Gold", lathe_bmesh(lip, SH, closed=True), c_handle, M["gold"])
    add("front_gold", "FrontBand_Gold",
        lathe_bmesh(ring_profile(xg0, xg1, R_b - gt, R_b, 0.22, groove_at=xg0 + 0.9), SH, closed=True), c_handle, M["gold"])
    # ---------------- frame (scale lattice) + inner tube ----------------
    if frame_mesh is None:
        frame_mesh, finfo = build_frame_mesh(P, seg, R_outer, pre + "ScaleFrame")
        frame_mesh.materials.append(M["emerald"])
    else:
        finfo = None
    frame = bpy.data.objects.new(pre + "ScaleFrame", frame_mesh)
    c_handle.objects.link(frame)
    frame.parent = root
    frame.material_slots[0].link = "OBJECT"
    frame.material_slots[0].material = mat_frame
    objs["frame"] = frame
    r_tube = P["INNER_TUBE_DIAMETER"] / 2.0
    add("tube", "InnerTube", lathe_bmesh([(xf0 + 1.0, 0.0), (xf0 + 1.0, r_tube), (xf1 - 1.0, r_tube), (xf1 - 1.0, 0.0)], 64),
        c_handle, mat_tube)
    # ---------------- rear: gold band, cap (black), gold button ----------------
    add("rear_gold", "RearBand_Gold",
        lathe_bmesh(ring_profile(xh0, xh1, R_b - gt, R_b, 0.22, groove_at=xh1 - 0.9), SH, closed=True), c_handle, M["gold"])
    pts = [(xf1 - 2.0, 0.0), (xf1 - 2.0, r_sp), (xf1, r_sp), (xf1, r_core), (xe0, r_core), (xe0, R_b), (xe1, R_b), (xe1, 0.0)]
    rad = [0.0, 0.0, 0.0, 0.0, 0.0, 0.15, P["CAP_END_RADIUS"], 0.0]
    add("cap", "ButtCap", lathe_bmesh(round_corners(pts, rad, 10), SH), c_handle, M["black"])
    if P["CAP_BUTTON_DIAMETER"] > 0:
        r_bt = min(P["CAP_BUTTON_DIAMETER"] / 2.0, R_b - P["CAP_END_RADIUS"] - 0.2)
        pts = [(xe1 - 0.3, 0.0), (xe1 - 0.3, r_bt), (xe1 + 0.45, r_bt), (xe1 + 0.45, 0.0)]
        add("button", "CapButton_Gold", lathe_bmesh(round_corners(pts, [0, 0, 0.3, 0], 5), SH), c_handle, M["gold"])
    return {"objects": objs, "segments": seg, "collection": col, "root": root, "tag": tag, "colorway": colorway,
            "frame_mesh": frame_mesh, "frame_info": finfo, "R_mid": R_mid, "R_end": R_end, "barrel_arc_radius": rho}


# =============================================================================== validation
def validate_rod(rod, P):
    me = rod["frame_mesh"]
    bm = bmesh.new()
    bm.from_mesh(me)
    V, E, F = len(bm.verts), len(bm.edges), len(bm.faces)
    non_manifold = sum(1 for e in bm.edges if not e.is_manifold)
    boundary = sum(1 for e in bm.edges if e.is_boundary)
    degenerate = sum(1 for f in bm.faces if f.calc_area() < 1e-9)
    seen = set(); comps = 0
    for v in bm.verts:
        if v.index in seen:
            continue
        comps += 1
        stack = [v]; seen.add(v.index)
        while stack:
            w = stack.pop()
            for e in w.link_edges:
                o = e.other_vert(w)
                if o.index not in seen:
                    seen.add(o.index); stack.append(o)
    genus = (2 * comps - (V - E + F)) / 2.0
    xr = np.array([(v.co.x, math.hypot(v.co.y, v.co.z)) for v in bm.verts])
    bm.free()
    seg = rod["segments"]
    xm = 0.5 * (seg["frame"][0] + seg["frame"][1])
    mid = xr[np.abs(xr[:, 0] - xm) < 0.5]
    N, ncol = int(P["SCALES_AROUND"]), int(P["SCALE_COLUMNS"])
    info = rod["frame_info"] or {}
    return {
        "frame_verts_edges_faces": [V, E, F],
        "mesh_components": comps,
        "non_manifold_edges": non_manifold,
        "boundary_edges": boundary,
        "degenerate_faces": degenerate,
        "openings_by_topology": genus - 1,
        "openings_expected": N * (ncol + 1),
        "outer_diameter_mid_mm": round(2 * float(mid[:, 1].max()), 4),
        "inner_diameter_mid_mm": round(2 * float(mid[:, 1].min()), 4),
        "outer_diameter_max_mm": round(2 * float(xr[:, 1].max()), 4),
        "frame_length_mm": round(float(xr[:, 0].max() - xr[:, 0].min()), 4),
        "frame_x": [round(seg["frame"][0], 3), round(seg["frame"][1], 3)],
        "lattice_x": [round(seg["lattice"][0], 3), round(seg["lattice"][1], 3)],
        "scale_column_pitch_mm": round(info.get("pitch", 0.0), 4),
        "scale_width_arc_mm": round(P["OUTER_DIAMETER"] / 2.0 * info.get("dtheta", 0.0), 4),
        "barrel_arc_radius_mm": (round(rod["barrel_arc_radius"], 1) if rod["barrel_arc_radius"] else None),
        "total_rod_length_mm": round(seg["total"], 3),
        "handle_length_mm": round(seg["total"] - seg["ferrule"][0], 3),
        "frame_build": info,
    }


# =============================================================================== studio
def setup_scene(P, cfg):
    scene = bpy.context.scene
    u = scene.unit_settings
    u.system = "METRIC"; u.scale_length = 0.001; u.length_unit = "MILLIMETERS"
    try:
        scene.render.engine = "CYCLES"
    except TypeError as ex:
        log("engine:", ex)
    try:
        scene.cycles.device = "GPU"
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dev_type in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = dev_type
                prefs.get_devices()
                break
            except Exception:
                continue
        for d in prefs.devices:
            d.use = True
    except Exception as ex:
        log("GPU setup skipped:", ex)
    scene.cycles.samples = int(cfg.get("samples", 256))
    scene.cycles.use_denoising = True
    scene.cycles.use_adaptive_sampling = True
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    try:
        scene.view_settings.view_transform = "AgX"
    except Exception:
        pass
    for look in ("AgX - Medium High Contrast", "Medium High Contrast"):
        try:
            scene.view_settings.look = look
            break
        except Exception:
            pass
    scene.view_settings.exposure = 0.0
    world = scene.world or bpy.data.worlds.new(GEN_TAG + "_World")
    scene.world = world
    try:
        world.use_nodes = True
    except Exception:
        pass
    nt = world.node_tree
    bg = next((n for n in nt.nodes if n.type == "BACKGROUND"), None)
    if bg is None:
        nt.nodes.clear()
        bg = nt.nodes.new("ShaderNodeBackground")
        out = nt.nodes.new("ShaderNodeOutputWorld")
        nt.links.new(bg.outputs[0], out.inputs[0])
    bg.inputs["Color"].default_value = (0.010, 0.010, 0.011, 1.0)
    bg.inputs["Strength"].default_value = 1.0


def look_at(ob, target):
    ob.rotation_euler = (Vector(target) - ob.location).to_track_quat("-Z", "Y").to_euler()


def add_camera(col, name, loc, target, lens=85.0, ortho_scale=None, fstop=None):
    cam = bpy.data.cameras.new(name)
    cam.sensor_width = 36.0; cam.clip_start = 1.0; cam.clip_end = 20000.0
    if ortho_scale:
        cam.type = "ORTHO"; cam.ortho_scale = ortho_scale
    else:
        cam.lens = lens
    ob = bpy.data.objects.new(name, cam)
    col.objects.link(ob)
    ob.location = loc
    look_at(ob, target)
    if fstop:
        cam.dof.use_dof = True
        cam.dof.focus_distance = (Vector(target) - Vector(loc)).length
        cam.dof.aperture_fstop = fstop
    return ob


def add_area(col, name, loc, target, size_x, size_y, energy, color=(1.0, 1.0, 1.0)):
    li = bpy.data.lights.new(name, "AREA")
    li.shape = "RECTANGLE"; li.size = size_x; li.size_y = size_y
    li.energy = energy; li.color = color
    ob = bpy.data.objects.new(name, li)
    col.objects.link(ob)
    ob.location = loc
    look_at(ob, target)
    return ob


def orbit(target, dist, azimuth, elevation):
    """Camera position: azimuth 0 = straight in front (-Y), positive = toward the tip (-X); elevation up."""
    az, el = math.radians(azimuth), math.radians(elevation)
    return (target[0] - dist * math.sin(az) * math.cos(el), target[1] - dist * math.cos(az) * math.cos(el),
            target[2] + dist * math.sin(el))


def setup_studio(P, M, rods, cfg):
    scene = bpy.context.scene
    seg = rods[0]["segments"]
    total = seg["total"]
    xf = 0.5 * (seg["frame"][0] + seg["frame"][1])
    xh = 0.5 * (seg["ferrule"][0] + seg["total"])
    x_mid = total / 2.0
    col = new_collection(GEN_TAG + "_Studio")
    z_floor = -(P["OUTER_DIAMETER"] / 2.0 + 0.03)
    # table + backdrop in one sweep (floor, large fillet, back wall) so no horizon line shows behind the rod
    bm = bmesh.new()
    S, y_back, r_sweep, z_top = 6000.0, 900.0, 700.0, 3000.0
    prof = [(-S, z_floor), (y_back, z_floor)]
    for i in range(1, 17):
        a = math.radians(90.0 * i / 16)
        prof.append((y_back + r_sweep * math.sin(a), z_floor + r_sweep * (1.0 - math.cos(a))))
    prof.append((y_back + r_sweep, z_top))
    rows = [(bm.verts.new((x_mid - S, y, z)), bm.verts.new((x_mid + S, y, z))) for y, z in prof]
    for (a0, a1), (b0, b1) in zip(rows[:-1], rows[1:]):
        bm.faces.new((a0, a1, b1, b0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        if f.normal.z < -0.5 or f.normal.y > 0.5:
            f.normal_flip()
    floor = mesh_object(GEN_TAG + "_Floor", bm, col, M["floor"], smooth=True, sharp_angle=60.0)
    # lights (watt values suit the mm-scaled scene: distances are hundreds of units)
    add_area(col, GEN_TAG + "_Key_TopFront", (xh - 30, -170, 300), (xh, 0, 0), 520, 150, 2.4e6)
    add_area(col, GEN_TAG + "_Rim_TopBack", (xh + 10, 190, 230), (xh, 0, 0), 620, 60, 1.3e6)
    add_area(col, GEN_TAG + "_Fill_FrontLow", (xh - 120, -420, 60), (xh, 0, 0), 600, 260, 2.6e5)
    add_area(col, GEN_TAG + "_Kick_Warm", (xh + 300, 120, 90), (xh, 0, 0), 240, 140, 3.0e5, (1.0, 0.78, 0.5))
    add_area(col, GEN_TAG + "_Strip_FullRod", (x_mid, -260, 520), (x_mid, 0, 0), total * 1.2, 120, 2.0e6)
    cams = {}
    tgt = (xh - 10.0, 0.0, 0.0)
    cams["hero"] = add_camera(col, GEN_TAG + "_Cam_Hero", orbit(tgt, 205.0, 17.0, 4.5), tgt, lens=50.0, fstop=4.0)
    cams["hero"].data.dof.focus_distance = (Vector((xh - 25.0, -P["OUTER_DIAMETER"] / 2.0, 0.0)) - cams["hero"].location).length
    cams["side"] = add_camera(col, GEN_TAG + "_Cam_HandleSide", (xh - 6, -500.0, 0.0), (xh - 6, 0.0, 0.0), ortho_scale=168.0)
    tgt = (xf + 3.0, -6.0, 1.0)
    cams["detail"] = add_camera(col, GEN_TAG + "_Cam_ScaleDetail", orbit(tgt, 78.0, -24.0, 22.0), tgt, lens=100.0, fstop=5.6)
    cams["full"] = add_camera(col, GEN_TAG + "_Cam_FullRod", (x_mid, -1500.0, 0.0), (x_mid, 0.0, 0.0), ortho_scale=total * 1.04)
    cams["variants"] = add_camera(col, GEN_TAG + "_Cam_Variants", (xh - 6, -500.0, -15.0), (xh - 6, 0.0, -15.0), ortho_scale=168.0)
    scene.camera = cams["hero"]
    return cams, floor


RENDER_RES = {"hero": (2400, 640), "side": (1920, 640), "detail": (1600, 1100), "full": (2560, 360), "variants": (1920, 900)}


def render_view(cams, view, filepath, cfg, rods, floor):
    scene = bpy.context.scene
    scale = float(cfg.get("scale", 1.0))
    rx, ry = RENDER_RES[view]
    scene.render.resolution_x = int(rx * scale); scene.render.resolution_y = int(ry * scale)
    scene.render.resolution_percentage = 100
    scene.camera = cams[view]
    hidden = [r for r in rods if r.get("hidden")]
    show_b = (view == "variants")
    for r in hidden:                                   # the second colourway is only shown in the variants view
        r["collection"].hide_render = not show_b
    floor.hide_render = view in ("variants", "side", "full")   # pure side views: plain dark background, no table
    scene.render.filepath = filepath
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    for r in hidden:
        r["collection"].hide_render = True
    floor.hide_render = False
    log("rendered %s -> %s (%.1fs)" % (view, filepath, time.time() - t0))


def frame_viewport(target, dist):
    try:
        for win in bpy.context.window_manager.windows:
            for area in win.screen.areas:
                if area.type == "VIEW_3D":
                    sp = area.spaces.active
                    sp.clip_start = 1.0; sp.clip_end = 100000.0
                    r3d = sp.region_3d
                    r3d.view_perspective = "PERSP"
                    r3d.view_location = target
                    r3d.view_distance = dist
                    r3d.view_rotation = (Vector(orbit((0, 0, 0), 1.0, 25.0, 14.0))).to_track_quat("Z", "Y")
    except Exception as ex:
        log("viewport framing skipped:", ex)


# =============================================================================== main
def main(cfg):
    t0 = time.time()
    P = dict(PARAMS)
    P.update(cfg.get("params", {}))
    clear_generated()
    if cfg.get("clear_scene"):
        for ob in list(bpy.context.scene.objects):
            bpy.data.objects.remove(ob, do_unlink=True)
        try:
            bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=False, do_recursive=True)
        except Exception:
            pass
    setup_scene(P, cfg)
    M = make_materials(P)
    main_way = P["COLORWAY"]
    other_way = "gold_green" if main_way == "green_gold" else "green_gold"
    rods = [build_rod(P, M, "A", main_way, 0.0)]
    if cfg.get("variant_b", True):
        rod_b = build_rod(P, M, "B", other_way, -30.0, frame_mesh=rods[0]["frame_mesh"])
        rod_b["hidden"] = True
        rods.append(rod_b)
    cams, floor = setup_studio(P, M, rods, cfg)
    bpy.context.view_layer.update()
    report = validate_rod(rods[0], P)
    for rod in rods:
        if rod.get("hidden"):
            rod["collection"].hide_viewport = True
            rod["collection"].hide_render = True
    seg = rods[0]["segments"]
    frame_viewport((0.5 * (seg["ferrule"][0] + seg["total"]), 0.0, 0.0), 300.0)
    if cfg.get("report"):
        os.makedirs(os.path.dirname(cfg["report"]), exist_ok=True)
        with open(cfg["report"], "w", encoding="utf-8") as fh:
            json.dump({"blender": bpy.app.version_string,
                       "params": {k: (list(v) if isinstance(v, tuple) else v) for k, v in P.items()},
                       "report": report}, fh, indent=2)
    if cfg.get("save"):
        path = cfg["save"]
        os.makedirs(os.path.dirname(path), exist_ok=True)
        win = bpy.context.window_manager.windows[0] if bpy.context.window_manager.windows else None
        if win is not None:
            with bpy.context.temp_override(window=win):
                bpy.ops.wm.save_as_mainfile(filepath=path, copy=False)
        else:
            bpy.ops.wm.save_as_mainfile(filepath=path, copy=False)
        log("saved", path)
    for view, path in cfg.get("render", {}).items():
        os.makedirs(os.path.dirname(path), exist_ok=True)
        render_view(cams, view, path, cfg, rods, floor)
    log("done in %.1fs" % (time.time() - t0))
    log("VALIDATION", json.dumps(report))
    return {"report": report, "rods": rods, "cams": cams, "floor": floor}


def _cli_config():
    cfg = {}
    if "--" in sys.argv:
        args = sys.argv[sys.argv.index("--") + 1:]
        i = 0
        while i < len(args):
            a = args[i]
            if a == "--save":
                cfg["save"] = args[i + 1]; i += 2
            elif a == "--report":
                cfg["report"] = args[i + 1]; i += 2
            elif a == "--samples":
                cfg["samples"] = int(args[i + 1]); i += 2
            elif a == "--render":
                cfg["render"] = dict(kv.split("=", 1) for kv in args[i + 1].split(",")); i += 2
            elif a == "--no-variant-b":
                cfg["variant_b"] = False; i += 1
            else:
                i += 1
    return cfg


if __name__ == "__main__" or "RUN_CONFIG" in globals():
    _cfg = dict(globals().get("RUN_CONFIG") or {})
    if not _cfg and __name__ == "__main__":
        _cfg = _cli_config()
    RESULT = main(_cfg)
