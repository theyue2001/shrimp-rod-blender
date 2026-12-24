"""Cut a piece out of a picture and/or reduce it, for checking a render before it is delivered.

    python tools/view.py <picture> <out.jpg> [--crop x0,y0,x1,y1] [--width N] [--grid]

    --crop   part of the source in pixels (left, top, right, bottom); leave it out for the whole picture
    --width  width of the result in pixels; leave it out to keep the pixels as they are (a 100 % check)
    --grid   lines every tenth of the picture with their fractions, ticks every twentieth: for reading the
             label and ring positions that make_frames.py wants (FRAMES, fractions from the top left)

A delivery picture is checked twice: the whole frame reduced (--width 1800) and a few pieces at 100 %
(--crop, about 1500 x 900) on the smallest detail, the noisiest dark area and every material.
"""
import argparse
import os

from PIL import Image, ImageDraw, ImageFont

Image.MAX_IMAGE_PIXELS = None
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "fonts", "Archivo-VF.ttf")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--crop")
    ap.add_argument("--width", type=int)
    ap.add_argument("--grid", action="store_true")
    a = ap.parse_args()
    im = Image.open(a.src).convert("RGB")
    if a.crop:
        im = im.crop(tuple(int(v) for v in a.crop.split(",")))
    if a.width:
        im = im.resize((a.width, round(im.height * a.width / im.width)), Image.LANCZOS)
    if a.grid:
        d = ImageDraw.Draw(im, "RGBA")
        f = ImageFont.truetype(FONT, max(12, im.width // 90))
        for i in range(1, 20):
            major = i % 2 == 0
            x, y = im.width * i / 20.0, im.height * i / 20.0
            ink = (255, 235, 0, 150 if major else 60)
            d.line((x, 0, x, im.height), fill=ink, width=1)
            d.line((0, y, im.width, y), fill=ink, width=1)
            if major:
                d.text((x + 3, 2), "%.1f" % (i / 20.0), font=f, fill=(255, 235, 0, 255))
                d.text((3, y + 2), "%.1f" % (i / 20.0), font=f, fill=(255, 235, 0, 255))
    im.save(a.out, quality=92)
    print(a.out, im.size)


if __name__ == "__main__":
    main()
