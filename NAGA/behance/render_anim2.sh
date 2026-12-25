#!/bin/bash
# Renders the looping clips of the second set (render_set2.py) and encodes them.  Run from this folder:
#   bash render_anim2.sh              the clips in CHOSEN, shortest first (four hours and a quarter on an Apple M3)
#   bash render_anim2.sh scales band  only these shots (exploded | hero | band | scales | ridge | button | axis)
# Frames go to anim2/<shot>/f0001.png ..., the clips to gif2/<name>.gif and .mp4; a clip whose GIF plays at 12 frames
# a second also gets gif2/<name>_24fps.gif, the smooth one, about twice the size.
# Frames that already exist are kept (a stopped run continues where it was); delete the folder to render a clip again.
# Needs the model without logo and name (model/naga180_v3_plain.blend, see README) and ffmpeg:
# on PATH, or FFMPEG=/path/to/ffmpeg; on this Mac it is ~/Applications/ffmpeg/ffmpeg.
B="${BLENDER:-$HOME/Applications/Blender.app/Contents/MacOS/Blender}"     # another install: BLENDER=/path/to/blender
MODEL="${MODEL:-model/naga180_v3_plain.blend}"
PY="${PYTHON:-python3}"                                                   # needs numpy and Pillow
if [ -z "$FFMPEG" ] && ! command -v ffmpeg >/dev/null && [ -x "$HOME/Applications/ffmpeg/ffmpeg" ]; then
  FFMPEG="$HOME/Applications/ffmpeg/ffmpeg"
fi
export FFMPEG
# shot : name of the clip : frames of the loop : frame size : width of the GIF : frames a second of the GIF : loop | mirror
#   loop    frame N + 1 would be frame 1 (the rod turns one scale pitch, 72 deg; a lamp goes once round or comes
#           and goes).  Every frame is rendered.
#   mirror  the clip runs out and back the same way: the first half (N/2 + 1 frames) is rendered, make_gif.py plays it back.
#           No clip uses it now: exploded did until 2026-12-25, when the author asked for the handle to turn while it opens.
# What moves in each clip is written in the shot's docstring in render_set2.py.
# Measured on the M3 at these settings, whole clips, 2026-12-25 (seconds a frame, minutes a clip):
#   exploded 10 s, 13 min; hero 15 s, 18 min; band 32 s, 39 min; scales 67 s, 81 min; ridge 87 s, 105 min.
#   One frame each, 2026-12-24, clips not rendered: button 20 s, axis 64 s.
# GIF width and rate are set so that each GIF stays under the 10 MB Behance asks for (sizes in README, "動畫").
# Where the whole picture moves (scales, ridge) 640 wide at 24 a second is 17 to 20 MB, so those two play every
# second frame; no dither or palette brought them under 14 MB.  button and axis were not rendered: 640 and 24 are guesses.
CLIPS="exploded:ladon_exploded:72:1200x1500:800:24:loop hero:ladon_hero:72:1200x1500:720:24:loop
       band:ladon_band:72:1200x1500:640:24:loop scales:ladon_scales:72:1200x1500:640:12:loop
       ridge:ladon_ridge:72:1200x1500:640:12:loop button:ladon_button:72:1200x1200:640:24:loop
       axis:ladon_axis:72:1200x1200:640:24:loop"
# The author chose these five on 2026-12-25 ("D E不需要 其他可以渲染了": no button, no axis).  The two others
# stay in CLIPS and render when named.
CHOSEN="exploded hero band scales ridge"
[ $# -eq 0 ] && set -- $CHOSEN
for item in $CLIPS; do
  IFS=: read -r shot name frames res gifw giffps mode <<< "$item"
  if [ $# -gt 0 ] && [[ " $* " != *" $shot "* ]]; then continue; fi
  need=$frames; extra=""
  if [ "$mode" = mirror ]; then need=$((frames / 2 + 1)); extra="--mirror"; fi
  echo "== $shot: start $(date '+%H:%M:%S'), $need frames"
  HOME=/var/empty CFFIXED_USER_HOME=/var/empty "$B" -b --factory-startup --disable-autoexec "$MODEL" \
      --python render_set2.py -- --shot "$shot" --frames "$frames" --only "1-$need" --out "anim2/$shot" --res "$res" \
      --samples 320 --noise 0.015 2>&1 \
      | grep --line-buffered -E "\[BH\] frame (1|[0-9]*0)/|Error|Traceback|line [0-9]"
  have=$(ls "anim2/$shot" 2>/dev/null | grep -c '^f[0-9]*\.png$')
  if [ "$have" -ne "$need" ]; then
    echo "== $shot: FAILED, $have of $need frames are there; no clip made"; continue
  fi
  ok=1
  if [ "$giffps" != 24 ]; then
    "$PY" make_gif.py "anim2/$shot" "gif2/${name}_24fps" --fps 24 --width "$gifw" --bloom 0.12 --no-mp4 $extra || ok=0
  fi
  "$PY" make_gif.py "anim2/$shot" "gif2/$name" --fps 24 --gif-fps "$giffps" --width "$gifw" --bloom 0.12 $extra || ok=0
  if [ $ok = 1 ]; then echo "== $shot: done $(date '+%H:%M:%S')"; else echo "== $shot: FAILED in make_gif.py"; fi
done
echo "== all: end $(date '+%H:%M:%S')"
