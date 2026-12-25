"""Cut the looping clips of the second set into one film, with the name at the end.

    python make_film.py                                  gif2/ladon_film.mp4: 1200x1500, 24 a second, 18 s, no sound
    python make_film.py --no-name                        the same cut, the name beat left out
    python make_film.py --sheet preview/film_sheet.jpg   no film: a sheet of small pictures, one every half second
    python make_film.py --sheet x.jpg --span 200 290 --step 4      the sheet for a part of the film, closer together

It reads the rendered frames (anim2/<shot>/f0001.png ..., from render_anim2.sh), not the MP4s, so nothing is encoded
twice, and puts the glow of the stills on every frame, as make_gif.py does.  Needs numpy, Pillow and ffmpeg: on PATH,
or its path in the environment variable FFMPEG.

The cut.  The author asked on 2026-12-25 for the five clips in one film with the name in it; after the first cut
(name between the third and fourth clip, short plain dissolves) he pointed at the name beat and said it can go to the
end, and asked for "a little transition" between the shots.  The order of the clips and how the transition looks are
Claude's.
  - Every clip plays its loop once.  Between two clips the picture goes out of focus, changes, and comes back into
    focus (MIX frames, half before the cut and half after); a clip runs on round its loop under it, so no frame is lost.
  - The film opens out of black and out of focus.
  - After the last clip the same shot goes out of focus and dims, LADON / YUE. comes up small in the middle as on the
    cover, and the picture goes to black.
"""
import argparse
import functools
import os
import subprocess

import numpy as np
from PIL import Image, ImageDraw

from make_frames import font, lens
from make_frames2 import BLOOM, INK, halo, signature

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, LOOP = 24, 72                          # every clip is one loop of 72 frames
ORDER = ["scales", "ridge", "band", "exploded", "hero"]     # close-ups, how it comes apart, the whole handle; the name stands on the last
MIX = 20                                    # frames of a transition, half before the cut and half after
MIX_BLUR, MIX_DIM = 34.0, 0.9               # at its middle: Gaussian sigma in px on the 1200 px frame, brightness
END = 80                                    # frames of the name beat after the last clip
BLUR, DIM = 42.0, 0.5                       # under the name: sigma as above, brightness
DEFOCUS = 22                                # the last clip goes out of focus over the first frames of the beat
NAME_ON, RAMP = 12, 14                      # the name comes from frame 12 of the beat, over 14 frames, and stays
NAME_SIZE = 1.7                             # the name, times its proportion on the cover
FOCUS_IN, OPEN_BLUR = 14, 24.0              # the opening: frames until the first clip is sharp, and the sigma it starts from
FADE_IN, FADE_OUT = 8, 18                   # from black at the start, to black at the end


def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3.0 - 2.0 * x)


@functools.lru_cache(maxsize=100)
def frame(shot, i):
    """Frame i of a clip's loop (any integer: it goes round), with the glow of the stills."""
    img = Image.open(os.path.join(HERE, "anim2", shot, "f%04d.png" % (i % LOOP + 1))).convert("RGB")
    return np.asarray(lens(img, BLOOM, 0.0))


def resized(a, size, how):
    return np.stack([np.asarray(Image.fromarray(np.ascontiguousarray(a[..., c])).resize(size, how))
                     for c in range(3)], axis=2)


def gauss(a, sigma):
    """Gaussian blur of a float picture; kept in float, so the dark backdrop does not come out in steps.
    A wide blur is worked on a reduced copy."""
    if sigma < 0.3:
        return a
    h, w = a.shape[:2]
    s = max(1, int(sigma / 4))
    b = resized(a, (w // s, h // s), Image.BOX) if s > 1 else a
    sg = sigma / s
    r = int(3 * sg + 0.5)
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sg) ** 2).astype(np.float32)
    k /= k.sum()
    for axis in (0, 1):
        pad = [(0, 0)] * 3
        pad[axis] = (r, r)
        p = np.pad(b, pad, mode="edge")
        out = np.zeros_like(b)
        for j, kv in enumerate(k):
            cut = [slice(None)] * 3
            cut[axis] = slice(j, j + b.shape[axis])
            out += kv * p[tuple(cut)]
        b = out
    return resized(b, (w, h), Image.BICUBIC) if s > 1 else b


def soften(a, sigma, gain, seed):
    """A float picture out of focus by sigma (px on the 1200 px frame) and dimmed to gain."""
    sigma = sigma * a.shape[1] / 1200.0
    if sigma < 0.3:
        return a * gain
    a = gauss(a, sigma) * gain
    # the blur takes the render's own grain away; a little goes back, or the dark backdrop shows bands
    rng = np.random.default_rng(1000 + seed)
    return a + rng.normal(0.0, 1.2 * min(1.0, sigma / 6.0), a.shape[:2]).astype(np.float32)[..., None]


class Film:
    def __init__(self, name=True):
        self.name = name
        self.shots = list(ORDER)
        self.last = len(self.shots) * LOOP          # the frame the name beat starts at
        self.total = self.last + (END if name else 0)
        self.cuts = [k * LOOP for k in range(1, len(self.shots))]
        self.plate = None

    def name_plate(self, size):
        if self.plate is None:
            layer = Image.new("RGBA", size, (0, 0, 0, 0))
            signature(layer, NAME_SIZE * size[0] / 2134.0)
            plate = Image.new("RGBA", size, (0, 0, 0, 0))
            plate.alpha_composite(halo(layer, 14 * size[0] / 1200.0, 0.8))
            plate.alpha_composite(layer)
            a = np.asarray(plate).astype(np.float32)
            self.plate = a[..., :3], a[..., 3:] / 255.0
        return self.plate

    def clip(self, k, t):
        """Clip k at film frame t, as a float picture (before and after its own three seconds it goes round its loop)."""
        return frame(self.shots[k], t - k * LOOP).astype(np.float32)

    def picture(self, t):
        a = None
        for j, c in enumerate(self.cuts):
            x = (t - (c - MIX / 2.0) + 0.5) / MIX
            if 0.0 < x < 1.0:
                # out of focus first, the change in the middle half while both are soft, then back into focus
                w = ease((x - 0.25) / 0.5)
                soft = float(np.sin(np.pi * x))
                a = (1.0 - w) * self.clip(j, t) + w * self.clip(j + 1, t)
                a = soften(a, MIX_BLUR * soft, 1.0 - (1.0 - MIX_DIM) * soft, t)
        if a is None:
            a = self.clip(min(t // LOOP, len(self.shots) - 1), t)
        if t < FOCUS_IN:
            a = soften(a, OPEN_BLUR * (1.0 - ease((t + 1.0) / FOCUS_IN)), 1.0, t)
        if self.name and t >= self.last:
            u = t - self.last
            f = ease((u + 1.0) / DEFOCUS)
            a = soften(a, BLUR * f, 1.0 - (1.0 - DIM) * f, t)
            n = ease((u - NAME_ON) / float(RAMP))
            if n > 0:
                rgb, alpha = self.name_plate((a.shape[1], a.shape[0]))
                a = a * (1.0 - alpha * n) + rgb * alpha * n
        a = a * ease((t + 1.0) / FADE_IN) * ease((self.total - t) / float(FADE_OUT))
        return np.clip(a + 0.5, 0, 255).astype(np.uint8)


def sheet(film, path, first, last, step, cols=8, width=300):
    """Small pictures in rows, each with its time, to check a cut without encoding it."""
    times = list(range(first, last, step))
    h = width * 5 // 4
    rows = (len(times) + cols - 1) // cols
    out = Image.new("RGB", (cols * width, rows * h), (0, 0, 0))
    d = ImageDraw.Draw(out)
    f = font(15, 500, 108)
    for n, t in enumerate(times):
        x, y = n % cols * width, n // cols * h
        out.paste(Image.fromarray(film.picture(t)).resize((width, h), Image.LANCZOS), (x, y))
        d.text((x + 8, y + 8), "%.2f s" % (t / float(FPS)), font=f, fill=INK[:3])
    os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
    out.save(path, quality=90)
    print("%s  %d pictures" % (path, len(times)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "gif2", "ladon_film.mp4"))
    ap.add_argument("--no-name", action="store_true")
    ap.add_argument("--sheet")
    ap.add_argument("--span", type=int, nargs=2)
    ap.add_argument("--step", type=int, default=12)
    a = ap.parse_args()
    film = Film(not a.no_name)
    if a.sheet:
        first, last = a.span or (0, film.total)
        sheet(film, a.sheet, first, min(last, film.total), a.step)
        return
    first = film.picture(0)
    h, w = first.shape[:2]
    os.makedirs(os.path.dirname(os.path.abspath(a.out)) or ".", exist_ok=True)
    # the same encoder settings as make_gif.py, so the film matches the single clips
    ff = subprocess.Popen([os.environ.get("FFMPEG") or "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo",
                           "-pix_fmt", "rgb24", "-s", "%dx%d" % (w, h), "-framerate", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "slow", "-crf", "15", "-pix_fmt", "yuv420p",
                           "-movflags", "+faststart", a.out], stdin=subprocess.PIPE)
    for t in range(film.total):
        ff.stdin.write((first if t == 0 else film.picture(t)).tobytes())
        if t % 48 == 47:
            print("frame %d / %d" % (t + 1, film.total), flush=True)
    ff.stdin.close()
    if ff.wait():
        raise SystemExit("ffmpeg failed")
    print("%s  %.1f s  %.1f MB" % (a.out, film.total / float(FPS), os.path.getsize(a.out) / 1e6))


if __name__ == "__main__":
    main()
