#!/bin/bash
# Quick look at a shot of the second set (render_set2.py): 30 % size, 96 samples.  Run from NAGA/behance:
#   bash tools/pv2.sh <shot> [options]            -> preview/l_<shot>.png
#   PVNAME=hero_b bash tools/pv2.sh hero --tilt 8  -> preview/l_hero_b.png
# For setting a shot up, never for delivery.
B="${BLENDER:-$HOME/Applications/Blender.app/Contents/MacOS/Blender}"
shot=$1; shift
name=${PVNAME:-$shot}
mkdir -p preview
HOME=/var/empty CFFIXED_USER_HOME=/var/empty "$B" -b --factory-startup --disable-autoexec \
    "${MODEL:-model/naga180_v3_plain.blend}" --python render_set2.py -- \
    --shot "$shot" --preview --out "preview/l_$name.png" "$@" 2>&1 \
    | grep -E "\[BH\] rendered|Error|Traceback|line [0-9]|rror:" | head -12
