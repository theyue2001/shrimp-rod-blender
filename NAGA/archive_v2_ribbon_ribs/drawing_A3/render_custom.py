# -*- coding: utf-8 -*-
"""Product renders (Cycles) of naga_v2_custom.blend, same views and look as the generator's render_view().

The studio cameras in the .blend were set for the original 129.55 mm handle (fixed distance / ortho width).
This handle is longer, so the camera distances and ortho widths are scaled by length / 129.55 before rendering.
The .blend is only read, never saved.

    blender -b --factory-startup naga_v2_custom.blend --python render_custom.py -- hero side detail variants
        [--samples 256] [--scale 1.0] [--noise 0.01] [--out renders] [--cpu]
Views: hero, side, detail, variants (same names as the generator).  Output: <out>/naga_v2_custom_<view>.png

Picture quality: --scale multiplies the pixel size of every view (4 = four times as wide and as high), --samples is
the most samples a pixel gets and --noise the noise level at which a pixel stops early (the .blend has 0.01; lower is
cleaner and slower).  The blank is 5 mm thick: at scale 1 the whole-rod views show it 20 to 25 px thick and the 2.6 mm
letters on it 13 px high, so for a print on the blank use --scale 4 --samples 1024 --noise 0.003.

Artwork on the blank (the slender rod in front of the handle):

    ... -- rod rodside pattern patternclose full --pattern patterns/blank_pattern_01.png
        [--pattern-length <mm>|natural|section] [--pattern-base black|pearl] [--pattern-tag p01]
        [--pattern-light 1.5] [--pattern-rim 0.35] [--pattern-saturation 1.15] [--pattern-value 0.9]

--pattern puts a side-view artwork (tip on the left, handle on the right) on the butt section of the blank, between
the first joint ring and the two gold rings in front of the ferrule.  The picture is projected straight through the
rod from the side (planar, v = z / radius), so the side view shows it exactly as drawn and a drawn side view of
spiralling ribbons becomes real spirals round the rod.  The NAGA mark sits in the same place and is hidden.
The butt section is split off as its own object and lit for the artwork: the studio lamps, which the lacquer mirrors
as white streaks across the picture, do not light it; two big panels without a mirror image do (--pattern-light),
and a dimmed copy of the rim lamp leaves one thin highlight along the top edge (--pattern-rim, 0 = none).
Extra views for the blank: rod (3/4 view, handle + butt section), rodside and pattern (orthographic side views),
patternclose (close 3/4 view), full (whole rod).  Output: <out>/naga_v2_custom_<tag>_<view>.png

A whole print on the blank, from a layout file (patterns/make_layout_d.py writes one):

    ... -- full rod pattern logo logoside joint1 joint2 joint3 hero --layout patterns/layout_d/layout_d.json

--layout takes the place of --pattern.  The file names a ground colour and a list of pictures, each with its x range
along the rod, its height range across the side view and its side: "through" pictures are projected through the rod
like --pattern, "front" pictures (logo, product name) are on the camera side only, so they do not show mirrored on
the back.  The whole blank gets the print and its light, not just the butt section.  Views that come with it:
logo (close 3/4 view of logo and name), logoside (the same from the side), joint1..3 (side views of the joints).
The same --pattern-light / --pattern-rim / --pattern-saturation / --pattern-value / --pattern-tag apply, plus
--pattern-gamma (below 1 lifts the dark end of the print); the layout file can carry its own values ("render").
"""
import bpy, bmesh, json, math, os, re, sys, time
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(bpy.data.filepath)) if bpy.data.filepath else os.getcwd()
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = {}
for i, a in enumerate(args):
    if a in ("--samples", "--scale", "--noise", "--out", "--pattern", "--pattern-length", "--pattern-base", "--pattern-tag",
             "--pattern-saturation", "--pattern-value", "--pattern-light", "--pattern-rim", "--pattern-gamma",
             "--layout"):
        opt[a[2:]] = args[i + 1]
RES_NAMES = ("hero", "side", "detail", "variants", "rod", "rodside", "pattern", "patternclose", "full",
             "logo", "logoside", "joint1", "joint2", "joint3")
views = [a for i, a in enumerate(args)
         if a in RES_NAMES and not (i and (args[i - 1].startswith("--pattern") or args[i - 1] == "--layout"))]
SAMPLES = int(opt.get("samples", 256))
SCALE = float(opt.get("scale", 1.0))
NOISE = float(opt["noise"]) if "noise" in opt else None      # None: what the .blend has
OUT = opt.get("out", "renders")
OUT = OUT if os.path.isabs(OUT) else os.path.join(HERE, OUT)
os.makedirs(OUT, exist_ok=True)

RES = {"hero": (2400, 640), "side": (1920, 640), "detail": (1600, 1100), "variants": (1920, 900),
       "rod": (2400, 640), "rodside": (2880, 480), "pattern": (2850, 330), "patternclose": (2400, 1000), "full": (3840, 480)}
PATTERN = opt.get("pattern")
if PATTERN and not os.path.isabs(PATTERN):
    PATTERN = os.path.join(HERE, PATTERN)
PATTERN_BASE = opt.get("pattern-base", "black")
_m = re.search(r"(\d+)", os.path.basename(PATTERN)) if PATTERN else None
TAG = opt.get("pattern-tag", ("p" + _m.group(1)) if _m else "pattern") if PATTERN else ""
LAYOUT, LAY = opt.get("layout"), None
if LAYOUT:
    LAYOUT = LAYOUT if os.path.isabs(LAYOUT) else os.path.join(HERE, LAYOUT)
    with open(LAYOUT, encoding="utf-8") as _fh:
        LAY = json.load(_fh)
    _m = re.search(r"layout_(\w+)\.json$", os.path.basename(LAYOUT))
    TAG = opt.get("pattern-tag", "p" + (_m.group(1).upper() if _m else "L"))
    for _k, _v in LAY.get("render", {}).items():      # the layout's own light / colour settings, unless given here
        opt.setdefault("pattern-" + _k, _v)
ORIGINAL_LENGTH = 129.55                      # handle length the studio cameras were tuned for
scene = bpy.context.scene


def log(*a):
    print("[RENDER]", *a, flush=True)


# ---- handle length from the mesh (ferrule front to the end of the butt cap), rod A
def xs(name):
    ob = bpy.data.objects[name]
    n = len(ob.data.vertices)
    co = np.empty(n * 3, dtype=np.float64)
    ob.data.vertices.foreach_get("co", co)
    return (np.asarray(ob.matrix_world) @ np.c_[co.reshape(-1, 3), np.ones(n)].T).T[:, 0]


x0 = float(xs("NG_A_FrontCone_Ferrule").min())
x1 = float(xs("NG_A_ButtCap").max())
K = (x1 - x0) / ORIGINAL_LENGTH
log("handle x %.2f .. %.2f, length %.2f, camera scale %.4f" % (x0, x1, x1 - x0, K))

cams = {"hero": bpy.data.objects["NG_Cam_Hero"], "side": bpy.data.objects["NG_Cam_HandleSide"],
        "detail": bpy.data.objects["NG_Cam_ScaleDetail"], "variants": bpy.data.objects["NG_Cam_Variants"]}
xh = cams["side"].location.x + 6.0                       # the generator puts the side camera at xh - 6
hero = cams["hero"]
tgt = Vector((xh - 10.0, 0.0, 0.0))
hero.location = tgt + (hero.location - tgt) * K
R_OUT = bpy.data.objects["NG_A_ScaleFrame"].dimensions.y / 2.0
hero.data.dof.focus_distance = (Vector((xh - 25.0 * K, -R_OUT, 0.0)) - hero.location).length
for k in ("side", "variants"):
    cams[k].data.ortho_scale *= K


# ---- extra cameras for the blank (butt section between the first joint ring and the ferrule)
def obj(name):
    return bpy.data.objects.get(name)


def orbit(target, dist, azimuth, elevation):
    """Same convention as the generator: azimuth 0 = straight in front (-Y), positive = toward the tip (-X)."""
    az, el = math.radians(azimuth), math.radians(elevation)
    return (target[0] - dist * math.sin(az) * math.cos(el), target[1] - dist * math.cos(az) * math.cos(el),
            target[2] + dist * math.sin(el))


def add_cam(name, loc, target, lens=None, ortho=None, fstop=None, focus=None):
    cam = bpy.data.cameras.new(name)
    cam.sensor_width = 36.0; cam.clip_start = 1.0; cam.clip_end = 20000.0
    if ortho:
        cam.type = "ORTHO"; cam.ortho_scale = ortho
    else:
        cam.lens = lens
    ob = bpy.data.objects.new(name, cam)
    scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    if fstop:
        cam.dof.use_dof = True
        cam.dof.focus_distance = (Vector(focus or target) - Vector(loc)).length
        cam.dof.aperture_fstop = fstop
    return ob


X_RING = float(xs("NG_A_FerruleRing_thin").min()) if obj("NG_A_FerruleRing_thin") else x0 - 3.6   # front of the two gold rings
X_SEC0 = float(xs("NG_A_JointRing_0_thin").max()) if obj("NG_A_JointRing_0_thin") else X_RING - 155.0  # behind the first joint ring
R_BUTT = bpy.data.objects["NG_A_Blank"].dimensions.y / 2.0
log("butt section of the blank: x %.2f .. %.2f (%.2f mm), blank radius %.2f" % (X_SEC0, X_RING, X_RING - X_SEC0, R_BUTT))
ART = bpy.data.images.load(PATTERN) if PATTERN else None
_len = opt.get("pattern-length", "natural")
if LAY:                                        # the print of the butt section, from its tip end to the rings
    PAT_LEN = X_RING - min(l["x0"] for l in LAY["layers"] if l["x1"] > X_SEC0)
elif ART is None or _len == "section":         # the whole butt section, picture stretched to fit
    PAT_LEN = X_RING - X_SEC0
elif _len == "natural":                        # as drawn: picture height = blank diameter at the butt
    PAT_LEN = 2.0 * R_BUTT * ART.size[0] / float(ART.size[1])
else:
    PAT_LEN = float(_len)
if obj("NG_Cam_FullRod"):
    cams["full"] = obj("NG_Cam_FullRod")
_w = x1 - X_SEC0 + 12.0
_c = (0.5 * (X_SEC0 - 12.0 + x1), 0.0, 0.0)
_az, _half = 14.0, math.tan(math.atan(18.0 / 50.0)) * 0.92
_d = 0.5 * _w * (math.cos(math.radians(_az)) / _half + math.sin(math.radians(_az)))
cams["rod"] = add_cam("NG_Cam_Rod", orbit(_c, _d, _az, 5.5), _c, lens=50.0, fstop=8.0, focus=(X_RING - 45.0, -R_BUTT, 0.0))
_xa, _xb = X_SEC0 - 12.0, x1 + 6.0
cams["rodside"] = add_cam("NG_Cam_RodSide", (0.5 * (_xa + _xb), -500.0, 0.0), (0.5 * (_xa + _xb), 0.0, 0.0), ortho=_xb - _xa)
_xa, _xb = X_RING - PAT_LEN - 10.0, x0 + 26.0          # the artwork, the two gold rings, the ferrule
cams["pattern"] = add_cam("NG_Cam_Pattern", (0.5 * (_xa + _xb), -500.0, 0.0), (0.5 * (_xa + _xb), 0.0, 0.0), ortho=_xb - _xa)
if _xb - _xa > 110.0:                                  # a longer print: same px per mm as the 2850 px of strip 01
    RES["pattern"] = (int(round((_xb - _xa) * 28.1 / 2.0)) * 2, 330)
_w = PAT_LEN + 14.0                                    # the artwork and the two gold rings
_c = (X_RING - 0.5 * PAT_LEN + 3.0, 0.0, 0.0)
_az, _half = 32.0, math.tan(math.atan(18.0 / 85.0)) * 0.94
_d = 0.5 * _w * (math.cos(math.radians(_az)) / _half + math.sin(math.radians(_az)))
cams["patternclose"] = add_cam("NG_Cam_PatternClose", orbit(_c, _d, _az, 12.0), _c, lens=85.0, fstop=11.0,
                               focus=(_c[0], -R_BUTT, 0.5))
if LAY:
    _front = [l for l in LAY["layers"] if l["side"] == "front"]
    if _front:                                         # logo and product name, up to the two gold rings
        _xa, _xb = min(l["x0"] for l in _front) - 9.0, X_RING + 5.0
        _c = (0.5 * (_xa + _xb), 0.0, 0.0)
        _az, _half = 30.0, math.tan(math.atan(18.0 / 85.0)) * 0.94
        _d = 0.5 * (_xb - _xa) * (math.cos(math.radians(_az)) / _half + math.sin(math.radians(_az)))
        cams["logo"] = add_cam("NG_Cam_Logo", orbit(_c, _d, _az, 12.0), _c, lens=85.0, fstop=11.0,
                               focus=(_c[0], -R_BUTT, 0.5))
        RES["logo"] = (2400, 800)
        cams["logoside"] = add_cam("NG_Cam_LogoSide", (_c[0], -500.0, 0.0), _c, ortho=_xb - _xa)
        RES["logoside"] = (int(round((_xb - _xa) * 42.0 / 2.0)) * 2, 420)
    _joints = sorted((l for l in LAY["layers"] if l["x1"] <= X_SEC0), key=lambda l: -l["x1"])
    for _k, _l in enumerate(_joints[:3], 1):           # the pictures at the joints, handle end first
        _xa, _xb = _l["x0"] - 6.0, _l["x1"] + 7.0
        cams["joint%d" % _k] = add_cam("NG_Cam_Joint%d" % _k, (0.5 * (_xa + _xb), -500.0, 0.0),
                                       (0.5 * (_xa + _xb), 0.0, 0.0), ortho=_xb - _xa)
        RES["joint%d" % _k] = (int(round((_xb - _xa) * 40.0 / 2.0)) * 2, 300)
# the wide 3/4 view looks past the butt cap, where the table mirrors the warm kicker lamp as a bright patch:
# in that view the lamp does not light the table (it still lights the rod)
KICK = obj("NG_Kick_Warm")
_no_kick = bpy.data.collections.new("NG_NoKick")
_no_kick.objects.link(bpy.data.objects["NG_Floor"])
_no_kick.collection_objects[0].light_linking.link_state = "EXCLUDE"


# ---- artwork on the butt section of the blank
def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def area_light(name, loc, target, size_x, size_y, energy):
    li = bpy.data.lights.new(name, "AREA")
    li.shape = "RECTANGLE"; li.size = size_x; li.size_y = size_y; li.energy = energy
    ob = bpy.data.objects.new(name, li)
    scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return ob


def link_set(name, objs, state):
    """Collection for light linking: state INCLUDE = only these objects, EXCLUDE = everything but these."""
    col = bpy.data.collections.new(name)
    for ob in objs:
        col.objects.link(ob)
    for co in col.collection_objects:
        co.light_linking.link_state = state
    return col


def split_butt(ob, x_cut):
    """Cut the blank at x_cut (under the first joint ring); returns the new object for the butt section."""
    butt = ob.copy()
    butt.data = ob.data.copy()
    butt.name = ob.name + "_Butt"
    for c in ob.users_collection:
        c.objects.link(butt)
    for me, keep_butt in ((ob.data, False), (butt.data, True)):
        bm = bmesh.new(); bm.from_mesh(me)
        gone = [f for f in bm.faces if (f.calc_center_median().x > x_cut) != keep_butt]
        bmesh.ops.delete(bm, geom=gone, context="FACES")
        bm.to_mesh(me); bm.free()
    return butt


def apply_pattern(art, length, base):
    """Planar projection of a side-view artwork through the blank; see the module docstring."""
    path = art.filepath
    w, h = art.size
    px = np.empty(w * h * 4, dtype=np.float32)
    art.pixels.foreach_get(px)                       # stored sRGB values 0..1, bottom row first
    px = px.reshape(h, w, 4)
    cover = smooth(px[..., :3].max(axis=2), 0.08, 0.30)                  # ribbon coverage (the black ground is 0)
    mk = np.zeros((h, w, 4), dtype=np.float32)
    mk[..., 0], mk[..., 3] = cover, 1.0
    mask = bpy.data.images.new("NG_PatternMask", w, h, alpha=False, is_data=True)
    mask.pixels.foreach_set(mk.ravel())
    mask.pack()
    x_art0 = X_RING - length
    log("pattern %s %dx%d on x %.2f .. %.2f (%.2f mm, picture stretched %.2fx along the rod), base %s"
        % (os.path.basename(path), w, h, x_art0, X_RING, length, (length / (2.0 * R_BUTT)) / (w / float(h)), base))
    blanks = [o for o in bpy.data.objects if o.type == "MESH" and o.name.endswith("_Blank")]
    # the butt section becomes its own object, so it can have its own finish and its own light
    ring_x = np.unique(np.round(xs(blanks[0].name), 3))
    x_cut = float(ring_x[ring_x <= X_SEC0].max()) if (ring_x <= X_SEC0).any() else X_SEC0
    butts = [split_butt(ob, x_cut) for ob in blanks]
    log("butt section split off at x %.2f: %s" % (x_cut, [b.name for b in butts]))

    mat = butts[0].data.materials[0].copy(); mat.name = "NG_BlankPattern"
    nt = mat.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    pearl = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    uvn = nt.nodes.new("ShaderNodeUVMap"); uvn.uv_map = "NG_Pattern"

    def tex(img):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = img; t.interpolation = "Cubic"; t.extension = "CLIP"
        nt.links.new(uvn.outputs["UV"], t.inputs["Vector"])
        return t
    t_art, t_mask = tex(art), tex(mask)
    # the artwork as a print under clear lacquer: all diffuse, so it shows the same wherever the light comes from
    lac = nt.nodes.new("ShaderNodeBsdfPrincipled")
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value = PAT_SAT; hsv.inputs["Value"].default_value = PAT_VAL
    nt.links.new(t_art.outputs["Color"], hsv.inputs["Color"])
    nt.links.new(hsv.outputs["Color"], lac.inputs["Base Color"])
    lac.inputs["Metallic"].default_value = 0.0
    lac.inputs["Roughness"].default_value = 0.5
    lac.inputs["Coat Weight"].default_value = 1.0
    lac.inputs["Coat Roughness"].default_value = 0.03
    if base == "black":                                     # the whole butt section is black lacquer
        nt.links.new(lac.outputs[0], out.inputs["Surface"])
    else:                                                   # ribbons only, the pearl green blank stays
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(t_mask.outputs["Color"], mix.inputs[0])
        nt.links.new(pearl.outputs[0], mix.inputs[1])
        nt.links.new(lac.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs["Surface"])
    for ob in butts:
        me = ob.data
        n = len(me.vertices)
        co = np.empty(n * 3, dtype=np.float64); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        rr = np.hypot(co[:, 1], co[:, 2])
        v = 0.5 + 0.5 * np.divide(co[:, 2], rr, out=np.zeros(n), where=rr > 1e-9)
        u = (co[:, 0] - x_art0) / length
        li = np.empty(len(me.loops), dtype=np.int32); me.loops.foreach_get("vertex_index", li)
        layer = me.uv_layers.new(name="NG_Pattern")
        layer.data.foreach_set("uv", np.c_[u[li], v[li]].astype(np.float32).ravel())
        me.materials[0] = mat
    for ob in bpy.data.objects:                             # the NAGA mark lies inside the pattern
        if ob.name.endswith(("_LogoText", "_LogoEmblem")):
            ob.hide_render = True

    light_print(butts, X_RING - 0.5 * length)


def light_print(objs, xc, extra=0.0):
    """Light for the printed part of the blank (objs), centred on xc.  The studio lamps are mirrored in the lacquer as
    white streaks that run right across the artwork, so they do not light it.  Two big panels light it instead,
    without a mirror image (visible_glossy off), for the print only and not shadowed by the table.  A dimmed copy of
    the rim lamp behind keeps one thin line along the top edge, so the rod still reads as a lacquered round bar.
    extra: mm by which the print is longer than strip 01; the lamps grow by as much and keep their brightness."""
    no_butt = link_set("NG_NotTheButt", objs, "EXCLUDE")
    for name in ("NG_Key_TopFront", "NG_Strip_FullRod", "NG_Fill_FrontLow", "NG_Rim_TopBack"):
        if obj(name):
            obj(name).light_linking.receiver_collection = no_butt
    only_butt = link_set("NG_OnlyTheButt", objs, "INCLUDE")
    if obj("NG_Rim_TopBack"):
        rim = obj("NG_Rim_TopBack").copy()
        rim.data = rim.data.copy()
        rim.name = "NG_Blank_Rim"
        rim.data.energy *= PAT_RIM
        if extra:                                           # over the middle of the print instead of the handle
            rim.location.x += xc - xh
            rim.data.energy *= (rim.data.size + extra) / rim.data.size
            rim.data.size += extra
        scene.collection.objects.link(rim)
        rim.light_linking.receiver_collection = only_butt
    for lamp in (area_light("NG_Blank_Front", (xc, -420.0, 0.0), (xc, 0.0, 0.0), 700.0 + extra, 420.0,
                            PAT_LIGHT * 1.0e6 * (700.0 + extra) / 700.0),
                 area_light("NG_Blank_Top", (xc, -210.0, 340.0), (xc, 0.0, 0.0), 600.0 + extra, 300.0,
                            PAT_LIGHT * 0.45e6 * (600.0 + extra) / 600.0)):
        lamp.visible_glossy = False
        lamp.light_linking.receiver_collection = only_butt
        lamp.light_linking.blocker_collection = _no_kick     # the table does not shadow it


def apply_layout(lay, folder):
    """A whole print on the blank: ground colour plus pictures, each with its own place; see the module docstring."""
    blanks = [o for o in bpy.data.objects if o.type == "MESH" and o.name.endswith("_Blank")]
    mat = blanks[0].data.materials[0].copy(); mat.name = "NG_BlankPrint"
    nt = mat.node_tree
    link = nt.links.new

    def sock(sockets, identifier):
        return next(k for k in sockets if k.identifier == identifier)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    uvn = nt.nodes.new("ShaderNodeUVMap"); uvn.uv_map = "NG_Print"        # u = x in mm, v = 0.5 + 0.5 z / radius
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    link(tc.outputs["Object"], sep.inputs[0])
    front = nt.nodes.new("ShaderNodeMath"); front.operation = "LESS_THAN"  # the camera side of the rod is -Y
    link(sep.outputs["Y"], front.inputs[0]); front.inputs[1].default_value = 0.0
    ground = nt.nodes.new("ShaderNodeRGB")
    lin = [c / 255.0 for c in lay["ground_rgb"]]
    ground.outputs[0].default_value = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in lin] + [1.0]
    colour = ground.outputs[0]
    for l in lay["layers"]:
        img = bpy.data.images.load(os.path.normpath(os.path.join(folder, l["image"])))
        du = l["x1"] - l["x0"]
        v0 = 0.5 + 0.5 * l["v0"]
        dv = 0.5 * (l["v1"] - l["v0"])
        mp = nt.nodes.new("ShaderNodeMapping"); mp.vector_type = "POINT"
        mp.inputs["Scale"].default_value = (1.0 / du, 1.0 / dv, 1.0)
        mp.inputs["Location"].default_value = (-l["x0"] / du, -v0 / dv, 0.0)
        link(uvn.outputs["UV"], mp.inputs["Vector"])
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = img; t.interpolation = "Cubic"; t.extension = "CLIP"
        link(mp.outputs["Vector"], t.inputs["Vector"])
        fac = t.outputs["Alpha"]                            # 0 outside the picture, the picture's own alpha inside
        if l["side"] == "front":
            m = nt.nodes.new("ShaderNodeMath"); m.operation = "MULTIPLY"
            link(fac, m.inputs[0]); link(front.outputs[0], m.inputs[1])
            fac = m.outputs[0]
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MIX"
        link(fac, sock(mix.inputs, "Factor_Float"))
        link(colour, sock(mix.inputs, "A_Color"))
        link(t.outputs["Color"], sock(mix.inputs, "B_Color"))
        colour = sock(mix.outputs, "Result_Color")
        log("layer %-28s x %.2f .. %.2f, v %.3f .. %.3f, %s, %dx%d"
            % (os.path.basename(l["image"]), l["x0"], l["x1"], l["v0"], l["v1"], l["side"], img.size[0], img.size[1]))
    # as in apply_pattern: a print under clear lacquer, all diffuse
    lac = nt.nodes.new("ShaderNodeBsdfPrincipled")
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value = PAT_SAT; hsv.inputs["Value"].default_value = PAT_VAL
    link(colour, hsv.inputs["Color"])
    # see PAT_GAMMA: colour * value ** (gamma - 1), value = the largest of R, G, B, so hue and saturation stay
    rgb = nt.nodes.new("ShaderNodeSeparateColor")
    link(hsv.outputs["Color"], rgb.inputs[0])
    val = rgb.outputs[0]
    for k in (1, 2):
        mx = nt.nodes.new("ShaderNodeMath"); mx.operation = "MAXIMUM"
        link(val, mx.inputs[0]); link(rgb.outputs[k], mx.inputs[1])
        val = mx.outputs[0]
    lo = nt.nodes.new("ShaderNodeMath"); lo.operation = "MAXIMUM"
    link(val, lo.inputs[0]); lo.inputs[1].default_value = 0.002
    gain = nt.nodes.new("ShaderNodeMath"); gain.operation = "POWER"
    link(lo.outputs[0], gain.inputs[0]); gain.inputs[1].default_value = PAT_GAMMA - 1.0
    lift = nt.nodes.new("ShaderNodeVectorMath"); lift.operation = "SCALE"
    link(hsv.outputs["Color"], lift.inputs[0]); link(gain.outputs[0], lift.inputs["Scale"])
    link(lift.outputs["Vector"], lac.inputs["Base Color"])
    lac.inputs["Metallic"].default_value = 0.0
    lac.inputs["Roughness"].default_value = 0.5
    lac.inputs["Coat Weight"].default_value = 1.0
    lac.inputs["Coat Roughness"].default_value = 0.03
    link(lac.outputs[0], out.inputs["Surface"])
    for ob in blanks:
        me = ob.data
        n = len(me.vertices)
        co = np.empty(n * 3, dtype=np.float64); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        rr = np.hypot(co[:, 1], co[:, 2])
        v = 0.5 + 0.5 * np.divide(co[:, 2], rr, out=np.zeros(n), where=rr > 1e-9)
        li = np.empty(len(me.loops), dtype=np.int32); me.loops.foreach_get("vertex_index", li)
        layer = me.uv_layers.new(name="NG_Print")
        layer.data.foreach_set("uv", np.c_[co[li, 0], v[li]].astype(np.float32).ravel())
        me.materials[0] = mat
    for ob in bpy.data.objects:                             # the NAGA mark of the model lies inside the print
        if ob.name.endswith(("_LogoText", "_LogoEmblem")):
            ob.hide_render = True
    light_print(blanks, 0.5 * X_RING, extra=X_RING - 61.7)


PAT_SAT = float(opt.get("pattern-saturation", 1.15))        # the artwork's colours: saturation and brightness
PAT_VAL = float(opt.get("pattern-value", 0.9))
PAT_LIGHT = float(opt.get("pattern-light", 1.5))            # brightness of the two panels on the butt section
PAT_RIM = float(opt.get("pattern-rim", 0.35))               # strength of the one highlight line left on it (0 = none)
# --layout only.  The scene's view transform (AgX, medium high contrast) pushes dark colours down much more than
# bright ones: a deep ground comes out nearly black next to artwork that is about right.  A gamma below 1 on the
# brightness of the print (hue and saturation are kept) lifts its dark end to make up for that.
PAT_GAMMA = float(opt.get("pattern-gamma", 1.0))
if LAY:
    apply_layout(LAY, os.path.dirname(LAYOUT))
elif ART:
    apply_pattern(ART, PAT_LEN, PATTERN_BASE)

# ---- device: GPU if there is one (OptiX / CUDA on Windows and Linux, Metal on Apple silicon), else CPU
scene.cycles.device = "CPU"
if "--cpu" not in args:
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for kind in ("OPTIX", "CUDA", "METAL", "HIP", "ONEAPI"):
            try:
                prefs.compute_device_type = kind
            except TypeError:                               # this build has no such back end
                continue
            prefs.get_devices()
            used = [d.name for d in prefs.devices if d.type == kind]
            if used:
                for d in prefs.devices:
                    d.use = d.type == kind
                scene.cycles.device = "GPU"
                log("device: GPU", kind, used)
                break
        else:
            log("no GPU back end, CPU")
    except Exception as ex:
        log("GPU unavailable, CPU:", ex)
scene.cycles.samples = SAMPLES
if NOISE is not None:
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = NOISE
log("samples %d, noise threshold %.4f, denoiser %s" % (SAMPLES, scene.cycles.adaptive_threshold,
                                                      scene.cycles.denoiser if scene.cycles.use_denoising else "off"))
# Blender writes the full path of the .blend (home folder, account name) into the PNG metadata unless this is off
scene.render.use_stamp_filename = False
scene.render.use_stamp_hostname = False

rodB = [c for c in bpy.data.collections if c.name.startswith("NG_Rod_B")]
rodA = [c for c in bpy.data.collections if c.name.startswith("NG_Rod_A")]
floor = bpy.data.objects["NG_Floor"]
for view in views:
    rx, ry = RES[view]
    scene.render.resolution_x, scene.render.resolution_y = int(rx * SCALE), int(ry * SCALE)
    scene.render.resolution_percentage = 100
    scene.camera = cams[view]
    for c in rodB:
        c.hide_render = view != "variants"
    for c in rodA:
        c.hide_render = False
    floor.hide_render = view in ("variants", "side", "rodside", "pattern", "full", "logoside", "joint1", "joint2", "joint3")
    if KICK:
        KICK.light_linking.receiver_collection = _no_kick if view == "rod" else None
    path = os.path.join(OUT, "naga_v2_custom_%s%s.png" % (TAG + "_" if TAG else "", view))
    scene.render.filepath = path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    log("rendered %s %dx%d %d samples -> %s (%.1fs)" % (view, scene.render.resolution_x, scene.render.resolution_y,
                                                       SAMPLES, os.path.basename(path), time.time() - t0))
