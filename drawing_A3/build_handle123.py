# -*- coding: utf-8 -*-
"""Build the 123 mm handle version of the 4/3 alternating shrimp rod.

Run headless (never inside the open session: the generator deletes every SR_* object first):
    blender -b --factory-startup --python build_handle123.py

Decision (user, 2026-12-07): the handle (cone + decorative tube + rear end, the thin rod in front
excluded) is 123 mm. Keep OD 18 / wall 1.5 / decorative tube 90 / floral region 76 (client: 7.6 cm),
shrink the cone and the rear end lengths by the same factor 33 / 73.8 = 0.447:
    cone 58 -> 25.9, rear shoulder 8.6 -> 3.9, knurled ring 2.9 -> 1.3, end cap 4.3 -> 1.9
    25.9 + 90 + 3.9 + 1.3 + 1.9 = 123.0
Diameters are unchanged. The original generator and .blend files are only read, never written.
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
GEN = os.path.join(ROOT, "shrimp_rod_generator.py")
sys.path.insert(0, HERE)
from build_params import HANDLE_PARAMS  # noqa: E402

RUN_CONFIG = {
    "mode": "variant",
    "flowers": 4,
    "layout": "alternate",
    "tag": "C",
    "clear_scene": True,
    "params": HANDLE_PARAMS,
    "save": os.path.join(HERE, "shrimp_rod_handle123.blend"),
    "report": os.path.join(HERE, "validation_handle123.json"),
}

exec(compile(open(GEN, encoding="utf-8").read(), GEN, "exec"))
