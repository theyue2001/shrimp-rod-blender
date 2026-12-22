"""Design sheet of the NAGA 180 rod as a PDF, laid out like page 1 of the customer's DUALITY sheet
(EW26238HM, 2026-11-24): the length as a big label, the butt section with the handle and its length as a dimension,
two more pieces under it, all the same scale, right ends in line, white ground, nothing else on the page.

    python design_sheet/make_sheet_pdf.py [--pieces design_sheet/pieces] [--out design_sheet/<name>.pdf] [--jpeg 97]

Input: the cut-out side views and pieces.json written by render_pieces.py.  The pictures go in at full size
(lossless unless --jpeg is given); the page is 600 mm wide like the reference, as high as the rows need.
"""
import io, json, os, sys

from PIL import Image
import reportlab.rl_config as rl_config
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

Image.MAX_IMAGE_PIXELS = None
rl_config.useA85 = 0                         # binary image streams: a quarter smaller than ASCII85
HERE = os.path.dirname(os.path.abspath(__file__))
MM = 72.0 / 25.4

LABEL = "180"                                # rod length, as on the reference
SCALE = 1.5                                  # drawing scale of the rod on the page
PAGE_W = 600.0                               # mm, as the reference
RIGHT = 568.0                                # right end of every piece (the reference: 568 of 600)
ROW_Y = (71.0, 111.0, 139.0)                 # centre line of the three pieces, from the top of the page
PAGE_H = ROW_Y[-1] + 33.0
INK = (0x23 / 255.0, 0x19 / 255.0, 0x16 / 255.0)      # the reference's text colour
LINE = (0.35, 0.34, 0.34)
LABEL_H, LABEL_X, LABEL_ABOVE = 19.1, 17.7, 22.0      # digit height, left edge, foot above the centre line of row 1
DIM_GAP, DIM_EXT, DIM_H, DIM_LIFT = 9.8, 11.8, 7.65, 5.9   # line above the handle, extension above it, digits, their foot
DIGIT = 0.716                                # height of an Arial digit, in em


def fonts():
    """Arial as on the reference (Windows, then macOS); Helvetica if neither is there."""
    for reg, bold in (("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf"),
                      ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf")):
        if os.path.exists(reg) and os.path.exists(bold):
            pdfmetrics.registerFont(TTFont("Sheet", reg))
            pdfmetrics.registerFont(TTFont("SheetBold", bold))
            return "Sheet", "SheetBold"
    return "Helvetica", "Helvetica-Bold"


def picture(path, jpeg):
    """The cut-out on white (lossless, or a JPEG stream without colour subsampling) and its first solid row."""
    im = Image.open(path).convert("RGBA")
    top = im.getchannel("A").point(lambda a: 255 if a > 127 else 0).getbbox()[1]
    flat = Image.new("RGBA", im.size, (255, 255, 255, 255))
    flat.alpha_composite(im)
    flat = flat.convert("RGB")
    if not jpeg:
        return ImageReader(flat), top
    buf = io.BytesIO()
    flat.save(buf, "JPEG", quality=jpeg, subsampling=0, optimize=True)
    buf.seek(0)
    return ImageReader(buf), top


def main():
    args = sys.argv[1:]
    opt = {a[2:]: args[i + 1] for i, a in enumerate(args) if a.startswith("--") and i + 1 < len(args)}
    folder = opt.get("pieces", os.path.join(HERE, "pieces"))
    out = opt.get("out", os.path.join(HERE, "NAGA180蝦竿_竿身設計稿.pdf"))
    jpeg = int(opt["jpeg"]) if "jpeg" in opt else 0
    with open(os.path.join(folder, "pieces.json"), encoding="utf-8") as fh:
        rec = json.load(fh)
    regular, bold = fonts()

    c = canvas.Canvas(out, pagesize=(PAGE_W * MM, PAGE_H * MM), pageCompression=1)
    c.setTitle("NAGA %s" % LABEL)
    c.setAuthor(""); c.setCreator(""); c.setSubject("")

    def Y(y):                                # mm from the top of the page -> points from the bottom
        return (PAGE_H - y) * MM

    c.setFillColorRGB(1, 1, 1)
    c.rect(0, 0, PAGE_W * MM, PAGE_H * MM, stroke=0, fill=1)
    x_end = rec["rod_end"]
    tops = []                                # top of each piece on the page
    for piece, yc in zip(rec["pieces"], ROW_Y):
        w = (piece["x1"] - piece["x0"]) * SCALE
        h = 2.0 * piece["half_height"] * SCALE
        left = RIGHT - (piece["cut_x1"] - piece["x0"]) * SCALE      # the cut end on RIGHT; the picture may run a pixel past it
        img, row = picture(os.path.join(folder, piece["image"]), jpeg)
        c.drawImage(img, left * MM, Y(yc + 0.5 * h), width=w * MM, height=h * MM)
        tops.append(yc - 0.5 * h + row / rec["px_per_mm"] * SCALE)

    # the label
    c.setFillColorRGB(*INK)
    c.setFont(regular, LABEL_H / DIGIT * MM)
    c.drawString(LABEL_X * MM, Y(ROW_Y[0] - LABEL_ABOVE), LABEL)

    # the handle length: front of the ferrule to the end of the butt cap button
    xa = RIGHT - (x_end - rec["handle_x0"]) * SCALE
    top = tops[0] - 0.6                      # the extension lines stop just short of the handle
    y_line = tops[0] - DIM_GAP
    c.setStrokeColorRGB(*LINE)
    c.setLineWidth(0.25 * MM)
    c.line(xa * MM, Y(y_line), RIGHT * MM, Y(y_line))
    for x in (xa, RIGHT):
        c.line(x * MM, Y(y_line - DIM_EXT), x * MM, Y(top))
    text = ("%.2f" % (x_end - rec["handle_x0"])).rstrip("0").rstrip(".")
    size = DIM_H / DIGIT * MM
    c.setFont(bold, size)
    c.setFillColorRGB(*INK)
    spacing = 0.06 * size
    width = pdfmetrics.stringWidth(text, bold, size) + spacing * (len(text) - 1)
    t = c.beginText(0.5 * (xa + RIGHT) * MM - 0.5 * width, Y(y_line - DIM_LIFT))
    t.setFont(bold, size)
    t.setCharSpace(spacing)
    t.textOut(text)
    c.drawText(t)
    c.showPage()
    c.save()
    print("wrote %s  %.0f x %.0f mm, %.1f MB, handle %s mm, pictures %s" % (
        os.path.basename(out), PAGE_W, PAGE_H, os.path.getsize(out) / 1e6, text, "JPEG %d" % jpeg if jpeg else "lossless"))

    try:
        import pymupdf
    except ImportError:                      # no PyMuPDF: the PDF alone
        return
    doc = pymupdf.open(out)
    k = 3600.0 / doc[0].rect.width
    doc[0].get_pixmap(matrix=pymupdf.Matrix(k, k), alpha=False).save(os.path.splitext(out)[0] + "_preview.png")
    print("wrote the preview, 3600 px wide")


if __name__ == "__main__":
    main()
