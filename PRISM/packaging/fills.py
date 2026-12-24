"""Fill in the part of a picture that a vector piece will cover."""
import numpy as np
import cv2
from scipy import ndimage as ndi


def pushpull(img, known):
    """Fill the unknown pixels smoothly from the known ones (image pyramid, then a little diffusion)."""
    c = img * known[..., None]; w = known.astype(np.float32)
    levels = []
    while min(c.shape[:2]) > 2:
        levels.append((c, w))
        size = ((c.shape[1] + 1) // 2, (c.shape[0] + 1) // 2)
        c = cv2.resize(c, size, interpolation=cv2.INTER_AREA); w = cv2.resize(w, size, interpolation=cv2.INTER_AREA)
    up = c / np.maximum(w[..., None], 1e-6)
    for c, w in reversed(levels):
        up = cv2.resize(up, (c.shape[1], c.shape[0]), interpolation=cv2.INTER_LINEAR)
        k = np.clip(w * 4, 0, 1)[..., None]
        up = np.where(w[..., None] > 1e-6, c / np.maximum(w[..., None], 1e-6), up) * k + up * (1 - k)
    out = np.where(known[..., None], img, up)
    for _ in range(40):
        out = np.where(known[..., None], img, cv2.GaussianBlur(out, (0, 0), 1.5))
    return out


def nearest(img, known, soften=1.0):
    """Every unknown pixel takes the colour of the nearest known pixel, so that nothing leaks across a
    thin piece from one side to the other; the filled area is then smoothed by soften px."""
    _, (jy, jx) = ndi.distance_transform_edt(~known, return_indices=True)
    out = img[jy, jx]
    if soften:
        out = np.where(known[..., None], img, cv2.GaussianBlur(out, (0, 0), soften))
    return out
