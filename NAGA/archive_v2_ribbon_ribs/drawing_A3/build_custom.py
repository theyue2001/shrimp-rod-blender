# -*- coding: utf-8 -*-
"""Build the revised v2 handle (cone 40 mm, ferrule dia 6, frame dia 16 / 19 / 16, inner tube to the front end).

Run headless (never inside an open session: the generator deletes every NG_* object first):
    blender -b --factory-startup --python build_custom.py
Writes, next to this script:
    naga_v2_custom.blend       both colourways, same scene set-up as ../naga_shrimp_rod.blend
    validation_custom.json     parameters and the geometry report of the generator

The dimensions and the decisions behind them are in build_params.py.  After the generator has run, the inner
tube is extended to the front end of the handle (tube_through_front below).  The archived generator
../naga_rod_generator.py and ../naga_shrimp_rod.blend are only read, never written.
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
GEN = os.path.join(ROOT, "naga_rod_generator.py")
sys.path.insert(0, HERE)
from build_params import HANDLE_PARAMS, TUBE_THROUGH_FRONT  # noqa: E402

params = dict(HANDLE_PARAMS)
# logo font: the generator default is the Windows path.  Same face on macOS; otherwise Blender's built-in font.
MAC_FONT = "/System/Library/Fonts/Supplemental/Times New Roman Italic.ttf"
if not os.path.exists(r"C:\Windows\Fonts\timesi.ttf") and os.path.exists(MAC_FONT):
    params["LOGO_FONT"] = MAC_FONT

SAVE = os.path.join(HERE, "naga_v2_custom.blend")
RUN_CONFIG = {
    "clear_scene": True,
    "params": params,
    "report": os.path.join(HERE, "validation_custom.json"),      # no "save": the file is saved below, after the edit
}

exec(compile(open(GEN, encoding="utf-8").read(), GEN, "exec"))


def tube_through_front(P):
    """User decision 2026-12-19 (marked on section B-B): the inner tube runs on to the front end of the handle.
    The generator stops it 1 mm inside the frame and makes ferrule + cone solid, so both meshes are rebuilt
    here: the tube from the front face of the ferrule, and ferrule + cone with a through bore of the tube
    diameter.  Same profile and corner radii as build_rod() otherwise."""
    seg = rod_layout(P)
    _R_outer, _R_mid, R_end, _rho = barrel_functions(P, seg)
    xfe0 = seg["ferrule"][0]
    xc0, xc1 = seg["cone"]
    xcb1 = seg["cone_band"][1]
    xg1 = seg["front_gold"][1]
    xf1 = seg["frame"][1]
    r_f = P["FERRULE_DIAMETER"] / 2.0
    r_t = P["INNER_TUBE_DIAMETER"] / 2.0
    R_b = R_end + P["BAND_PROUD"]
    r_core = R_b - P["GOLD_BAND_THICKNESS"] - 0.04
    r_sp = R_end - P["WALL_THICKNESS"] - 0.05
    assert r_f - r_t >= 0.8, "ferrule wall round the tube would be %.2f mm" % (r_f - r_t)
    pts = [(xfe0, r_t), (xfe0, r_f), (xc0, r_f), (xc1, R_b), (xcb1, R_b), (xcb1, r_core), (xg1, r_core),
           (xg1, r_sp), (xg1 + 2.0, r_sp), (xg1 + 2.0, r_t)]
    rad = [0.0, 0.35, 1.2, 0.7, 0.15, 0.0, 0.0, 0.0, 0.0, 0.0]
    SH = int(P["SEGMENTS_HANDLE"])
    for tag in ("A", "B"):
        pre = "%s_%s_" % (GEN_TAG, tag)
        if pre + "InnerTube" not in bpy.data.objects:
            continue
        for name, bm in ((pre + "FrontCone_Ferrule", lathe_bmesh(round_corners(pts, rad, 6), SH, closed=True)),
                         (pre + "InnerTube", lathe_bmesh([(xfe0, 0.0), (xfe0, r_t), (xf1 - 1.0, r_t), (xf1 - 1.0, 0.0)], 64))):
            finish_bmesh(bm)
            me = bpy.data.objects[name].data
            bm.to_mesh(me)
            bm.free()
            me.update()
            log("rebuilt", name, "verts", len(me.vertices))


_P = dict(PARAMS)
_P.update(params)
if TUBE_THROUGH_FRONT:
    tube_through_front(_P)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=SAVE, copy=False)
log("saved", os.path.basename(SAVE))
