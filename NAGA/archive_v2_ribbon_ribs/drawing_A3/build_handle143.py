# -*- coding: utf-8 -*-
"""Build the revised v2 handle (front section 40 mm, ferrule dia 6, frame dia 16 / 19 / 16, 143.45 mm long).

Run headless (never inside an open session: the generator deletes every NG_* object first):
    blender -b --factory-startup --python build_handle143.py
Writes, next to this script:
    naga_v2_handle143.blend       both colourways, same scene set-up as ../naga_shrimp_rod.blend
    validation_handle143.json     parameters and the geometry report of the generator

The dimensions and the decisions behind them are in build_params.py.  The archived generator
../naga_rod_generator.py and ../naga_shrimp_rod.blend are only read, never written.
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
GEN = os.path.join(ROOT, "naga_rod_generator.py")
sys.path.insert(0, HERE)
from build_params import HANDLE_PARAMS  # noqa: E402

params = dict(HANDLE_PARAMS)
# logo font: the generator default is the Windows path.  Same face on macOS; otherwise Blender's built-in font.
MAC_FONT = "/System/Library/Fonts/Supplemental/Times New Roman Italic.ttf"
if not os.path.exists(r"C:\Windows\Fonts\timesi.ttf") and os.path.exists(MAC_FONT):
    params["LOGO_FONT"] = MAC_FONT

RUN_CONFIG = {
    "clear_scene": True,
    "params": params,
    "save": os.path.join(HERE, "naga_v2_handle143.blend"),
    "report": os.path.join(HERE, "validation_handle143.json"),
}

exec(compile(open(GEN, encoding="utf-8").read(), GEN, "exec"))
