"""Three-dimensional first-return LiDAR, with no ROS dependency."""

from dataclasses import dataclass
from itertools import product
import math
import random
from .geometry import WheelShape, cylinder_range, wheel_centers


@dataclass(frozen=True)
class Scene:
    name: str
    distance: float
    bearing: float
    yaw: float
    obstruction: str = ""
    fault: str = ""


def scenario_sequence():
    """Fixed timeline at 10 Hz, including dynamic angle and sensor faults."""
    for name, distance, bearing in (
        ("near", 1.5, 0), ("middle", 5.0, 0), ("far", 10.0, 0),
        ("left", 5.0, 58), ("right", 5.0, -58),
        ("towbar", 4.0, 0), ("occluded", 4.0, 0),
        ("empty", 5.0, 0), ("frozen", 5.0, 0), ("reacquired", 5.0, 0), ("dropout", 5.0, 0),
        ("recovery", 5.0, 0),
    ):
        for index in range(12):
            yaw = bearing + (-45 + index * 8 if name == "towbar" else -35 + index * 6)
            obstruction = name if name in {"towbar", "occluded", "empty"} else ""
            fault = name if name in {"frozen", "dropout"} else ""
            yield Scene(name, distance, bearing, yaw, obstruction, fault)


def stress_sequence():
    for distance, bearing, yaw, _ in product(
        (1.5, 5.0, 10.0), (-60, 0, 60), (-80, -45, 0, 45, 80), range(3)
    ):
        yield Scene(f"grid_{distance:g}m_{bearing:+d}deg", distance, bearing, yaw)


def box_range(direction, lower, upper, sensor_height):
    near, far = 0.0, math.inf
    for index, component in enumerate(direction):
        origin = sensor_height if index == 2 else 0.0
        lower_offset, upper_offset = lower[index] - origin, upper[index] - origin
        if abs(component) < 1e-12:
            if not lower_offset <= 0 <= upper_offset:
                return math.inf
            continue
        enter, leave = sorted((lower_offset / component, upper_offset / component))
        near, far = max(near, enter), min(far, leave)
        if near > far:
            return math.inf
    return near


class LidarScene:
    def __init__(self, shape=WheelShape(), height=0.49, seed=42):
        self.shape = shape
        self.height = height
        self.random = random.Random(seed)
        self.rays = []
        for row in range(10):
            vertical = math.radians(-7.0 + row * 1.8)
            for column in range(-230, 231):
                horizontal = math.radians(column * 0.35)
                self.rays.append((math.cos(vertical) * math.cos(horizontal),
                                  math.cos(vertical) * math.sin(horizontal),
                                  math.sin(vertical)))

    def scan(self, scene):
        bearing, yaw = math.radians(scene.bearing), math.radians(scene.yaw)
        x, y = scene.distance * math.cos(bearing), scene.distance * math.sin(bearing)
        cosine, sine = math.cos(yaw), math.sin(yaw)
        centers = wheel_centers(x, y, yaw, self.shape.track)
        wheel_geometry = [
            (-cosine * cx - sine * cy, sine * cx - cosine * cy)
            for cx, cy in centers
        ]
        if scene.obstruction == "empty":
            wheel_geometry = []
        boxes = []
        if scene.obstruction == "towbar":
            boxes.append(((0.75, -0.05, 0.24), (3.65, 0.05, 0.33)))
        if scene.obstruction == "occluded":
            cx, cy = centers[0]
            ox, oy = cx * 0.56, cy * 0.56
            boxes.append(((ox - 0.1, oy - 0.24, 0.02), (ox + 0.1, oy + 0.24, 0.83)))

        points = []
        for dx, dy, dz in self.rays:
            distance = -self.height / dz if dz < 0 else math.inf
            # Wings of the sweeps outside the site add ground returns only.
            if abs(-dx * y + dy * x) < 1.05:
                for u0, v0 in wheel_geometry:
                    distance = min(distance, cylinder_range(
                        dx, dy, dz, u0, v0, self.height - self.shape.radius,
                        cosine, sine, self.shape,
                    ))
            for lower, upper in boxes:
                distance = min(distance, box_range((dx, dy, dz), lower, upper, self.height))
            if 0.25 < distance < 13.0 and self.random.random() >= 0.05:
                measured = distance + self.random.gauss(0.0, 0.004)
                points.append((dx * measured, dy * measured, dz * measured))
        return points
