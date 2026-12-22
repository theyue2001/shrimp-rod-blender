"""Re-lay-out the NAGA packaging dieline to a new size.

usage: resize_dieline.py SRC OUT H_mm Wc_mm [--side Ws_mm] [--single] [--no-reveal]

SRC   : the original 蝦竿-naga-包裝.ai (PDF-compatible Illustrator file; the dieline
        is its second artboard). It is kept outside this repository.
H_mm  : overall height of the dieline
Wc_mm : width of the centre strip (the patterned front panel)
Side panels keep their original width unless --side is given.
--single writes the dieline page only; without it the other artboards are kept as they are.

Plain colour blocks and the red dieline are redrawn at the new size. Every piece of
artwork (logo block, each NAGA letter, label, 180UL, H-72, TITAN) is scaled uniformly,
never stretched; its centre height follows the vertical stretch. The pattern image is
scaled by the vertical factor and cropped by the strip.

The top-level object numbers used below are those of this one source file. The script
checks the shapes it relies on and stops if the file is laid out differently.

Needs pymupdf.
"""
import argparse, os, sys
import pymupdf as fitz
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pdftree as T

MM = 72 / 25.4
ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("out")
ap.add_argument("H", type=float); ap.add_argument("Wc", type=float)
ap.add_argument("--side", type=float, default=None)
ap.add_argument("--margin", type=float, default=10.0)
ap.add_argument("--no-reveal", dest="reveal", action="store_false", help="cut label scratches at the old strip width")
ap.add_argument("--single", action="store_true", help="write only the dieline page")
ap.add_argument("--scale", type=float, default=None, help="override artwork scale factor")
a = ap.parse_args()

doc = fitz.open(a.src)
PNO = 1
page = doc[PNO]
cont = page.get_contents()
assert len(cont) == 1
data = doc.xref_stream(cont[0])
root = T.parse(data)
C = root.children

# ---------- old geometry (pt, origin bottom-left), read from the file ----------
def rect_of(n):
    assert n.kind == "paint" and len(n.ops) == 2 and n.ops[0][0] == b"re", n.ops[:2]
    return n.bbox.tup()

fx0, fy0, fx1, fy1 = rect_of(C[14])                 # red dieline
assert C[14].ops[-1][0] == b"S"
top_band = rect_of(C[9]); left_blk = rect_of(C[10]); right_blk = rect_of(C[11]); rich = rect_of(C[5])
sx0, sx1 = left_blk[2], right_blk[0]                # centre strip
oH, oW, oWc = fy1 - fy0, fx1 - fx0, sx1 - sx0
oWs = sx0 - fx0
b1 = rich[3] - fy0                                  # top of TITAN band
b3 = left_blk[3] - fy0                              # top of side black blocks = pattern split
b4 = top_band[1] - fy0                              # bottom of top band
up_clip = T.group_clip(C[6]); lo_clip = T.group_clip(C[7])
assert up_clip.info["rect"] and lo_clip.info["rect"]
b2 = lo_clip.bbox.y0 - fy0                          # top of white window
CXo = (sx0 + sx1) / 2
print("old: frame %.2f x %.2f mm, strip %.2f, side %.2f" % (oW/MM, oH/MM, oWc/MM, oWs/MM))
print("old bands from bottom (mm): titan %.2f | window %.2f | H-72 strip %.2f | pattern %.2f | top %.2f"
      % (b1/MM, (b2-b1)/MM, (b3-b2)/MM, (b4-b3)/MM, (oH-b4)/MM))

# ---------- new geometry ----------
H = a.H * MM; Wc = a.Wc * MM
Ws = (a.side * MM) if a.side is not None else oWs
W = Wc + 2 * Ws
mg = a.margin * MM
X0, Y0 = mg, mg
PW, PH = W + 2 * mg, H + 2 * mg
SX0, SX1 = X0 + Ws, X0 + Ws + Wc
CXn = X0 + W / 2
sy = H / oH
s = a.scale if a.scale else min(sy, Wc / oWc)
print("new: frame %.2f x %.2f mm, strip %.2f, side %.2f; vertical x%.4f, artwork x%.4f"
      % (W/MM, H/MM, Wc/MM, Ws/MM, sy, s))
ny = lambda b: Y0 + sy * b                          # old height above frame bottom -> new y

def f(v): return ("%.4f" % v).rstrip("0").rstrip(".").encode()
def rect(x0, y0, x1, y1): return b" ".join(f(v) for v in (x0, y0, x1 - x0, y1 - y0)) + b" re\n"
def cm(m): return b" ".join(f(v) for v in m) + b" cm\n"

def ser(n):
    """Serialise a node unchanged."""
    if n.kind == "group":
        return b"q\n" + b"".join(ser(c) for c in n.children) + b"Q\n"
    return n.raw() + b"\n"

def atom_T(yc_old, scale=None):
    """Uniform scale about the strip centre line; the piece's own centre height
    follows the vertical stretch."""
    k = scale or s
    return (k, 0, 0, k, CXn - k * CXo, ny(yc_old - fy0) - k * yc_old)

def wrap(m, body): return b"q\n" + cm(m) + body + b"Q\n"

def ycen(nodes):
    bb = T.BBox()
    for n in nodes: bb.merge(T.eff_bbox(n))
    return (bb.y0 + bb.y1) / 2, bb

out = [b"/OC /MC0 BDC\n"]
report = {}

# -- top-band logo block: black base letters, gradient letters, rule, tagline
g18, g34 = C[18], C[34]
special_nodes = [c for c in g18.children[4:]] + C[19:34] + [c for c in g34.children[1:18]]
assert all(n.kind in ("group", "paint") for n in special_nodes)
yc_special, bb_special = ycen(special_nodes)
assert bb_special.y0 > top_band[1], "logo must sit in the top band"
T_special = atom_T(yc_special)
report["SPECIAL logo"] = bb_special

def letter_T(n):
    yc, bb = ycen([n]); return atom_T(yc)

# label anchor = its white box
lab = C[35]; lab_clip = T.group_clip(lab)
white = lab.children[1]; wx0, wy0, wx1, wy1 = rect_of(white)
T_label = atom_T((wy0 + wy1) / 2)
ul_nodes = C[36:41]
yc_ul, bb_ul = ycen(ul_nodes)
T_ul = atom_T(yc_ul)
ov = C[41]; ov_clip = T.group_clip(ov)
half = Wc / (2 * s)                                 # new strip half-width, seen in old units
if a.reveal:
    clipx = (CXo - half, CXo + half)
else:
    clipx = (max(lab_clip.bbox.x0, CXo - half), min(lab_clip.bbox.x1, CXo + half))

for i, n in enumerate(C):
    if n.kind == "state":
        if n.ops[0][0] in (b"BDC", b"EMC"): continue
        out.append(ser(n)); continue
    if i == 5:      # TITAN band (rich black)
        out.append(rect(X0, Y0, X0 + W, ny(b1)) + b"f\n")
    elif i in (6, 7):   # pattern image, upper and lower piece
        y_lo, y_hi = (ny(b3), ny(b4)) if i == 6 else (ny(b2), ny(b3))
        inner = [c for c in n.children if c.kind == "group"]
        assert len(inner) == 1
        Fm = (sy, 0, 0, sy, CXn - sy * CXo, Y0 - sy * fy0)
        out.append(b"q\n" + rect(SX0, y_lo, SX1, y_hi) + b"W n\n" + wrap(Fm, ser(inner[0])) + b"Q\n")
        # coverage check
        ib = inner[0].bbox
        nx0, nx1 = Fm[0]*ib.x0 + Fm[4], Fm[0]*ib.x1 + Fm[4]
        ny0, ny1 = Fm[3]*ib.y0 + Fm[5], Fm[3]*ib.y1 + Fm[5]
        assert nx0 <= SX0 and nx1 >= SX1 and ny0 <= y_lo + 0.01 and ny1 >= y_hi - 0.01, "pattern image does not cover the strip"
        d = [c for c in inner[0].children if c.kind == "do"][0]
        xref = [x for x in page.get_images(full=True) if x[7] == d.info["name"][1:].decode()][0]
        report.setdefault("pattern dpi", xref[2] / ((nx1 - nx0) / 72))
    elif i == 9:
        out.append(rect(X0, ny(b4), X0 + W, Y0 + H) + b"f\n")
    elif i == 10:
        out.append(rect(X0, Y0, SX0, ny(b3)) + b"f\n")
    elif i == 11:
        out.append(rect(SX1, Y0, X0 + W, ny(b3)) + b"f\n")
    elif i == 14:
        out.append(rect(X0, Y0, X0 + W, Y0 + H) + b"S\n")
    elif i in (16, 17):
        out.append(wrap(letter_T(n), ser(n)))
    elif i == 18:
        body = b""
        for j, c in enumerate(n.children):
            if c.kind == "clip": continue                  # old page clip
            if c.kind == "state": body += ser(c)
            elif j in (1, 2): body += wrap(letter_T(c), ser(c))
            else: body += wrap(T_special, ser(c))
        out.append(b"q\n" + body + b"Q\n")
    elif 19 <= i <= 33:
        out.append(wrap(T_special, ser(n)))
    elif i == 34:
        body = b""
        for j, c in enumerate(n.children):
            if c.kind == "clip": continue
            if j == 18: continue                           # off-artboard leftovers, invisible in the original
            if c.kind == "state": body += ser(c)
            else: body += wrap(T_special, ser(c))
        out.append(b"q\n" + body + b"Q\n")
    elif i == 35:   # label: white box + pink lettering, clipped as before
        e = 0.3 / s                                   # hair of overlap onto the white side panels, as in the original
        body = rect(CXo - half - e, wy0, CXo + half + e, wy1) + b"f\n"
        body += b"q\n" + rect(clipx[0], lab_clip.bbox.y0, clipx[1], lab_clip.bbox.y1) + b"W n\n"
        last = len(n.children) - 1
        for j, c in enumerate(n.children):
            if c.kind == "clip" or j == 1: continue
            if j == last and c.kind == "paint":            # block lying wholly outside the clip
                assert c.bbox.y1 <= lab_clip.bbox.y0 + 0.01
                continue
            body += ser(c)
        body += b"Q\n"
        out.append(wrap(T_label, body))
    elif 36 <= i <= 40:
        out.append(wrap(T_ul, ser(n)))
    elif i == 41:   # white U/L faces and scratch texture over 180UL
        body = rect(clipx[0], ov_clip.bbox.y0, clipx[1], ov_clip.bbox.y1) + b"W n\n"
        body += b"".join(ser(c) for c in n.children if c.kind != "clip")
        out.append(wrap(T_ul, body))
    elif i == 42:
        yc, bb = ycen([n]); out.append(wrap(atom_T(yc), ser(n))); report["TITAN"] = bb
    elif i == 43:
        yc, bb = ycen([n])
        body = b"".join(ser(c) for c in n.children if not (c.kind == "state" and c.ops[0][0] == b"EMC"))
        out.append(wrap(atom_T(yc), b"q\n" + body + b"Q\n")); report["H-72"] = bb
    else:
        raise SystemExit(f"unhandled top-level node {i} {n.kind}")
out.append(b"EMC\n")
new = b"".join(out)

doc.update_stream(cont[0], new)
box = "[0 0 %s %s]" % (f(PW).decode(), f(PH).decode())
for key in ("MediaBox", "CropBox", "BleedBox", "TrimBox", "ArtBox"):
    doc.xref_set_key(page.xref, key, box)
# The Illustrator-private copy of the artwork still holds the old layout; drop it so
# Illustrator reads the page content instead.
for p in doc:
    doc.xref_set_key(p.xref, "PieceInfo", "null")
cat = doc.pdf_catalog()
doc.xref_set_key(cat, "Metadata", "null")      # stale thumbnail / page-size records
if a.single:
    doc.select([PNO])
doc.set_metadata({})                           # title, creator, dates
doc.save(a.out, garbage=4, deflate=True)
print("pattern image effective resolution: %.0f dpi" % report["pattern dpi"])
print("page %.1f x %.1f mm, wrote %s" % (PW/MM, PH/MM, a.out))
