"""Behance shots of NAGA 180 (stills and light animations), laid out after the KHIONE project.

Run on the presentation model (v3 multi-ridge handle + the D print, built by tools/build_model.py); the .blend
itself is never saved:

    blender -b --factory-startup --disable-autoexec model/naga180_v3_print.blend \
        --python render_behance.py -- --shot cover --out renders/01_cover.png

Options
    --shot NAME        one of SHOTS below
    --out PATH         picture path; with --frames a folder that receives f0001.png ...
    --res WxH          default 4000x2250
    --samples N        default 768
    --noise X          adaptive sampling threshold, default 0.008
    --preview          1280x720, 96 samples (for checking a set-up, not for delivery)
    --frames N         render the shot's light animation as N frames (loops: frame N would equal frame 0)
    --only a-b         with --frames: render frames a..b only (1-based, inclusive)
    --t X              with a still: the animation phase 0..1 to render
    --region a,b,c,d   render only this part of the frame (x0,y0,x1,y1 from the lower left, 0..1), at full scale
    --flat             the plain materials of the model file (the first version, kept for comparison)
    --floor ID         Poly Haven scan for the sunlit floor (default moon_flat_macro_01)
    --cam/--tgt/--focus x,y,z, --lens f, --roll deg     try another camera without editing the shot
Each shot also reads a few numbers of its own (--warm, --rim, --front ...); the defaults are the delivered pictures.

The look of every shot is the picture the user approved on 2026-12-24 (approved/standard_pattern_macro.png):
black surroundings, orange from behind through the lattice, a cool strip from behind above, hardly any fill.
mood() lays those three lamps out on a rod.

Units as in the model: 1 BU = 1 mm.  Rod coordinates: axis +X, tip at x = 0, handle x = 600 .. 729.55.
Props (a rock, plants) are Poly Haven models, CC0, fetched by tools/fetch_assets.py into assets/polyhaven.
"""
import math
import os
import sys
import time

import bpy
from mathutils import Euler, Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets", "polyhaven")
sys.path.insert(0, HERE)
import realism  # noqa: E402  (finishes, scanned floor, environment; see realism.py)
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def opt(name, default=None, cast=str):
    key = "--" + name
    if key in argv:
        return cast(argv[argv.index(key) + 1])
    return default


def flag(name):
    return ("--" + name) in argv


def log(*a):
    print("[BH]", *a)
    sys.stdout.flush()


scene = bpy.context.scene
STAGE = bpy.data.collections.new("BH_Stage")
scene.collection.children.link(STAGE)

REAL = "--flat" not in argv   # realistic finishes, scanned floor and a studio environment in the reflections


def _x_range(name):
    """Extent along the rod of one part (the parts sit at identity under the root, so local x = rod coordinate)."""
    xs = [c[0] for c in bpy.data.objects[name].bound_box]
    return min(xs), max(xs)


# read from the model, so the same shots work on either handle (v3: frame 626.1 .. 716.1, butt at 729.55)
FRAME_X0, FRAME_X1 = _x_range("NG_A_ScaleFrame")
HANDLE_MID = 0.5 * (FRAME_X0 + FRAME_X1)                               # middle of the scale frame
R_FRAME = bpy.data.objects["NG_A_ScaleFrame"].dimensions.y / 2.0       # largest radius of the handle
HANDLE_X0 = _x_range("NG_A_FrontCone_Ferrule")[0]                      # front end of the handle
BUTT_X = _x_range("NG_A_CapButton_Gold")[1]                            # rear end of the rod
BAND_X0, BAND_X1 = _x_range("NG_A_FrontBand_Gold")


# ------------------------------------------------------------------------------------------------ helpers
def aim(ob, target, roll=0.0):
    d = Vector(target) - ob.location
    q = d.to_track_quat("-Z", "Y")
    ob.rotation_euler = (q.to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, "Z")).to_euler()


def vec_opt(name, default):
    """--name x,y,z"""
    v = opt(name)
    return tuple(float(s) for s in v.split(",")) if v else default


def camera(loc, target, lens=50.0, fstop=None, focus=None, roll=0.0):
    # try-outs from the command line: --cam x,y,z  --tgt x,y,z  --focus x,y,z  --lens f  --roll deg
    loc, target, focus = vec_opt("cam", loc), vec_opt("tgt", target), vec_opt("focus", focus)
    lens = opt("lens", lens, float)
    roll = math.radians(opt("roll", math.degrees(roll), float))
    data = bpy.data.cameras.new("BH_Cam")
    ob = bpy.data.objects.new("BH_Cam", data)
    STAGE.objects.link(ob)
    ob.location = loc
    aim(ob, target, roll)
    data.lens = lens
    data.sensor_width = 36.0
    data.clip_start = 1.0
    data.clip_end = 20000.0
    if fstop:
        data.dof.use_dof = True
        data.dof.aperture_fstop = fstop
        f = Vector(focus if focus is not None else target) - Vector(loc)
        view = (Vector(target) - Vector(loc)).normalized()
        data.dof.focus_distance = f.dot(view)
    scene.camera = ob
    return ob


def area(name, loc, target, sx, sy, power, color=(1, 1, 1), spread=None, visible=True):
    """Rectangular lamp.  power is in W for a scene in metres; the scene is in mm, hence the 1e6."""
    data = bpy.data.lights.new("BH_" + name, "AREA")
    data.shape = "RECTANGLE"
    data.size, data.size_y = sx, sy
    data.energy = power * 1e6
    data.color = color
    if spread is not None:
        data.spread = spread
    ob = bpy.data.objects.new("BH_" + name, data)
    STAGE.objects.link(ob)
    ob.location = loc
    aim(ob, target)
    if not visible:                       # lights the scene but shows in no reflection
        ob.visible_glossy = False
    return ob


def sun_dir(az_deg, el_deg):
    """Unit vector from the scene towards the sun."""
    az, el = math.radians(az_deg), math.radians(el_deg)
    return Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))


def sun(name, direction, strength, angle_deg=0.6, color=(1.0, 0.95, 0.88)):
    data = bpy.data.lights.new("BH_" + name, "SUN")
    data.energy = strength
    data.angle = math.radians(angle_deg)
    data.color = color
    ob = bpy.data.objects.new("BH_" + name, data)
    STAGE.objects.link(ob)
    ob.location = Vector(direction) * 3000.0
    aim(ob, ob.location - Vector(direction))
    return ob


def new_mat(name):
    m = bpy.data.materials.new("BH_" + name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    return m, nt, bsdf


def mesh_object(name, verts, faces, mat=None):
    me = bpy.data.meshes.new("BH_" + name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new("BH_" + name, me)
    STAGE.objects.link(ob)
    if mat:
        me.materials.append(mat)
    return ob


def shafts(sun_vec, bands, phi_deg, height=1600.0, span=5000.0, u_limits=None):
    """Shadow mask for the sun: a black sheet at `height` with slots, so the sun reaches the floor in bands.

    bands: [(v, width)] on the floor, v measured across the band direction from the origin;
    phi_deg: direction of the bands on the floor.  A horizontal sheet projects on the floor unchanged
    (parallel light), only shifted by sun_vec * height / sun_vec.z, so the slots are the bands moved by that.
    u_limits (u0, u1) ends the bands along their length.
    """
    phi = math.radians(phi_deg)
    eu = Vector((math.cos(phi), math.sin(phi), 0.0))
    ev = Vector((-math.sin(phi), math.cos(phi), 0.0))
    shift = Vector(sun_vec) * (height / sun_vec[2])
    shift.z = height
    cuts = sorted((v - w / 2, v + w / 2) for v, w in bands)
    blocks, v0 = [], -span
    for a, b in cuts:
        blocks.append((-span, span, v0, a))
        v0 = b
    blocks.append((-span, span, v0, span))
    if u_limits:
        for a, b in cuts:
            blocks.append((-span, u_limits[0], a, b))
            blocks.append((u_limits[1], span, a, b))
    verts, faces = [], []
    for u0, u1, va, vb in blocks:
        if vb - va < 1e-3 or u1 - u0 < 1e-3:
            continue
        n = len(verts)
        for u, v in ((u0, va), (u1, va), (u1, vb), (u0, vb)):
            verts.append(tuple(eu * u + ev * v + shift))
        faces.append((n, n + 1, n + 2, n + 3))
    m, nt, bsdf = new_mat("Mask")
    bsdf.inputs["Base Color"].default_value = (0, 0, 0, 1)
    bsdf.inputs["Roughness"].default_value = 1.0
    ob = mesh_object("SunMask", verts, faces, m)
    ob.visible_camera = False             # only shadow rays see the mask
    ob.visible_glossy = False
    ob.visible_diffuse = False
    ob.visible_transmission = False
    return ob


_loaded = {}


def prop(asset, name, loc, rot=(0, 0, 0), scale=1.0):
    """A copy of one Poly Haven object (models are in metres, the scene in mm)."""
    key = (asset, name)
    if key not in _loaded:
        folder = os.path.join(ASSETS, asset)
        path = next(os.path.join(folder, f) for f in sorted(os.listdir(folder)) if f.endswith(".blend"))
        with bpy.data.libraries.load(path, link=False) as (src, dst):
            dst.objects = [name]
        _loaded[key] = dst.objects[0]
    src_ob = _loaded[key]
    ob = src_ob.copy()
    STAGE.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = Euler([math.radians(a) for a in rot], "XYZ")
    ob.scale = (1000.0 * scale,) * 3
    return ob


def no_sun_shadow(sun_ob, objects):
    """Shadow linking: these props are lit by the sun but throw no sun shadow (kept off the product)."""
    col = bpy.data.collections.new("BH_NoShadow")
    for o in objects:
        col.objects.link(o)
    sun_ob.light_linking.blocker_collection = col
    for item in col.collection_objects:
        item.light_linking.link_state = "EXCLUDE"


class Rod:
    """One of the two rods of the file (A emerald frame / gold tube, B gold frame / emerald tube)."""

    def __init__(self, tag):
        self.prefix = "NG_Rod_%s" % tag
        self.cols = [c for c in bpy.data.collections if c.name.startswith(self.prefix)]
        self._layers(bpy.context.view_layer.layer_collection, True)
        for c in self.cols:
            c.hide_render = False
            c.hide_viewport = False
        self.root = next(o for o in bpy.data.objects if o.name.startswith(self.prefix) and o.name.endswith("_root"))
        self.parts = {o.name[len("NG_%s_" % tag):]: o for o in bpy.data.objects if o.name.startswith("NG_%s_" % tag)}

    def _layers(self, lc, on):
        if lc.collection.name.startswith(self.prefix):
            lc.exclude = not on
        for ch in lc.children:
            self._layers(ch, on)

    def hide(self):
        for c in self.cols:
            c.hide_render = True

    def pose(self, pos, rot=(0, 0, 0), pivot=HANDLE_MID, spin=0.0):
        """Put rod point (pivot, 0, 0) at pos; rot = XYZ Euler in degrees; spin = turn about the rod axis."""
        r = Euler([math.radians(a) for a in rot], "XYZ").to_matrix().to_4x4()
        s = Matrix.Rotation(math.radians(spin), 4, "X")
        self.root.matrix_world = Matrix.Translation(pos) @ r @ s @ Matrix.Translation((-pivot, 0, 0))

    def world(self, x, y=0.0, z=0.0):
        return self.root.matrix_world @ Vector((x, y, z))

    def slide(self, names, dx):
        for key, ob in self.parts.items():
            if any(key.startswith(n) for n in names):
                ob.location.x += dx

    def hide_parts(self, names):
        for key, ob in self.parts.items():
            if any(key.startswith(n) for n in names):
                ob.hide_render = True


def base_setup():
    for c in bpy.data.collections:
        if c.name == "NG_Studio":
            c.hide_render = True
    for o in scene.collection.objects:                 # the print's own lamps sit in the scene collection
        if o.type == "LIGHT":
            o.hide_render = True
    for c in bpy.data.collections:
        if c.name.startswith("NG_Rod_B"):
            c.hide_render = True
    world = scene.world
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0, 0, 0, 1)
    bg.inputs["Strength"].default_value = 0.0


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


# ------------------------------------------------------------------------------------------------ sun stage
def only_for(light_ob, objects):
    """Light linking: the lamp lights (and shows in the reflections of) these objects only."""
    col = bpy.data.collections.new("BH_Receivers")
    for o in objects:
        col.objects.link(o)
    light_ob.light_linking.receiver_collection = col


def sun_stage(t, *, sun_az, sun_el, bands, phi, strength=5.5, fill=1.0, u_limits=None, warm=True, floor=True,
              floor_value=1.85, env=0.6, env_turn=0.0, mask_height=1600.0, sun_angle=0.55, sun_color=None):
    """Floor, sun through a slotted mask, a large dim sky panel below the mask.

    The edge of a shaft is as soft as the mask is high: across a shaft that runs square to the sun it is
    mask_height * sun_angle (radians) / sin(sun_el) ** 2 wide (1600 and 0.55 deg at 24 deg: 93 mm, a haze;
    700 and 0.3 deg at 27 deg: 18 mm, a shaft with an edge)."""
    if floor:
        scan = opt("floor", "moon_flat_macro_01")
        tile = {"moon_flat_macro_01": 370.0, "moon_dusted_01": 370.0}.get(scan, 400.0)
        info = realism.scan_floor(STAGE, 0.0, scan, tile, relief=opt("relief", 10.0, float), value=floor_value,
                                  sat=opt("floorsat", 0.5, float))[2]
        log("floor", scan, info)
    s = sun_dir(sun_az, sun_el)
    color = sun_color or ((1.0, 0.93, 0.82) if warm else (1.0, 0.98, 0.95))
    lamp = sun("Sun", s, strength, sun_angle, color)
    shafts(s, bands, phi, height=mask_height, u_limits=u_limits)
    # sky panel: a soft cool top light, the level of the shadow side; with the environment on, the metal
    # mirrors the studio instead of this flat panel
    area("Sky", (0, 0, min(1100.0, mask_height - 100.0)), (0, 0, 0), 2600, 2600, 5.0 * fill, (0.74, 0.86, 1.0), visible=not REAL)
    if REAL:
        realism.reflections(scene, strength=opt("env", env, float), turn_deg=opt("envturn", env_turn, float))
    return s, lamp


WARM = (1.0, 0.47, 0.13)        # the orange of the approved picture (approved/standard_pattern_macro.png)
COOL = (0.86, 0.94, 1.0)        # its rim


def sun_mood(rods, centre, axis_deg, sun_vec, warm=1.0, rim=1.0, front=1.0):
    """The approved light on a rod that lies in the sun: orange from low on the sun side (through the lattice, onto the
    inner tube), a cool strip from above on the far side along the rod, a trace of fill from the camera.  Rods only."""
    objs = [o for r in rods for o in r.parts.values()]
    c = Vector(centre)
    side = Vector((sun_vec[0], sun_vec[1], 0.0)).normalized()
    along = Vector((math.cos(math.radians(axis_deg)), math.sin(math.radians(axis_deg)), 0.0))
    w = area("Warm", c + side * 230 + Vector((0, 0, 34)), c, 200, 60, 4.2 * warm, WARM)
    only_for(w, objs)
    r = area("Rim", c - side * 150 + Vector((0, 0, 260)), c, 520, 60, 7.0 * rim, COOL)
    r.rotation_euler = (Matrix.Rotation(math.atan2(along.y, along.x), 4, "Z") @ Matrix.Rotation(math.radians(-30), 4, "X")).to_euler()
    only_for(r, objs)
    f = area("Front", c + Vector((-60, -330, 300)), c, 320, 320, 0.7 * front, (0.9, 0.95, 1.0))
    only_for(f, objs)
    return w, r, f


# ------------------------------------------------------------------------------------------------ shots
def shot_cover(t):
    """01 - the rod on the floor in one shaft of low sun, the rest of the picture dark; plants at the rim."""
    rod = Rod("A")
    axis = opt("axis", 318.0, float)                # butt towards the lower right, so the print reads left to right
    rod.pose((14, -4, R_FRAME + 0.05), rot=(0, 0, axis), spin=opt("spin", -102.0, float))
    # animation: the shaft drifts across the rod; the pattern repeats every 420 mm, so the loop closes
    drift = (t - 0.5) * 420.0
    bands = [(v + drift + 420.0 * k, w) for k in (-2, -1, 0, 1) for v, w in ((opt("bv", -12.0, float), opt("bw", 92.0, float)), (opt("b2", 118.0, float), 12))]
    s, lamp = sun_stage(t, sun_az=axis - 270.0, sun_el=opt("sunel", 27.0, float), phi=axis - 360.0 + opt("bphi", 0.0, float), bands=bands,
                        strength=opt("sun", 6.5, float), fill=opt("fill", 0.07, float),
                        floor_value=opt("floorv", 0.55, float), env=0.25,
                        mask_height=opt("maskh", 700.0, float), sun_angle=opt("sunang", 0.3, float))
    sun_mood([rod], (14, -4, 10), axis, s, warm=opt("warm", 1.5, float), rim=opt("rim", 1.0, float),
             front=opt("front", 1.0, float))
    prop("shrub_04", "shrub_04_d_LOD0", (-150, 82, 0), (0, 0, 160), 0.9)
    prop("shrub_04", "shrub_04_b_LOD0", (178, -58, 0), (0, 0, 290), 0.95)
    prop("shrub_04", "shrub_04_a_LOD0", (205, 12, 0), (0, 0, 100), 0.9)
    decor = [prop("shrub_04", "shrub_04_c_LOD0", (128, 96, 0), (0, 0, 40), 0.95)]
    no_sun_shadow(lamp, decor)
    k = opt("camk", 0.9, float)
    camera((4 + 18 * k, 4 - 154 * k, 318 * k), (4, 4, 0), lens=45, fstop=opt("fstop", 8.0, float), focus=(14, -4, 10))


def aim_strip(ob, target, along):
    """Turn a lamp towards target with its long side (local X) along `along`."""
    z = (ob.location - Vector(target)).normalized()
    x = Vector(along) - z * Vector(along).dot(z)
    x.normalize()
    y = z.cross(x)
    ob.rotation_euler = Matrix((x, y, z)).transposed().to_euler()


def parts_of(*rods):
    return [o for r in rods for o in r.parts.values()]


def mood(me, target, axis, view, warm=1.0, rim=1.0, front=1.0, scale=1.0, side=1.0, drop=117.0, back=150.0,
         lift=214.0, warm_color=WARM, along=0.0, no_warm=()):
    """The light of the approved picture (approved/standard_pattern_macro.png), laid out on the rod.

    axis points along the rod, view from the camera to it.  Orange comes from behind on one side of the rod
    (through the lattice, onto the inner tube), a cool strip from behind on the other side with its long side
    along the rod, and a trace of cool fill from the camera.  side=-1 swaps the two sides; scale moves and
    enlarges the lamps together (same light on the rod, wider cover).  With `me` the lamps light those objects only.
    With scale 1 and the rod of shot_pattern this is that shot's light exactly.  A lamp with factor 0 is left out.

    along moves the orange and the strip along the rod: a camera that looks along the rod sees their mirror image
    further down it (shift = camera offset along the axis * lamp distance / camera distance, both across the axis).
    no_warm: parts the orange does not light (a gold end face reads as copper in it)."""
    a = Vector(axis).normalized()
    d = Vector(view).normalized()
    d = (d - a * d.dot(a)).normalized()
    u = a.cross(d) * side
    c = Vector(target)
    k = scale
    lamps = []
    sh = a * along
    if warm > 0:
        w = area("Warm", c + (a * 23 + sh - u * drop + d * back) * k, c + sh * k, 160 * k, 120 * k, 7.5 * warm * k * k, warm_color)
        lamps.append(w)
        if me is not None:
            only_for(w, [o for o in me if o not in no_warm])
    if rim > 0:
        r = area("Rim", c + (-a * 75 + sh + u * lift + d * 110) * k, c + sh * k, 260 * k, 60 * k, 3.6 * rim * k * k, COOL)
        aim_strip(r, c + sh * k, a)
        lamps.append(r)
        if me is not None:
            only_for(r, me)
    if front > 0:
        f = area("Front", c + (-a * 152 + u * 158 - d * 260) * k, c, 300 * k, 300 * k, 0.6 * front * k * k, (0.9, 0.95, 1.0))
        lamps.append(f)
        if me is not None:
            only_for(f, me)
    return lamps


def button_box(objs, face, normal, cam, power=0.4, size=70.0, off=(0.0, 40.0, 60.0), dist=330.0):
    """A soft box where a flat end face mirrors the camera, a little off, so the turned face shows its fan of
    reflections in a neutral light.  Lights objs only."""
    n = Vector(normal).normalized()
    v = (Vector(cam) - Vector(face)).normalized()
    m = 2 * v.dot(n) * n - v
    box = area("Button", Vector(face) + m * dist + Vector(off), face, size, size, power, (1.0, 0.96, 0.9))
    only_for(box, objs)
    return box


def shot_sunframe(t):
    """03 - against the light: the handle lies in a shaft of low sun, seen from near the floor; the lattice throws
    its shadow towards the camera.  Animation: the rod turns about its axis by one scale pitch (72 deg), which loops."""
    rod = Rod("A")
    axis = opt("axis", 20.0, float)
    rod.pose((0, 0, R_FRAME + 0.05), rot=(0, 0, axis), spin=opt("spin", -60.0, float) + 72.0 * t)
    s, lamp = sun_stage(0.5, sun_az=axis + 90.0, sun_el=opt("sunel", 20.0, float), phi=axis + opt("bphi", 50.0, float),
                        bands=[(opt("bv", 0.0, float), opt("bw", 64.0, float))], strength=opt("sun", 6.5, float),
                        fill=opt("fill", 0.06, float), floor_value=opt("floorv", 0.55, float), env=0.25,
                        mask_height=opt("maskh", 700.0, float), sun_angle=opt("sunang", 0.3, float))
    sun_mood([rod], (0, 0, 10), axis, s, warm=opt("warm", 1.6, float), rim=opt("rim", 0.8, float),
             front=opt("front", 0.6, float))
    camera((34, -236, 92), (2, -10, 4), lens=70, fstop=opt("fstop", 5.6, float), focus=(0, -8, 12))


def shot_spin(t):
    """Animation - the set-up of 03: the rod turns by one scale pitch (72 deg), its shadow runs over the floor.
    The printed blank is out of focus and nearly out of the light, so frame N equals frame 0 to the eye."""
    shot_sunframe(t)


def shot_pattern(t):
    """02 - macro of the scale lattice on black.  This is the approved picture: same rod position, same three lamps,
    the lens made longer so the frame shows what the approved crop showed (the aperture opening is kept).
    Animation: the rod turns about its axis by one scale pitch (72 deg, five scales around), which loops."""
    rod = Rod("A")
    rod.pose((0, 0, 60), rot=(0, -22, 0), spin=opt("spin", -18.0, float) + 72.0 * (t - 0.5))
    me = parts_of(rod)
    axis = rod.world(HANDLE_MID + 1) - rod.world(HANDLE_MID)
    mood(me, (5, 0, 60), axis, (0, 1, 0))
    k = opt("zoom", 2.17, float)
    camera((-14, -212, 74), (2.4, 0, 58.3), lens=100 * k, fstop=7.1 * k, focus=(0, -8, 60))


def shot_lean(t):
    """04 - the handle leaning on dark, damp stone.  The rod has the approved light; the stones get a cool strip
    from behind above (it draws their wet edges) and a trace of the orange."""
    rod = Rod("A")
    lean = opt("lean", 33.0, float)
    rod.pose((54, 0, 5.0), rot=(0, lean, 0), pivot=BUTT_X, spin=opt("spin", -24.0, float))
    me = parts_of(rod)
    realism.dark_floor(STAGE, 0.0, rough=0.2)
    rx, ry, rz = vec_opt("rockat", (-78.0, 70.0, -4.0))
    rocks = [prop("rock_07", "rock_07_LOD0", (rx, ry, rz), vec_opt("rockrot", (0.0, 0.0, 250.0)), opt("rocks", 0.58, float))]
    for r in rocks:                                  # the scan's own surface, darker and a little damp
        sub = r.modifiers.new("Smooth", "SUBSURF")   # rounds the facets of the scan's outline
        sub.levels = sub.render_levels = 1
        realism.wet_stone(r, value=opt("stonev", 0.30, float), sat=opt("stonesat", 0.45, float),
                          gloss=opt("stoneg", 0.75, float), coat=opt("stonec", 0.1, float))
    c = rod.world(HANDLE_MID)
    axis = rod.world(HANDLE_MID + 1) - c
    # the orange from straight behind (below the rod it would be under the floor), the cool strip from above
    mood(me, c, axis, (0, 1, 0), scale=1.7, drop=opt("drop", -20.0, float), warm=opt("warm", 1.0, float),
         rim=opt("rim", 1.0, float), front=opt("front", 1.0, float))
    k = opt("stone", 1.0, float)
    top = area("StoneRim", (-190, 250, 330), (-30, 30, 50), 420, 70, 12.6 * k, (0.62, 0.8, 1.0))
    only_for(top, rocks)
    fill = area("StoneFront", (-260, -300, 220), (-30, 20, 40), 300, 300, 0.38 * k * opt("stonef", 1.0, float), (0.8, 0.9, 1.0))
    only_for(fill, rocks)
    camera((-4, -360, 78), (-4, 0, 44), lens=70, fstop=opt("fstop", 8.0, float), focus=tuple(c))


EXPLODE = (("FrontCone", -24.0), ("ConeLip", -24.0), ("FrontBand", -12.0), ("RearBand", 12.0), ("ButtCap", 24.0),
           ("CapButton", 34.0))


def _pair(explode):
    """The two colourways parallel on black, rising to the right like the rod of the approved picture, the emerald
    frame above.  Each rod has its own set of the approved lamps, so both are lit exactly alike."""
    a, b = Rod("A"), Rod("B")
    tilt = math.radians(opt("tilt", 10.0, float))
    gap = opt("gap", 20.0, float)                    # each axis this far from the middle line
    ax = Vector((math.cos(tilt), 0.0, math.sin(tilt)))
    up = Vector((-math.sin(tilt), 0.0, math.cos(tilt)))
    k = opt("lk", 3.0 if explode else 2.4, float)
    for rod, s in ((a, 1.0), (b, -1.0)):
        if explode:
            rod.hide_parts(["Blank", "JointRing", "FerruleRing", "Logo"])
            for name, dx in EXPLODE:
                rod.slide([name], dx)
        c = up * (gap * s) + ax * (opt("stagger", 0.0, float) * s)
        rod.pose(tuple(c), rot=(0, -math.degrees(tilt), 0), pivot=0.5 * (HANDLE_X0 + BUTT_X), spin=opt("spin", -18.0, float))
        # the gold frame takes a paler orange, or it turns to copper
        mood(parts_of(rod), c, ax, (0, 1, 0), scale=k, warm=opt("warm", 1.0, float), rim=opt("rim", 0.85, float),
             front=opt("front", 1.6 if explode else 1.0, float), warm_color=WARM if rod is a else (1.0, 0.62, 0.30))
    return a, b


def shot_pair(t):
    """05 - the two colourways side by side, the blanks running out of the picture."""
    _pair(False)
    camera((-12, -540, 32), (-12, 0, 1), lens=100, fstop=opt("fstop", 11.0, float), focus=(0, -6, 0))


def shot_exploded(t):
    """06 - the same two with the handle parts pulled apart along the axis, blank removed."""
    _pair(True)
    camera((5, -700, 42), (5, 0, 1), lens=100, fstop=opt("fstop", 11.0, float), focus=(0, -6, 0))


def shot_band(t):
    """07 - close-up of the gold band between cone and scale frame, the rod upright.  A plain cylinder seen from the
    front mirrors nothing of the approved lamps but the fill, so a narrow strip stands in front on the left: it draws
    one clean line down the gold, the cone and the scales."""
    rod = Rod("A")
    mid = 0.5 * (BAND_X0 + BAND_X1)
    rod.pose((-14, 0, 0), rot=(0, -90, 0), pivot=mid, spin=opt("spin", -18.0, float))
    me = parts_of(rod)
    mood(me, (-14, 0, 0), (0, 0, 1), (0, 1, 0), scale=1.0, warm=opt("warm", 1.0, float), rim=opt("rim", 1.0, float),
         front=opt("front", 0.1, float))
    sx, sy = opt("stripx", -200.0, float), opt("stripy", -170.0, float)
    strip = area("Strip", (-14 + sx, sy, 10), (-14, 0, 0), 340, opt("stripw", 22.0, float), 2.1 * opt("strip", 1.0, float), (1.0, 0.97, 0.93))
    aim_strip(strip, (-14, 0, 0), (0, 0, 1))         # long side upright, along the rod
    only_for(strip, me)
    camera((18, -226, -30), (0, 0, 2), lens=opt("lens", 125.0, float), fstop=opt("fstop", 8.0, float), focus=(-14, -9, 0))


def shot_print(t):
    """08 - the print on the blank, seen along the rod: NAGA 180 sharp between the braids, the TITAN logo behind it,
    the cone and the first scales out of focus at the end."""
    rod = Rod("A")
    rod.pose((0, 0, R_FRAME + 0.05), rot=(0, 0, 0), spin=opt("spin", -10.0, float))
    me = parts_of(rod)
    cx = 536.0 - HANDLE_MID                         # the name sits at x = 523 .. 544
    cam = (cx - 155, -88, 40)
    mood(me, (cx, 0, 9), (1, 0, 0), (0, 88, -31), scale=1.3, drop=opt("drop", 20.0, float), lift=150.0,
         along=opt("along", 260.0, float), warm=opt("warm", 1.0, float), rim=opt("rim", 1.0, float),
         front=opt("front", 2.2, float))
    camera(cam, (cx + 13, 0, 9), lens=105, fstop=opt("fstop", 16.0, float), focus=(cx, -3.5, 9.0))


def shot_butt(t):
    """09 - end view of the butt cap, the lattice receding out of focus."""
    rod = Rod("A")
    rod.pose((0, 0, 0), rot=(0, 0, 0), spin=opt("spin", -18.0, float))
    bx = BUTT_X - HANDLE_MID
    cap = [o for key, o in rod.parts.items() if key.startswith(("RearBand", "ButtCap", "CapButton"))]
    body = [o for o in rod.parts.values() if o not in cap]
    # lattice and tube: the approved light.  The cap gets the cool strip and the fill, but only a trace of the
    # orange: in full orange the gold button reads as copper.
    mood(body, (bx - 40, 0, 0), (1, 0, 0), (0, 1, 0), scale=1.2, warm=opt("warm", 1.0, float), rim=opt("rim", 0.3, float),
         front=opt("front", 0.2, float))
    mood(cap, (bx - 8, 0, 0), (1, 0, 0), (0, 1, 0), scale=1.2, warm=opt("capwarm", 0.12, float),
         rim=opt("caprim", 1.2, float), front=opt("capfront", 1.0, float))
    cam = (bx + 96, -58, 36)
    button_box(cap, (bx, 0, 0), (1, 0, 0), cam, power=0.4 * opt("key", 1.0, float))
    camera(cam, (bx - 7, 0, 0), lens=85, fstop=opt("fstop", 4.0, float), focus=(bx, 0, 0), roll=math.radians(-12))


TABLE_CAM = ((143, -205, 62), (-20, 22, 2))


def _table(warm=1.0, rim=1.0, front=1.6):
    """Both rods on the black table, seen from the butt end.  The orange stays off the two gold end buttons; each
    gets a neutral soft box instead."""
    a, b = Rod("A"), Rod("B")
    a.pose((0, 0, R_FRAME + 0.05), rot=(0, 0, 0), spin=opt("spin", -80.0, float))
    b.pose((-46, 62, R_FRAME + 0.05), rot=(0, 0, -3.5), spin=opt("spin", -80.0, float))
    me = parts_of(a, b)
    realism.dark_floor(STAGE, 0.0, rough=opt("floorr", 0.12, float), smudge=opt("floors", 0.06, float),
                       dust=opt("floord", 0.25, float))
    buttons = [o for r in (a, b) for key, o in r.parts.items() if key.startswith("CapButton")]
    mood(me, (-10, 30, 10), (1, 0, 0), (0, 1, 0), scale=2.8, drop=-10.0, lift=150.0, back=150.0,
         along=opt("along", 0.0, float), no_warm=buttons, warm=warm * opt("warm", 1.0, float),
         rim=rim * opt("rim", 1.0, float), front=front * opt("front", 1.0, float))
    cam = vec_opt("cam", TABLE_CAM[0])
    for r in (a, b):
        caps = [o for key, o in r.parts.items() if key.startswith(("CapButton", "ButtCap", "RearBand"))]
        face = r.world(BUTT_X)
        button_box(caps, face, r.world(BUTT_X + 1) - face, cam, power=0.4 * opt("key", 1.0, float))
    return a, b


def shot_final(t):
    """10 - both rods on the black table, seen from the butt end."""
    _table()
    camera(TABLE_CAM[0], TABLE_CAM[1], lens=62, fstop=opt("fstop", 8.0, float), focus=(20, 0, 10))


def shot_sweep(t):
    """Animation - the table of 10 with the long cool strip taken away: the rods glow in the orange alone, then a bar
    of cool light runs down the blanks towards the camera and over the two handles.  Frame N equals frame 0."""
    a, b = _table(warm=0.8, rim=0.0, front=0.5)
    me = parts_of(a, b)
    x = opt("x0", -320.0, float) + opt("travel", 500.0, float) * t    # the camera sees x from about -200 to +60
    gate = smooth(t / 0.1) * smooth((1.0 - t) / 0.1)          # off at both ends, so the loop closes
    if gate > 0:                                              # a gridded strip: its light stays a band
        bar = area("Sweep", (x, 30, 150), (x, 30, 8), 320, 24, opt("bar", 0.8, float) * gate, COOL,
                   spread=math.radians(opt("spread", 22.0, float)))    # stronger than this bleaches the emerald to mint
        aim_strip(bar, (x, 30, 8), (0, 1, 0))
        only_for(bar, me)
    camera(TABLE_CAM[0], TABLE_CAM[1], lens=62, fstop=opt("fstop", 8.0, float), focus=(20, 0, 10))


SHOTS = {"cover": shot_cover, "pattern": shot_pattern, "sunframe": shot_sunframe, "lean": shot_lean,
         "pair": shot_pair, "exploded": shot_exploded, "band": shot_band, "print": shot_print, "butt": shot_butt,
         "final": shot_final, "sweep": shot_sweep, "spin": shot_spin}


# ------------------------------------------------------------------------------------------------ render
def setup_render():
    r = scene.render
    r.engine = "CYCLES"
    cy = scene.cycles
    cy.device = "CPU"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for kind in ("OPTIX", "CUDA", "METAL"):          # METAL: Apple silicon
            try:
                prefs.compute_device_type = kind
            except TypeError:
                continue
            prefs.get_devices()
            if any(d.type == kind for d in prefs.devices):
                for d in prefs.devices:
                    d.use = d.type == kind
                cy.device = "GPU"
                log("device GPU", kind)
                break
    except Exception as ex:
        log("GPU unavailable:", ex)
    preview = flag("preview")
    w, h = (int(v) for v in opt("res", "1280x720" if preview else "4000x2250").split("x"))
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    if opt("region"):                      # x0,y0,x1,y1 from the lower left, 0..1: renders that part only
        x0, y0, x1, y1 = (float(v) for v in opt("region").split(","))
        r.use_border, r.use_crop_to_border = True, True
        r.border_min_x, r.border_min_y, r.border_max_x, r.border_max_y = x0, y0, x1, y1
    cy.samples = opt("samples", 96 if preview else 768, int)
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = opt("noise", 0.03 if preview else 0.008, float)
    cy.use_denoising = True
    try:
        cy.denoiser = "OPENIMAGEDENOISE"
        cy.denoising_use_gpu = True
    except Exception:
        pass
    cy.max_bounces = 10
    cy.glossy_bounces = 8
    cy.diffuse_bounces = 4
    cy.caustics_reflective = True          # the gold throws its glow on the floor
    cy.caustics_refractive = False
    cy.blur_glossy = 0.3
    cy.sample_clamp_indirect = 12.0
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    r.image_settings.color_depth = "8"
    r.image_settings.compression = 30
    r.dither_intensity = 1.0
    r.film_transparent = False
    r.use_stamp_filename = False           # keeps the file path (account name) out of the PNG metadata
    r.use_stamp_hostname = False
    r.use_file_extension = True
    vs = scene.view_settings
    vs.view_transform = "AgX"
    vs.look = opt("look", "AgX - Medium High Contrast")
    vs.exposure = opt("exposure", 0.0, float)
    vs.gamma = 1.0


def main():
    shot = opt("shot")
    if shot not in SHOTS:
        raise SystemExit("--shot must be one of: " + ", ".join(sorted(SHOTS)))
    out = os.path.abspath(opt("out", os.path.join(HERE, "renders", shot + ".png")))
    base_setup()
    setup_render()
    if REAL:
        log("finishes", ", ".join(realism.apply_finishes()))
    frames = opt("frames", 0, int)
    if not frames:
        SHOTS[shot](opt("t", 0.5, float))
        scene.render.filepath = out
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        log("rendered %s %dx%d -> %s (%.1fs)" % (shot, scene.render.resolution_x, scene.render.resolution_y,
                                                 os.path.basename(out), time.time() - t0))
        return
    os.makedirs(out, exist_ok=True)
    a, b = 1, frames
    if opt("only"):
        a, b = (int(v) for v in opt("only").split("-"))
    for i in range(a, b + 1):
        path = os.path.join(out, "f%04d.png" % i)
        if os.path.exists(path) and not flag("force"):
            continue
        build_anim(shot, (i - 1) / frames)
        scene.render.filepath = path
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        log("frame %d/%d (%.1fs)" % (i, frames, time.time() - t0))


_built = False


def build_anim(shot, t):
    """Animation frames rebuild the stage; the rod poses are reset first so slides do not add up."""
    global _built
    if _built:
        for ob in list(STAGE.objects):
            bpy.data.objects.remove(ob, do_unlink=True)
        for o in bpy.data.objects:
            if o.name.startswith("NG_A_") or o.name.startswith("NG_B_"):
                o.location = (0, 0, 0)
                o.hide_render = o.name.endswith("LogoText") or o.name.endswith("LogoEmblem")
    SHOTS[shot](t)
    _built = True


if __name__ == "__main__":
    main()
