#!/bin/bash
# Renders the light animations and encodes them.  Run from this folder with Git Bash:
#   bash render_anim.sh              all four clips
#   bash render_anim.sh sweep        only this shot (pattern | spin | sweep | cover)
# Frames go to anim/<shot>/f0001.png ..., the clips to gif/<name>.gif and .mp4.
# Frames that already exist are kept; delete the folder to render a clip again.
B="${BLENDER:-C:/Program Files/Blender Foundation/Blender 5.2/blender.exe}"     # another install: BLENDER=/path/to/blender
MODEL="model/naga180_v3_print.blend"
CLIPS="pattern:naga180_scale_macro:72 spin:naga180_scale_shadow:72 sweep:naga180_light_sweep:72 cover:naga180_sun_sweep:96"
for item in $CLIPS; do
  IFS=: read -r shot name frames <<< "$item"
  if [ $# -gt 0 ] && [[ " $* " != *" $shot "* ]]; then continue; fi
  "$B" -b --factory-startup --disable-autoexec "$MODEL" --python render_behance.py -- \
      --shot "$shot" --frames "$frames" --out "anim/$shot" --res 1600x900 --samples 320 --noise 0.015 2>&1 \
      | grep -E "\[BH\] frame (1|[0-9]*0)/|Error|Traceback|line [0-9]"
  python make_gif.py "anim/$shot" "gif/$name" --fps 24 --width 1280
done
