#!/bin/bash
# Renders the second set (render_set2.py) into renders2/: ten stills.  Run from this folder:
#   bash render_set2.sh            all
#   bash render_set2.sh 01 06      only these numbers
# Two to seventeen minutes per picture on an Apple M3 (Metal); the macros with depth of field are the slow ones.  Needs the model without logo and name on the blank:
#   model/naga180_v3_plain.blend, built by tools/build_model.py --without logo_gold.png,name.png (README).
B="${BLENDER:-$HOME/Applications/Blender.app/Contents/MacOS/Blender}"     # another install: BLENDER=/path/to/blender
MODEL="${MODEL:-model/naga180_v3_plain.blend}"
SHOTS="01:hero 02:pattern 03:duo 04:scales 05:cage 06:axis 07:exploded 08:band 09:butt 10:final"
# The cover is cut out of 04 by make_frames2.py.  The earlier cover render (the whole handle, shot "cover")
# is still in render_set2.py:  bash render_set2.sh 00
if [[ " $* " == *" 00 "* ]]; then SHOTS="00:cover $SHOTS"; fi
mkdir -p renders2
for item in $SHOTS; do
  n=${item%%:*}; shot=${item##*:}
  if [ $# -gt 0 ] && [[ " $* " != *" $n "* ]]; then continue; fi
  HOME=/var/empty CFFIXED_USER_HOME=/var/empty "$B" -b --factory-startup --disable-autoexec "$MODEL" \
      --python render_set2.py -- --shot "$shot" --out "renders2/${n}_${shot}.png" 2>&1 \
      | grep -E "\[BH\] rendered|Error|Traceback|line [0-9]"
done
