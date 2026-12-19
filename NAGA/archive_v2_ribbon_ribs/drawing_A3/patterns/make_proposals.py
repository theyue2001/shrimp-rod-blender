#!/usr/bin/env python3
"""Flat design proposals for the artwork on the blank of the NAGA v2 custom rod.

Requested 2026-12-19: "現在目前只有後面有設計，前面有一點空，你也幫我根據竿子的風格進行設計",
then "你可以先產出設計圖給我，如果我說可以你再貼上3d就好" and
"或是可以將現有的貼圖整個加長，不要那麼短".

So this script only draws.  Nothing here touches the .blend or the renders; the chosen
proposal is put on the model afterwards with render_custom.py.

Every proposal is built from the customer's own strip 01 (blank_pattern_01.png); nothing is
redrawn.  The braid in that strip repeats every 115 px (column mismatch 1.9 / 255 against
33 for unrelated columns), so it can be

  * made longer by inserting more periods (ribbon width and angle stay as drawn), and
  * made shorter by taking periods out (for the smaller echoes at the joints).

Output (folder proposals/ next to this file):
  blank_proposals.png      the sheet to show
  art_long.png             strip 01 with 17 extra periods (proposal A / C, butt section)
  art_echo_1..3.png        strip 01 with 1 / 2 / 3 periods removed (proposal B / C, joints)
  art_gold_*.png           the same strips recoloured, gold ribbons on the green ground (proposal D,
                           asked for after the first sheet: "幫我新增一版綠色底搭配金色紋路")

Run with any Python that has numpy and pillow:
  python make_proposals.py
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "blank_pattern_01.png")
RENDER = os.path.join(HERE, "..", "renders", "naga_v2_custom_p01_full.png")
OUT = os.path.join(HERE, "proposals")

FONT_BOLD = "/System/Library/Fonts/STHeiti Medium.ttc"
FONT_REG = "/System/Library/Fonts/STHeiti Light.ttc"

# --- the model, read from naga_v2_custom.blend (mm, tip of the blank at x = 0) ---------------
R_REF_BUTT = 2.5                      # radius the artwork is scaled to on the butt section
FERRULE_RINGS = ((596.4, 597.0, 2.76), (598.4, 600.2, 2.92))
JOINTS = (439.0, 342.0, 227.0)        # centre of the wide ring of each joint, handle end first
X_FERRULE = 600.0
R_FERRULE = 3.0
EXTRA_PERIODS = 17                    # proposal A: 62 mm -> 148 mm

# the `full` render: orthographic, 3840 px across 802.204 mm, centred on x = 385.67
FULL_SCALE = 3840 / 802.2039794921875
FULL_X0 = 385.67 - 802.2039794921875 / 2


def radius(x):
    return 0.7 + 0.003 * np.asarray(x, dtype=np.float64)


def joint_rings(c):
    r = float(radius(c))
    return ((c - 1.2, c + 1.2, r + 0.32), (c + 2.0, c + 2.7, r + 0.22))


# --- lengthening and shortening the strip ----------------------------------------------------
def column_error(a, x1, x2, w=8):
    return float(np.abs(a[:, x1 - w:x1 + w] - a[:, x2 - w:x2 + w]).mean())


def best_pair(a, x_range, p_range):
    best = None
    for x1 in range(*x_range):
        for p in range(*p_range):
            if x1 + p + 8 >= a.shape[1]:
                break
            e = column_error(a, x1, x1 + p)
            if best is None or e < best[0]:
                best = (e, x1, p)
    return best


def add_periods(a, n, fade=6):
    err, x1, p = best_pair(a, (1000, 1200), (100, 130))
    x2 = x1 + p
    img = np.concatenate([a[:, :x2]] + [a[:, x1:x2]] * n + [a[:, x2:]], axis=1)
    w = np.linspace(1, 0, fade + 2)[1:-1][None, :, None]
    for k in range(n):                      # soften each joint with what originally followed x2
        s = x2 + k * p
        img[:, s:s + fade] = w * a[:, x2:x2 + fade] + (1 - w) * img[:, s:s + fade]
    return img, (err, x1, p)


def remove_periods(a, k, fade=6):
    """Take k periods out of the braid, keeping both ends of the strip as drawn."""
    err, x1, p = best_pair(a, (880, 1010), (k * 108, k * 128))
    img = np.concatenate([a[:, :x1], a[:, x1 + p:]], axis=1)
    w = np.linspace(1, 0, fade + 2)[1:-1][None, :, None]
    img[:, x1:x1 + fade] = w * a[:, x1:x1 + fade] + (1 - w) * img[:, x1:x1 + fade]
    return img, (err, x1, p)


# --- drawing the rod flat ---------------------------------------------------------------------
GOLD_V = (-1.0, -0.62, -0.25, 0.35, 1.0)
GOLD_C = ((128, 94, 40), (255, 236, 176), (214, 168, 84), (160, 116, 50), (92, 64, 24))
BODY = np.array((4.0, 4.0, 4.0))
# ground of the green / gold version.  First sheet had (5, 100, 54); the customer: "我底色要深綠色，
# 現在綠色太淺了".  This is close to the mid tone of the model's own pearl-green blank (6, 44, 28).
GREEN = np.array((4.0, 54.0, 31.0))
# ribbon brightness in the strip (max channel, 0..1) -> gold; the strip's own gold hairlines are
# its brightest pixels and come out as the palest gold
TONE_T = (0.0, 0.15, 0.37, 0.60, 0.88, 1.0)
TONE_C = ((110, 78, 30), (128, 92, 36), (196, 150, 68), (228, 186, 102), (250, 228, 164), (255, 242, 196))


def gold(v):
    return np.stack([np.interp(v, GOLD_V, [c[i] for c in GOLD_C]) for i in range(3)], axis=-1)


def lacquer(v, body=BODY, level=150.0):
    """gloss lacquer with the one thin line of light near the top edge"""
    line = np.exp(-((v + 0.80) / 0.05) ** 2) * level
    round_off = 0.72 + 0.28 * np.sqrt(np.clip(1 - v * v, 0, 1))      # a little darker towards the edges
    return np.maximum(body * round_off[..., None], line[..., None])


def gold_on_green(art):
    """The same ribbons in gold, with an alpha so they can sit on a coloured ground."""
    t = art.max(axis=2) / 255.0
    rgb = np.stack([np.interp(t, TONE_T, [c[i] for c in TONE_C]) for i in range(3)], axis=-1)
    a = np.clip((t - 0.05) / (0.22 - 0.05), 0, 1)
    a = a * a * (3 - 2 * a)
    return rgb, a


def flat(rgb, a, ground):
    return rgb * a[..., None] + ground * (1 - a[..., None])


def sample(art, col, row):
    """bilinear; col / row in pixel units, outside = black"""
    h, w, _ = art.shape
    ok = (col >= 0) & (col <= w - 1) & (row >= 0) & (row <= h - 1)
    col = np.clip(col, 0, w - 1.001)
    row = np.clip(row, 0, h - 1.001)
    c0 = np.floor(col).astype(int)
    r0 = np.floor(row).astype(int)
    fc = (col - c0)[..., None]
    fr = (row - r0)[..., None]
    out = (art[r0, c0] * (1 - fc) + art[r0, c0 + 1] * fc) * (1 - fr) + \
          (art[r0 + 1, c0] * (1 - fc) + art[r0 + 1, c0 + 1] * fc) * fr
    return out * ok[..., None]


def rod_layer(x_left, width, half, scale, placements, rings=True, ferrule=True, ss=4, x_clip=None, body=BODY):
    """The blank between x_left and x_left + width / scale as RGB + alpha (floats).

    placements: (art, x_edge, r_ref[, art_alpha]) - right edge of the picture and the radius it is
    scaled to.  Without an alpha the picture is on black and is laid on by "lighten".
    x_clip: only this x range is drawn (the rest stays transparent)."""
    x = x_left + (np.arange(width * ss) + 0.5) / (scale * ss)
    z = ((np.arange(2 * half * ss) + 0.5) / ss - half) / scale          # mm, down positive
    xx, zz = np.meshgrid(x, z)
    rgb = np.zeros(xx.shape + (3,))
    alpha = np.zeros(xx.shape)

    r = radius(xx)
    v = zz / r
    blank = (np.abs(v) <= 1) & (xx >= 0) & (xx <= 601.5)
    rgb[blank] = lacquer(v[blank], body, level=0.0)
    alpha[blank] = 1
    for art, x_edge, r_ref, *rest in placements:
        h, w, _ = art.shape
        length = w * 2 * r_ref / h
        col = (xx - (x_edge - length)) / length * w - 0.5
        row = (v * 0.5 + 0.5) * h - 0.5
        pic = sample(art, col, row) * blank[..., None]
        if rest:
            a = sample(rest[0][..., None], col, row) * blank[..., None]
            rgb = pic * a + rgb * (1 - a)
        else:
            rgb = np.maximum(rgb, pic)
    rgb[blank] = np.maximum(rgb[blank], lacquer(v[blank], body * 0.0))       # the line of light on top
    if ferrule:
        vf = zz / R_FERRULE
        m = (np.abs(vf) <= 1) & (xx >= X_FERRULE)
        rgb[m] = lacquer(vf[m])
        alpha[m] = 1
    if rings:
        bars = list(FERRULE_RINGS)
        for c in JOINTS:
            bars += joint_rings(c)
        for xa, xb, rr in bars:
            vr = zz / rr
            m = (np.abs(vr) <= 1) & (xx >= xa) & (xx <= xb)
            rgb[m] = gold(vr[m])
            alpha[m] = 1
    if x_clip is not None:
        alpha = alpha * ((xx >= x_clip[0]) & (xx <= x_clip[1]))
    hh, ww = 2 * half, width
    rgb = (rgb * alpha[..., None]).reshape(hh, ss, ww, ss, 3).mean(axis=(1, 3))
    alpha = alpha.reshape(hh, ss, ww, ss).mean(axis=(1, 3))
    return rgb, alpha


def over(dst, rgb, alpha, left, top):
    h, w = alpha.shape
    region = dst[top:top + h, left:left + w]
    region[:] = rgb + region * (1 - alpha[..., None])


# --- the sheet --------------------------------------------------------------------------------
PAGE = (222, 223, 226)
INK = (22, 22, 24)
GREY = (96, 98, 104)
BAND = np.array((17.0, 17.0, 19.0))
MAG = 16.0                         # px per mm in the enlarged views
MARGIN = 80
WIDTH = 3840 + 2 * MARGIN


def font(size, bold=False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)


def overview(render, placements, repaint, body=BODY):
    """The whole rod at true proportions: the real render, with the listed x ranges of the blank
    repainted flat (black lacquer + the proposed artwork)."""
    half = 96
    img = render[240 - half:240 + half].copy()
    bg = render[40:60, 600:900].reshape(-1, 3).mean(axis=0)
    for xa, xb in repaint:
        pa = int(np.floor((xa - FULL_X0) * FULL_SCALE))
        pb = int(np.ceil((xb - FULL_X0) * FULL_SCALE))
        rgb, alpha = rod_layer(FULL_X0 + pa / FULL_SCALE, pb - pa, half, FULL_SCALE, placements,
                               rings=False, ferrule=False, x_clip=(xa, xb), body=body)
        # wipe what the render shows there (the rod is at most 3 mm thick), then draw
        rows = slice(half - 16, half + 16)
        cover = ((np.arange(pa, pb) + 0.5) / FULL_SCALE + FULL_X0 >= xa) & \
                ((np.arange(pa, pb) + 0.5) / FULL_SCALE + FULL_X0 <= xb)
        img[rows, pa:pb][:, cover] = bg
        over(img, rgb, alpha, pa, 0)
    return img


def window(xa, xb, placements, dims, half=92, body=BODY):
    """Enlarged piece of the blank with a dimension line under each picture."""
    width = int(round((xb - xa) * MAG))
    band = np.tile(BAND, (2 * half, width, 1))
    rgb, alpha = rod_layer(xa, width, half, MAG, placements, ss=3, body=body)
    over(band, rgb, alpha, 0, 0)
    im = Image.fromarray(band.clip(0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    f = font(24)
    for x0, x1, text in dims:
        p0, p1 = (x0 - xa) * MAG, (x1 - xa) * MAG
        y = 2 * half - 22
        col = (150, 152, 158)
        d.line((p0, y, p1, y), fill=col, width=2)
        d.line((p0, y - 9, p0, y + 9), fill=col, width=2)
        d.line((p1, y - 9, p1, y + 9), fill=col, width=2)
        tw = d.textlength(text, font=f)
        cx = (p0 + p1) / 2
        d.rectangle((cx - tw / 2 - 10, y - 15, cx + tw / 2 + 10, y + 15), fill=tuple(int(c) for c in BAND))
        d.text((cx, y), text, font=f, fill=(206, 208, 214), anchor="mm")
    return im


def length_of(art, r_ref):
    return art.shape[1] * 2 * r_ref / art.shape[0]


def main():
    os.makedirs(OUT, exist_ok=True)
    art = np.asarray(Image.open(ART).convert("RGB")).astype(np.float64)
    render = np.asarray(Image.open(RENDER).convert("RGB")).astype(np.float64)

    long_art, info = add_periods(art, EXTRA_PERIODS)
    print("[DESIGN] long: +%d periods of %d px at column %d (mismatch %.2f) -> %d px" %
          (EXTRA_PERIODS, info[2], info[1], info[0], long_art.shape[1]))
    echoes = []
    for k in (1, 2, 3):
        e, info = remove_periods(art, k)
        echoes.append(e)
        print("[DESIGN] echo %d: %d px removed at column %d (mismatch %.2f) -> %d px" %
              (k, info[2], info[1], info[0], e.shape[1]))
    Image.fromarray(long_art.clip(0, 255).astype(np.uint8)).save(os.path.join(OUT, "art_long.png"))
    for k, e in enumerate(echoes, 1):
        Image.fromarray(e.clip(0, 255).astype(np.uint8)).save(os.path.join(OUT, "art_echo_%d.png" % k))

    edge_butt = FERRULE_RINGS[0][0]
    butt_now = (art, edge_butt, R_REF_BUTT)
    butt_long = (long_art, edge_butt, R_REF_BUTT)
    joints = []
    for c, e in zip(JOINTS, echoes):
        edge = c - 1.2
        joints.append((e, edge, float(radius(edge))))

    def dim(p):
        length = length_of(p[0], p[2])
        return (p[1] - length, p[1], "%.0f mm" % length)

    def golden(p, name):
        rgb, a = gold_on_green(p[0])
        Image.fromarray(flat(rgb, a, GREEN).clip(0, 255).astype(np.uint8)).save(os.path.join(OUT, name))
        return (rgb, p[1], p[2], a)

    golden(butt_now, "art_gold_01.png")
    g_long = golden(butt_long, "art_gold_long.png")
    g_joints = [golden(p, "art_gold_echo_%d.png" % k) for k, p in enumerate(joints, 1)]

    for name, p in (("now", butt_now), ("long", butt_long), ("echo 1", joints[0]), ("echo 2", joints[1]), ("echo 3", joints[2])):
        x0, x1, text = dim(p)
        print("[DESIGN] %-7s x %.1f .. %.1f  %s  (scaled to diameter %.2f)" % (name, x0, x1, text, 2 * p[2]))

    sections = [(0.0, JOINTS[2] - 1.25), (JOINTS[2] + 2.75, JOINTS[1] - 1.25), (JOINTS[1] + 2.75, JOINTS[0] - 1.25)]
    butt = (JOINTS[0] + 2.75, edge_butt - 0.05)
    # the bit of blank that shows between the two rings of each joint and of the ferrule
    slots = [(c + 1.22, c + 1.98) for c in JOINTS] + [(FERRULE_RINGS[0][1] + 0.02, FERRULE_RINGS[1][0] - 0.02)]
    lens = [dim(p)[2] for p in joints]

    W_BUTT = (432.0, 606.0)
    W_J = [(dim(p)[0] - 6.0, p[1] + 7.0) for p in joints]
    blocks = [
        dict(tag="現況", title="目前的樣子",
             text="圖案 %s，只在握把前面一小段；尾節還有 93 mm 是空的，前面三節沒有圖案。" % dim(butt_now)[2],
             over=([butt_now], []),
             rows=[[("尾節（握把前面這一節）", W_BUTT, [butt_now], [dim(butt_now)])]]),
        dict(tag="A", title="加長",
             text="同一款編織多編 %d 格，緞帶的粗細和角度不變，不是把圖拉長；從握把一路鋪到第一個接頭前，"
                  "%s → %s。" % (EXTRA_PERIODS, dim(butt_now)[2], dim(butt_long)[2]),
             over=([butt_long], [butt]),
             rows=[[("尾節（握把前面這一節）", W_BUTT, [butt_long], [dim(butt_long)])]]),
        dict(tag="B", title="節節呼應",
             text="尾節維持原本的 %s；前面三個接頭各加一段同款編織，越往竿尖越短、越細：%s / %s / %s。"
                  % ((dim(butt_now)[2],) + tuple(lens)),
             over=([butt_now] + joints, [butt] + sections),
             rows=[[("尾節", (dim(butt_now)[0] - 6.0, 606.0), [butt_now], [dim(butt_now)]),
                    ("第一接頭", W_J[0], joints, [dim(joints[0])]),
                    ("第二接頭", W_J[1], joints, [dim(joints[1])]),
                    ("第三接頭（最靠竿尖）", W_J[2], joints, [dim(joints[2])])]]),
        dict(tag="C", title="加長＋節節呼應",
             text="A 和 B 一起用：尾節鋪滿 %s，前面三個接頭各有一段 %s / %s / %s。"
                  % ((dim(butt_long)[2],) + tuple(lens)),
             over=([butt_long] + joints, [butt] + sections),
             rows=[[("尾節（握把前面這一節）", W_BUTT, [butt_long], [dim(butt_long)])],
                   [("第一接頭", W_J[0], joints, [dim(joints[0])]),
                    ("第二接頭", W_J[1], joints, [dim(joints[1])]),
                    ("第三接頭（最靠竿尖）", W_J[2], joints, [dim(joints[2])])]]),
        dict(tag="D", title="深綠底金紋",
             text="整支竿身改成深綠色底，緞帶改成金色。排法先用 C：尾節 %s，前面三個接頭 %s / %s / %s。"
                  % ((dim(butt_long)[2],) + tuple(lens)),
             body=GREEN,
             over=([g_long] + g_joints, [butt] + sections + slots),
             rows=[[("尾節（握把前面這一節）", W_BUTT, [g_long], [dim(g_long)])],
                   [("第一接頭", W_J[0], g_joints, [dim(g_joints[0])]),
                    ("第二接頭", W_J[1], g_joints, [dim(g_joints[1])]),
                    ("第三接頭（最靠竿尖）", W_J[2], g_joints, [dim(g_joints[2])])]]),
    ]

    # pass 1: build the pictures, pass 2: place them
    y = 250
    plan = []
    for b in blocks:
        b["y"] = y
        y += 118
        plan.append(("img", MARGIN, y, Image.fromarray(overview(render, *b["over"], body=b.get("body", BODY)).clip(0, 255).astype(np.uint8)),
                     "整支竿（實際比例）"))
        y += 192 + 52
        for row in b["rows"]:
            x = MARGIN
            for cap, (xa, xb), placements, dims in row:
                im = window(xa, xb, placements, dims, body=b.get("body", BODY))
                plan.append(("img", x, y, im, cap + "　放大 %.1f 倍" % (MAG / FULL_SCALE)))
                x += im.width + 46
            y += 184 + 52
        y += 46
    height = y + 200

    page = Image.new("RGB", (WIDTH, height), PAGE)
    d = ImageDraw.Draw(page)
    d.text((MARGIN, 62), "NAGA 竿身圖案　加長與前段設計提案", font=font(64, True), fill=INK)
    d.text((MARGIN, 152), "平面設計稿，還沒有貼到 3D。圖案全部取自你的 01 設計稿，沒有重畫。"
           "左邊是竿尖，右邊是握把。", font=font(32), fill=GREY)
    d.text((WIDTH - MARGIN, 96), "2026-12-19", font=font(32), fill=GREY, anchor="rm")
    for b in blocks:
        y0 = b["y"]
        d.line((MARGIN, y0 - 24, WIDTH - MARGIN, y0 - 24), fill=(180, 182, 188), width=2)
        tw = d.textlength(b["tag"], font=font(56, True))
        d.text((MARGIN, y0 + 40), b["tag"], font=font(56, True), fill=INK, anchor="lm")
        d.text((MARGIN + tw + 26, y0 + 40), b["title"], font=font(44, True), fill=INK, anchor="lm")
        tw2 = d.textlength(b["title"], font=font(44, True))
        d.text((MARGIN + tw + 26 + tw2 + 40, y0 + 42), b["text"], font=font(32), fill=GREY, anchor="lm")
    for _, x, y0, im, cap in plan:
        d.text((x, y0 - 12), cap, font=font(26), fill=GREY, anchor="ls")
        page.paste(im, (x, y0))
    d.line((MARGIN, height - 200, WIDTH - MARGIN, height - 200), fill=(180, 182, 188), width=2)
    d.text((MARGIN, height - 146), "B、C 的前三節底色會和尾節一樣改成亮黑，圖案才看得清楚；現在是深綠珠光。"
           "A 的長度可以任意調，每多編一格是 5.1 mm。", font=font(32), fill=GREY, anchor="lm")
    d.text((MARGIN, height - 92), "D 的深綠底金紋也可以配 A 或 B 的排法；金色是用原圖緞帶的明暗換色，"
           "原本的金色細邊變成最亮的淺金。", font=font(32), fill=GREY, anchor="lm")
    path = os.path.join(OUT, "blank_proposals.png")
    page.save(path)
    print("[DESIGN] sheet %dx%d -> %s" % (WIDTH, height, os.path.relpath(path, HERE)))


if __name__ == "__main__":
    main()
