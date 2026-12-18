# -*- coding: utf-8 -*-
"""
shrimp_rod_generator.py
=======================
Parametric reconstruction of the premium green shrimp fishing rod
(reference render: 11003311.png, client note: reduce floral density by ~half).

Blender 5.2 LTS / bpy.   Units: 1 Blender unit = 1 millimetre (scene displays mm).
Axis: rod along +X, tip at x = 0, butt at x = +TOTAL_LENGTH.  Camera-facing side = -Y, up = +Z.

HOW TO RUN
  * Blender > Text Editor > open this file > Run Script
        -> rebuilds everything from PARAMS (default: one rod with FLOWERS_PER_ROW flowers)
  * Blender MCP (execute_blender_code):
        RUN_CONFIG = {"mode": "variant", "flowers": 4}; exec(open(path, encoding="utf-8").read())
  * Headless:
        blender -b --python shrimp_rod_generator.py -- --variant 4 --save out.blend --render full=full.png

RUN_CONFIG keys (all optional):
  mode      "variant" (one rod, z = 0)  |  "master" (several rods stacked; default: C visible at z=0, A/B built but hidden)
  variants  master mode: list of [flowers, tag, z_offset, layout, hidden]
  flowers   flowers per longitudinal row for mode "variant" (default PARAMS["FLOWERS_PER_ROW"])
  params    dict of PARAMS overrides
  save      path of the .blend to save after generation
  render    {"full": path, "quarter": path, "closeup": path, "ortho": path, "comparison": path}
  samples   Cycles samples (default 256);  scale: render resolution multiplier (default 1.0)
  report    path of a JSON validation report to write
  clear_scene  True removes every other object from the scene first (default scene cube, camera, light)

Changing FLOWERS_PER_ROW from 4 to 3 (or any value) and re-running regenerates the complete pattern;
the flower geometry itself (petal shape / size) never changes with the count.
"""
import bpy, bmesh, math, os, sys, json, time
from mathutils import Vector

# =============================================================================== PARAMETERS
PARAMS = {
    # ---- Supplied provisional inputs (NOT confirmed CNC specifications) -------------------
    "OUTER_DIAMETER": 18.0,            # mm  handle outer diameter
    "WALL_THICKNESS": 1.5,             # mm  perforated wall  (inner diameter = 15.0 derived)
    "DECORATIVE_ZONE_LENGTH": 90.0,    # mm  cylindrical decorative handle section
    "ACTIVE_FLORAL_LENGTH": 76.0,      # mm  length that carries the flower lattice (kept separate from the zone)
    "FLORAL_ZONE_OFFSET": 0.0,         # mm  shift of the active region toward the butt (+). 0 = centred (as briefed).
                                       #     Reference image suggests about +3.5 mm (pattern sits nearer the butt).
    # ---- Floral lattice --------------------------------------------------------------------
    "FLOWERS_PER_ROW": 4,              # Variant A = 4, Variant B = 3  (reference ~ 6 per row at 12 mm pitch)
    "FLOWER_SPACING": 0.0,             # mm axial pitch; 0 = auto-fit FLOWERS_PER_ROW into ACTIVE_FLORAL_LENGTH
    "CIRCUMFERENTIAL_ROW_COUNT": 6,    # rows around the handle (reference: 6, 60 deg apart)
    "ROW_STAGGER": 0.5,                # alternate rows shifted by this fraction of the pitch (reference lattice = 0.5)
    "ROW_LAYOUT": "alternate",         # "equal": every row carries FLOWERS_PER_ROW flowers, alternate rows shifted by ROW_STAGGER*pitch
                                       # "alternate": rows alternate FLOWERS_PER_ROW and FLOWERS_PER_ROW-1 flowers, the shorter rows
                                       #              sitting midway between the longer rows' flowers (4/3 interleaved lattice)
    "PATTERN_ROTATION": 0.0,           # deg, rotates every flower about its own normal. 0 = one petal pair circumferential (reference)
    "PATTERN_PHASE": 0.0,              # deg, rotates the whole lattice about the rod axis. 0 = one row faces the camera (-Y)
    # ---- Flower geometry (identical for every variant) -------------------------------------
    "FLOWER_SIZE": 9.6,                # mm tip-to-tip diameter of the un-stretched flower (= 2 * (hub + PETAL_LENGTH))
    "PETAL_LENGTH": 4.2,               # mm radial length of one petal; hub radius = FLOWER_SIZE/2 - PETAL_LENGTH
    "PETAL_WIDTH": 1.5,                # mm maximum width of one petal (marquise / lens shaped, pointed curved tips)
    "PETAL_COUNT": 6,
    "FLOWER_AXIAL_STRETCH": 1.2,       # image-derived: flowers in the render are slightly elongated along the rod axis.
                                       # 1.0 = perfectly 6-fold symmetric rosette.
    "PETAL_PROFILE_SEGMENTS": 14,      # outline samples per petal side
    "CUTOUT_EDGE_BEVEL": 0.08,         # mm bevel on the cut edges (0 = no bevel modifier)
    "CUTOUT_WELD_DISTANCE": 0.003,     # mm merge distance that removes zero-area bevel faces at the petal tips
    # ---- Handle body (image-derived, provisional) --------------------------------------------
    "HANDLE_TAPER": 0.44,              # cone start diameter / OUTER_DIAMETER   (image ~ 7.9 / 18)
    "HANDLE_TAPER_LENGTH": 58.0,       # mm emerald tapered connection
    "GOLD_RING_WIDTH": 1.2,            # mm transition gold accent rings
    "REAR_SHOULDER_LENGTH": 8.6,       # mm convex taper from the handle to the rear ring
    "REAR_RING_DIAMETER": 15.1,        # mm rear champagne-gold knurled ring
    "REAR_RING_WIDTH": 2.9,
    "REAR_KNURL_COUNT": 72,
    "REAR_KNURL_DEPTH": 0.10,
    "END_CAP_LENGTH": 4.3,             # mm rounded rear end cap
    "END_CAP_DIAMETER": 14.4,
    "LINER_CLEARANCE": 0.2,            # mm gap between the perforated wall and the gold liner seen through the cut-outs
    # ---- Barrel curvature of the decorative tube (photo-derived, provisional) ----------------
    "HANDLE_BARREL_END_DIAMETER": 16.2, # mm outer diameter at both ends of the decorative zone; OUTER_DIAMETER is the
                                       #     diameter at mid-length. Equal values = straight cylinder. Caliper photo: end/mid ~ 0.90
    "BARREL_CONSTANT_WALL": True,      # True: inner surface follows the arc (wall = WALL_THICKNESS everywhere)
                                       # False: straight bore of INNER diameter, wall thins toward the ends
    # ---- Rod / transition (image-derived, provisional; total rod length NOT confirmed) --------
    "SHAFT_LENGTH": 193.0,             # mm black/green spiral shaft (image proportion only)
    "SHAFT_TIP_DIAMETER": 1.5,
    "SHAFT_BUTT_DIAMETER": 3.8,
    "TIP_BAND_POSITIONS": (15.0, 21.0, 27.0),   # mm from the tip, thin gold windings
    "TIP_BAND_WIDTH": 1.0,
    "RING1_DIAMETER": 4.6,
    "GREY_SECTION_LENGTH": 30.0,       # mm glossy gunmetal transition section
    "GREY_SECTION_DIAMETER": 5.0,
    "RING2_DIAMETER": 5.4,
    "CONNECTOR_LENGTH": 21.6,          # mm emerald twisted connector before the cone
    "CONNECTOR_DIAMETER": 5.2,
    "SHAFT_SPIRAL_PITCH": 90.0,        # mm per turn of the green stripe on the shaft
    "SHAFT_GREEN_FRACTION": 0.30,
    "CONNECTOR_SPIRAL_PITCH": 24.0,
    # ---- Mesh resolution ----------------------------------------------------------------------
    "SEGMENTS_HANDLE": 144,
    "SEGMENTS_MID": 64,
    "SEGMENTS_SHAFT": 48,
    "TUBE_AXIAL_STEP": 2.5,
    "TUBE_SMOOTH_ANGLE": 12.0,         # deg; must stay above 360/SEGMENTS_HANDLE and below the bevel facet angle (30)
}

GEN_TAG = "SR"            # everything generated lives in collections / datablocks named SR_*


# =============================================================================== small helpers
def srgb(r, g, b, a=1.0):
    def f(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (f(r), f(g), f(b), a)


def log(*a):
    print("[SR]", *a)


def clear_generated():
    """Remove every collection / object / datablock created by a previous run."""
    def kill_collection(col):
        for child in list(col.children):
            kill_collection(child)
        for ob in list(col.objects):
            bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.collections.remove(col)
    names = [c.name for c in bpy.data.collections if c.name.startswith(GEN_TAG + "_")]
    for name in names:
        col = bpy.data.collections.get(name)
        if col is not None:
            kill_collection(col)
    for mat in list(bpy.data.materials):
        if mat.name.startswith(GEN_TAG + "_"):
            bpy.data.materials.remove(mat)
    for ng in list(bpy.data.node_groups):
        if ng.name.startswith(GEN_TAG + "_"):
            bpy.data.node_groups.remove(ng)
    for coll_name in ("meshes", "curves", "lights", "cameras"):
        coll = getattr(bpy.data, coll_name)
        for idb in list(coll):
            if idb.name.startswith(GEN_TAG + "_") and idb.users == 0:
                coll.remove(idb)
    try:
        bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=False, do_recursive=True)
    except Exception:
        pass


def new_collection(name, parent=None):
    col = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(col)
    return col


def finish_bmesh(bm, smooth=True, sharp_angle=30.0):
    """Mark faces smooth and edges sharper than sharp_angle as sharp (Blender 4.1+ shading)."""
    if smooth:
        for f in bm.faces:
            f.smooth = True
        thr = math.radians(sharp_angle)
        for e in bm.edges:
            if len(e.link_faces) == 2:
                if e.calc_face_angle(0.0) > thr:
                    e.smooth = False
    else:
        for f in bm.faces:
            f.smooth = False


def mesh_object(name, bm, col, mat=None, parent=None, smooth=True, sharp_angle=30.0):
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
    """Revolve a list of (x, r) points about the X axis. r == 0 creates a pole vertex.
    closed=True connects the last point back to the first (closed profile loop, e.g. a tube)."""
    bm = bmesh.new()
    rings = []
    for x, r in profile:
        if r < 1e-6:
            rings.append([bm.verts.new((x, 0.0, 0.0))])
        else:
            rings.append([ring_vert(bm, x, r, 2 * math.pi * k / segments) for k in range(segments)])
    n = len(rings)
    pairs = [(i, (i + 1) % n) for i in range(n if closed else n - 1)]
    for i, j in pairs:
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


def solid_cylinder_profile(x0, x1, r):
    return [(x0, 0.0), (x0, r), (x1, r), (x1, 0.0)]


def knurl_ring_bmesh(x0, x1, r_outer, depth, count):
    bm = bmesh.new()
    n = 2 * count
    rings = []
    for x in (x0, x1):
        ring = []
        for k in range(n):
            r = r_outer - (depth if (k % 2) else 0.0)
            ring.append(ring_vert(bm, x, r, 2 * math.pi * k / n))
        rings.append(ring)
    p0 = bm.verts.new((x0, 0.0, 0.0))
    p1 = bm.verts.new((x1, 0.0, 0.0))
    for k in range(n):
        k1 = (k + 1) % n
        bm.faces.new((rings[0][k], rings[0][k1], rings[1][k1], rings[1][k]))
        bm.faces.new((p0, rings[0][k1], rings[0][k]))
        bm.faces.new((p1, rings[1][k], rings[1][k1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


# =============================================================================== materials
def principled(name, base, metallic=1.0, roughness=0.3, coat=0.0, coat_rough=0.1, specular=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = base
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    for key, val in (("Coat Weight", coat), ("Coat Roughness", coat_rough)):
        if key in bsdf.inputs:
            bsdf.inputs[key].default_value = val
    if specular is not None and "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    return mat


def spiral_material(name, col_a, col_b, pitch, fraction, rough_a, rough_b, metal_a, metal_b,
                    coat_a=0.0, coat_b=0.0, softness=0.12):
    """Two-tone helical stripe in object space: colour B occupies `fraction` of each turn."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial"); out.location = (900, 0)
    tc = nodes.new("ShaderNodeTexCoord"); tc.location = (-900, 0)
    sep = nodes.new("ShaderNodeSeparateXYZ"); sep.location = (-700, 0)
    links.new(tc.outputs["Object"], sep.inputs[0])
    negy = nodes.new("ShaderNodeMath"); negy.operation = "MULTIPLY"; negy.inputs[1].default_value = -1.0; negy.location = (-520, -120)
    links.new(sep.outputs["Y"], negy.inputs[0])
    atan = nodes.new("ShaderNodeMath"); atan.operation = "ARCTAN2"; atan.location = (-340, -120)
    links.new(sep.outputs["Z"], atan.inputs[0])
    links.new(negy.outputs[0], atan.inputs[1])
    angn = nodes.new("ShaderNodeMath"); angn.operation = "DIVIDE"; angn.inputs[1].default_value = 2 * math.pi; angn.location = (-160, -120)
    links.new(atan.outputs[0], angn.inputs[0])
    xdiv = nodes.new("ShaderNodeMath"); xdiv.operation = "DIVIDE"; xdiv.inputs[1].default_value = pitch; xdiv.location = (-160, 80)
    links.new(sep.outputs["X"], xdiv.inputs[0])
    add = nodes.new("ShaderNodeMath"); add.operation = "ADD"; add.location = (20, 0)
    links.new(xdiv.outputs[0], add.inputs[0]); links.new(angn.outputs[0], add.inputs[1])
    mul = nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 2 * math.pi; mul.location = (200, 0)
    links.new(add.outputs[0], mul.inputs[0])
    cos = nodes.new("ShaderNodeMath"); cos.operation = "COSINE"; cos.location = (380, 0)
    links.new(mul.outputs[0], cos.inputs[0])
    mr = nodes.new("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHSTEP"; mr.location = (560, 0)
    thr = math.cos(math.pi * fraction)
    mr.inputs["From Min"].default_value = thr - softness
    mr.inputs["From Max"].default_value = thr + softness
    links.new(cos.outputs[0], mr.inputs["Value"])

    def bsdf(col, rough, metal, coat, y):
        b = nodes.new("ShaderNodeBsdfPrincipled"); b.location = (560, y)
        b.inputs["Base Color"].default_value = col
        b.inputs["Metallic"].default_value = metal
        b.inputs["Roughness"].default_value = rough
        if "Coat Weight" in b.inputs:
            b.inputs["Coat Weight"].default_value = coat
            b.inputs["Coat Roughness"].default_value = 0.08
        return b
    ba = bsdf(col_a, rough_a, metal_a, coat_a, -250)
    bb = bsdf(col_b, rough_b, metal_b, coat_b, -650)
    mix = nodes.new("ShaderNodeMixShader"); mix.location = (760, 0)
    links.new(mr.outputs["Result"], mix.inputs["Fac"])
    links.new(ba.outputs[0], mix.inputs[1])
    links.new(bb.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], out.inputs["Surface"])
    return mat


def make_materials(P):
    M = {}
    M["emerald"] = principled(GEN_TAG + "_EmeraldMetal", srgb(34, 148, 94), 1.0, 0.22, coat=0.25, coat_rough=0.05)
    M["emerald_dark"] = principled(GEN_TAG + "_EmeraldDark", srgb(14, 92, 56), 1.0, 0.16, coat=0.4, coat_rough=0.05)
    M["gold"] = principled(GEN_TAG + "_ChampagneGold", srgb(232, 192, 136), 1.0, 0.30)
    M["gold_liner"] = principled(GEN_TAG + "_GoldLiner", srgb(214, 168, 108), 1.0, 0.42)
    try:
        bsdf = M["gold_liner"].node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Emission Color"].default_value = srgb(214, 168, 108)
        bsdf.inputs["Emission Strength"].default_value = 0.25
    except Exception:
        pass
    M["gunmetal"] = principled(GEN_TAG + "_Gunmetal", srgb(118, 121, 126), 1.0, 0.16)
    M["shaft"] = spiral_material(GEN_TAG + "_ShaftSpiral",
                                 srgb(10, 10, 12), srgb(16, 112, 64),
                                 P["SHAFT_SPIRAL_PITCH"], P["SHAFT_GREEN_FRACTION"],
                                 0.12, 0.30, 0.35, 0.95, coat_a=0.9, coat_b=0.3)
    M["connector"] = spiral_material(GEN_TAG + "_ConnectorSpiral",
                                     srgb(10, 70, 42), srgb(40, 160, 100),
                                     P["CONNECTOR_SPIRAL_PITCH"], 0.5,
                                     0.22, 0.27, 1.0, 1.0, softness=0.25)
    M["label"] = principled(GEN_TAG + "_Label", (0.85, 0.85, 0.85, 1.0), 0.0, 0.5)
    try:
        bsdf = M["label"].node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Emission Color"].default_value = (0.9, 0.9, 0.9, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 1.0
    except Exception:
        pass
    return M


def smooth_by_angle_group(angle_deg):
    """Minimal self-contained 'Smooth by Angle' geometry-nodes group (applied after the boolean)."""
    name = GEN_TAG + "_SmoothByAngle"
    ng = bpy.data.node_groups.get(name)
    if ng:
        return ng
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    n_in = ng.nodes.new("NodeGroupInput"); n_in.location = (-600, 0)
    n_out = ng.nodes.new("NodeGroupOutput"); n_out.location = (400, 0)
    faces = ng.nodes.new("GeometryNodeSetShadeSmooth"); faces.domain = "FACE"; faces.location = (-300, 0)
    faces.inputs["Shade Smooth"].default_value = True
    edges = ng.nodes.new("GeometryNodeSetShadeSmooth"); edges.domain = "EDGE"; edges.location = (100, 0)
    edges.inputs["Shade Smooth"].default_value = False
    ang = ng.nodes.new("GeometryNodeInputMeshEdgeAngle"); ang.location = (-300, -250)
    cmp = ng.nodes.new("FunctionNodeCompare"); cmp.data_type = "FLOAT"; cmp.operation = "GREATER_THAN"; cmp.location = (-100, -250)
    cmp.inputs[1].default_value = math.radians(angle_deg)
    L = ng.links
    L.new(n_in.outputs[0], faces.inputs["Geometry"])
    L.new(faces.outputs["Geometry"], edges.inputs["Geometry"])
    L.new(ang.outputs["Unsigned Angle"], cmp.inputs[0])
    L.new(cmp.outputs["Result"], edges.inputs["Selection"])
    L.new(edges.outputs["Geometry"], n_out.inputs[0])
    return ng


# =============================================================================== floral lattice
def petal_outline(L, W, nseg):
    """Closed marquise (lens) outline in petal coordinates: s along the petal (0 = hub end, L = tip), t across."""
    rho = (L * L + W * W) / (4.0 * W)          # radius of the two bounding arcs

    def half(s):
        return math.sqrt(max(rho * rho - (s - L / 2.0) ** 2, 0.0)) - (rho - W / 2.0)
    pts = []
    for i in range(nseg + 1):
        s = L * i / nseg
        pts.append((s, half(s)))
    for i in range(nseg - 1, 0, -1):
        s = L * i / nseg
        pts.append((s, -half(s)))
    return pts


def flower_layout(P, x_zone_a, x_zone_b):
    """Return flower centres (x, theta, row, index) and the shared petal outlines
    (u = axial mm, v = circumferential arc mm, measured on the outer surface)."""
    R_out = P["OUTER_DIAMETER"] / 2.0
    L, W = P["PETAL_LENGTH"], P["PETAL_WIDTH"]
    hub = P["FLOWER_SIZE"] / 2.0 - L
    if hub < 0.15:
        raise ValueError("FLOWER_SIZE/2 - PETAL_LENGTH (hub radius) must be >= 0.15 mm, got %.3f" % hub)
    stretch = P["FLOWER_AXIAL_STRETCH"]
    outline = petal_outline(L, W, P["PETAL_PROFILE_SEGMENTS"])
    petals = []
    for j in range(P["PETAL_COUNT"]):
        a = math.radians(P["PATTERN_ROTATION"] + 90.0 + 360.0 * j / P["PETAL_COUNT"])
        ca, sa = math.cos(a), math.sin(a)
        pts = [(((hub + s) * ca - t * sa) * stretch, (hub + s) * sa + t * ca) for s, t in outline]
        petals.append(pts)
    a_u = max(abs(u) for pts in petals for u, v in pts)      # axial half extent of one flower
    a_v = max(abs(v) for pts in petals for u, v in pts)      # circumferential half extent (arc)
    N = max(1, int(P["FLOWERS_PER_ROW"]))
    mode = str(P.get("ROW_LAYOUT", "equal")).lower()
    alternate = (mode == "alternate")
    stag = 0.5 if alternate else float(P["ROW_STAGGER"])
    L_act = P["ACTIVE_FLORAL_LENGTH"]
    denom = (N - 1) if alternate else (N - 1 + stag)      # pitches spanned by the union of all rows
    if P["FLOWER_SPACING"] > 0:
        pitch = P["FLOWER_SPACING"]
    else:
        pitch = (L_act - 2 * a_u) / denom if denom > 0 else 0.0
    span = denom * pitch + 2 * a_u
    x_center = 0.5 * (x_zone_a + x_zone_b) + P["FLORAL_ZONE_OFFSET"]
    x_first = x_center - span / 2.0 + a_u
    rows = int(P["CIRCUMFERENTIAL_ROW_COUNT"])
    flowers = []
    for k in range(rows):
        theta = math.radians(P["PATTERN_PHASE"] + 360.0 * k / rows)
        if alternate and (k % 2):
            count, shift = max(N - 1, 0), 0.5 * pitch       # shorter row, midway between the longer row's flowers
        else:
            count, shift = N, (stag * pitch if (k % 2) else 0.0)
        for i in range(count):
            flowers.append((x_first + shift + i * pitch, theta, k, i))
    warn = []
    if rows % 2 and stag:
        warn.append("odd CIRCUMFERENTIAL_ROW_COUNT with ROW_STAGGER: rows %d and 0 share the same offset (seam)" % (rows - 1))
    if N > 1 and pitch < 2 * a_u:
        warn.append("flowers overlap along the axis (pitch %.2f < flower extent %.2f)" % (pitch, 2 * a_u))
    row_arc = 2 * math.pi * R_out / rows
    if row_arc < 2 * a_v and stag == 0:
        warn.append("adjacent rows overlap circumferentially (row arc %.2f < flower extent %.2f)" % (row_arc, 2 * a_v))
    return {"flowers": flowers, "petals": petals, "pitch": pitch, "span": span, "a_u": a_u, "a_v": a_v,
            "hub": hub, "R_out": R_out, "x_start": x_center - span / 2.0, "x_end": x_center + span / 2.0,
            "rows": rows, "per_row": N, "per_row_alt": (N - 1 if alternate else N), "layout": mode,
            "warnings": warn, "row_arc": row_arc}


def cutters_bmesh(layout, R_inner, R_outer, margin=0.8):
    """One closed, triangulated radial prism per petal (walls radial to the surface).
    R_inner / R_outer are radii (floats) or callables radius(x) for a curved (barrel) tube."""
    bm = bmesh.new()
    fi = R_inner if callable(R_inner) else (lambda x: R_inner)
    fo = R_outer if callable(R_outer) else (lambda x: R_outer)
    for (xc, th, k, i) in layout["flowers"]:
        Rc = fo(xc)
        for pts in layout["petals"]:
            ring_i, ring_o = [], []
            for (u, v) in pts:
                phi = th + v / Rc
                x = xc + u
                ring_i.append(ring_vert(bm, x, fi(x) - margin, phi))
                ring_o.append(ring_vert(bm, x, fo(x) + margin, phi))
            uc = sum(u for u, v in pts) / len(pts)
            vc = sum(v for u, v in pts) / len(pts)
            phic = th + vc / Rc
            ci = ring_vert(bm, xc + uc, fi(xc + uc) - margin, phic)
            co = ring_vert(bm, xc + uc, fo(xc + uc) + margin, phic)
            n = len(pts)
            for a in range(n):
                b = (a + 1) % n
                bm.faces.new((ring_i[a], ring_i[b], ring_o[b]))
                bm.faces.new((ring_i[a], ring_o[b], ring_o[a]))
                bm.faces.new((ci, ring_i[b], ring_i[a]))
                bm.faces.new((co, ring_o[a], ring_o[b]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def min_bridge(layout):
    """Smallest metal bridge between neighbouring cut-outs (mm), evaluated on the unrolled outer surface."""
    R = layout["R_out"]
    circ = 2 * math.pi * R
    flowers = layout["flowers"]
    petals = layout["petals"]

    def pts_of(f):
        xc, th = f[0], f[1]
        return [[(xc + u, th * R + v) for u, v in pet] for pet in petals]
    best = 1e9
    pf = pts_of(flowers[0])
    np_ = len(pf)
    for j in range(np_):
        A, B = pf[j], pf[(j + 1) % np_]
        for (x1, y1) in A:
            for (x2, y2) in B:
                d = math.hypot(x1 - x2, y1 - y2)
                if d < best:
                    best = d
    within = best
    best2 = 1e9
    reach = layout["pitch"] + 2 * layout["a_u"] + 1.0
    for ia, fa in enumerate(flowers):
        pa = [p for pet in pts_of(fa) for p in pet]
        for ib in range(ia + 1, len(flowers)):
            fb = flowers[ib]
            if abs(fa[0] - fb[0]) > reach:
                continue
            darc = (fb[1] - fa[1]) * R
            darc = (darc + circ / 2) % circ - circ / 2
            if abs(darc) > 2 * layout["a_v"] + 2.0:
                continue
            pb = [(fb[0] + u, fa[1] * R + darc + v) for pet in petals for (u, v) in pet]
            for (x1, y1) in pa:
                for (x2, y2) in pb:
                    d = math.hypot(x1 - x2, y1 - y2)
                    if d < best2:
                        best2 = d
    return within, (best2 if best2 < 1e8 else None)


# =============================================================================== the rod
def rod_layout(P):
    x = 0.0
    seg = {}
    seg["shaft"] = (x, x + P["SHAFT_LENGTH"]); x = seg["shaft"][1]
    seg["ring1"] = (x, x + P["GOLD_RING_WIDTH"]); x = seg["ring1"][1]
    seg["grey"] = (x, x + P["GREY_SECTION_LENGTH"]); x = seg["grey"][1]
    seg["ring2"] = (x, x + P["GOLD_RING_WIDTH"]); x = seg["ring2"][1]
    seg["connector"] = (x, x + P["CONNECTOR_LENGTH"]); x = seg["connector"][1]
    seg["cone"] = (x, x + P["HANDLE_TAPER_LENGTH"]); x = seg["cone"][1]
    seg["tube"] = (x, x + P["DECORATIVE_ZONE_LENGTH"]); x = seg["tube"][1]
    seg["shoulder"] = (x, x + P["REAR_SHOULDER_LENGTH"]); x = seg["shoulder"][1]
    seg["rear_ring"] = (x, x + P["REAR_RING_WIDTH"]); x = seg["rear_ring"][1]
    seg["cap"] = (x, x + P["END_CAP_LENGTH"]); x = seg["cap"][1]
    seg["total"] = x
    return seg


def build_rod(P, M, tag, z_offset=0.0):
    """Build one complete rod. Returns dict with objects, layout and segment table."""
    seg = rod_layout(P)
    R_out = P["OUTER_DIAMETER"] / 2.0
    R_in = R_out - P["WALL_THICKNESS"]
    if str(P.get("ROW_LAYOUT", "equal")).lower() == "alternate":
        n_lbl = "%d-%d" % (P["FLOWERS_PER_ROW"], P["FLOWERS_PER_ROW"] - 1)
    else:
        n_lbl = "%d" % P["FLOWERS_PER_ROW"]
    col = new_collection("%s_Rod_%sflowers_%s" % (GEN_TAG, n_lbl, tag))
    c_shaft = new_collection(col.name + "_Shaft", col)
    c_trans = new_collection(col.name + "_Transition", col)
    c_handle = new_collection(col.name + "_Handle", col)
    c_cut = new_collection(col.name + "_Cutters", col)
    root = bpy.data.objects.new(col.name + "_root", None)
    root.empty_display_type = "ARROWS"; root.empty_display_size = 20.0
    root.location = (0.0, 0.0, z_offset)
    col.objects.link(root)
    objs = {}

    # ---------------- shaft (tapered, rounded tip) ----------------
    xs0, xs1 = seg["shaft"]
    r_t, r_b = P["SHAFT_TIP_DIAMETER"] / 2.0, P["SHAFT_BUTT_DIAMETER"] / 2.0

    def shaft_r(x):
        return r_t + (r_b - r_t) * (x - 2.0) / max(xs1 - 2.0, 1e-6) if x > 2.0 else r_t
    prof = [(xs0, 0.0), (xs0 + 0.25, r_t * 0.55), (xs0 + 0.8, r_t * 0.9), (xs0 + 2.0, r_t)]
    xx = 20.0
    while xx < xs1 - 1.0:
        prof.append((xx, shaft_r(xx))); xx += 20.0
    prof += [(xs1, r_b), (xs1, 0.0)]
    objs["shaft"] = mesh_object(col.name + "_Shaft", lathe_bmesh(prof, P["SEGMENTS_SHAFT"]), c_shaft, M["shaft"], root)
    for n, pos in enumerate(P["TIP_BAND_POSITIONS"]):
        w = P["TIP_BAND_WIDTH"]
        rr = shaft_r(pos) + 0.08
        objs["tip_band_%d" % n] = mesh_object(col.name + "_TipBand_%d" % n,
                                             lathe_bmesh(solid_cylinder_profile(pos - w / 2, pos + w / 2, rr), P["SEGMENTS_SHAFT"]),
                                             c_shaft, M["gold"], root)
    # ---------------- transition: ring1, grey, ring2, connector ----------------
    objs["ring1"] = mesh_object(col.name + "_GoldRing_1", lathe_bmesh(solid_cylinder_profile(*seg["ring1"], P["RING1_DIAMETER"] / 2), P["SEGMENTS_MID"]), c_trans, M["gold"], root)
    objs["grey"] = mesh_object(col.name + "_GunmetalSection", lathe_bmesh(solid_cylinder_profile(*seg["grey"], P["GREY_SECTION_DIAMETER"] / 2), P["SEGMENTS_MID"]), c_trans, M["gunmetal"], root)
    objs["ring2"] = mesh_object(col.name + "_GoldRing_2", lathe_bmesh(solid_cylinder_profile(*seg["ring2"], P["RING2_DIAMETER"] / 2), P["SEGMENTS_MID"]), c_trans, M["gold"], root)
    objs["connector"] = mesh_object(col.name + "_EmeraldConnector", lathe_bmesh(solid_cylinder_profile(*seg["connector"], P["CONNECTOR_DIAMETER"] / 2), P["SEGMENTS_MID"]), c_trans, M["connector"], root)
    # ---------------- barrel profile of the decorative tube ----------------
    xa, xb = seg["tube"]
    R_end = P["HANDLE_BARREL_END_DIAMETER"] / 2.0 if P["HANDLE_BARREL_END_DIAMETER"] > 0 else R_out
    R_end = min(R_end, R_out)
    sag = R_out - R_end
    xm, half = 0.5 * (xa + xb), 0.5 * (xb - xa)
    rho = (half * half + sag * sag) / (2.0 * sag) if sag > 1e-9 else None   # radius of the circular arc

    def R_outer(x):
        if rho is None:
            return R_out
        dx = max(-half, min(half, x - xm))
        return R_out - (rho - math.sqrt(max(rho * rho - dx * dx, 0.0)))

    def R_inner(x):
        return (R_outer(x) - P["WALL_THICKNESS"]) if P["BARREL_CONSTANT_WALL"] else R_in
    # ---------------- handle cone (emerald tapered connection) ----------------
    xc0, xc1 = seg["cone"]
    r0 = R_out * P["HANDLE_TAPER"]
    prof = [(xc0, 0.0), (xc0, r0)]
    nseg = 8
    for i in range(1, nseg + 1):
        t = i / nseg
        prof.append((xc0 + (xc1 - xc0) * t, r0 + (R_end - r0) * t))
    prof.append((xc1, 0.0))
    objs["cone"] = mesh_object(col.name + "_TaperedConnection", lathe_bmesh(prof, P["SEGMENTS_HANDLE"]), c_handle, M["emerald"], root)
    # ---------------- decorative tube (perforated) ----------------
    xa, xb = seg["tube"]
    step = P["TUBE_AXIAL_STEP"]
    nx = max(1, int(round((xb - xa) / step)))
    xs = [xa + (xb - xa) * i / nx for i in range(nx + 1)]
    prof = [(x, R_outer(x)) for x in xs] + [(x, R_inner(x)) for x in reversed(xs)]
    tube = mesh_object(col.name + "_DecorativeTube", lathe_bmesh(prof, P["SEGMENTS_HANDLE"], closed=True), c_handle, M["emerald"], root)
    objs["tube"] = tube
    r_l = min(R_inner(xa), R_inner(xm)) - P["LINER_CLEARANCE"]
    objs["liner"] = mesh_object(col.name + "_GoldLiner", lathe_bmesh(solid_cylinder_profile(xa - 0.4, xb + 0.4, r_l), P["SEGMENTS_MID"]), c_handle, M["gold_liner"], root)
    lay = flower_layout(P, xa, xb)
    cut = mesh_object(col.name + "_FloralCutters", cutters_bmesh(lay, R_inner, R_outer), c_cut, None, root, smooth=False)
    cut.display_type = "WIRE"; cut.hide_render = True
    objs["cutters"] = cut
    mod = tube.modifiers.new("Floral_Cutout", "BOOLEAN")
    mod.operation = "DIFFERENCE"; mod.solver = "EXACT"; mod.object = cut
    mod.use_self = False; mod.use_hole_tolerant = False
    if P["CUTOUT_EDGE_BEVEL"] > 0:
        bv = tube.modifiers.new("Cutout_Bevel", "BEVEL")
        bv.width = P["CUTOUT_EDGE_BEVEL"]; bv.segments = 2
        bv.limit_method = "ANGLE"; bv.angle_limit = math.radians(30.0)
        bv.use_clamp_overlap = True; bv.miter_outer = "MITER_ARC"
        # the bevel collapses to zero width at the sharp petal tips; weld the collapsed vertices away
        wd = tube.modifiers.new("Cutout_Weld", "WELD")
        wd.mode = "ALL"; wd.merge_threshold = P["CUTOUT_WELD_DISTANCE"]
    gn = tube.modifiers.new("Smooth_by_Angle", "NODES")
    gn.node_group = smooth_by_angle_group(P["TUBE_SMOOTH_ANGLE"])
    # ---------------- rear: shoulder, knurled ring, end cap ----------------
    xsh0, xsh1 = seg["shoulder"]
    r_ring = P["REAR_RING_DIAMETER"] / 2.0
    prof = [(xsh0, 0.0), (xsh0, R_end)]
    nseg = 10
    for i in range(1, nseg + 1):
        th = (i / nseg) * math.pi / 2
        prof.append((xsh0 + (xsh1 - xsh0) * math.sin(th), r_ring + (R_end - r_ring) * math.cos(th)))
    prof.append((xsh1, 0.0))
    objs["shoulder"] = mesh_object(col.name + "_RearShoulder", lathe_bmesh(prof, P["SEGMENTS_HANDLE"]), c_handle, M["emerald"], root)
    xr0, xr1 = seg["rear_ring"]
    objs["rear_ring"] = mesh_object(col.name + "_RearGoldRing", knurl_ring_bmesh(xr0, xr1, r_ring, P["REAR_KNURL_DEPTH"], P["REAR_KNURL_COUNT"]), c_handle, M["gold"], root, smooth=False)
    xe0, xe1 = seg["cap"]
    r_c = P["END_CAP_DIAMETER"] / 2.0
    prof = [(xe0, 0.0), (xe0, r_c)]
    nseg = 12
    for i in range(1, nseg + 1):
        th = (i / nseg) * math.pi / 2
        prof.append((xe0 + (xe1 - xe0) * math.sin(th), r_c * math.cos(th)))
    objs["cap"] = mesh_object(col.name + "_EndCap", lathe_bmesh(prof, P["SEGMENTS_HANDLE"]), c_handle, M["emerald_dark"], root)
    cut.hide_set(True)
    return {"objects": objs, "layout": lay, "segments": seg, "collection": col, "root": root, "tag": tag,
            "R_out": R_out, "R_in": R_in, "R_end": R_end, "barrel_arc_radius": rho}


# =============================================================================== validation
def validate_rod(rod, P):
    tube = rod["objects"]["tube"]
    lay = rod["layout"]
    dg = bpy.context.evaluated_depsgraph_get()
    ev = tube.evaluated_get(dg)
    me = ev.to_mesh()
    bm = bmesh.new(); bm.from_mesh(me)
    V, E, F = len(bm.verts), len(bm.edges), len(bm.faces)
    non_manifold = sum(1 for e in bm.edges if not e.is_manifold)
    boundary = sum(1 for e in bm.edges if e.is_boundary)
    degenerate = sum(1 for f in bm.faces if f.calc_area() < 1e-7)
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
    # self-intersections: overlapping face pairs that share no vertex
    from mathutils.bvhtree import BVHTree
    bm.faces.ensure_lookup_table()
    tree = BVHTree.FromBMesh(bm, epsilon=0.0)
    self_x = 0
    for a, b in tree.overlap(tree):
        if a < b:
            va = {v.index for v in bm.faces[a].verts}
            if not any(v.index in va for v in bm.faces[b].verts):
                self_x += 1
    chi = V - E + F
    genus = (2 * comps - chi) / 2.0
    holes = genus - 1          # a plain tube has genus 1; every through-cut adds one handle
    expected = len(lay["flowers"]) * P["PETAL_COUNT"]
    pts_xr = [(v.co.x, math.hypot(v.co.y, v.co.z)) for v in bm.verts]
    xsv = [x for x, r in pts_xr]
    x_lo, x_hi = min(xsv), max(xsv)
    # exact end diameters: the outermost vertices within 0.12 mm of each end (bevel included)
    end_lo = max(r for x, r in pts_xr if x < x_lo + 0.12)
    end_hi = max(r for x, r in pts_xr if x > x_hi - 0.12)
    # wall thickness per lathe ring: vertices sharing one x (>= 60 per ring), end bevels excluded
    groups = {}
    for x, r in pts_xr:
        groups.setdefault(round(x, 2), []).append(r)
    rings = sorted((x, max(rs), min(rs)) for x, rs in groups.items()
                   if len(rs) >= 60 and x_lo + 0.15 < x < x_hi - 0.15)
    outer_b = [o for x, o, i in rings]
    inner_b = [i for x, o, i in rings]
    wall_b = [o - i for x, o, i in rings]
    bm.free(); ev.to_mesh_clear()
    within, between = min_bridge(lay)
    seg = rod["segments"]
    rep = {
        "variant": rod["tag"],
        "hidden_in_master": bool(rod.get("hidden")),
        "flowers_per_row": lay["per_row"],
        "flowers_per_row_alt": lay["per_row_alt"],
        "row_layout": lay["layout"],
        "rows": lay["rows"],
        "flower_count": len(lay["flowers"]),
        "petal_cutouts_expected": expected,
        "through_holes_by_topology": holes,
        "cut_through_ok": abs(holes - expected) < 1e-6,
        "mesh_components": comps,
        "non_manifold_edges": non_manifold,
        "boundary_edges": boundary,
        "degenerate_faces": degenerate,
        "self_intersecting_face_pairs": self_x,
        "verts_edges_faces": [V, E, F],
        "outer_diameter_mid_mm": round(2 * max(r for x, r in pts_xr), 4),
        "outer_diameter_end_mm": round(2 * min(end_lo, end_hi), 4),
        "inner_diameter_mid_mm": round(2 * max(inner_b), 4),
        "inner_diameter_end_mm": round(2 * min(inner_b[0], inner_b[-1]), 4),
        "wall_rings_measured": len(rings),
        "wall_thickness_min_mm": round(min(wall_b), 4),
        "wall_thickness_max_mm": round(max(wall_b), 4),
        "barrel_arc_radius_mm": (round(rod["barrel_arc_radius"], 2) if rod["barrel_arc_radius"] else None),
        "decorative_zone_length_mm": round(max(xsv) - min(xsv), 4),
        "active_floral_length_mm": round(lay["span"], 4),
        "floral_region_x": [round(lay["x_start"], 3), round(lay["x_end"], 3)],
        "decorative_zone_x": [round(seg["tube"][0], 3), round(seg["tube"][1], 3)],
        "flower_pitch_mm": round(lay["pitch"], 4),
        "row_stagger_mm": round(lay["pitch"] * P["ROW_STAGGER"], 4),
        "row_arc_spacing_mm": round(lay["row_arc"], 4),
        "flower_axial_extent_mm": round(2 * lay["a_u"], 4),
        "flower_circ_extent_mm": round(2 * lay["a_v"], 4),
        "hub_radius_mm": round(lay["hub"], 4),
        "min_bridge_within_flower_mm": round(within, 3),
        "min_bridge_between_flowers_mm": (round(between, 3) if between is not None else None),
        "total_rod_length_mm": round(seg["total"], 3),
        "warnings": lay["warnings"],
    }
    return rep


# =============================================================================== studio
def setup_scene(P, cfg):
    scene = bpy.context.scene
    u = scene.unit_settings
    u.system = "METRIC"; u.scale_length = 0.001; u.length_unit = "MILLIMETERS"
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    try:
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
            scene.view_settings.look = look; break
        except Exception:
            pass
    scene.view_settings.exposure = 0.0
    world = scene.world or bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = srgb(23, 28, 35)
    bg.inputs["Strength"].default_value = 1.0


def add_camera(col, name, loc, target=None, lens=85.0, ortho_scale=None, clip_end=10000.0, sensor=36.0):
    cam = bpy.data.cameras.new(name)
    cam.sensor_width = sensor; cam.clip_end = clip_end; cam.clip_start = 1.0
    if ortho_scale:
        cam.type = "ORTHO"; cam.ortho_scale = ortho_scale
    else:
        cam.lens = lens
    ob = bpy.data.objects.new(name, cam)
    col.objects.link(ob)
    ob.location = loc
    tgt = Vector(target) if target is not None else Vector((loc[0], 0.0, loc[2]))
    ob.rotation_euler = (tgt - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return ob


def add_area(col, name, loc, target, size_x, size_y, energy, color=(1.0, 1.0, 1.0)):
    li = bpy.data.lights.new(name, "AREA")
    li.shape = "RECTANGLE"; li.size = size_x; li.size_y = size_y
    li.energy = energy; li.color = color
    ob = bpy.data.objects.new(name, li)
    col.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return ob


def add_label(col, text, loc, M, size=4.0):
    cu = bpy.data.curves.new(GEN_TAG + "_Label_" + text[:9], "FONT")
    cu.body = text; cu.size = size; cu.align_x = "LEFT"
    ob = bpy.data.objects.new(GEN_TAG + "_Label_" + text[:9], cu)
    col.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    cu.materials.append(M["label"])
    return ob


def setup_studio(P, M, rods, cfg):
    scene = bpy.context.scene
    seg = rod_layout(P)
    total = seg["total"]
    x_mid = total / 2.0
    x_handle = 0.5 * (seg["cone"][0] + seg["cap"][1])
    x_floral = 0.5 * (seg["tube"][0] + seg["tube"][1]) + P["FLORAL_ZONE_OFFSET"]
    col = new_collection(GEN_TAG + "_Studio")
    # lights (power values suit a mm-scaled scene: distances are hundreds of units)
    add_area(col, GEN_TAG + "_Key_TopStrip", (x_handle - 60, -220, 520), (x_handle, 0, 0), 1100, 110, 2.8e6)
    add_area(col, GEN_TAG + "_Fill_Front", (x_mid, -900, 40), (x_mid, 0, 0), 1600, 900, 2.0e6)
    add_area(col, GEN_TAG + "_Rim_BackTop", (x_handle, 260, 420), (x_handle, 0, 0), 1100, 70, 2.2e6)
    add_area(col, GEN_TAG + "_Kick_Bottom", (x_handle, -320, -520), (x_handle, 0, 0), 1000, 220, 0.9e6)
    cams = {}
    d_full = total * 1.10 / (36.0 / 200.0)
    cams["full"] = add_camera(col, GEN_TAG + "_Cam_FullSide", (x_mid, -d_full, 0.0), (x_mid, 0.0, 0.0), lens=200.0)
    cams["quarter"] = add_camera(col, GEN_TAG + "_Cam_ThreeQuarter", (x_handle - 250, -330, 150), (x_handle + 5, 0.0, -1.0), lens=85.0)
    cams["closeup"] = add_camera(col, GEN_TAG + "_Cam_FloralCloseup", (x_floral - 55, -215, 90), (x_floral, 0.0, 0.0), lens=85.0)
    cams["ortho"] = add_camera(col, GEN_TAG + "_Cam_FloralOrtho", (x_floral, -400, 0.0), (x_floral, 0.0, 0.0), ortho_scale=100.0)
    shown = [r for r in rods if not r.get("hidden")]
    cmp_scale = 175.0 if len(shown) >= 3 else 150.0
    cams["comparison"] = add_camera(col, GEN_TAG + "_Cam_Comparison", (x_floral, -400, 0.0), (x_floral, 0.0, 0.0), ortho_scale=cmp_scale)
    scene.camera = cams["full"]
    if cfg.get("mode") == "master" and len(shown) >= 2:
        for rod in shown:
            z = rod["root"].location.z
            lay = rod["layout"]
            if lay["layout"] == "alternate":
                text = "VARIANT %s  -  %d / %d flowers, alternating rows" % (rod["tag"], lay["per_row"], lay["per_row_alt"])
            else:
                text = "VARIANT %s  -  %d flowers / row" % (rod["tag"], lay["per_row"])
            add_label(col, text, (x_floral - cmp_scale / 2.0 + 5.0, -12.0, z + 12.0), M, size=4.0)
    return cams


RENDER_RES = {"full": (1920, 900), "quarter": (1920, 1080), "closeup": (1920, 1080), "ortho": (1920, 640), "comparison": (1920, 1080)}


def render_view(cams, view, filepath, cfg):
    scene = bpy.context.scene
    scale = float(cfg.get("scale", 1.0))
    rx, ry = RENDER_RES[view]
    scene.render.resolution_x = int(rx * scale); scene.render.resolution_y = int(ry * scale)
    scene.render.resolution_percentage = 100
    scene.camera = cams[view]
    for ob in bpy.data.objects:
        if ob.name.startswith(GEN_TAG + "_Label_"):
            ob.hide_render = (view != "comparison")
    scene.render.filepath = filepath
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    log("rendered %s -> %s (%.1fs)" % (view, filepath, time.time() - t0))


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
    rods = []
    if cfg.get("mode", "variant") == "master":
        default_variants = [(4, "C", 0.0, "alternate", False), (4, "A", 28.0, "equal", True), (3, "B", -28.0, "equal", True)]
        for spec in cfg.get("variants", default_variants):
            n, tag, z = spec[0], spec[1], spec[2]
            p = dict(P); p["FLOWERS_PER_ROW"] = n
            p["ROW_LAYOUT"] = spec[3] if len(spec) > 3 else P["ROW_LAYOUT"]
            rod = build_rod(p, M, tag, z)
            rod["hidden"] = bool(spec[4]) if len(spec) > 4 else False
            rods.append(rod)
    else:
        p = dict(P); p["FLOWERS_PER_ROW"] = int(cfg.get("flowers", P["FLOWERS_PER_ROW"]))
        p["ROW_LAYOUT"] = cfg.get("layout", P["ROW_LAYOUT"])
        default_tag = "C" if p["ROW_LAYOUT"] == "alternate" else ("A" if p["FLOWERS_PER_ROW"] == 4 else "B")
        rods.append(build_rod(p, M, cfg.get("tag", default_tag), 0.0))
    cams = setup_studio(P, M, rods, cfg)
    bpy.context.view_layer.update()
    reports = []
    for rod in rods:
        p = dict(P); p["FLOWERS_PER_ROW"] = rod["layout"]["per_row"]; p["ROW_LAYOUT"] = rod["layout"]["layout"]
        reports.append(validate_rod(rod, p))
    for rod in rods:                      # hide secondary variants only after they were validated
        if rod.get("hidden"):
            rod["collection"].hide_viewport = True
            rod["collection"].hide_render = True
    if cfg.get("report"):
        with open(cfg["report"], "w", encoding="utf-8") as fh:
            json.dump({"blender": bpy.app.version_string,
                       "params": {k: (list(v) if isinstance(v, tuple) else v) for k, v in P.items()},
                       "reports": reports}, fh, indent=2)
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
        render_view(cams, view, path, cfg)
    log("done in %.1fs" % (time.time() - t0))
    for rep in reports:
        log("VALIDATION", json.dumps(rep))
    return reports


def _cli_config():
    cfg = {}
    if "--" in sys.argv:
        args = sys.argv[sys.argv.index("--") + 1:]
        i = 0
        while i < len(args):
            a = args[i]
            if a == "--variant":
                cfg["flowers"] = int(args[i + 1]); i += 2
            elif a == "--master":
                cfg["mode"] = "master"; i += 1
            elif a == "--save":
                cfg["save"] = args[i + 1]; i += 2
            elif a == "--report":
                cfg["report"] = args[i + 1]; i += 2
            elif a == "--samples":
                cfg["samples"] = int(args[i + 1]); i += 2
            elif a == "--render":
                cfg["render"] = dict(kv.split("=", 1) for kv in args[i + 1].split(",")); i += 2
            else:
                i += 1
    return cfg


if __name__ == "__main__" or "RUN_CONFIG" in globals():
    _cfg = dict(globals().get("RUN_CONFIG") or {})
    if not _cfg:
        _cfg = _cli_config()
    main(_cfg)
