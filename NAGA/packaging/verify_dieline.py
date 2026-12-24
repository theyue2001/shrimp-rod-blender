"""Measure a resized dieline file.

usage: verify_dieline.py SRC OUT [OUT ...]

Prints the dieline size, the centre-strip and side-panel widths and the effective
resolution of every placed image, and checks that no Illustrator-private copy of
the old artwork is left in the file. When OUT still holds the other artboards,
they are rendered and compared with SRC.

Needs pymupdf.
"""
import sys
import pymupdf as fitz

MM = 25.4 / 72


def red_frames(doc):
    """(page number, rectangle, line width) of every red stroked box over 100 mm tall."""
    for pno, page in enumerate(doc):
        for g in page.get_drawings():
            c = g.get("color")
            # plain CMYK red (0 100 100 0) comes back from MuPDF as about (0.93, 0.11, 0.14)
            if g["type"] == "s" and c and c[0] > 0.8 and c[1] < 0.2 and c[2] < 0.25 and g["rect"].height * MM > 100:
                yield pno, g["rect"], g["width"]


def measure(doc):
    """Dieline frame and centre strip, in points on the page (y down).

    The source file has a second red frame on its reference artboard; the dieline is
    the frame whose two bottom corners are filled by the black side blocks."""
    for pno, fr, lw in red_frames(doc):
        blocks = [g["rect"] for g in doc[pno].get_drawings()
                  if g["type"] == "f" and len(g["items"]) == 1 and g["items"][0][0] == "re"
                  and g["rect"].width * MM > 20 and g["rect"].height * MM > 15]
        side = sorted((r for r in blocks if abs(r.y1 - fr.y1) < 0.5 and r.width < fr.width * 0.9),
                      key=lambda r: r.x0)
        if len(side) == 2 and abs(side[0].x0 - fr.x0) < 1 and abs(side[1].x1 - fr.x1) < 1:
            return {"pno": pno, "frame": fr, "stroke": lw, "strip": (side[0].x1, side[1].x0),
                    "sides": (side[0].x1 - fr.x0, fr.x1 - side[1].x0)}
    raise SystemExit("no dieline found")


if __name__ == "__main__":
    src = fitz.open(sys.argv[1])
    for path in sys.argv[2:]:
        d = fitz.open(path)
        m = measure(d)
        fr = m["frame"]; page = d[m["pno"]]
        print("==", path, "| pages:", d.page_count, "| dieline on page", m["pno"] + 1)
        print("  page: %.2f x %.2f mm" % (page.rect.width * MM, page.rect.height * MM))
        print("  dieline: %.2f x %.2f mm" % (fr.width * MM, fr.height * MM))
        print("  centre strip: %.2f mm | side panels: %.2f / %.2f mm"
              % ((m["strip"][1] - m["strip"][0]) * MM, m["sides"][0] * MM, m["sides"][1] * MM))
        for info in page.get_image_info(xrefs=True):
            if info["xref"]:
                b = info["bbox"]
                print("  image %d x %d px placed %.1f x %.1f mm -> %.0f dpi"
                      % (info["width"], info["height"], (b[2] - b[0]) * MM, (b[3] - b[1]) * MM,
                         info["width"] / ((b[2] - b[0]) / 72)))
        private = [p.number + 1 for p in d if d.xref_get_key(p.xref, "PieceInfo")[0] != "null"]
        print("  pages still carrying Illustrator-private data:", private or "none")
        if d.page_count == src.page_count:
            for pno in range(d.page_count):
                if pno == m["pno"]:
                    continue
                same = src[pno].get_pixmap(dpi=100).samples == d[pno].get_pixmap(dpi=100).samples
                print("  page %d renders the same as the source: %s" % (pno + 1, same))
