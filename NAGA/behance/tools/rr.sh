#!/bin/bash
# A piece of a shot at delivery scale (4000x2250, 200 samples), to judge a material at 100 % without
# rendering the whole frame.  Run from NAGA/behance with Git Bash:
#   bash tools/rr.sh <shot> <name> <x0,y0,x1,y1> [options of render_behance.py]    -> preview/<name>.png
# The region is in fractions of the frame, measured from the LOWER left (Blender's render border):
#   bash tools/rr.sh lean rock 0.30,0.20,0.62,0.70
# Another Blender: BLENDER="/path/to/blender" bash tools/rr.sh ...      another model: MODEL=model/x.blend bash tools/rr.sh ...
B="${BLENDER:-C:/Program Files/Blender Foundation/Blender 5.2/blender.exe}"
shot=$1; name=$2; reg=$3; shift 3
mkdir -p preview
"$B" -b --factory-startup --disable-autoexec "${MODEL:-model/naga180_v3_print.blend}" --python render_behance.py -- \
    --shot "$shot" --samples 200 --noise 0.02 --region "$reg" --out "preview/$name.png" "$@" 2>&1 \
    | grep -E "\[BH\] (floor|rendered)|Error|Traceback|line [0-9]|rror:" | head -12
