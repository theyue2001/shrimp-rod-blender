# -*- coding: utf-8 -*-
"""Extract drawing geometry of the 123 mm handle from shrimp_rod_handle123.blend.

Run headless (reads the .blend, never saves it):
    blender -b --factory-startup shrimp_rod_handle123.blend --python extract_views.py
Writes, next to this script:
    views.json        profiles, visible hole outlines (front / top view), knurl lines,
                      B-B section loops (plane y = 0), unrolled outline of one flower
    perspective.png   shaded grey with black Freestyle edges on white (handle only)

Model axes: rod along +X, camera-facing side -Y, up +Z.  u = x - X0 (X0 = cone start).
Front view: seen from -Y, paper (u, z).   Top view: seen from +Z, paper (u, y)
(first-angle projection: placed below the front view, +Y towards the top of the sheet).
Section B-B: cutting plane y = 0, seen from -Y, paper (u, z).
"""
import bpy, bmesh, json, math, os, sys
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)
GEN = os.path.join(ROOT, "shrimp_rod_generator.py")
OUT_JSON = os.path.join(HERE, "views.json")
OUT_PNG = os.path.join(HERE, "perspective.png")
PERSP_RES = (2700, 1800)          # landscape, like the 3D view of the reference drawing

# generator functions only (main() does not run: no RUN_CONFIG, __name__ != "__main__")
gen = {"__name__": "shrimp_rod_generator_lib"}
exec(compile(open(GEN, encoding="utf-8").read(), GEN, "exec"), gen)
from build_params import HANDLE_PARAMS  # noqa: E402  (same folder)

P = dict(gen["PARAMS"]); P.update(HANDLE_PARAMS)
P["FLOWERS_PER_ROW"] = 4; P["ROW_LAYOUT"] = "alternate"

PARTS = ["TaperedConnection", "DecorativeTube", "GoldLiner", "RearShoulder", "RearGoldRing", "EndCap"]
VISIBLE_PARTS = ["TaperedConnection", "DecorativeTube", "RearShoulder", "RearGoldRing", "EndCap"]


def obj(suffix):
    return next(o for o in bpy.data.objects if o.type == "MESH" and o.name.endswith("_" + suffix))


dg = bpy.context.evaluated_depsgraph_get()


def world_bmesh(o, evaluated):
    bm = bmesh.new()
    if evaluated:
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        bm.from_mesh(me)
        ev.to_mesh_clear()
    else:
        bm.from_mesh(o.data)
    bm.transform(o.matrix_world)
    bm.normal_update()
    return bm


cone = obj("TaperedConnection")
X0 = min((cone.matrix_world @ v.co).x for v in cone.data.vertices)


def U(x):
    return round(x - X0, 5)


# ------------------------------------------------------------------ profiles (base lathe meshes)
profiles, extents = {}, {}
for name in PARTS:
    o = obj(name)
    bins = {}
    for v in o.data.vertices:
        w = o.matrix_world @ v.co
        r = math.hypot(w.y, w.z)
        k = round(w.x, 4)
        lo, hi = bins.get(k, (1e9, -1e9))
        bins[k] = (min(lo, r), max(hi, r))
    prof = [[U(x), round(hi, 5), round(lo, 5)] for x, (lo, hi) in sorted(bins.items())]
    profiles[name] = prof
    extents[name] = [prof[0][0], prof[-1][0]]

tube = obj("DecorativeTube")
tube_prof = profiles["DecorativeTube"]


def R_outer(u):
    """Outer radius of the decorative tube at u, interpolated on the base lathe rings."""
    pts = [(p[0], p[1]) for p in tube_prof]
    if u <= pts[0][0]:
        return pts[0][1]
    for (u0, r0), (u1, r1) in zip(pts, pts[1:]):
        if u0 <= u <= u1:
            t = (u - u0) / (u1 - u0) if u1 > u0 else 0.0
            return r0 + (r1 - r0) * t
    return pts[-1][1]


# ------------------------------------------------------------------ hole outlines on the outer surface
bm = world_bmesh(tube, evaluated=True)
ua, ub = extents["DecorativeTube"]
outer = set()
for f in bm.faces:
    c = f.calc_center_median()
    r = math.hypot(c.y, c.z)
    if r < 1e-6:
        continue
    radial = Vector((0.0, c.y / r, c.z / r))
    if f.normal.dot(radial) > 0.95 and r > R_outer(U(c.x)) - 0.3:
        outer.add(f.index)
bnd = []
for e in bm.edges:
    n = sum(1 for f in e.link_faces if f.index in outer)
    if n != 1:
        continue
    us = [U(v.co.x) for v in e.verts]
    if all(abs(u - ua) < 0.02 for u in us) or all(abs(u - ub) < 0.02 for u in us):
        continue                                   # tube end rims, not holes
    bnd.append(e)

adj = {}
for e in bnd:
    a, b = e.verts
    adj.setdefault(a.index, []).append(b.index)
    adj.setdefault(b.index, []).append(a.index)
bm.verts.ensure_lookup_table()
seen, loops, open_chains = set(), [], 0
for start in list(adj):
    if start in seen:
        continue
    chain = [start]; seen.add(start)
    prev, cur = None, start
    while True:
        nxt = [n for n in adj[cur] if n != prev and n not in seen]
        if not nxt:
            break
        prev, cur = cur, nxt[0]
        seen.add(cur); chain.append(cur)
    if start not in adj[cur] or len(chain) < 3:
        open_chains += 1
    loops.append([tuple(bm.verts[i].co) for i in chain])
bm.free()


def visible_runs(loop, axis_idx, sign):
    """Split a closed loop into runs whose points face the viewer (sign * coord[axis] > 0)."""
    n = len(loop)
    vis = [sign * p[axis_idx] > 0 for p in loop]
    if all(vis):
        return [loop + [loop[0]]]
    if not any(vis):
        return []
    k0 = next(i for i in range(n) if not vis[i])          # start just after a hidden point
    runs, cur = [], []
    for j in range(1, n + 1):
        i = (k0 + j) % n
        if vis[i]:
            cur.append(loop[i])
        elif cur:
            runs.append(cur); cur = []
    if cur:
        runs.append(cur)
    return [r for r in runs if len(r) >= 2]


front_holes, top_holes = [], []
for lp in loops:
    for run in visible_runs(lp, 1, -1.0):                  # front view: y < 0 faces the viewer
        front_holes.append([[U(p[0]), round(p[2], 5)] for p in run])
    for run in visible_runs(lp, 2, +1.0):                  # top view: z > 0 faces the viewer
        top_holes.append([[U(p[0]), round(p[1], 5)] for p in run])

# ------------------------------------------------------------------ design layout (same code that built the cutters)
seg = gen["rod_layout"](P)
lay = gen["flower_layout"](P, *seg["tube"])
flowers = [[round(x - X0, 4), round(math.degrees(th), 3), k, i] for (x, th, k, i) in lay["flowers"]]

# unrolled outline of one flower of row 0 (front row): pick the one nearest the tube centre
centre_u = 0.5 * (ua + ub)
row0 = sorted([f for f in lay["flowers"] if f[2] == 0], key=lambda f: abs((f[0] - X0) - centre_u))
fx, fth = row0[0][0], row0[0][1]
Rc = R_outer(fx - X0)
detail = []
for lp in loops:
    cx = sum(p[0] for p in lp) / len(lp)
    angs = [math.atan2(p[2], -p[1]) for p in lp]
    ca = sum(angs) / len(angs)
    if abs(cx - fx) < 6.0 and abs(ca - fth) < 0.6:
        detail.append([[round(p[0] - fx, 5), round(math.atan2(p[2], -p[1]) * Rc - fth * Rc, 5)] for p in lp])
design_petals = [[[round(u, 5), round(v, 5)] for (u, v) in pet] for pet in lay["petals"]]

# ------------------------------------------------------------------ knurl ridge lines
ring = obj("RearGoldRing")
r_max = max(math.hypot((ring.matrix_world @ v.co).y, (ring.matrix_world @ v.co).z) for v in ring.data.vertices)
ridge = []
x_first = min((ring.matrix_world @ v.co).x for v in ring.data.vertices)
for v in ring.data.vertices:
    w = ring.matrix_world @ v.co
    if abs(w.x - x_first) < 1e-4 and abs(math.hypot(w.y, w.z) - r_max) < 1e-4:
        ridge.append((w.y, w.z))
knurl = {"u0": extents["RearGoldRing"][0], "u1": extents["RearGoldRing"][1], "r": round(r_max, 5),
         "count": len(ridge),
         "front": sorted(round(z, 5) for (y, z) in ridge if y < 0),
         "top": sorted(round(y, 5) for (y, z) in ridge if z > 0)}

# ------------------------------------------------------------------ sections
def cut_loops(o, evaluated, plane_co, plane_no, to2d):
    """Bisect the (evaluated) world-space mesh and chain the cut edges into loops of 2D points."""
    b = world_bmesh(o, evaluated)
    res = bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], dist=1e-6,
                                 plane_co=plane_co, plane_no=plane_no)
    cut_edges = [e for e in res["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
    adj = {}
    for e in cut_edges:
        a, c = e.verts
        adj.setdefault(a, []).append(c); adj.setdefault(c, []).append(a)
    used, out, n_open = set(), [], 0
    for s in list(adj):
        if s in used:
            continue
        chain = [s]; used.add(s); prev, cur = None, s
        while True:
            nxt = [n for n in adj[cur] if n is not prev and n not in used]
            if not nxt:
                break
            prev, cur = cur, nxt[0]; used.add(cur); chain.append(cur)
        closed = s in adj[cur] and len(chain) >= 3
        n_open += 0 if closed else 1
        out.append({"closed": closed, "pts": [to2d(v.co) for v in chain]})
    b.free()
    return {"loops": out, "open": n_open}


# B-B: plane y = 0 through the axis, seen from -Y  -> paper (u, z)
section = {}
for name in PARTS:
    section[name] = cut_loops(obj(name), name == "DecorativeTube", (0.0, 0.0, 0.0), (0.0, 1.0, 0.0),
                              lambda co: [U(co.x), round(co.z, 5)])

# A-A: plane x = const at the middle of the tube (centre of the middle 3-flower row), seen along +X
# -> paper (-y, z): paper angle = model angle a of ring_vert (a = 0 is the -Y / front row)
A_U = round(0.5 * (ua + ub), 5)
section_aa = {}
for name in ("DecorativeTube", "GoldLiner"):
    section_aa[name] = cut_loops(obj(name), name == "DecorativeTube", (X0 + A_U, 0.0, 0.0), (1.0, 0.0, 0.0),
                                 lambda co: [round(-co.y, 5), round(co.z, 5)])

# ------------------------------------------------------------------ write JSON
data = {
    "source": bpy.data.filepath,
    "X0": X0,
    "total_length": round(max(e[1] for e in extents.values() if True) - 0.0, 4),
    "extents": extents,
    "segments_u": {k: [round(v[0] - X0, 4), round(v[1] - X0, 4)] for k, v in seg.items() if isinstance(v, tuple)},
    "profiles": profiles,
    "front_holes": front_holes,
    "top_holes": top_holes,
    "hole_loops": len(loops),
    "hole_loops_open": open_chains,
    "knurl": knurl,
    "section": section,
    "section_aa": {"u": A_U, "R_outer": R_outer(A_U), "parts": section_aa},
    "flowers": flowers,
    "layout": {k: (round(v, 5) if isinstance(v, float) else v) for k, v in lay.items()
               if k in ("pitch", "span", "a_u", "a_v", "hub", "rows", "per_row", "per_row_alt", "layout")},
    "floral_u": [round(lay["x_start"] - X0, 4), round(lay["x_end"] - X0, 4)],
    "detail": {"flower_u": round(fx - X0, 4), "theta_deg": round(math.degrees(fth), 3), "Rc": Rc,
               "loops": detail, "design_petals": design_petals},
    "params": {k: P[k] for k in ("OUTER_DIAMETER", "WALL_THICKNESS", "DECORATIVE_ZONE_LENGTH", "ACTIVE_FLORAL_LENGTH",
                                 "HANDLE_BARREL_END_DIAMETER", "HANDLE_TAPER", "HANDLE_TAPER_LENGTH",
                                 "REAR_SHOULDER_LENGTH", "REAR_RING_DIAMETER", "REAR_RING_WIDTH", "REAR_KNURL_COUNT",
                                 "REAR_KNURL_DEPTH", "END_CAP_LENGTH", "END_CAP_DIAMETER", "LINER_CLEARANCE",
                                 "FLOWER_SIZE", "PETAL_LENGTH", "PETAL_WIDTH", "PETAL_COUNT", "FLOWER_AXIAL_STRETCH",
                                 "CIRCUMFERENTIAL_ROW_COUNT", "CUTOUT_EDGE_BEVEL")},
}
with open(OUT_JSON, "w", encoding="utf-8") as fh:
    json.dump(data, fh)
print("[EXTRACT] X0=%.3f extents=%s" % (X0, json.dumps(extents)))
print("[EXTRACT] hole loops=%d open=%d front runs=%d top runs=%d detail loops=%d knurl ridges=%d (front %d, top %d)" % (
    len(loops), open_chains, len(front_holes), len(top_holes), len(detail), knurl["count"], len(knurl["front"]), len(knurl["top"])))
for name in PARTS:
    print("[EXTRACT] section %-18s loops=%d open=%d" % (name, len(section[name]["loops"]), section[name]["open"]))
for name, s in section_aa.items():
    print("[EXTRACT] A-A at u=%.2f %-16s loops=%d open=%d" % (A_U, name, len(s["loops"]), s["open"]))
if "--no-render" in sys.argv:
    raise SystemExit(0)

# ------------------------------------------------------------------ perspective line drawing (Freestyle)
sc = bpy.context.scene
handle_names = {obj(n).name for n in PARTS}
for o in sc.objects:
    if o.type == "MESH":
        o.hide_render = o.name not in handle_names
    elif o.type in ("LIGHT", "FONT", "CURVE"):
        o.hide_render = True

# shaded with edges, like the 3D view of the reference drawing: one grey material, soft light, black outlines
grey = bpy.data.materials.new("DRW_Grey")
grey.use_nodes = True
bsdf = next(n for n in grey.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
bsdf.inputs["Base Color"].default_value = (0.50, 0.52, 0.58, 1.0)
bsdf.inputs["Metallic"].default_value = 0.0
bsdf.inputs["Roughness"].default_value = 0.55
vl = sc.view_layers[0]
vl.material_override = grey
world = bpy.data.worlds.new("DRW_World"); world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs["Color"].default_value = (1, 1, 1, 1)
# pure white behind the part for the camera, a dimmer sky for lighting so the body reads mid-grey
lp = world.node_tree.nodes.new("ShaderNodeLightPath")
mad = world.node_tree.nodes.new("ShaderNodeMath"); mad.operation = "MULTIPLY_ADD"
mad.inputs[1].default_value = 0.62; mad.inputs[2].default_value = 0.38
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
sc.render.use_freestyle = True
sc.render.line_thickness_mode = "ABSOLUTE"
sc.render.line_thickness = 1.0
vl.use_freestyle = True
fs = vl.freestyle_settings
fs.crease_angle = math.radians(152.0)
ls = fs.linesets[0] if len(fs.linesets) else fs.linesets.new("Lines")
ls.select_by_visibility = True; ls.visibility = "VISIBLE"
ls.select_by_edge_types = True
ls.select_silhouette = True; ls.select_border = True; ls.select_crease = True; ls.select_external_contour = True
ls.linestyle.color = (0.0, 0.0, 0.0)
ls.linestyle.thickness = 4.5

# camera: from the cone side, in front and above; handle runs lower-left -> upper-right on the image
target = Vector(((extents["TaperedConnection"][0] + extents["EndCap"][1]) / 2 + X0, 0.0, 0.0))
d = Vector((-0.55, -0.80, 0.42)).normalized()
cam_data = bpy.data.cameras.new("DRW_Cam"); cam_data.lens = 85.0; cam_data.sensor_fit = "AUTO"
cam_data.clip_start = 1.0; cam_data.clip_end = 100000.0
cam = bpy.data.objects.new("DRW_Cam", cam_data); sc.collection.objects.link(cam); sc.camera = cam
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
    b = world_to_camera_view(sc, cam, Vector((X0 + 123.0, 0, 0)))
    ax = (b.x - a.x) * PERSP_RES[0]; ay = (b.y - a.y) * PERSP_RES[1]
    return math.atan2(ay, ax)


def wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


roll = 0.0
place(600.0, roll)
for _ in range(6):                       # rolling the camera by +a turns the image content by -a
    roll += wrap(axis_angle_on_image() - TARGET_ANGLE)
    place(600.0, roll)
# fit: sample points on every handle surface, scale the distance so the drawing fills ~88 %
samples = []
for name in VISIBLE_PARTS:
    o = obj(name)
    vs = o.data.vertices
    step = max(1, len(vs) // 400)
    samples += [o.matrix_world @ vs[i].co for i in range(0, len(vs), step)]
dist = 600.0
for _ in range(8):
    place(dist, roll)
    pts = [world_to_camera_view(sc, cam, p) for p in samples]
    xs = [p.x for p in pts]; ys = [p.y for p in pts]
    span = max(max(xs) - min(xs), max(ys) - min(ys))
    dist *= span / 0.88
place(dist, roll)
pts = [world_to_camera_view(sc, cam, p) for p in samples]
cam_data.shift_x = ((max(p.x for p in pts) + min(p.x for p in pts)) / 2 - 0.5) * (PERSP_RES[0] / max(PERSP_RES))
cam_data.shift_y = ((max(p.y for p in pts) + min(p.y for p in pts)) / 2 - 0.5) * (PERSP_RES[1] / max(PERSP_RES))
sun_data = bpy.data.lights.new("DRW_Sun", "SUN"); sun_data.energy = 1.6; sun_data.angle = math.radians(25.0)
sun = bpy.data.objects.new("DRW_Sun", sun_data); sc.collection.objects.link(sun)
sun.matrix_world = cam.matrix_world @ Matrix.Rotation(math.radians(-35.0), 4, "X") @ Matrix.Rotation(math.radians(-25.0), 4, "Y")
print("[EXTRACT] camera dist %.1f roll %.1f deg, axis angle %.1f deg" % (dist, math.degrees(roll), math.degrees(axis_angle_on_image())))
sc.render.filepath = OUT_PNG
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
bpy.ops.render.render(write_still=True)
print("[EXTRACT] wrote", OUT_JSON, OUT_PNG)
