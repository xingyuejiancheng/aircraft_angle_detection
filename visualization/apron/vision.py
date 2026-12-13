"""LiDAR-directed image patches. Calibration applies only to the apron rig."""

import math
import numpy as np

FOCAL = 320 / math.tan(1.05 / 2)
THRESHOLD = 0.70


def boxes(x, y, yaw):
    a = math.radians(yaw)
    for side in (-0.425, 0.425):
        depth = x - side * math.sin(a)
        if depth < 0.5:
            return
        scale = FOCAL / depth
        u = 320 - (y + side * math.cos(a)) * scale
        v = 180 + 0.55 * scale
        w = (0.31 + 0.4 * abs(math.sin(a))) * scale / 2
        h = 0.365 * scale
        yield tuple(round(i) for i in (u - w, v - h, u + w, v + h))


def features(image, box):
    x, y, r, b = box
    if (
        r - x < 10
        or b - y < 16
        or x < 0
        or y < 0
        or r > image.width
        or b > image.height
        or r <= x
        or b <= y
    ):
        return None
    patch = image.crop(box).convert("L").resize((12, 16))
    return np.asarray(patch, dtype=float).flatten() / 255.0


def score(image, box, weights):
    f = features(image, box)
    return probability(f, weights)


def descriptor(f):
    # Vertically illuminated tread versus a flat rectangular silhouette.
    grid = f.reshape(16, 12)
    tread = grid[2:14, 4:8].mean(axis=1)
    return np.r_[f, 24 * (tread - tread.mean()), 25 * np.std(tread), 1.0]


def probability(f, weights):
    if f is None or np.std(f) < 0.06 or np.std(f.reshape(16, 12).mean(axis=1)) < 0.025:
        return 0.0
    return float(1 / (1 + np.exp(-np.clip(descriptor(f) @ weights, -40, 40))))
