"""Train logistic wheel verifier on rendered crops. Split before augmentation."""

import json
import sys
from pathlib import Path
import numpy as np
from PIL import Image
from vision import THRESHOLD, boxes, features, probability, descriptor

rng = np.random.default_rng(241)
train, test = [], []
for path in sorted(Path(sys.argv[1]).glob("*.png")):
    angle = int(path.stem)
    split = test if angle % 10 == 0 else train
    image = Image.open(path)
    for box in boxes(5, 0, angle):
        for dx, dy in [(0, 0), (0, -105), (145, -20), (-145, 0), (0, 75), (180, -90)]:
            for _ in range((36 if not dx and not dy else 12) if split is train else 1):
                offsets = (
                    rng.integers(-2, 3, 4) if split is train else np.zeros(4, dtype=int)
                )
                shifted = tuple(np.array(box) + [dx, dy, dx, dy] + offsets)
                f = features(image, shifted)
                if f is None:
                    continue
                if split is train:
                    f = np.clip(
                        f * rng.uniform(0.7, 1.25)
                        + rng.normal(0, 0.012, f.shape)
                        + rng.uniform(-0.06, 0.06),
                        0,
                        1,
                    )
                split.append((np.r_[f, 1.0], int(dx == dy == 0)))
for gray in np.linspace(0, 1, 15):
    train.append((np.r_[np.full(192, gray), 1.0], 0))
for width in range(2, 13):
    for i in range(10):
        strip = np.full((16, 12), rng.uniform(0.35, 0.85))
        start = (12 - width) // 2
        strip[:, start : start + width] = rng.uniform(0.01, 0.16)
        train.append((np.r_[strip.flatten(), 1.0], 0))
for _ in range(360):
    patch = np.full((16, 12), rng.uniform(0.4, 0.85))
    x, y = rng.integers(0, 4, 2)
    patch[y : 16 - y, x : 12 - x] = rng.uniform(0.02, 0.17)
    train.append((np.r_[patch.flatten(), 1.0], 0))
X, y = map(np.array, zip(*train))
X = np.array([descriptor(v[:-1]) for v in X])
w = np.zeros(X.shape[1])
for _ in range(1500):
    prob = 1 / (1 + np.exp(-X @ w))
    w -= 0.14 * (X.T @ (prob - y) / len(y) + 0.0005 * w)
Xv, yv = map(np.array, zip(*test))
pred = np.array([probability(v[:-1], w) > THRESHOLD for v in Xv])
metrics = dict(
    train=len(train),
    held_out=len(test),
    tp=int(sum(pred & (yv == 1))),
    fp=int(sum(pred & (yv == 0))),
    fn=int(sum(~pred & (yv == 1))),
    tn=int(sum(~pred & (yv == 0))),
)
print(metrics)
Path(sys.argv[2]).write_text(
    json.dumps(dict(metrics=metrics, weights=w.tolist()), indent=2)
)
