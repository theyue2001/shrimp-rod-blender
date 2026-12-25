"""Turn a folder of animation frames (f0001.png ...) into a looping GIF and an MP4.

    python make_gif.py anim/sweep gif/naga180_light_sweep --fps 24 --width 1600

Writes <out>.gif (palette per clip, loops for ever) and <out>.mp4 (H.264, yuv420p, loops when the player loops).
--width scales the GIF only; the MP4 keeps the frame size.  --gif-fps N makes the GIF from every (fps / N)th frame and
plays it at N frames a second: the same clip in the same time, a smaller file, less smooth (the MP4 keeps every frame).
--no-mp4 writes the GIF only.
--dither picks the GIF dither (bayer is smaller,
sierra2_4a is smoother in dark gradients).  --bloom X first puts the glow of the stills on every frame
(make_frames.lens; the second set uses 0.12), so a clip looks like the picture it belongs to; needs numpy and Pillow.
--name puts LADON / YUE. in the middle of every frame, GIF and MP4 alike (make_frames2.name_plate).
--mirror: the folder holds the first half of a clip that runs out and back the same way (frames 1 .. n);
the clip plays 1 .. n and then n-1 .. 2, so 2n - 2 frames loop.  Needs ffmpeg: on PATH, or its path in the environment variable FFMPEG.
"""
import argparse
import glob
import os
import subprocess
import tempfile


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise SystemExit("ffmpeg failed:\n" + r.stderr[-1500:])


def staged(frames, bloom, mirror, folder, name=False):
    """The clip as ffmpeg reads it, in `folder`: the frames in playing order (mirror: out and back), with the lens
    glow of the stills if bloom > 0 and the name in the middle if asked."""
    paths = [os.path.abspath(p) for p in sorted(glob.glob(os.path.join(frames, "f[0-9]*.png")))]
    if bloom > 0 or name:
        from PIL import Image
        from make_frames import lens
        from make_frames2 import name_plate
        plate = None
        for i, path in enumerate(paths):
            img = Image.open(path).convert("RGB")
            if bloom > 0:
                img = lens(img, bloom, 0.0)
            if name:
                plate = plate or name_plate(img.size)
                img = Image.alpha_composite(img.convert("RGBA"), plate).convert("RGB")
            paths[i] = os.path.join(folder, "g%04d.png" % i)
            img.save(paths[i], compress_level=1)
    if mirror:
        paths += paths[-2:0:-1]
    for i, path in enumerate(paths, 1):
        os.symlink(path, os.path.join(folder, "f%04d.png" % i))
    return folder


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("frames")
    ap.add_argument("out")
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--width", type=int, default=1600)
    ap.add_argument("--gif-fps", type=int, default=0)
    ap.add_argument("--dither", default="sierra2_4a")
    ap.add_argument("--colors", type=int, default=256)
    ap.add_argument("--bloom", type=float, default=0.0)
    ap.add_argument("--mirror", action="store_true")
    ap.add_argument("--name", action="store_true")
    ap.add_argument("--no-mp4", action="store_true")
    a = ap.parse_args()
    ff = os.environ.get("FFMPEG") or "ffmpeg"
    tmp = tempfile.TemporaryDirectory() if a.bloom > 0 or a.mirror or a.name else None
    src = os.path.join(staged(a.frames, a.bloom, a.mirror, tmp.name, a.name) if tmp else a.frames, "f%04d.png")
    os.makedirs(os.path.dirname(os.path.abspath(a.out)) or ".", exist_ok=True)
    dither = "dither=bayer:bayer_scale=4" if a.dither == "bayer" else "dither=" + a.dither
    thin = ""
    if a.gif_fps and a.gif_fps != a.fps:
        if a.fps % a.gif_fps:
            raise SystemExit("--gif-fps must divide --fps (%d), or the steps are uneven" % a.fps)
        thin = "fps=%d," % a.gif_fps
    vf = ("%sscale=%d:-2:flags=lanczos,split[a][b];[a]palettegen=max_colors=%d:stats_mode=full[p];"
          "[b][p]paletteuse=%s:diff_mode=rectangle" % (thin, a.width, a.colors, dither))
    run([ff, "-y", "-loglevel", "error", "-framerate", str(a.fps), "-i", src, "-vf", vf, "-loop", "0", a.out + ".gif"])
    if not a.no_mp4:
        run([ff, "-y", "-loglevel", "error", "-framerate", str(a.fps), "-i", src, "-c:v", "libx264", "-preset", "slow",
             "-crf", "15", "-pix_fmt", "yuv420p", "-movflags", "+faststart", a.out + ".mp4"])
    if tmp:
        tmp.cleanup()
    for ext in (".gif",) if a.no_mp4 else (".gif", ".mp4"):
        print("%s  %.1f MB" % (a.out + ext, os.path.getsize(a.out + ext) / 1e6))


if __name__ == "__main__":
    main()
