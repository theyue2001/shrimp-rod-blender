"""Realistic finishes for the rod, a scanned floor and an environment for the reflections.

Used by render_behance.py; nothing here is saved into the .blend.

Finishes (the colours stay those of the model, only the surface changes):
    anodised   bead-blasted, dyed aluminium: satin, fine grain, a soft oxide sheen, lighter worn edges
    turned     lathe-turned metal: fine rings around the axis, the highlight stretched along it
    black      satin black lacquer: soft highlight, faint orange peel, a little dust
    blank      the printed blank: clear lacquer with a slight waviness instead of a mirror coat

Pictures: assets/imperfections (ambientCG, CC0), assets/textures and assets/hdri (Poly Haven, CC0);
tools/fetch_realism.py downloads them.  All sizes below are millimetres (1 BU = 1 mm).
"""
import math
import os

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
_images = {}


def image(rel, data=True):
    path = os.path.join(ASSETS, *rel.split("/"))
    key = (path, data)
    if key not in _images:
        im = bpy.data.images.load(path, check_existing=False)
        if data:
            im.colorspace_settings.name = "Non-Color"
        _images[key] = im
    return _images[key]


# ------------------------------------------------------------------------------------------------ node helpers
def _set(nt, sock, value):
    if isinstance(value, bpy.types.NodeSocket):
        nt.links.new(value, sock)
    elif value is not None:
        sock.default_value = value


def fmath(nt, op, a, b=None, c=None, clamp=False):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    n.use_clamp = clamp
    _set(nt, n.inputs[0], a)
    _set(nt, n.inputs[1], b)
    _set(nt, n.inputs[2], c)
    return n.outputs[0]


def remap(nt, v, a0, a1, b0=0.0, b1=1.0, smooth=False):
    n = nt.nodes.new("ShaderNodeMapRange")
    n.clamp = True
    if smooth:
        n.interpolation_type = "SMOOTHSTEP"
    _set(nt, n.inputs["Value"], v)
    n.inputs["From Min"].default_value = a0
    n.inputs["From Max"].default_value = a1
    n.inputs["To Min"].default_value = b0
    n.inputs["To Max"].default_value = b1
    return n.outputs["Result"]


def mix(nt, fac, a, b, blend="MIX"):
    n = nt.nodes.new("ShaderNodeMixRGB")
    n.blend_type = blend
    _set(nt, n.inputs["Fac"], fac)
    for sock, v in ((n.inputs["Color1"], a), (n.inputs["Color2"], b)):
        if isinstance(v, (int, float)):
            v = (v, v, v, 1.0)
        elif not isinstance(v, bpy.types.NodeSocket) and len(v) == 3:
            v = (*v, 1.0)
        _set(nt, sock, v)
    return n.outputs["Color"]


def noise(nt, vec=None, scale=1.0, detail=2.0, rough=0.5, w=None):
    n = nt.nodes.new("ShaderNodeTexNoise")
    if w is not None:
        n.noise_dimensions = "1D"
        _set(nt, n.inputs["W"], w)
    else:
        _set(nt, n.inputs["Vector"], vec)
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = rough
    return n.outputs[0]


def mapping(nt, vec, scale=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0)):
    n = nt.nodes.new("ShaderNodeMapping")
    nt.links.new(vec, n.inputs["Vector"])
    n.inputs["Scale"].default_value = scale
    n.inputs["Location"].default_value = loc
    n.inputs["Rotation"].default_value = rot
    return n.outputs["Vector"]


def tex(nt, vec, rel, box=False, data=True):
    n = nt.nodes.new("ShaderNodeTexImage")
    n.image = image(rel, data)
    n.extension = "REPEAT"
    if box:
        n.projection = "BOX"
        n.projection_blend = 0.3
    nt.links.new(vec, n.inputs["Vector"])
    return n.outputs["Color"]


def object_coords(nt):
    return nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]


def principled(m):
    return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED" and n.outputs[0].is_linked)


def free(nt, bsdf, names):
    for name in names:
        for l in list(bsdf.inputs[name].links):
            nt.links.remove(l)


def bump(nt, height, distance, normal=None, strength=1.0):
    n = nt.nodes.new("ShaderNodeBump")
    n.inputs["Strength"].default_value = strength
    n.inputs["Distance"].default_value = distance
    nt.links.new(height, n.inputs["Height"])
    if normal is not None:
        nt.links.new(normal, n.inputs["Normal"])
    return n.outputs["Normal"]


def bevel(nt, radius, samples=6):
    n = nt.nodes.new("ShaderNodeBevel")
    n.samples = samples
    n.inputs["Radius"].default_value = radius
    return n.outputs["Normal"]


def edge_mask(nt, radius, width=0.10):
    """0 on faces, towards 1 on sharp edges: how far a rounded normal leans away from the real one."""
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    d = nt.nodes.new("ShaderNodeVectorMath")
    d.operation = "DOT_PRODUCT"
    nt.links.new(bevel(nt, radius, 4), d.inputs[0])
    nt.links.new(geo.outputs["Normal"], d.inputs[1])
    return remap(nt, fmath(nt, "SUBTRACT", 1.0, d.outputs["Value"]), 0.0, width, 0.0, 1.0)


def ring_coord(nt, obj):
    """x + radius: constant around the rod axis, so anything driven by it forms rings (also on end faces)."""
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(obj, sep.inputs[0])
    yz = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(sep.outputs["Y"], yz.inputs["Y"])
    nt.links.new(sep.outputs["Z"], yz.inputs["Z"])
    r = nt.nodes.new("ShaderNodeVectorMath")
    r.operation = "LENGTH"
    nt.links.new(yz.outputs[0], r.inputs[0])
    w = fmath(nt, "ADD", sep.outputs["X"], r.outputs["Value"])
    ang = fmath(nt, "ARCTAN2", sep.outputs["Z"], sep.outputs["Y"])
    return w, ang


# ------------------------------------------------------------------------------------------------ finishes
def anodised(m, rough=0.34, coat=0.4, value=1.0, grain=1.0, edge=0.3, smudge_k=1.0):
    """Bead-blasted anodised aluminium.  The defaults are the look the user approved on 2026-12-24
    (approved/standard_pattern_macro.png); do not tone them down."""
    nt = m.node_tree
    b = principled(m)
    free(nt, b, ("Base Color", "Roughness", "Normal", "Coat Normal", "Coat Roughness"))
    col = [c * value for c in b.inputs["Base Color"].default_value[:3]]
    obj = object_coords(nt)
    fine = noise(nt, obj, 9.0, 2.0, 0.6)                    # 0.1 mm bead texture
    mott = noise(nt, obj, 1.7, 3.0, 0.55)                   # 0.6 mm mottling of the blast
    smudge = tex(nt, mapping(nt, obj, (1 / 55.0,) * 3), "imperfections/SurfaceImperfections014/SurfaceImperfections014_2K-JPG_Opacity.jpg", box=True)
    e = edge_mask(nt, 0.22)
    # colour: the dye is thinner on the edges, they come out lighter and less saturated
    light = [min(1.0, c * 2.4 + 0.035) for c in col]
    b.inputs["Base Color"].default_value = (*col, 1.0)
    base = mix(nt, fmath(nt, "MULTIPLY", e, edge), col, light)
    base = mix(nt, remap(nt, mott, 0.3, 0.7, 0.0, 0.10), base, (0.0, 0.0, 0.0), "MULTIPLY")
    nt.links.new(base, b.inputs["Base Color"])
    r = fmath(nt, "ADD", rough, remap(nt, mott, 0.25, 0.75, -0.05, 0.05))
    r = fmath(nt, "ADD", r, remap(nt, smudge, 0.05, 0.7, -0.04 * smudge_k, 0.07 * smudge_k))
    r = fmath(nt, "SUBTRACT", r, fmath(nt, "MULTIPLY", e, 0.12), clamp=True)
    nt.links.new(r, b.inputs["Roughness"])
    b.inputs["Metallic"].default_value = 1.0
    round_n = bevel(nt, 0.12)
    h = fmath(nt, "ADD", fmath(nt, "MULTIPLY", fine, 0.65), fmath(nt, "MULTIPLY", mott, 0.35))
    nt.links.new(bump(nt, h, 0.007 * grain, round_n), b.inputs["Normal"])
    # the oxide layer: a clear skin over the metal with its own, slightly tighter highlight
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat IOR"].default_value = 1.6
    nt.links.new(fmath(nt, "ADD", 0.20, remap(nt, smudge, 0.05, 0.7, -0.03 * smudge_k, 0.10 * smudge_k)), b.inputs["Coat Roughness"])
    nt.links.new(round_n, b.inputs["Coat Normal"])


def turned(m, rough=0.3, aniso=0.72, value=1.0, lines=1.0, smudge_k=1.0):
    """Lathe-turned, lightly brushed metal.  Defaults as in the approved picture (see anodised)."""
    nt = m.node_tree
    b = principled(m)
    free(nt, b, ("Base Color", "Roughness", "Normal", "Tangent"))
    col = [min(1.0, c * value) for c in b.inputs["Base Color"].default_value[:3]]
    b.inputs["Base Color"].default_value = (*col, 1.0)
    obj = object_coords(nt)
    w, ang = ring_coord(nt, obj)
    fine = noise(nt, w=w, scale=13.0, detail=2.0, rough=0.6)        # tool marks, about 0.08 mm apart
    band = noise(nt, w=w, scale=1.9, detail=1.0, rough=0.5)         # slower change of the cut, about 0.5 mm
    uv = nt.nodes.new("ShaderNodeCombineXYZ")                        # picture laid around the axis, twice per turn
    nt.links.new(fmath(nt, "MULTIPLY", ang, 2.0 / (2 * math.pi)), uv.inputs["X"])
    nt.links.new(fmath(nt, "MULTIPLY", w, 1 / 14.0), uv.inputs["Y"])
    scr = tex(nt, uv.outputs[0], "imperfections/Scratches001/Scratches001_2K-JPG_Opacity.jpg")
    smudge = tex(nt, mapping(nt, obj, (1 / 48.0,) * 3, (0.3, 0.1, 0.7)), "imperfections/SurfaceImperfections014/SurfaceImperfections014_2K-JPG_Opacity.jpg", box=True)
    e = edge_mask(nt, 0.18)
    r = fmath(nt, "ADD", rough, remap(nt, band, 0.25, 0.75, -0.03 * lines, 0.03 * lines))
    r = fmath(nt, "ADD", r, fmath(nt, "MULTIPLY", scr, 0.10 * lines))
    r = fmath(nt, "ADD", r, remap(nt, smudge, 0.05, 0.7, -0.03 * smudge_k, 0.06 * smudge_k))
    r = fmath(nt, "SUBTRACT", r, fmath(nt, "MULTIPLY", e, 0.10), clamp=True)
    nt.links.new(r, b.inputs["Roughness"])
    nt.links.new(mix(nt, fmath(nt, "MULTIPLY", e, 0.35), col, [min(1.0, c * 1.25 + 0.03) for c in col]), b.inputs["Base Color"])
    b.inputs["Metallic"].default_value = 1.0
    b.inputs["Anisotropic"].default_value = aniso
    b.inputs["Anisotropic Rotation"].default_value = 0.25           # across the rings
    tan = nt.nodes.new("ShaderNodeTangent")
    tan.direction_type = "RADIAL"
    tan.axis = "X"
    nt.links.new(tan.outputs[0], b.inputs["Tangent"])
    h = fmath(nt, "ADD", fmath(nt, "MULTIPLY", fine, 0.6), fmath(nt, "MULTIPLY", band, 0.4))
    h = fmath(nt, "ADD", h, fmath(nt, "MULTIPLY", scr, 0.5))
    nt.links.new(bump(nt, h, 0.003 * lines, bevel(nt, 0.10)), b.inputs["Normal"])


def black(m, rough=0.12, coat=0.7, dust=0.22):
    """Satin black lacquer."""
    nt = m.node_tree
    b = principled(m)
    free(nt, b, ("Base Color", "Roughness", "Normal", "Coat Normal", "Coat Roughness"))
    obj = object_coords(nt)
    smudge = tex(nt, mapping(nt, obj, (1 / 62.0,) * 3, (0.2, 0.6, 0.4)), "imperfections/SurfaceImperfections014/SurfaceImperfections014_2K-JPG_Opacity.jpg", box=True)
    specks = tex(nt, mapping(nt, obj, (1 / 70.0,) * 3), "imperfections/SurfaceImperfections020/SurfaceImperfections020_2K-JPG_Opacity.jpg", box=True)
    peel = noise(nt, obj, 0.85, 2.0, 0.5)                    # orange peel of the lacquer, about 1.2 mm
    fine = noise(nt, obj, 7.0, 2.0, 0.6)
    d = fmath(nt, "MULTIPLY", remap(nt, specks, 0.62, 0.85, 0.0, 1.0), dust)
    nt.links.new(mix(nt, fmath(nt, "MULTIPLY", d, 0.35), (0.006, 0.006, 0.007), (0.16, 0.15, 0.14)), b.inputs["Base Color"])
    b.inputs["Metallic"].default_value = 0.0
    r = fmath(nt, "ADD", rough, remap(nt, smudge, 0.05, 0.7, -0.015, 0.03))
    r = fmath(nt, "ADD", r, fmath(nt, "MULTIPLY", d, 0.4), clamp=True)
    nt.links.new(r, b.inputs["Roughness"])
    round_n = bevel(nt, 0.15)
    h = fmath(nt, "ADD", fmath(nt, "MULTIPLY", peel, 0.8), fmath(nt, "MULTIPLY", fine, 0.2))
    n = bump(nt, h, 0.006, round_n)
    nt.links.new(n, b.inputs["Normal"])
    b.inputs["Coat Weight"].default_value = coat
    cr = fmath(nt, "ADD", 0.055, remap(nt, smudge, 0.05, 0.7, -0.008, 0.022))
    nt.links.new(fmath(nt, "ADD", cr, fmath(nt, "MULTIPLY", d, 0.4), clamp=True), b.inputs["Coat Roughness"])
    nt.links.new(bump(nt, peel, 0.004, round_n), b.inputs["Coat Normal"])


def blank(m):
    """Printed blank: the clear lacquer gets a little waviness and an uneven gloss."""
    nt = m.node_tree
    b = principled(m)
    free(nt, b, ("Coat Normal", "Coat Roughness"))
    obj = object_coords(nt)
    smudge = tex(nt, mapping(nt, obj, (1 / 44.0,) * 3, (0.5, 0.2, 0.9)), "imperfections/SurfaceImperfections014/SurfaceImperfections014_2K-JPG_Opacity.jpg", box=True)
    peel = noise(nt, mapping(nt, obj, (0.35, 1.0, 1.0)), 1.1, 2.0, 0.5)      # stretched along the blank
    nt.links.new(fmath(nt, "ADD", 0.07, remap(nt, smudge, 0.05, 0.7, -0.01, 0.03)), b.inputs["Coat Roughness"])
    nt.links.new(bump(nt, peel, 0.004), b.inputs["Coat Normal"])


FINISH = {
    "NG_EmeraldAnodised": lambda m: anodised(m),
    "NG_ChampagneGoldSatin": lambda m: anodised(m, rough=0.42, coat=0.3, edge=0.3),
    "NG_ChampagneGold": lambda m: turned(m),
    "NG_ChampagneGoldTube": lambda m: turned(m, rough=0.33, aniso=0.5, lines=0.7),
    "NG_EmeraldTube": lambda m: turned(m, rough=0.34, aniso=0.5, lines=0.7),
    "NG_GlossBlack": lambda m: black(m),
    "NG_BlankPrint": lambda m: blank(m),
}


def apply_finishes():
    done = []
    for name, fn in FINISH.items():
        m = bpy.data.materials.get(name)
        if m is not None:
            fn(m)
            done.append(name)
    return done


# ------------------------------------------------------------------------------------------------ floor
_stats = {}


def _mean(rel):
    """Mean and the 0.5 % .. 99.5 % range of a height picture (red channel)."""
    if rel not in _stats:
        import numpy as np
        im = image(rel)
        px = np.empty(len(im.pixels), dtype=np.float32)
        im.pixels.foreach_get(px)
        red = px[0::4][::7]
        lo, hi = np.percentile(red, (0.5, 99.5))
        _stats[rel] = (float(red.mean()), float(lo), float(hi))
    return _stats[rel]


def scan_floor(stage, z=0.0, scan="moon_flat_macro_01", tile=370.0, relief=10.0, value=1.0, sat=1.0,
               size=1500.0, centre=(0.0, 0.0), pixel=1.0, outer=9000.0):
    """Floor from a Poly Haven surface scan, with real relief (adaptive subdivision, about one facet per pixel).

    tile: real width of the scan in mm.  Two shifted copies are blended by a slow noise, so no repeat shows.
    relief: mm of height per unit of the height picture; the scans are published with 10 (0.01 m).
    """
    m = bpy.data.materials.new("BH_ScanFloor")
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    pos = geo.outputs["Position"]
    uv_a = mapping(nt, pos, (1 / tile,) * 3)
    uv_b = mapping(nt, pos, (1 / (tile * 1.13),) * 3, (0.37, 0.61, 0.0))
    mask = remap(nt, noise(nt, pos, 1 / 240.0, 2.0, 0.5), 0.44, 0.56, 0.0, 1.0, smooth=True)
    base = "textures/%s/%s_" % (scan, scan)

    def both(suffix, data=True):
        return mix(nt, mask, tex(nt, uv_a, base + suffix, data=data), tex(nt, uv_b, base + suffix, data=data))

    col = both("Diffuse_4k.jpg", data=False)
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value = sat
    hsv.inputs["Value"].default_value = value
    nt.links.new(col, hsv.inputs["Color"])
    nt.links.new(hsv.outputs["Color"], b.inputs["Base Color"])
    nt.links.new(both("Rough_4k.jpg"), b.inputs["Roughness"])
    mean, lo, hi = _mean(base + "Displacement_4k.exr")
    disp = nt.nodes.new("ShaderNodeDisplacement")
    disp.inputs["Midlevel"].default_value = mean
    disp.inputs["Scale"].default_value = relief
    nt.links.new(both("Displacement_4k.exr"), disp.inputs["Height"])
    nt.links.new(disp.outputs["Displacement"], out.inputs["Displacement"])
    m.displacement_method = "BOTH"

    def plane(name, s, cz):
        me = bpy.data.meshes.new(name)
        cx, cy = centre
        me.from_pydata([(cx - s, cy - s, cz), (cx + s, cy - s, cz), (cx + s, cy + s, cz), (cx - s, cy + s, cz)], [], [(0, 1, 2, 3)])
        me.materials.append(m)
        ob = bpy.data.objects.new(name, me)
        stage.objects.link(ob)
        return ob

    inner = plane("BH_ScanFloor", size / 2, z)
    mod = inner.modifiers.new("Dice", "SUBSURF")
    mod.subdivision_type = "SIMPLE"
    mod.use_adaptive_subdivision = True
    mod.adaptive_space = "PIXEL"
    mod.adaptive_pixel_size = pixel
    far = plane("BH_ScanFloorFar", outer / 2, z - 0.5 * relief * (hi - lo) - 0.2)   # under the diced part, to the horizon
    return inner, far, {"mean": round(mean, 3), "range": (round(lo, 3), round(hi, 3))}


def dark_floor(stage, z=0.0, rough=0.16, size=8000.0, smudge=0.08, value=0.006, dust=0.5):
    """Black acrylic sheet for the dark shots: a mirror that is not perfect.  Wiping marks change the gloss from
    place to place and a little dust lies on it, so the reflection breaks up the way it does on a real table."""
    m = bpy.data.materials.new("BH_DarkFloor")
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    pos = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    marks = tex(nt, mapping(nt, pos, (1 / 260.0,) * 3, (0.13, 0.41, 0.0)), "imperfections/SurfaceImperfections014/SurfaceImperfections014_2K-JPG_Opacity.jpg")
    specks = tex(nt, mapping(nt, pos, (1 / 190.0,) * 3, (0.6, 0.2, 0.0)), "imperfections/SurfaceImperfections020/SurfaceImperfections020_2K-JPG_Opacity.jpg")
    d = fmath(nt, "MULTIPLY", remap(nt, specks, 0.82, 0.97, 0.0, 1.0), dust)
    nt.links.new(mix(nt, fmath(nt, "MULTIPLY", d, 0.18), (value, value, value * 1.1), (0.10, 0.095, 0.09)), b.inputs["Base Color"])
    r = fmath(nt, "ADD", rough, remap(nt, marks, 0.05, 0.7, -0.5 * smudge, smudge))
    nt.links.new(fmath(nt, "ADD", r, fmath(nt, "MULTIPLY", d, 0.25), clamp=True), b.inputs["Roughness"])
    b.inputs["Coat Weight"].default_value = 0.0
    s = size / 2
    me = bpy.data.meshes.new("BH_DarkFloor")
    me.from_pydata([(-s, -s, z), (s, -s, z), (s, s, z), (-s, s, z)], [], [(0, 1, 2, 3)])
    me.materials.append(m)
    ob = bpy.data.objects.new("BH_DarkFloor", me)
    stage.objects.link(ob)
    return ob


def wet_stone(ob, value=0.22, sat=0.6, gloss=0.4, coat=0.6):
    """A scanned stone made dark and damp: the colour texture goes deeper, the scan's roughness is pulled down and a
    thin water film lies on top.  Works on a copy of the material."""
    m = ob.material_slots[0].material.copy()
    ob.material_slots[0].material = m
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    sock = b.inputs["Base Color"]
    if sock.is_linked:
        src = sock.links[0].from_socket
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Saturation"].default_value = sat
        hsv.inputs["Value"].default_value = value
        nt.links.new(src, hsv.inputs["Color"])
        nt.links.new(hsv.outputs["Color"], sock)
    sock = b.inputs["Roughness"]
    if sock.is_linked:
        src = sock.links[0].from_socket
        nt.links.new(fmath(nt, "MULTIPLY", src, gloss), sock)
    else:
        sock.default_value = sock.default_value * gloss
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = 0.12
    b.inputs["Coat IOR"].default_value = 1.33
    return m


# ------------------------------------------------------------------------------------------------ environment
def reflections(scene, hdr="hdri/brown_photostudio_02_2k.hdr", strength=0.6, turn_deg=0.0, diffuse=0.0):
    """A studio environment that the glossy surfaces mirror.  It lights nothing unless diffuse > 0.

    The world is not importance-sampled: the sun mask must not hide it, and only reflection rays look for it.
    """
    world = scene.world
    nt = world.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_WORLD")
    for n in list(nt.nodes):
        if n is not out:
            nt.nodes.remove(n)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(turn_deg))
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = image(hdr, data=False)
    nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    bg = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    lp = nt.nodes.new("ShaderNodeLightPath")
    # strength by ray kind: reflections full, diffuse bounces `diffuse`, the camera sees black
    k = fmath(nt, "MULTIPLY", lp.outputs["Is Glossy Ray"], strength)
    k = fmath(nt, "ADD", k, fmath(nt, "MULTIPLY", lp.outputs["Is Diffuse Ray"], strength * diffuse))
    nt.links.new(k, bg.inputs["Strength"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    world.cycles.sampling_method = "NONE"
