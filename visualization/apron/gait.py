"""Distance-driven articulated walking cycle with a planted stance foot."""

from math import atan2, cos, hypot, pi, sin, sqrt

STEP_CYCLE = 1.24
STANCE = 0.58
LEG_LENGTH = 0.435


def ankle(distance, side):
    phase = (distance / STEP_CYCLE + (0.5 if side < 0 else 0.0)) % 1
    step = STEP_CYCLE * STANCE
    if phase < STANCE:
        return step / 2 - phase * STEP_CYCLE, 0.083
    swing = (phase - STANCE) / (1 - STANCE)
    return (
        step * (swing * swing * (3 - 2 * swing) - 0.5),
        0.083 + 0.145 * sin(pi * swing) ** 2,
    )


def gait(distance, walking):
    for side in (-1, 1):
        forward, foot_z = ankle(distance, side) if walking else (0.0, 0.083)
        hip = (0.0, 0.865)
        dx, dz = forward, foot_z - hip[1]
        span = hypot(dx, dz)
        bend = sqrt(max(0.0, LEG_LENGTH**2 - span**2 / 4))
        knee = (dx / 2 - bend * dz / span, hip[1] + dz / 2 + bend * dx / span)
        swing = sin(2 * pi * distance / STEP_CYCLE) * side if walking else 0.0
        paths = (
            (("leg", "shin"), hip, knee, (forward, foot_z), 0.105 * side),
            (
                ("arm", "forearm"),
                (0.0, 1.37),
                (-0.145 * swing, 1.105),
                (-0.27 * swing + 0.064, 0.86),
                0.235 * side,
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
        yield f"boot_{side}", forward + 0.052, 0.105 * side, foot_z - 0.040, 0.0
