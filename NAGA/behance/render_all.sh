#!/bin/bash
# Renders the ten stills (4000x2250) into renders/.  Run from this folder with Git Bash:
#   bash render_all.sh            all ten
#   bash render_all.sh 03 08      only these numbers
# One to four minutes per picture on the RTX 5070 Ti.
# Frame 08 as delivered has no logo and no name on the blank: it comes from the model built with --without
# (tools/build_model.py), so render it with  MODEL=model/naga180_v3_plain.blend bash render_all.sh 08
B="${BLENDER:-C:/Program Files/Blender Foundation/Blender 5.2/blender.exe}"     # another install: BLENDER=/path/to/blender
MODEL="${MODEL:-model/naga180_v3_print.blend}"     # built by tools/build_model.py (README, step 2)
SHOTS="01:cover 02:pattern 03:sunframe 04:lean 05:pair 06:exploded 07:band 08:print 09:butt 10:final"
mkdir -p renders
for item in $SHOTS; do
  n=${item%%:*}; shot=${item##*:}
  if [ $# -gt 0 ] && [[ " $* " != *" $n "* ]]; then continue; fi
  "$B" -b --factory-startup --disable-autoexec "$MODEL" --python render_behance.py -- \
      --shot "$shot" --out "renders/${n}_${shot}.png" 2>&1 | grep -E "\[BH\] rendered|Error|Traceback|line [0-9]"
done
