"""LADON - the second Behance set: the handle floating in front of one graded backdrop, most frames upright.

The first set (render_behance.py) followed the KHIONE project frame by frame; the author found it too close to that
project ("too much like the wine bottle") and asked for a layout after Behance projects with many views or a
curator's badge.  What those have in common (Nike Jewelry CGI, Hublot Time Lock, M-Stick, Picasso Pen,
Peter Tarka's product renders): upright frames, one backdrop colour for the whole project, the product in the air
or cut by the frame, many close views of the form, hardly any lettering on the pictures.  The blank's print is no
longer a subject ("the point is the 3D form behind it"); render on the model without logo and name:

    blender -b --factory-startup --disable-autoexec model/naga180_v3_plain.blend \
        --python render_set2.py -- --shot hero --out renders2/01_hero.png

Options are those of render_behance.py (--preview, --samples, --region, --cam ...).  Without --res a shot renders
at its own size (SIZES below); --preview takes 30 % of it.

The light on the rod is unchanged: the three lamps of the approved picture (render_behance.mood), on the rod
only.  New is what the camera sees behind it: backdrop(), a pool of dark colour.  It lights nothing.
"""
import math
import os
import sys

from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import realism  # noqa: E402
import render_behance as bh  # noqa: E402
from render_behance import (BAND_X0, BAND_X1, BUTT_X, COOL, FRAME_X0, FRAME_X1, HANDLE_MID, HANDLE_X0, R_FRAME,  # noqa: E402
                            STAGE, WARM, Rod, aim_strip, area, button_box, camera, log, mood, only_for, opt, parts_of,
                            scene, smooth, vec_opt)

HANDLE_C = 0.5 * (HANDLE_X0 + BUTT_X)          # middle of the handle, cone to button
PORTRAIT, WIDE, SQUARE, COVER = (2800, 3500), (2800, 1575), (2800, 2800), (3201, 2504)   # cover: 1.5 x 2134x1669
SIZES = {"hero": PORTRAIT, "duo": PORTRAIT, "pattern": WIDE, "scales": PORTRAIT, "cage": PORTRAIT,
         "exploded": PORTRAIT, "band": PORTRAIT, "butt": WIDE, "axis": SQUARE, "final": WIDE, "cover": COVER,
         "ridge": PORTRAIT, "button": SQUARE}

# backdrop colours (scene-linear): a deep green-grey that the emerald and the gold both stand off from
POOL = (0.026, 0.075, 0.055)
EDGE = (0.0012, 0.0045, 0.0033)


def colour_opt(name, default):
    v = opt(name)
    return tuple(float(s) for s in v.split(",")) if v else default


def backdrop(centre=(0.5, 0.5), radius=0.8, pool=None, edge=None, power=1.5, gloss=0.0):
    """What the camera sees behind the rod: a pool of colour around `centre` (0..1 across and up the picture) that
    falls off to `edge` at `radius` picture heights.  Camera rays only: reflections and the light stay black,
    unless gloss > 0: then mirror-like surfaces see the pool colour at that strength, evenly from all sides
    (the black table of the last frame, which otherwise has nothing of the backdrop in it)."""
    pool, edge = colour_opt("pool", pool or POOL), colour_opt("edge", edge or EDGE)
    k = opt("bg", 1.0, float)
    radius = opt("bgr", radius, float)
    r = scene.render
    aspect = r.resolution_x / r.resolution_y
    nt = scene.world.node_tree
    for n in [n for n in nt.nodes if n.type != "OUTPUT_WORLD"]:
        nt.nodes.remove(n)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Window"], sep.inputs[0])
    dx = realism.fmath(nt, "MULTIPLY", realism.fmath(nt, "SUBTRACT", sep.outputs["X"], centre[0]), aspect)
    dy = realism.fmath(nt, "SUBTRACT", sep.outputs["Y"], centre[1])
    d = realism.fmath(nt, "SQRT", realism.fmath(nt, "ADD", realism.fmath(nt, "MULTIPLY", dx, dx),
                                                 realism.fmath(nt, "MULTIPLY", dy, dy)))
    fall = realism.fmath(nt, "POWER", realism.remap(nt, d, 0.0, radius, 1.0, 0.0, smooth=True), power)
    col = realism.mix(nt, fall, tuple(c * k for c in edge), tuple(c * k for c in pool))
    bg = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(col, bg.inputs["Color"])
    lp = nt.nodes.new("ShaderNodeLightPath")
    amb = nt.nodes.new("ShaderNodeBackground")
    amb.inputs["Color"].default_value = (*(c * k for c in pool), 1.0)
    nt.links.new(realism.fmath(nt, "MULTIPLY", lp.outputs["Is Glossy Ray"], opt("gloss", gloss, float)), amb.inputs["Strength"])
    both = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], both.inputs[0])
    nt.links.new(amb.outputs[0], both.inputs[1])
    nt.links.new(bg.outputs[0], both.inputs[2])
    out = next(n for n in nt.nodes if n.type == "OUTPUT_WORLD")     # looked up after the removals
    nt.links.new(both.outputs[0], out.inputs[0])
    scene.world.cycles.sampling_method = "NONE"


def lit(me, target, axis, view=(0, 1, 0), **kw):
    """The approved lamps on these parts; the lamps themselves stay out of the picture."""
    lamps = mood(me, target, axis, view, **kw)
    for lamp in lamps:
        lamp.visible_camera = False
    return lamps


def upright(tilt_deg):
    """Rod direction (tip to butt) for a rod that hangs butt down, leaning `tilt_deg` to the right, and the
    Y rotation that puts a rod there."""
    t = math.radians(tilt_deg)
    return Vector((math.sin(t), 0.0, -math.cos(t))), 90.0 - tilt_deg


# ------------------------------------------------------------------------------------------------ light moves
# The stills are lit by fixed lamps.  In a clip (--frames) the lamps move as well.  swing() and orbit() are 0 at
# t = 0.5 and off in a still, so the stills keep their light; a bar() exists in clips only.  All moves close the loop.
ANIM = "--frames" in bh.argv


def swing(t, deg):
    """Out to one side, back through the still and out to the other side: once per loop."""
    return deg * math.sin(2.0 * math.pi * (t - 0.5)) if ANIM else 0.0


def orbit(t):
    """Once round per loop."""
    return 360.0 * (t - 0.5) if ANIM else 0.0


def turned(v, axis, deg):
    """v turned about axis."""
    return Matrix.Rotation(math.radians(deg), 3, Vector(axis).normalized()) @ Vector(v)


def gate(t, edge=0.14, base=0.0):
    """1 through the middle of a loop, `base` at both ends: a lamp that comes and goes, so the loop closes."""
    return base + (1.0 - base) * smooth(t / edge) * smooth((1.0 - t) / edge)


def bar(me, centre, axis, view, deg, dist, length, width, power, color=(0.92, 0.96, 1.0), spread=None, along=0.0,
        across=False):
    """A narrow strip of light `dist` from the rod, `deg` round the axis from the camera side (0 = between camera
    and rod), `along` mm down the axis from `centre`.  Its long side lies along the axis: its mirror image is a
    thin line on every ridge, and turning it round the axis runs those lines over the form.  across=True lays the
    long side across the axis instead: with a small spread it lights one band of the rod, and moving it along
    the axis runs that band down the handle."""
    a = Vector(axis).normalized()
    d = Vector(view).normalized()
    d = (d - a * d.dot(a)).normalized()
    c = Vector(centre) + a * along
    out = turned(-d, a, deg)
    lamp = area("Bar", c + out * dist, c, length, width, power, color, spread=spread)
    aim_strip(lamp, c, a.cross(out) if across else a)
    only_for(lamp, me)
    lamp.visible_camera = False
    return lamp


# ------------------------------------------------------------------------------------------------ shots
def shot_hero(t):
    """01 - the handle alone, butt down, leaning a little, the blank running out of the top of the picture.
    Clip: the rod turns about its axis by one scale pitch (72 deg, which loops); the lamps are low, the orange
    stays, and a band of light runs down the scales from the front gold band to the rear one."""
    rod = Rod("A")
    ax, beta = upright(opt("tilt", 12.0, float))
    c = Vector((opt("x0", 3.0, float), 0.0, opt("z0", -6.0, float)))
    rod.pose(tuple(c), rot=(0, beta, 0), pivot=HANDLE_C, spin=opt("spin", -18.0, float) + 72.0 * (t - 0.5))
    me = parts_of(rod)
    low = opt("low", 0.3, float) if ANIM else 1.0
    lit(me, c, ax, scale=opt("lk", 2.4, float), warm=opt("warm", 1.0, float), rim=opt("rim", 0.85, float) * low,
        front=opt("front", 1.0, float) * low)
    if ANIM:
        run = opt("run", 80.0, float)                        # scales and gold bands are 100 long; the band starts and ends off them
        # The band lights the scale frame, the tube inside it and the gold next to them.  Not the blank, and not the
        # gloss black cone and cap: under the band they turn flat grey and look like another material (seen in
        # the first full render, 2026-12-25; --bardark 0.12 was still grey), so they keep their own reflections.
        skip = ("Blank", "JointRing", "FerruleRing")
        black = ("ButtCap", "FrontCone")
        for names, k in ((None, 1.0), (black, opt("bardark", 0.0, float))):
            objs = [o for key, o in rod.parts.items()
                    if not key.startswith(skip) and key.startswith(black) == (names is black)]
            if k > 0:
                bar(objs, c, ax, (0, 1, 0), opt("bardeg", -40.0, float), opt("bard", 130.0, float), 120,
                    opt("barw", 8.0, float), opt("bar", 0.35, float) * k * gate(t, 0.1),
                    spread=math.radians(opt("spread", 12.0, float)), along=run * (2.0 * t - 1.0), across=True)
    backdrop(centre=(0.5, 0.46), radius=0.7)
    camera((0, -opt("dist", 400.0 if ANIM else 500.0, float), 0), (0, 0, 0), lens=100, fstop=opt("fstop", 11.0, float),
           focus=(c.x, -R_FRAME, c.z))                             # the clip goes closer: the handle fills the height


def shot_duo(t):
    """02 - the two colourways on one diagonal, head to tail: the emerald frame comes in from the upper left, the
    gold frame leaves at the lower right, the two lattices side by side in the middle.  Each has its own lamps."""
    a, b = Rod("A"), Rod("B")
    ang = math.radians(opt("ang", 34.0, float))              # diagonal, from the vertical
    ax = Vector((math.sin(ang), 0.0, -math.cos(ang)))        # down to the right
    perp = Vector((math.cos(ang), 0.0, math.sin(ang)))       # up to the right
    gap, lap = opt("gap", 14.5, float), opt("lap", 30.0, float)
    k = opt("lk", 2.4, float)
    for rod, s in ((a, 1.0), (b, -1.0)):
        c = perp * (gap * s) - ax * (lap * s)                # A up right and back along the diagonal
        rod.pose(tuple(c), rot=(0, 90.0 - math.degrees(ang) + (0.0 if s > 0 else 180.0), 0), pivot=HANDLE_C,
                 spin=opt("spin", -18.0, float))
        lit(parts_of(rod), c, ax * s, scale=k, warm=opt("warm", 1.0, float), rim=opt("rim", 0.85, float),
            front=opt("front", 1.0, float), warm_color=WARM if rod is a else (1.0, 0.62, 0.30))
    backdrop(centre=(0.5, 0.5), radius=0.9)
    camera((0, -opt("dist", 520.0, float), 0), (0, 0, 0), lens=100, fstop=opt("fstop", 11.0, float), focus=(0, -R_FRAME, 0))


def shot_pattern(t):
    """03 - the approved macro of the lattice (render_behance.shot_pattern: same rod, lamps and lens)."""
    bh.shot_pattern(t)
    for o in STAGE.objects:
        if o.type == "LIGHT":
            o.visible_camera = False
    backdrop(centre=(0.62, 0.42), radius=0.9)


def shot_scales(t):
    """04 - the approved macro once more, closer and turned upright: the rod runs up the picture, another row of
    scales faces the camera (spin).  Rod, lamps and camera position are those of the approved picture; the camera
    is rolled and the lens longer.
    Clip: the rod turns about its axis by one scale pitch (72 deg, five scales around), which loops, and the
    two cool lamps swing round the rod to one side and back: the bright line wanders over the arches.  The orange
    stays where it is (swung to the front it turns the emerald olive) and only breathes a little."""
    rod = Rod("A")
    rod.pose((0, 0, 60), rot=(0, -22, 0), spin=opt("spin", 18.0, float) + 72.0 * (t - 0.5))
    axis = rod.world(HANDLE_MID + 1) - rod.world(HANDLE_MID)
    me = parts_of(rod)
    if ANIM:
        lit(me, (5, 0, 60), axis, warm=1.0 + swing(t, opt("breath", 0.3, float)), rim=0.0, front=0.0)
        lit(me, (5, 0, 60), axis, turned((0, 1, 0), axis, swing(t, opt("swing", 28.0, float))), warm=0.0)
    else:
        lit(me, (5, 0, 60), axis)
    backdrop(centre=(0.4, 0.5), radius=0.9)
    k = opt("zoom", 2.6, float)
    camera((-14, -212, 74), vec_opt("tgt", (2.4, 0, 58.3)), lens=100 * k, fstop=opt("fstop", 7.1 * k, float), focus=(0, -8, 60),
           roll=math.radians(opt("roll", -40.0, float)))


def shot_ridge(t):
    """Clip - the ridges of one scale, twice as close as 04; the rod stands still.  The lamps are low, and a
    narrow bar of light goes round the rod from one side to the other: a thin bright line runs along every ridge.
    As a still (no bar) it is 04 closer and darker."""
    rod = Rod("A")
    rod.pose((0, 0, 60), rot=(0, -22, 0), spin=opt("spin", 18.0, float))
    me = parts_of(rod)
    axis = rod.world(HANDLE_MID + 1) - rod.world(HANDLE_MID)
    low = opt("low", 0.35, float)
    lit(me, (5, 0, 60), axis, warm=opt("warm", 0.8, float), rim=low, front=low)
    if ANIM:
        a0, a1 = opt("a0", -80.0, float), opt("a1", 80.0, float)
        bar(me, (5, 0, 60), axis, (0, 1, 0), a0 + (a1 - a0) * t, opt("bard", 240.0, float), 320, opt("barw", 16.0, float),
            opt("bar", 1.3, float) * gate(t))
    backdrop(centre=(0.4, 0.5), radius=0.9)
    k = opt("zoom", 5.2, float)
    camera((-14, -212, 74), vec_opt("tgt", (2.4, 0, 58.3)), lens=100 * k, fstop=opt("fstop", 7.1 * k, float), focus=(0, -8, 60),
           roll=math.radians(opt("roll", -40.0, float)))


def _frame_only(rod, keep=("ScaleFrame",)):
    for key, ob in rod.parts.items():
        if not key.startswith(keep):
            ob.hide_render = True


def shot_cage(t):
    """05 - the scale frame by itself: one piece, hollow, the light going through it."""
    rod = Rod("A")
    _frame_only(rod, ("ScaleFrame",) if not opt("tube", 0, int) else ("ScaleFrame", "InnerTube"))
    yaw, pitch = opt("yaw", 38.0, float), opt("pitch", 62.0, float)
    rod.pose((0, 0, 0), rot=(0, pitch, yaw), pivot=HANDLE_MID, spin=opt("spin", -18.0, float))
    c = Vector((0, 0, 0))
    ax = (rod.world(HANDLE_MID + 1) - rod.world(HANDLE_MID)).normalized()
    lit(parts_of(rod), c, ax, scale=opt("lk", 1.7, float), warm=opt("warm", 1.2, float), rim=opt("rim", 1.0, float),
        front=opt("front", 1.3, float))
    backdrop(centre=(0.5, 0.48), radius=0.85)
    camera((0, -opt("dist", 300.0, float), 0), (0, 0, 0), lens=100, fstop=opt("fstop", 9.0, float),
           focus=tuple(rod.world(HANDLE_MID + 20, 0, 0)))


EXPLODE = (("FrontCone", -28.0), ("ConeLip", -28.0), ("FrontBand", -13.0), ("InnerTube", 26.0), ("RearBand", 40.0),
           ("ButtCap", 54.0), ("CapButton", 66.0))


def shot_exploded(t):
    """06 - the handle taken apart along its axis, upright like the hero; the tube half way out of the frame.
    Animation: together at t = 0, the parts slide out to the still (t = 0.5, held a moment) and back again,
    while the whole handle turns about its axis by two scale pitches (144 deg, which loops: every part but the
    scale frame is a body of revolution, and the frame repeats every 72 deg)."""
    rod = Rod("A")
    rod.hide_parts(["Blank", "JointRing", "FerruleRing", "Logo"])
    e = smooth((0.5 - abs(t - 0.5) - 0.06) / 0.36)          # 0 at both ends, 1 from t = 0.42 to 0.58
    for name, dx in EXPLODE:
        rod.slide([name], dx * e)
    ax, beta = upright(opt("tilt", 0.0, float))
    mid = HANDLE_C + 0.5 * (EXPLODE[0][1] + EXPLODE[-1][1])   # middle of the spread parts
    c = Vector((opt("x0", -20.0, float), 0.0, opt("z0", 0.0, float)))      # left of the middle: the part names stand on the right
    rod.pose(tuple(c), rot=(0, beta, 0), pivot=mid,
             spin=opt("spin", -18.0, float) + opt("turn", 144.0, float) * (t - 0.5))
    lit(parts_of(rod), c, ax, scale=opt("lk", 3.4, float), warm=opt("warm", 1.0, float), rim=opt("rim", 0.85, float),
        front=opt("front", 1.6, float))
    backdrop(centre=(0.5, 0.5), radius=0.9)
    camera((0, -opt("dist", 760.0, float), 0), (0, 0, 0), lens=100, fstop=opt("fstop", 11.0, float),
           focus=(c.x, -R_FRAME, c.z))


def shot_band(t):
    """07 - the gold band between cone and scale frame (the set-up of render_behance.shot_band, upright frame).
    Clip: the strip that draws the line down the gold goes round the rod, from behind on the left past the
    camera to the right: the line crosses the band, the cone and the scales."""
    rod = Rod("A")
    mid = 0.5 * (BAND_X0 + BAND_X1)
    rod.pose((0, 0, 0), rot=(0, -90, 0), pivot=mid, spin=opt("spin", -18.0, float))
    me = parts_of(rod)
    lit(me, (0, 0, 0), (0, 0, 1), scale=1.0, warm=opt("warm", 1.0, float), rim=opt("rim", 1.0, float),
        front=opt("front", 0.1, float))
    at = Vector((opt("stripx", -200.0, float), opt("stripy", -170.0, float), 0.0))
    power = 2.1 * opt("strip", 1.0, float)
    if ANIM:
        a0, a1 = opt("a0", -75.0, float), opt("a1", 165.0, float)        # round the rod, from the strip of the still
        at = turned(at, (0, 0, 1), a0 + (a1 - a0) * t)
        power *= gate(t)
    strip = area("Strip", at + Vector((0, 0, 10)), (0, 0, 0), 340, opt("stripw", 22.0, float), power, (1.0, 0.97, 0.93))
    aim_strip(strip, (0, 0, 0), (0, 0, 1))
    only_for(strip, me)
    strip.visible_camera = False
    backdrop(centre=(0.5, 0.55), radius=0.9)
    k = opt("zoom", 1.45 if ANIM else 1.0, float)                 # the clip goes closer: band and cone fill the frame
    camera((32, -224, -30), (0, 0, opt("tz", 1.0 if ANIM else 6.0, float)), lens=opt("lens", 150.0, float) * k,
           fstop=opt("fstop", 8.0, float) * k, focus=(0, -9, 0), roll=math.radians(opt("roll", 10.0, float)))


def shot_butt(t):
    """08 - the butt cap from behind (render_behance.shot_butt)."""
    bh.shot_butt(t)
    for o in STAGE.objects:
        if o.type == "LIGHT":
            o.visible_camera = False
    backdrop(centre=(0.62, 0.5), radius=0.9)


def shot_button(t):
    """Clip - the butt cap closer than 09 (same rod, lamps and camera position, a longer lens).  The soft box that
    the turned gold face mirrors goes once round the mirror direction, so the fan of reflections on the face turns
    like a hand of a clock; the strip on the black cap swings; the lattice behind turns one scale pitch."""
    rod = Rod("A")
    rod.pose((0, 0, 0), rot=(0, 0, 0), spin=opt("spin", -18.0, float) + 72.0 * (t - 0.5))
    bx = BUTT_X - HANDLE_MID
    cap = [o for key, o in rod.parts.items() if key.startswith(("RearBand", "ButtCap", "CapButton"))]
    body = [o for o in rod.parts.values() if o not in cap]
    mood(body, (bx - 40, 0, 0), (1, 0, 0), (0, 1, 0), scale=1.2, warm=opt("warm", 1.0, float), rim=opt("rim", 0.3, float),
         front=opt("front", 0.2, float))
    mood(cap, (bx - 8, 0, 0), (1, 0, 0), turned((0, 1, 0), (1, 0, 0), swing(t, opt("swing", 30.0, float))), scale=1.2,
         warm=opt("capwarm", 0.12, float), rim=opt("caprim", 1.2, float), front=opt("capfront", 1.0, float))
    cam = Vector((bx + 96, -58, 36))
    face, n = Vector((bx, 0, 0)), Vector((1, 0, 0))
    v = (cam - face).normalized()
    mirror = 2 * v.dot(n) * n - v
    # a box half the size of 09's: the fan on the face is narrower, and its turning shows
    button_box(cap, face, n, cam, power=0.2 * opt("key", 1.0, float), size=opt("box", 34.0, float),
               off=tuple(turned((0.0, 40.0, 60.0), mirror, orbit(t))))
    for o in STAGE.objects:
        if o.type == "LIGHT":
            o.visible_camera = False
    backdrop(centre=(0.55, 0.5), radius=0.9)
    k = opt("zoom", 1.9, float)
    camera(tuple(cam), vec_opt("tgt", (bx - 2, 0, 0)), lens=85 * k, fstop=opt("fstop", 4.0 * k, float), focus=(bx, 0, 0),
           roll=math.radians(-12))


def shot_axis(t):
    """09 - straight down the axis of the scale frame: five scales around, ring after ring.
    Clip: the frame turns about its axis by one scale pitch (72 deg), which loops, and the lamps go once round
    the axis the other way: the bright side of the tunnel travels round it."""
    rod = Rod("A")
    _frame_only(rod, ("ScaleFrame", "InnerTube") if opt("tube", 0, int) else ("ScaleFrame",))
    rod.pose((0, 0, 0), rot=(0, 0, 90.0), pivot=FRAME_X0, spin=opt("spin", -18.0, float) + 72.0 * (t - 0.5))   # axis along +Y, away from the camera
    me = parts_of(rod)
    depth = FRAME_X1 - FRAME_X0
    lit(me, (0, depth * 0.5, 0), (0, 1, 0), turned((0.0, 0.2, -1.0), (0, 1, 0), -orbit(t)), scale=opt("lk", 1.2, float),
        warm=opt("warm", 1.0, float), rim=opt("rim", 1.0, float), front=opt("front", 1.0, float))
    back = area("Through", (0, depth + 120.0, 0), (0, 0, 0), 60, 60, opt("through", 0.5, float), WARM)
    only_for(back, me)
    back.visible_camera = False
    backdrop(centre=(0.5, 0.5), radius=0.75)
    camera((opt("ox", 1.5, float), -opt("dist", 13.0, float), opt("oz", 2.0, float)), (0, 0, 0), lens=opt("lens", 24.0, float),
           fstop=opt("fstop", 5.6, float), focus=(0, opt("fd", 20.0, float), R_FRAME))


def shot_final(t):
    """10 - both rods on the black table (render_behance.shot_final)."""
    bh.shot_final(t)
    if opt("glow", 1, int):
        backdrop(gloss=1.0)       # no backdrop in view (the camera looks down on the table): only its mirror image


def shot_cover(t):
    """Behance cover (2134 x 1669): the handle across the picture on the diagonal, both ends cut by the frame."""
    rod = Rod("A")
    ang = math.radians(opt("ang", 58.0, float))
    ax = Vector((math.sin(ang), 0.0, -math.cos(ang)))
    c = Vector((opt("x0", -4.0, float), 0.0, opt("z0", 3.0, float)))
    rod.pose(tuple(c), rot=(0, 90.0 - math.degrees(ang), 0), pivot=HANDLE_MID, spin=opt("spin", -18.0, float))
    lit(parts_of(rod), c, ax, scale=opt("lk", 2.2, float), warm=opt("warm", 0.8, float), rim=opt("rim", 0.9, float),
        front=opt("front", 1.0, float))
    backdrop(centre=(0.5, 0.5), radius=0.8)
    camera((0, -opt("dist", 318.0, float), 0), (0, 0, 0), lens=100, fstop=opt("fstop", 11.0, float), focus=(0, -R_FRAME, 0))


SHOTS = {"hero": shot_hero, "duo": shot_duo, "pattern": shot_pattern, "scales": shot_scales, "cage": shot_cage,
         "exploded": shot_exploded, "band": shot_band, "butt": shot_butt, "axis": shot_axis, "final": shot_final,
         "cover": shot_cover, "ridge": shot_ridge, "button": shot_button}


def main():
    shot = opt("shot")
    if shot not in SHOTS:
        raise SystemExit("--shot must be one of: " + ", ".join(sorted(SHOTS)))
    if "--res" not in bh.argv:
        w, h = SIZES[shot]
        if "--preview" in bh.argv:
            w, h = round(w * 0.3), round(h * 0.3)
        bh.argv += ["--res", "%dx%d" % (w, h)]
    bh.SHOTS.clear()
    bh.SHOTS.update(SHOTS)
    bh.main()


if __name__ == "__main__":
    main()
