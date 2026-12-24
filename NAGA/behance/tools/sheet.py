"""Put several pictures on one sheet with their file names, to compare settings side by side.

    python tools/sheet.py <out.jpg> <columns> <cell width> <picture> [<picture> ...]

Used with tools/pv.sh: render the same shot with a few values of one option, then look at one sheet
instead of opening every preview.
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "fonts", "Archivo-VF.ttf")


def main():
    out, cols, cw, files = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4:]
    cells = []
    for path in files:
        im = Image.open(path).convert("RGB")
        cells.append((os.path.basename(path), im.resize((cw, round(im.height * cw / im.width)), Image.LANCZOS)))
    font = ImageFont.truetype(FONT, 20)
    rows = [cells[i:i + cols] for i in range(0, len(cells), cols)]
    sheet = Image.new("RGB", (cols * (cw + 6), sum(max(c[1].height for c in r) + 6 for r in rows)), (70, 0, 70))
    d = ImageDraw.Draw(sheet)
    y = 0
    for r in rows:
        for i, (name, im) in enumerate(r):
            sheet.paste(im, (i * (cw + 6), y))
            d.text((i * (cw + 6) + 6, y + 4), name, fill=(255, 255, 0), font=font)
        y += max(c[1].height for c in r) + 6
    sheet.save(out, quality=90)
    print(out, sheet.size)


if __name__ == "__main__":
    main()
