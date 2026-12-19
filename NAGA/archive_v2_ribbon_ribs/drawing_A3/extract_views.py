# -*- coding: utf-8 -*-
"""Extract drawing geometry of the NAGA handle (scale frame version 2, ribbon ribs) from naga_v2_handle143.blend,
the v2 model with the dimensions of build_params.py (build it first with build_handle143.py).

Run headless (reads the .blend, never saves it):
    blender -b --factory-startup naga_v2_handle143.blend --python extract_views.py
    (add  -- --no-render  to skip the shaded 3D view)
Writes, next to this script:
    views.json        outline of the turned parts, visible lines of the scale frame in the main view and in the view
                      turned 90 deg, section B-B (plane y = 0) with the lines seen behind the cut, lattice data
    perspective.png   shaded grey with black Freestyle edges on white (handle only)

Model axes: rod along +X, camera-facing side -Y, up +Z.  u = x - X0 (X0 = front end of the ferrule).
Main view : seen from -Y, paper (u, z).
90 deg    : seen from +Z, paper (u, y)  (first-angle projection: placed below the main view).
Section   : cutting plane y = 0, seen from -Y, paper (u, z).

Lines of the frame (mesh_lines.py): every mesh edge sharper than SHARP_ANGLE that has a face towards the viewer,
plus the contours of the smooth facets, kept where a ray towards the viewer is free.  Classes:
    rim      edge of an opening on the outer surface (outer face | wall)        -> medium line
    ridge    edge between land and bevel / bevel and bevel (outer surface)    -> thin line
    contour  silhouette of an outer facet                                      -> medium line
    edge     other near lines: bore edge of an opening, wall corners           -> thin-medium line
    far      anything on the far half, seen through the openings               -> thinnest line
"""
import bpy, json, math, os, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mesh_lines as ML  # noqa: E402
from build_params import HANDLE_PARAMS  # noqa: E402

ROOT = os.path.dirname(HERE)
GEN = os.path.join(ROOT, "naga_rod_generator.py")
OUT_JSON = os.path.join(HERE, "views.json")
OUT_PNG = os.path.join(HERE, "perspective.png")
PRE = "NG_A_"
T0 = time.time()


def log(*a):
    print("[EXTRACT %5.1fs]" % (time.time() - T0), *a)
    sys.stdout.flush()


# generator functions only (main() does not run: no RUN_CONFIG, __name__ != "__main__")
gen = {"__name__": "naga_rod_generator_lib"}
exec(compile(open(GEN, encoding="utf-8").read(), GEN, "exec"), gen)
P = dict(gen["PARAMS"])
P.update(HANDLE_PARAMS)                                               # the same overrides the .blend was built with
seg = gen["rod_layout"](P)
R_outer, R_mid, R_end, rho_barrel = gen["barrel_functions"](P, seg)
R_bore, r_seat, r_lat = gen["bore_function"](P, seg, R_end)
lay = gen["lattice_layout"](P, seg)
X0 = seg["ferrule"][0]
assert P["SCALE_DIRECTION"] > 0 and abs(P["PATTERN_PHASE"]) < 1e-9 and abs(P["LATTICE_SHIFT"]) < 1e-9, \
    "the row labels below assume direction +1, phase 0, shift 0"

LATHE = ["FrontCone_Ferrule", "ConeLip_Gold", "FrontBand_Gold", "InnerTube", "RearBand_Gold", "ButtCap", "CapButton_Gold"]
OUTER = ["FrontCone_Ferrule", "ConeLip_Gold", "FrontBand_Gold", "RearBand_Gold", "ButtCap", "CapButton_Gold"]
FRAME = "ScaleFrame"


def obj(suffix):
    return bpy.data.objects[PRE + suffix]


# ------------------------------------------------------- the saved model must be generator defaults + build_params
fer = ML.world_co(obj("FrontCone_Ferrule"))
assert abs(fer[:, 0].min() - X0) < 1e-3, "ferrule position differs from generator defaults + build_params"
frame = obj(FRAME)
md = ML.mesh_data(frame, X0)
FV = md["V"]
fr = np.hypot(FV[:, 1], FV[:, 2])
xw = FV[:, 0] + X0
UF0, UF1 = float(FV[:, 0].min()), float(FV[:, 0].max())
U_LA0, U_LA1 = seg["lattice"][0] - X0, seg["lattice"][1] - X0
assert abs(UF0 - (seg["frame"][0] - X0)) < 1e-3 and abs(UF1 - (seg["frame"][1] - X0)) < 1e-3, "frame length differs"
assert abs(fr.max() - R_mid) < 1e-3, "frame diameter differs"
inner = np.abs(fr - R_bore(xw)) < 1e-4                                # bore / seat vertices
outer = ~inner
rng = np.random.default_rng(1)
pick = rng.choice(np.nonzero(outer)[0], 4000, replace=False)
th = np.arctan2(FV[pick, 2], -FV[pick, 1]) % (2 * math.pi)
E_, O_, C_, _D = gen["lattice_fields"](P, seg, lay, xw[pick], th)
drop = np.clip(np.minimum(np.minimum(E_, O_), C_), 0.0, P["BEVEL_DEPTH"])      # same roof as build_frame_mesh
err = float(np.abs(R_outer(xw[pick]) - drop - fr[pick]).max())
assert err < 2e-3, "frame surface differs from generator defaults + build_params by %.4f mm" % err
assert md["non_manifold"] == 0
ne, nf = len(frame.data.edges), len(frame.data.polygons)
openings = int(round((2 - (len(FV) - ne + nf)) / 2 - 1))              # genus - 1 (one closed shell)
log("frame: %d verts, %d faces, u %.3f..%.3f, r %.3f..%.3f, surface check %.1e mm, openings %d" % (
    len(FV), nf, UF0, UF1, fr.min(), fr.max(), err, openings))

# polygon class: 0 outer surface, 1 bore, 2 wall (opening walls and the two end faces)
me = frame.data
lt = np.empty(nf, dtype=np.int32)
me.polygons.foreach_get("loop_total", lt)
ls = np.empty(nf, dtype=np.int32)
me.polygons.foreach_get("loop_start", ls)
lv = np.empty(len(me.loops), dtype=np.int32)
me.loops.foreach_get("vertex_index", lv)
n_in = np.add.reduceat(inner[lv].astype(np.int32), ls)
PCLS = np.where(n_in == 0, 0, np.where(n_in == lt, 1, 2))

# ------------------------------------------------------------------ turned parts: profiles and side-view outline
profiles = {}
for name in LATHE:
    pts, closed = ML.lathe_profile(obj(name), X0)
    profiles[name] = {"pts": [[round(u, 5), round(r, 5)] for u, r in pts], "closed": closed}
xs = np.linspace(seg["frame"][0], seg["frame"][1], 181)
frame_profile = [[round(float(x) - X0, 5), round(float(r), 5)] for x, r in zip(xs, R_outer(xs))]
parts = {n: [tuple(p) for p in profiles[n]["pts"]] for n in OUTER}
parts["__frame__"] = [(frame_profile[0][0], 0.0)] + [tuple(p) for p in frame_profile] + [(frame_profile[-1][0], 0.0)]
limb, cross = ML.lathe_envelope(parts, no_limb={"__frame__"})
log("turned parts: %d limb polylines, %d cross lines" % (len(limb), len(cross)))

# ------------------------------------------------------------------ occluders
BVH_FRAME = ML.bvh_of([frame], X0)
BVH_TUBE = ML.bvh_of([obj("InnerTube")], X0)
BVH_FIT = ML.bvh_of([obj(n) for n in OUTER], X0)
md_tube = ML.mesh_data(obj("InnerTube"), X0)
log("BVH trees ready")


MAX_LEN = 0.12                                                      # visibility is judged every 0.12 mm
OPT = {a.split("=", 1)[0][2:]: a.split("=", 1)[1] for a in sys.argv if a.startswith("--") and "=" in a}
CREASE = float(OPT.get("crease", P["SHARP_ANGLE"] - 2.0))            # deg: feature edges
EPS = float(OPT.get("eps", 0.004))                                   # mm: ray origin lifted off the surface
if "out" in OPT:
    OUT_JSON = OPT["out"]


def pieces(L):
    """Split the candidate segments; the per-segment data follow their pieces."""
    P2, S2, par = ML.split(L["P"], L["S"], MAX_LEN)
    return {"P": P2, "S": S2, "F": L["F"][par], "kind": L["kind"][par], "L": L["L"][par]}


def frame_classes(L, v, w):
    """far = on the far half AND lower than the bore on the paper, i.e. seen through the hollow of the tube.
    Lines of the far half above the bore (over the limb) are seen directly and keep their own class."""
    S, F, kind = L["S"], L["F"], L["kind"]
    mid = 0.5 * (L["P"][S[:, 0]] + L["P"][S[:, 1]])
    far = (mid @ np.asarray(v, dtype=float) < -0.05) & (np.abs(mid @ np.asarray(w, dtype=float)) < r_lat - 0.02)
    c0 = PCLS[F[:, 0]]
    c1 = np.where(F[:, 1] >= 0, PCLS[np.maximum(F[:, 1], 0)], -1)
    cls = np.full(len(S), "edge", dtype=object)
    cls[(kind == 0) & (c0 == 0) & (c1 == 0)] = "ridge"
    cls[(kind == 0) & (((c0 == 0) & (c1 == 2)) | ((c0 == 2) & (c1 == 0)))] = "rim"
    cls[(kind == 1) & (c0 == 0)] = "contour"
    cls[far] = "far"
    return cls


VIEWS = {"front": {"v": (0.0, -1.0, 0.0), "w": (0.0, 0.0, 1.0)},      # v towards the viewer, w = paper up
         "top": {"v": (0.0, 0.0, 1.0), "w": (0.0, 1.0, 0.0)}}
views = {}
for vname, vw in VIEWS.items():
    v, w = np.array(vw["v"]), np.array(vw["w"])
    L0 = ML.line_segments(md, v, CREASE, groups=PCLS)
    L = pieces(L0)
    ok = ML.visible(L["P"], L["S"], L["L"], v, [BVH_FRAME, BVH_TUBE, BVH_FIT], eps=EPS)
    cls = frame_classes(L, v, w)
    paper = np.stack([L["P"][:, 0], L["P"] @ w], axis=1)
    out = {}
    for c in ("rim", "ridge", "contour", "edge", "far"):
        out[c] = ML.polylines(paper, L["S"][ok & (cls == c)])
    out["outline"] = ML.outline(paper, L["S"][ok], UF0, UF1)
    Lt = pieces(ML.line_segments(md_tube, v, 30.0))
    okt = ML.visible(Lt["P"], Lt["S"], Lt["L"], v, [BVH_FRAME, BVH_FIT, BVH_TUBE], eps=EPS)
    out["tube"] = ML.polylines(np.stack([Lt["P"][:, 0], Lt["P"] @ w], axis=1), Lt["S"][okt])
    views[vname] = out
    lat = [p for p in out["outline"][0] if U_LA0 + 1.0 < p[0] < U_LA1 - 1.0]
    log("view %-5s outline over the lattice: upper %.3f..%.3f" % (vname, min(p[1] for p in lat), max(p[1] for p in lat)))
    log("view %-5s candidates %d feature + %d contour -> %d pieces, visible %d; polylines %s" % (
        vname, L0["n_feature"], L0["n_contour"], len(L["S"]), int(ok.sum()),
        ", ".join("%s %d" % (k, len(out[k])) for k in ("rim", "ridge", "contour", "edge", "far", "tube"))))

# ------------------------------------------------------------------ section B-B (plane y = 0, seen from -Y)
sec_loops, n_open = ML.section_loops(frame, (0.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0), X0)
log("section: frame loops %d (open %d)" % (len(sec_loops), n_open))
v, w = np.array(VIEWS["front"]["v"]), np.array(VIEWS["front"]["w"])
L = pieces(ML.line_segments(md, v, CREASE, groups=PCLS))
mid = 0.5 * (L["P"][L["S"][:, 0]] + L["P"][L["S"][:, 1]])
behind = (L["P"][L["S"][:, 0], 1] > 0.01) & (L["P"][L["S"][:, 1], 1] > 0.01)   # far half only
lim = np.where(behind, mid[:, 1] - 0.02, 0.0)                                     # the ray stops at the cutting plane
ok = ML.visible(L["P"], L["S"], L["L"], v, [BVH_FRAME, BVH_TUBE, BVH_FIT], eps=EPS, limit=lim) & behind
paper = np.stack([L["P"][:, 0], L["P"] @ w], axis=1)
beyond = ML.polylines(paper, L["S"][ok])
log("section: lines behind the cut %d polylines" % len(beyond))

# ------------------------------------------------------------------ lattice data (same code that built the frame)
xl0, xl1 = seg["lattice"]
tips = [(round(tip - X0, 4), par) for j, tip, par in lay["columns"] if xl0 - 1e-6 <= tip <= xl1 + 1e-6]
row_a = [u for u, par in tips if par == 0]                            # junctions at 0, 72, ... deg (main view centre line)
row_b = [u for u, par in tips if par == 1]                            # junctions at 36, 108, ... deg
dth = math.degrees(lay["dtheta"])
ang_a = [k * dth for k in range(lay["N"])]
ang_b = [dth / 2 + k * dth for k in range(lay["N"])]


def top_view_row(angles):
    """Angle of the row nearest the top (90 deg) and its paper height in the view from +Z (paper v = y = -r cos)."""
    a = min(angles, key=lambda t: abs(t - 90.0))
    return a, -R_mid * math.cos(math.radians(a))


data = {
    "source": os.path.basename(bpy.data.filepath),                   # file name only, no machine path
    "X0": X0,
    "segments_u": {k: [round(v_[0] - X0, 4), round(v_[1] - X0, 4)] for k, v_ in seg.items() if isinstance(v_, tuple) and k != "blank"},
    "total": round(seg["total"] - X0, 4),
    "profiles": profiles,
    "frame_profile": frame_profile,
    "limb": limb,
    "cross": cross,
    "views": views,
    "section": {"frame": sec_loops, "frame_open": n_open, "beyond": beyond},
    "lattice": {"pitch": round(lay["pitch"], 5), "dtheta_deg": round(dth, 4), "around": lay["N"], "columns": lay["ncol"],
                "openings": openings, "row_a": row_a, "row_b": row_b, "angles_a": ang_a, "angles_b": ang_b,
                "top_row_a": top_view_row(ang_a), "top_row_b": top_view_row(ang_b),
                "flank_angle_deg": P["SCALE_FLANK_ANGLE"], "tip_radius": round(lay["rho"], 4),
                "scale_width_arc": round(2 * lay["half_width"], 4),
                "land_width": P["LAND_WIDTH"], "bevel_depth": P["BEVEL_DEPTH"], "bevel_inner": P["BEVEL_WIDTH_INNER"],
                "bevel_outer": P["BEVEL_WIDTH_OUTER"], "bevel_collar": P["BEVEL_WIDTH_COLLAR"]},
    "barrel": {"R_mid": R_mid, "R_end": R_end, "arc_radius": rho_barrel, "r_seat": r_seat, "r_lattice_bore": r_lat},
    "params": {k: (list(map(list, P[k])) if isinstance(P[k], tuple) else P[k]) for k in (
        "OUTER_DIAMETER", "BARREL_END_DIAMETER", "WALL_THICKNESS", "SEAT_DEPTH", "LATTICE_BORE_DIAMETER", "FRAME_LENGTH",
        "COLLAR_WIDTH", "SCALES_AROUND", "SCALE_COLUMNS", "SCALE_FLANK_ANGLE", "LAND_WIDTH", "BEVEL_DEPTH",
        "BEVEL_WIDTH_INNER", "BEVEL_WIDTH_OUTER", "BEVEL_WIDTH_COLLAR", "SHARP_ANGLE", "INNER_TUBE_DIAMETER", "BAND_PROUD", "FRONT_GOLD_WIDTH",
        "REAR_GOLD_WIDTH", "GOLD_BAND_THICKNESS", "CONE_BAND_LENGTH", "CONE_LENGTH", "FERRULE_LENGTH", "FERRULE_DIAMETER",
        "CAP_LENGTH", "CAP_END_RADIUS", "CAP_BUTTON_DIAMETER")},
}
with open(OUT_JSON, "w", encoding="utf-8") as fh:
    json.dump(data, fh)
log("wrote", OUT_JSON, "%.1f kB" % (os.path.getsize(OUT_JSON) / 1024.0))
if "--no-render" in sys.argv:
    raise SystemExit(0)

# ------------------------------------------------------------------ shaded 3D view
info = ML.shaded_view([obj(n) for n in LATHE + [FRAME]], OUT_PNG, (X0, 0.0, 0.0), (seg["total"], 0.0, 0.0),
                      freestyle="--no-freestyle" not in sys.argv)
log("camera dist %.1f roll %.1f deg, axis angle %.1f deg" % (info["distance"], info["roll_deg"], info["axis_angle_deg"]))
log("wrote", OUT_PNG)
