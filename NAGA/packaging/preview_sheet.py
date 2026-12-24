"""Preview image of one or more dieline files at a common scale, with the sizes drawn on.

usage: preview_sheet.py [--dpi N] OUT.png FILE TITLE SUBTITLE [FILE TITLE SUBTITLE ...]

The dieline and the centre strip are found in each file, so nothing is typed by hand.
When a file has a plain band across the top and the bottom and a picture filling the
strip (the second visual), the heights of the top band, the window and the bottom band
are drawn on the right as well.
Needs pymupdf and pillow, and a CJK font from macOS.
"""
import os, sys
import pymupdf as fitz
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from verify_dieline import measure

DPI = 58
PX = DPI / 72            # pixels per point
S = 1.0                  # size of lettering and lines, 1 at 58 dpi
RED = (226, 30, 50); INK = (30, 30, 30); GREY = (110, 110, 110)
FONTS = ("/System/Library/Fonts/PingFang.ttc", "/System/Library/Fonts/STHeiti Medium.ttc",
         "/System/Library/Fonts/Hiragino Sans GB.ttc")


def font(size):
    for p in FONTS:
        try:
            return ImageFont.truetype(p, int(round(size * S)), index=0)
        except Exception:
            pass
    raise SystemExit("no CJK font found")


def cm(pt):
    return ("%.2f" % (pt / 72 * 2.54)).rstrip("0").rstrip(".")


def bands(page, m):
    """(bottom of the top band, top of the window, top of the bottom band) in points, or None."""
    fr = m["frame"]; s0, s1 = m["strip"]
    full = [g["rect"] for g in page.get_drawings()
            if g["type"] == "f" and len(g["items"]) == 1 and g["items"][0][0] == "re" and abs(g["rect"].width - fr.width) < 1]
    top = [r for r in full if abs(r.y0 - fr.y0) < 1]; bottom = [r for r in full if abs(r.y1 - fr.y1) < 1]
    art = [i["bbox"] for i in page.get_image_info() if abs(i["bbox"][0] - s0) < 1 and abs(i["bbox"][2] - s1) < 1]
    if not (top and bottom and art):
        return None
    return top[0].y1, max(b[3] for b in art), bottom[0].y0


def panel(path, title, sub):
    doc = fitz.open(path)
    m = measure(doc)
    fr = m["frame"]; s0, s1 = m["strip"]
    pad = 3 * 72 / 25.4                               # show 3 mm around the dieline
    clip = fitz.Rect(fr.x0 - pad, fr.y0 - pad, fr.x1 + pad, fr.y1 + pad)
    pix = doc[m["pno"]].get_pixmap(matrix=fitz.Matrix(PX, PX), clip=clip, alpha=False)
    art = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    bd = bands(doc[m["pno"]], m)
    L, T, R, B = [int(v * S) for v in (150, 150, 250 if bd else 40, 110)]   # room for the dimension lines
    im = Image.new("RGB", (art.width + L + R, art.height + T + B), "white")
    im.paste(art, (L, T))
    dr = ImageDraw.Draw(im)
    ox, oy = L + pad * PX, T + pad * PX               # dieline top-left corner
    W, H = fr.width * PX, fr.height * PX
    f1, f2, f3 = font(34), font(22), font(26)
    dr.text((L, 18 * S), title, font=f1, fill=INK)
    dr.text((L, 64 * S), sub, font=f2, fill=GREY)
    lw, tick = max(1, int(round(3 * S))), 9 * S

    def hdim(xa, xb, y, label, above=True):
        dr.line([(xa, y), (xb, y)], fill=RED, width=lw)
        for x in (xa, xb):
            dr.line([(x, y - tick), (x, y + tick)], fill=RED, width=lw)
        tw = dr.textlength(label, font=f3)
        dr.text(((xa + xb) / 2 - tw / 2, y - 36 * S if above else y + 8 * S), label, font=f3, fill=RED)

    def vdim(x, ya, yb, label, left=True):
        dr.line([(x, ya), (x, yb)], fill=RED, width=lw)
        for y in (ya, yb):
            dr.line([(x - tick, y), (x + tick, y)], fill=RED, width=lw)
        tw = dr.textlength(label, font=f3)
        dr.text((x - tw - 14 * S if left else x + 16 * S, (ya + yb) / 2 - 16 * S), label, font=f3, fill=RED)

    vdim(ox - 26 * S, oy, oy + H, cm(fr.height) + " cm")
    hdim(ox + (s0 - fr.x0) * PX, ox + (s1 - fr.x0) * PX, oy - 22 * S, "中間 " + cm(s1 - s0) + " cm")
    hdim(ox, ox + W, oy + H + 30 * S, "總寬 " + cm(fr.width) + " cm", above=False)
    dr.text((ox, oy + H + 76 * S), "兩側各 " + cm(m["sides"][0]) + " cm", font=f2, fill=GREY)
    if bd:
        y = lambda v: oy + (v - fr.y0) * PX
        x = ox + W + 26 * S
        vdim(x, oy, y(bd[0]), "上帶 " + cm(bd[0] - fr.y0) + " cm", left=False)
        vdim(x, y(bd[1]), y(bd[2]), "空格 " + cm(bd[2] - bd[1]) + " cm", left=False)
        vdim(x, y(bd[2]), oy + H, "下帶 " + cm(fr.y1 - bd[2]) + " cm", left=False)
    return im


if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] == "--dpi":
        DPI = float(args[1]); PX = DPI / 72; S = DPI / 58; args = args[2:]
    out, rest = args[0], args[1:]
    assert rest and len(rest) % 3 == 0, __doc__
    panels = [panel(*rest[i:i + 3]) for i in range(0, len(rest), 3)]
    gap = 50
    sheet = Image.new("RGB", (sum(p.width for p in panels) + gap * (len(panels) + 1),
                              max(p.height for p in panels) + 2 * gap), "white")
    x = gap
    for p in panels:
        sheet.paste(p, (x, gap)); x += p.width + gap
    sheet.save(out)
    print("wrote", out, sheet.size)
