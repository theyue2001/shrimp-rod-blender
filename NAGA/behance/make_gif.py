"""Turn a folder of animation frames (f0001.png ...) into a looping GIF and an MP4.

    python make_gif.py anim/sweep gif/naga180_light_sweep --fps 24 --width 1600

Writes <out>.gif (palette per clip, loops for ever) and <out>.mp4 (H.264, yuv420p, loops when the player loops).
--width scales the GIF only; the MP4 keeps the frame size.  --dither picks the GIF dither (bayer is smaller,
sierra2_4a is smoother in dark gradients).  Needs ffmpeg on PATH.
"""
import argparse
import os
import subprocess


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise SystemExit("ffmpeg failed:\n" + r.stderr[-1500:])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("frames")
    ap.add_argument("out")
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--width", type=int, default=1600)
    ap.add_argument("--dither", default="sierra2_4a")
    ap.add_argument("--colors", type=int, default=256)
    a = ap.parse_args()
    src = os.path.join(a.frames, "f%04d.png")
    os.makedirs(os.path.dirname(os.path.abspath(a.out)) or ".", exist_ok=True)
    dither = "dither=bayer:bayer_scale=4" if a.dither == "bayer" else "dither=" + a.dither
    vf = ("scale=%d:-2:flags=lanczos,split[a][b];[a]palettegen=max_colors=%d:stats_mode=full[p];"
          "[b][p]paletteuse=%s:diff_mode=rectangle" % (a.width, a.colors, dither))
    run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(a.fps), "-i", src, "-vf", vf, "-loop", "0", a.out + ".gif"])
    run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(a.fps), "-i", src, "-c:v", "libx264", "-preset", "slow",
         "-crf", "15", "-pix_fmt", "yuv420p", "-movflags", "+faststart", a.out + ".mp4"])
    for ext in (".gif", ".mp4"):
        print("%s  %.1f MB" % (a.out + ext, os.path.getsize(a.out + ext) / 1e6))


if __name__ == "__main__":
    main()
