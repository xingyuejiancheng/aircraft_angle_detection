"""Geometry shared by the ray caster and the wheel fitting code."""

from dataclasses import dataclass
import math


def wrap_angle(angle):
    return (angle + 90.0) % 180.0 - 90.0


@dataclass(frozen=True)
class WheelShape:
    track: float = 0.85
    radius: float = 0.33
    half_width: float = 0.11

    def __post_init__(self):
        if not 0 < 2 * self.half_width < self.track or self.radius <= 0:
            raise ValueError("Invalid dual-wheel dimensions")


def wheel_centers(x, y, yaw, track):
    sin_yaw, cos_yaw = math.sin(yaw), math.cos(yaw)
    return tuple(
        (x - side * sin_yaw * track / 2, y + side * cos_yaw * track / 2)
        for side in (-1, 1)
    )


def cylinder_range(dx, dy, dz, u0, v0, w0, cosine, sine, shape):
    """First forward intersection with a closed cylinder, axle along local y."""
    du = cosine * dx + sine * dy
    dv = -sine * dx + cosine * dy
    a = du * du + dz * dz
    c = u0 * u0 + w0 * w0 - shape.radius * shape.radius
    if a < 1e-12:
        if c > 0:
            return math.inf
        low, high = -math.inf, math.inf
    else:
        half_b = u0 * du + w0 * dz
        discriminant = half_b * half_b - a * c
        if discriminant < 0:
            return math.inf
        root = math.sqrt(discriminant)
        low, high = (-half_b - root) / a, (-half_b + root) / a
    if abs(dv) < 1e-12:
        if abs(v0) > shape.half_width:
            return math.inf
    else:
        face_a = (-shape.half_width - v0) / dv
        face_b = (shape.half_width - v0) / dv
        low = max(low, min(face_a, face_b))
        high = min(high, max(face_a, face_b))
    if low > high or high < 0:
        return math.inf
    return low if low >= 0 else high
