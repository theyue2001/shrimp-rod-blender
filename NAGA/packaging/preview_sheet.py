"""Preview image of one or more dieline files at a common scale, with the sizes drawn on.

usage: preview_sheet.py OUT.png FILE TITLE SUBTITLE [FILE TITLE SUBTITLE ...]

The dieline and the centre strip are found in each file, so nothing is typed by hand.
Needs pymupdf and pillow, and a CJK font from macOS.
"""
import os, sys
import pymupdf as fitz
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from verify_dieline import measure

DPI = 58
PX = DPI / 72            # pixels per point
RED = (226, 30, 50); INK = (30, 30, 30); GREY = (110, 110, 110)
FONTS = ("/System/Library/Fonts/PingFang.ttc", "/System/Library/Fonts/STHeiti Medium.ttc",
         "/System/Library/Fonts/Hiragino Sans GB.ttc")


def font(size):
    for p in FONTS:
        try:
            return ImageFont.truetype(p, size, index=0)
        except Exception:
            pass
    raise SystemExit("no CJK font found")


def cm(pt):
    return ("%.2f" % (pt / 72 * 2.54)).rstrip("0").rstrip(".")


def panel(path, title, sub):
    doc = fitz.open(path)
    m = measure(doc)
    fr = m["frame"]; s0, s1 = m["strip"]
    pad = 3 * 72 / 25.4                               # show 3 mm around the dieline
    clip = fitz.Rect(fr.x0 - pad, fr.y0 - pad, fr.x1 + pad, fr.y1 + pad)
    pix = doc[m["pno"]].get_pixmap(matrix=fitz.Matrix(PX, PX), clip=clip, alpha=False)
    art = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    L, T, R, B = 150, 150, 40, 110                    # room for the dimension lines
    im = Image.new("RGB", (art.width + L + R, art.height + T + B), "white")
    im.paste(art, (L, T))
    dr = ImageDraw.Draw(im)
    ox, oy = L + pad * PX, T + pad * PX               # dieline top-left corner
    W, H = fr.width * PX, fr.height * PX
    f1, f2, f3 = font(34), font(22), font(26)
    dr.text((L, 18), title, font=f1, fill=INK)
    dr.text((L, 64), sub, font=f2, fill=GREY)

    def hdim(xa, xb, y, label, above=True):
        dr.line([(xa, y), (xb, y)], fill=RED, width=3)
        for x in (xa, xb):
            dr.line([(x, y - 9), (x, y + 9)], fill=RED, width=3)
        tw = dr.textlength(label, font=f3)
        dr.text(((xa + xb) / 2 - tw / 2, y - 36 if above else y + 8), label, font=f3, fill=RED)

    def vdim(x, ya, yb, label):
        dr.line([(x, ya), (x, yb)], fill=RED, width=3)
        for y in (ya, yb):
            dr.line([(x - 9, y), (x + 9, y)], fill=RED, width=3)
        tw = dr.textlength(label, font=f3)
        dr.text((x - tw - 14, (ya + yb) / 2 - 16), label, font=f3, fill=RED)

    vdim(ox - 26, oy, oy + H, cm(fr.height) + " cm")
    hdim(ox + (s0 - fr.x0) * PX, ox + (s1 - fr.x0) * PX, oy - 22, "中間 " + cm(s1 - s0) + " cm")
    hdim(ox, ox + W, oy + H + 30, "總寬 " + cm(fr.width) + " cm", above=False)
    dr.text((ox, oy + H + 76), "兩側各 " + cm(m["sides"][0]) + " cm", font=f2, fill=GREY)
    return im


if __name__ == "__main__":
    out, rest = sys.argv[1], sys.argv[2:]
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
