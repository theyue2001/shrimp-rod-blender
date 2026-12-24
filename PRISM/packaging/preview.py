"""Preview pictures of an .ai (PDF) file.

usage: preview.py FILE.ai OUT.png [--dpi 1200] [--bg R,G,B] [--vector-only]

Default: the page as it prints, composited on --bg where the page is transparent.
--vector-only: the same page redrawn from its vector paths alone, as read back by PyMuPDF.
Filled paths keep their colour; clipping paths (their inside is a gradient or a picture in the
real file) are drawn as magenta outlines; pictures are left out. Prints the path and picture counts."""
import argparse
import numpy as np
from PIL import Image
import pymupdf

ap = argparse.ArgumentParser()
ap.add_argument("ai"); ap.add_argument("out")
ap.add_argument("--dpi", type=float, default=1200)
ap.add_argument("--bg", default="128,128,128")
ap.add_argument("--vector-only", action="store_true")
a = ap.parse_args()
bg = tuple(int(v) for v in a.bg.split(","))

doc = pymupdf.open(a.ai)
page = doc[0]
zoom = a.dpi / 72

if a.vector_only:
    drawings = page.get_drawings(extended=True)
    fills = [d for d in drawings if d["type"] in ("f", "fs")]
    clips = [d for d in drawings if d["type"] == "clip"]
    nodes = sum(len(d["items"]) for d in fills + clips)
    print("filled paths %d, clipping paths %d, segments %d, pictures %d" %
          (len(fills), len(clips), nodes, len(page.get_images())))
    out = pymupdf.open()
    pg = out.new_page(width=page.rect.width, height=page.rect.height)
    pg.draw_rect(pg.rect, color=None, fill=[v / 255 for v in bg])
    for d in fills + clips:
        sh = pg.new_shape()
        for it in d["items"]:
            if it[0] == "l": sh.draw_line(it[1], it[2])
            elif it[0] == "c": sh.draw_bezier(it[1], it[2], it[3], it[4])
            elif it[0] == "re": sh.draw_rect(it[1])
            elif it[0] == "qu": sh.draw_quad(it[1])
        if d["type"] == "clip":
            sh.finish(color=(1, 0, 1), fill=None, width=0.06, closePath=True)
        else:
            sh.finish(color=None, fill=d["fill"], even_odd=d.get("even_odd", False), closePath=True)
        sh.commit()
    pix = pg.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False)
    Image.frombytes("RGB", (pix.width, pix.height), pix.samples).save(a.out)
else:
    pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=True)
    arr = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width, 4).astype(np.float32)
    al = arr[..., 3:4] / 255                                  # PyMuPDF returns premultiplied alpha
    rgb = arr[..., :3] + (1 - al) * np.array(bg, np.float32)
    Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(a.out)
print(a.out, "%d x %d px, page %.2f x %.2f mm" %
      (pix.width, pix.height, page.rect.width / 72 * 25.4, page.rect.height / 72 * 25.4))
