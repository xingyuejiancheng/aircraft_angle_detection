"""Two-segment walking animation in the direction of travel."""

from math import atan2, cos, hypot, pi, sin


def gait(distance, walking):
    phase = 2 * pi * distance / 1.40
    for side in (-1, 1):
        cycle = phase + (pi if side < 0 else 0)
        stride = sin(cycle) if walking else 0.0
        lift = max(0.0, cos(cycle)) if walking else 0.0
        paths = (
            (
                ("leg", "shin"),
                (0.0, 0.91),
                (0.18 * stride + 0.06, 0.48 + 0.06 * lift),
                (0.33 * stride, 0.08 + 0.16 * lift),
                0.105 * side,
            ),
            (
                ("arm", "forearm"),
                (0.0, 1.37),
                (-0.16 * stride, 1.11),
                (-0.29 * stride + 0.06, 0.88),
                0.265 * side,
            ),
        )
        for names, start, joint, end, lateral in paths:
            for name, a, b in zip(names, (start, joint), (joint, end)):
                yield (
                    f"{name}_{side}",
                    (a[0] + b[0]) / 2,
                    lateral,
                    (a[1] + b[1]) / 2,
                    atan2(a[0] - b[0], a[1] - b[1]),
                )
