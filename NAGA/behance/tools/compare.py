"""Side-by-side of two renders of the same shot, for checking a change.

    python compare.py OLD NEW OUT [x0,y0,x1,y1] [--labels A,B] [--width N]

The box is in fractions of the picture (x from the left, y from the top); without it the whole picture is used.
Each half is scaled to --width pixels (default: no scaling, i.e. the crop at 100 %).
"""
import sys

from PIL import Image, ImageDraw, ImageFont

Image.MAX_IMAGE_PIXELS = None


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opts = {sys.argv[i][2:]: sys.argv[i + 1] for i in range(1, len(sys.argv) - 1) if sys.argv[i].startswith("--")}
    old, new, out = args[:3]
    box = [float(v) for v in args[3].split(",")] if len(args) > 3 else [0, 0, 1, 1]
    labels = opts.get("labels", "舊版,新版").split(",")
    halves = []
    for path in (old, new):
        im = Image.open(path).convert("RGB")
        w, h = im.size
        im = im.crop((round(box[0] * w), round(box[1] * h), round(box[2] * w), round(box[3] * h)))
        if "width" in opts:
            tw = int(opts["width"])
            im = im.resize((tw, round(im.height * tw / im.width)), Image.LANCZOS)
        halves.append(im)
    gap = 12
    w = halves[0].width + halves[1].width + gap
    h = max(i.height for i in halves)
    sheet = Image.new("RGB", (w, h), (255, 255, 255))
    sheet.paste(halves[0], (0, 0))
    sheet.paste(halves[1], (halves[0].width + gap, 0))
    d = ImageDraw.Draw(sheet)
    size = max(22, h // 28)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/msjhbd.ttc", size)
    except OSError:
        font = ImageFont.load_default()
    for i, text in enumerate(labels):
        x = (halves[0].width + gap) * i + size // 2
        tw = d.textlength(text, font=font)
        d.rectangle((x - 8, size // 2 - 6, x + tw + 8, size // 2 + size + 10), fill=(0, 0, 0))
        d.text((x, size // 2), text, font=font, fill=(255, 255, 255))
    sheet.save(out, quality=93, subsampling=0)
    print(out, sheet.size)


if __name__ == "__main__":
    main()
