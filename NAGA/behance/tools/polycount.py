"""Face count and size of every mesh in the downloaded Poly Haven models, to judge a prop before using it.

    blender -b --factory-startup --python tools/polycount.py -- assets/polyhaven

A rock with a few thousand faces shows a faceted outline in a 4000 px close-up (moon_rock_02: 3 304 faces,
rejected); rock_07 has 14 844 and holds with one level of subdivision.
"""
import os
import sys

import bpy

root = sys.argv[sys.argv.index("--") + 1]
for d in sorted(os.listdir(root)):
    folder = os.path.join(root, d)
    if not os.path.isdir(folder):
        continue
    for f in sorted(os.listdir(folder)):
        if not f.endswith(".blend"):
            continue
        with bpy.data.libraries.load(os.path.join(folder, f), link=False) as (src, dst):
            dst.objects = list(src.objects)
        for o in dst.objects:
            if o and o.type == "MESH":
                print("[PC]", d, o.name, len(o.data.polygons), "faces",
                      [round(v * 1000) for v in o.dimensions], "mm", [m.name for m in o.data.materials])
