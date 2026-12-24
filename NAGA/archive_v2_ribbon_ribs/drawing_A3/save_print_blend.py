# -*- coding: utf-8 -*-
"""Save a copy of naga_v2_custom.blend with a blank print on it (requested 2026-12-24: 「貼進去另存一個」).

render_custom.py puts the print on the blank at render time and never saves.  This script runs after it, in the same
Blender, and saves what render_custom.py has set up as a new file, so the print can be seen just by opening it:

    blender -b --factory-startup naga_v2_custom.blend --python render_custom.py --python save_print_blend.py -- \
        --layout patterns/layout_d/layout_d.json --scale 4 --samples 1024 --noise 0.003 [--camera rod|hero] [--save naga_v2_custom_pD.blend]

No view names are given, so render_custom.py renders nothing.  The new file has:
  - the print material on both blanks (rod A and the hidden rod B), its pictures packed into the file;
  - the light setup of the print (panels and light linking) and the extra cameras (rod, logo, joint1..3, ...);
  - the studio cameras already scaled to the 171.35 mm handle; the rod camera active (handle and the printed butt
    section, the view of renders/naga_v2_custom_pD_rod.png; --camera hero for the handle close-up), with the render
    size, samples and noise level of the delivered renders;
  - the model's own NAGA mark hidden (the print has its own logo and name), viewports in material preview.
naga_v2_custom.blend itself is not saved.  Do not run render_custom.py on the new file: it would scale the cameras
and add the print a second time.
"""
import os
import re
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(bpy.data.filepath))
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = {a[2:]: args[i + 1] for i, a in enumerate(args) if a in ("--save", "--layout", "--scale", "--samples", "--noise", "--camera")}
if "layout" not in opt:
    raise SystemExit("save_print_blend.py: --layout is needed (render_custom.py must have put the print on)")
_m = re.search(r"layout_(\w+)\.json$", os.path.basename(opt["layout"]))   # same tag as render_custom.py
tag = "p" + (_m.group(1).upper() if _m else "L")
OUT = opt.get("save", "naga_v2_custom_%s.blend" % tag)
OUT = OUT if os.path.isabs(OUT) else os.path.join(HERE, OUT)
if os.path.normcase(os.path.abspath(OUT)) == os.path.normcase(os.path.abspath(bpy.data.filepath)):
    raise SystemExit("save_print_blend.py: will not overwrite the source file " + OUT)
scene = bpy.context.scene


def log(*a):
    print("[SAVE]", *a, flush=True)


# the print must be there: both blanks carry NG_BlankPrint and the NG_Print UV map
blanks = [o for o in bpy.data.objects if o.type == "MESH" and o.name.endswith("_Blank")]
for ob in blanks:
    if ob.data.materials[0].name != "NG_BlankPrint" or "NG_Print" not in ob.data.uv_layers:
        raise SystemExit("save_print_blend.py: %s has no print; run render_custom.py --layout first" % ob.name)
    ob.data.uv_layers.active = ob.data.uv_layers["NG_Print"]
log("print on", [o.name for o in blanks])

# the model's NAGA mark lies inside the print: render_custom.py hides it for the render, hide it in the viewport too
for ob in bpy.data.objects:
    if ob.name.endswith(("_LogoText", "_LogoEmblem")):
        ob.hide_render = True
        ob.hide_viewport = True

# pictures into the file, so it opens anywhere
packed = []
for img in bpy.data.images:
    if img.source == "FILE" and img.filepath and not img.packed_file:
        img.pack()
        packed.append(img.name)
log("packed %d pictures:" % len(packed), packed)

# the state of one delivered render (--camera rod or hero, both 2400 x 640 at scale 1): rod B hidden, table on,
# final quality.  In the rod view the warm kicker does not light the table (render_custom.py does the same).
CAMERAS = {"rod": "NG_Cam_Rod", "hero": "NG_Cam_Hero"}
view = opt.get("camera", "rod")
for c in bpy.data.collections:
    if c.name.startswith("NG_Rod_B"):
        c.hide_render = True
    elif c.name.startswith("NG_Rod_A"):
        c.hide_render = False
bpy.data.objects["NG_Floor"].hide_render = False
kick = bpy.data.objects.get("NG_Kick_Warm")
if kick:
    kick.light_linking.receiver_collection = bpy.data.collections["NG_NoKick"] if view == "rod" else None
scene.camera = bpy.data.objects[CAMERAS[view]]
k = float(opt.get("scale", 1.0))
scene.render.resolution_x, scene.render.resolution_y = int(2400 * k), int(640 * k)
scene.render.resolution_percentage = 100
scene.cycles.samples = int(opt.get("samples", scene.cycles.samples))
if "noise" in opt:
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = float(opt["noise"])
scene.render.filepath = "//renders/naga_v2_custom_%s_" % tag
log("camera %s, %dx%d, %d samples, noise %.4f" % (scene.camera.name, scene.render.resolution_x,
                                                  scene.render.resolution_y, scene.cycles.samples,
                                                  scene.cycles.adaptive_threshold))

# viewports show materials, so the print is visible on opening (solid shading would show plain grey)
n_view = 0
for scr in bpy.data.screens:
    for area in scr.areas:
        for sp in area.spaces:
            if sp.type == "VIEW_3D":
                sp.shading.type = "MATERIAL"
                n_view += 1
log("3D viewports set to material preview:", n_view)

bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=True, relative_remap=True)
log("saved", OUT, "%.1f MB" % (os.path.getsize(OUT) / 1e6))
