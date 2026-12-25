#!/bin/bash
# Quick look at a shot: 1280x720, 96 samples, a few seconds each.  Run from NAGA/behance with Git Bash:
#   bash tools/pv.sh <shot> [options of render_behance.py]       -> preview/<shot>.png
#   PVNAME=bar08 bash tools/pv.sh sweep --t 0.58 --bar 0.8       -> preview/bar08.png
# For setting a shot up, never for delivery.  Compare several with tools/sheet.py.
# Another Blender: BLENDER="/path/to/blender" bash tools/pv.sh ...      another model: MODEL=model/x.blend bash tools/pv.sh ...
B="${BLENDER:-C:/Program Files/Blender Foundation/Blender 5.2/blender.exe}"
shot=$1; shift
name=${PVNAME:-$shot}
mkdir -p preview
"$B" -b --factory-startup --disable-autoexec "${MODEL:-model/naga180_v3_print.blend}" --python render_behance.py -- \
    --shot "$shot" --preview --out "preview/$name.png" "$@" 2>&1 \
    | grep -E "\[BH\] (floor|rendered)|Error|Traceback|line [0-9]|rror:" | head -12
