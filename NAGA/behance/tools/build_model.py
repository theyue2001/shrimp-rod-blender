"""Model for the Behance renders: the v3 rod with the print of proposal D on its blank.

    blender -b --factory-startup --disable-autoexec ../naga_shrimp_rod.blend --python tools/build_model.py -- \
        --print ../archive_v2_ribbon_ribs/drawing_A3/naga_v2_custom_pD.blend \
        --layout ../archive_v2_ribbon_ribs/drawing_A3/patterns/layout_d/layout_d.json \
        --save model/naga180_v3_print.blend

    --without logo_gold.png,name.png      leaves these pictures of the print off the blank (the braid, the lines
                                          and the band stay); save that model as model/naga180_v3_plain.blend

Decided by the user on 2026-12-24 for the presentation: the handle of ../renders/naga_hero.png (frame v3, the
original proportions, handle 129.55 mm) and the blank print with NAGA 180 and the TITAN logo.  Later that day
the user asked for the logo and the name to be taken off the blank in frame 08, which is what --without is for.

The print was drawn for the blank of the custom-size model, dia 5 at the butt; this rod's blank is dia 7.8.
What this script does with that:
    - the print material comes from the printed file as it is (pictures packed), so colours and zone lengths
      along the rod are those of the approved sheet;
    - the braid, the lines and the band cover the whole width of the blank as before, so on the thicker blank
      they are 1.56 times higher than drawn (lengths unchanged);
    - logo and name keep their drawn size in mm (logo 17.5 long, name letters 2.6 high) and their shape:
      their height range across the blank is rescaled by old radius / new radius.
Only the renders use this.  The print sheets and the two source files are read, never written.
"""
import json
import os
import sys

import bpy
import numpy as np

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = {a[2:]: args[i + 1] for i, a in enumerate(args) if a in ("--print", "--layout", "--save", "--without")}
for key in ("print", "layout", "save"):
    if key not in opt:
        raise SystemExit("build_model.py: --%s is needed" % key)
SRC = os.path.abspath(bpy.data.filepath)
OUT = os.path.abspath(opt["save"])
if os.path.normcase(OUT) in (os.path.normcase(SRC), os.path.normcase(os.path.abspath(opt["print"]))):
    raise SystemExit("build_model.py: will not overwrite a source file")


def log(*a):
    print("[MODEL]", *a, flush=True)


def old_radius(x):
    """Blank of the custom-size model, as in patterns/make_proposals.py."""
    return 0.7 + 0.003 * x


with bpy.data.libraries.load(os.path.abspath(opt["print"]), link=False) as (src, dst):
    if "NG_BlankPrint" not in src.materials:
        raise SystemExit("build_model.py: no NG_BlankPrint in " + opt["print"])
    dst.materials = ["NG_BlankPrint"]
mat = dst.materials[0]
lay = json.load(open(opt["layout"], encoding="utf-8"))

blanks = [o for o in bpy.data.objects if o.type == "MESH" and o.name.endswith("_Blank")]
me0 = blanks[0].data
co = np.empty(len(me0.vertices) * 3)
me0.vertices.foreach_get("co", co)
co = co.reshape(-1, 3)
rr = np.hypot(co[:, 1], co[:, 2])
order = np.argsort(co[:, 0])
xs, rs = co[order, 0], rr[order]
keep = rs > 0.5 * rs.max() * (xs / xs.max()).clip(0.05, 1.0)      # drops the centre points of the end faces


def new_radius(x):
    return float(np.interp(x, xs[keep], rs[keep]))


log("blank radius at x = 100 / 300 / 590: %.3f / %.3f / %.3f" % (new_radius(100), new_radius(300), new_radius(590)))

# logo and name: the Mapping node in front of each picture carries its place (see render_custom.py, apply_layout)
zones = {z["image"]: z for z in lay["butt_zones"] if "image" in z}
for layer in lay["layers"]:
    if layer["side"] != "front":
        continue
    z = zones[layer["image"]]
    xc = 0.5 * (z["x0"] + z["x1"])
    k = old_radius(xc) / new_radius(xc)
    v0, v1 = layer["v0"] * k, layer["v1"] * k
    node = next(n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE" and n.image and n.image.name.startswith(layer["image"]))
    mp = node.inputs["Vector"].links[0].from_node
    du = layer["x1"] - layer["x0"]
    dv = 0.5 * (v1 - v0)
    mp.inputs["Scale"].default_value = (1.0 / du, 1.0 / dv, 1.0)
    mp.inputs["Location"].default_value = (-layer["x0"] / du, -(0.5 + 0.5 * v0) / dv, 0.0)
    log("%-14s x %.2f .. %.2f, height %.2f mm on dia %.2f (v %.3f .. %.3f, was %.3f .. %.3f)"
        % (layer["image"], layer["x0"], layer["x1"], (v1 - v0) * new_radius(xc), 2 * new_radius(xc), v0, v1, layer["v0"], layer["v1"]))

for name in filter(None, opt.get("without", "").split(",")):      # the picture stays in the file, its mix factor goes to 0
    node = next((n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE" and n.image and n.image.name.startswith(name)), None)
    if node is None:
        raise SystemExit("build_model.py: --without %s: the print has no such picture" % name)
    mix = node.outputs["Color"].links[0].to_node
    for sock in mix.inputs:
        if sock.name == "Factor" and sock.is_linked:
            for link in list(sock.links):
                mat.node_tree.links.remove(link)
            sock.default_value = 0.0
    log("left off the blank:", name)

for ob in blanks:
    me = ob.data
    n = len(me.vertices)
    c = np.empty(n * 3)
    me.vertices.foreach_get("co", c)
    c = c.reshape(-1, 3)
    r = np.hypot(c[:, 1], c[:, 2])
    v = 0.5 + 0.5 * np.divide(c[:, 2], r, out=np.zeros(n), where=r > 1e-9)
    li = np.empty(len(me.loops), dtype=np.int32)
    me.loops.foreach_get("vertex_index", li)
    layer = me.uv_layers.get("NG_Print") or me.uv_layers.new(name="NG_Print")     # u = x in mm, v = 0.5 + 0.5 z / radius
    layer.data.foreach_set("uv", np.c_[c[li, 0], v[li]].astype(np.float32).ravel())
    me.uv_layers.active = layer
    me.materials[0] = mat
log("print on", [o.name for o in blanks])

for ob in bpy.data.objects:                       # the model's own NAGA mark lies inside the print
    if ob.name.endswith(("_LogoText", "_LogoEmblem")):
        ob.hide_render = True
        ob.hide_viewport = True

for img in bpy.data.images:
    if img.source == "FILE" and img.filepath and not img.packed_file:
        img.pack()
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=True, relative_remap=True)
log("saved", os.path.basename(OUT), "%.1f MB" % (os.path.getsize(OUT) / 1e6))
