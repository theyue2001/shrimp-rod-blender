"""Cut-out side views of the rod for the design sheet (make_sheet_pdf.py): three pieces, as on the reference sheet.

    blender -b --factory-startup naga_v2_custom.blend --python design_sheet/render_pieces.py --
        --layout patterns/layout_d/layout_d.json --samples 1024 --noise 0.003 [--px-per-mm 60] [--pieces-out design_sheet/pieces]

The scene (print on the blank, its light, the GPU, the sampling) is set up by render_custom.py itself: this script runs
it with no view names, so it renders nothing, and then adds its own cameras.  Every option of render_custom.py works.

The reference (DUALITY, page 1) shows the butt section with the handle and two more pieces under it, each about as
long as the first.  The model is one extended rod with three joints, so only the first piece is the model as it is:

    piece 1   first joint ring .. end of the butt cap button: butt section + handle, exactly the model
    piece 2   the blank in front of the first joint, 97.7 % as long as piece 1: the picture of the first joint at its
              thick end as in the model, a joint ring pair moved to its thin end, the other joints left out
    piece 3   the blank from the tip, 98.1 % as long as piece 1: the picture of the second joint moved to its thick
              end, no rings

Pieces 2 and 3 are drawings in the manner of the reference, not sections of the model: their lengths and the places
of ring and picture are set here (SHORTER, the moves below).  Each piece is an orthographic view straight from the
side (camera at -Y), transparent background, the same number of pixels per mm; the left edge of a picture is exactly
the start of the piece.  pieces.json records the ranges.  The .blend is only read.
"""
import json, math, os, sys

import bpy

_here = os.path.dirname(os.path.abspath(__file__))
_args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def _opt(name, default):
    return _args[_args.index(name) + 1] if name in _args else default


PPM = float(_opt("--px-per-mm", 60))
PIECES_OUT = _opt("--pieces-out", os.path.join(_here, "pieces"))
if not os.path.isabs(PIECES_OUT):
    PIECES_OUT = os.path.join(os.path.dirname(_here), PIECES_OUT)
os.makedirs(PIECES_OUT, exist_ok=True)
SHORTER = (0.0, 0.0227, 0.0193)              # pieces 2 and 3 start this much later than piece 1 (the reference, 160 rod)

_script = os.path.join(os.path.dirname(_here), "render_custom.py")
with open(_script, encoding="utf-8") as _fh:
    exec(compile(_fh.read(), _script, "exec"), globals())      # scene set-up only: no view names were given
if not LAY:
    raise SystemExit("render_pieces.py needs --layout")

rings = []                                   # (front face, [wide ring, thin ring]) of the joints, handle end first
for k in range(3):
    pair = [obj("NG_A_JointRing_%d" % k), obj("NG_A_JointRing_%d_thin" % k)]
    rings.append((min(float(xs(o.name).min()) for o in pair), pair))
x_end = max(float(xs(o.name).max()) for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("NG_A_"))
x_handle = float(xs("NG_A_FrontCone_Ferrule").min())
x_joint = rings[0][0]
length = x_end - x_joint

_bx = np.round(xs("NG_A_Blank"), 4)
_bz = np.abs(np.array([v.co.z for v in obj("NG_A_Blank").data.vertices]))
_ring_x = np.unique(_bx)
_ring_r = np.array([_bz[_bx == x].max() for x in _ring_x])


def blank_radius(x):
    """Radius of the blank at x, from the rings of the mesh."""
    return float(np.interp(x, _ring_x, _ring_r))


# the pictures of the print, by file name: their mapping nodes, to move a picture along the rod
_nodes = bpy.data.materials["NG_BlankPrint"].node_tree.nodes
_layer = {}
for _l in LAY["layers"]:
    _tex = next(n for n in _nodes if n.type == "TEX_IMAGE" and n.image and
                os.path.basename(n.image.filepath) == os.path.basename(_l["image"]))
    _layer[os.path.basename(_l["image"])] = (_tex.inputs["Vector"].links[0].from_node, _l["x0"], _l["x1"])
_echo = sorted((k for k, v in _layer.items() if v[2] <= x_joint + 0.05), key=lambda k: -_layer[k][2])   # handle end first


def place(image, x0):
    """Put a picture of the print at x0 (None: where the layout has it)."""
    mp, at, x1 = _layer[image]
    mp.inputs["Location"].default_value[0] = -(at if x0 is None else x0) / (x1 - at)


def render(n, xa, xb, half, note):
    w = int(round((xb - xa) * PPM))
    h = int(math.ceil(half * PPM)) * 2
    xc = xa + 0.5 * w / PPM
    scene.camera = add_cam("NG_Cam_Piece%d" % n, (xc, -500.0, 0.0), (xc, 0.0, 0.0), ortho=max(w, h) / PPM)
    scene.render.resolution_x, scene.render.resolution_y = w, h
    name = "piece_%d.png" % n
    scene.render.filepath = os.path.join(PIECES_OUT, name)
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    log("piece %d  x %.2f .. %.2f  %dx%d -> %s (%.1fs)" % (n, xa, xb, w, h, name, time.time() - t0))
    return {"image": name, "x0": round(xa, 3), "x1": round(xa + w / PPM, 3), "cut_x1": round(xb, 3),
            "half_height": round(0.5 * h / PPM, 4), "px": [w, h], "what": note}


scene.render.film_transparent = True
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.resolution_percentage = 100
floor.hide_render = True
for c in rodB:
    c.hide_render = True
if KICK:
    KICK.light_linking.receiver_collection = None
record = {"unit": "mm, tip of the blank at x = 0", "px_per_mm": PPM, "handle_x0": round(x_handle, 3),
          "rod_end": round(x_end, 3), "pieces": []}

# piece 1: the model
r_max = max(o.dimensions.z for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("NG_A_")) / 2.0
record["pieces"].append(render(1, x_joint, x_end, r_max + 0.8, "butt section and handle, as modelled"))

# piece 2: in front of the first joint; a ring pair on its thin end, the pictures of the other joints away
for _, pair in rings:
    for o in pair:
        o.hide_render = True
xa = x_joint - length * (1.0 - SHORTER[1])
front, pair = rings[1]
k = blank_radius(xa + 1.2) / blank_radius(front + 1.2)        # the pair shrunk to the blank where it now sits
r_ring = pair[0].dimensions.z / 2.0
for o in pair:
    o.hide_render = False
    o.location.x = xa - front
    o.scale = (1.0, k, k)
for image in _echo[1:]:
    place(image, -1.0e5)
half = max(blank_radius(x_joint), k * r_ring) + 0.8
record["pieces"].append(render(2, xa, x_joint, half,
                               "drawing: blank x %.2f .. %.2f, picture %s as modelled, ring pair of the second joint "
                               "moved to the thin end and scaled %.3f" % (xa, x_joint, _echo[0], k)))
for o in pair:
    o.hide_render = True
    o.location.x = 0.0
    o.scale = (1.0, 1.0, 1.0)

# piece 3: from the tip; the picture of the second joint on its thick end
xb = length * (1.0 - SHORTER[2])
image = _echo[1]
x0 = xb - (_layer[image][2] - _layer[image][1])
place(image, x0)
record["pieces"].append(render(3, 0.0, xb, half,
                               "drawing: blank x 0 .. %.2f, picture %s moved to x %.2f .. %.2f, no rings"
                               % (xb, image, x0, xb)))
for image in _echo:
    place(image, None)
with open(os.path.join(PIECES_OUT, "pieces.json"), "w", encoding="utf-8", newline="\n") as fh:
    json.dump(record, fh, indent=1)
log("wrote pieces.json")
