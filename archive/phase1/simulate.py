"""Offline planar ray-casting experiment for the front-wheel axle normal."""

from dataclasses import dataclass
from itertools import combinations, product
import json
import math
import random
from statistics import fmean

TRACK_M = 0.85
WHEEL_LENGTH_M = 0.65
WHEEL_WIDTH_M = 0.22
SAMPLE_MS = 100
TIMEOUT_MS = 300
RAYS = tuple(
    (math.cos(math.radians(i / 4)), math.sin(math.radians(i / 4)))
    for i in range(-320, 321)
)


@dataclass(frozen=True)
class Box:
    x: float
    y: float
    yaw_deg: float
    length: float
    width: float

    def prepare(self):
        yaw = math.radians(self.yaw_deg)
        cosine, sine = math.cos(yaw), math.sin(yaw)
        origin_u = -cosine * self.x - sine * self.y
        origin_v = sine * self.x - cosine * self.y

        def intersection(dx, dy):
            du = cosine * dx + sine * dy
            dv = -sine * dx + cosine * dy
            near, far = 0.0, math.inf
            for origin, direction, half in (
                (origin_u, du, self.length / 2),
                (origin_v, dv, self.width / 2),
            ):
                if abs(direction) < 1e-10:
                    if abs(origin) > half:
                        return math.inf
                    continue
                enter, leave = sorted(((-half - origin) / direction,
                                       (half - origin) / direction))
                near, far = max(near, enter), min(far, leave)
                if near > far:
                    return math.inf
            return near

        return intersection


def axle_angle(first, second):
    """Return the unoriented wheel-axis normal, wrapped to [-90, 90) degrees."""
    dx = second[0] - first[0]
    dy = second[1] - first[1]
    if math.hypot(dx, dy) <= 1e-9:
        return None
    angle = math.degrees(math.atan2(-dx, dy))
    return (angle + 90) % 180 - 90


def sample_scene(distance, bearing, yaw, scenario, rng, noise_m):
    bearing_rad = math.radians(bearing)
    yaw_rad = math.radians(yaw)
    x, y = distance * math.cos(bearing_rad), distance * math.sin(bearing_rad)
    offset_x = -math.sin(yaw_rad) * TRACK_M / 2
    offset_y = math.cos(yaw_rad) * TRACK_M / 2
    wheels = (
        Box(x - offset_x, y - offset_y, yaw, WHEEL_LENGTH_M, WHEEL_WIDTH_M),
        Box(x + offset_x, y + offset_y, yaw, WHEEL_LENGTH_M, WHEEL_WIDTH_M),
    )
    objects = list(wheels)
    if scenario == "towbar":
        objects.append(Box(x * 0.75, y * 0.75, bearing, distance * 0.4, 0.1))
    if scenario == "self_occlusion":
        wheel = wheels[0]
        objects.append(Box(wheel.x * 0.55, wheel.y * 0.55, bearing, 0.25, 0.42))

    intersections = [obj.prepare() for obj in objects]
    points = []
    wheel_hits = [0, 0]
    for index, (dx, dy) in enumerate(RAYS):
        ranges = [intersect(dx, dy) for intersect in intersections]
        hit = min(range(len(ranges)), key=ranges.__getitem__)
        distance_to_hit = ranges[hit]
        if math.isinf(distance_to_hit) or rng.random() < 0.10:
            continue
        if hit < 2:
            wheel_hits[hit] += 1
        measured = distance_to_hit + rng.gauss(0, noise_m)
        points.append((index, dx * measured, dy * measured))
    return points, wheel_hits


def estimate(points):
    """Baseline. Cluster nearby first returns, then pair by nominal track."""
    clusters = []
    for ray, x, y in points:
        if clusters:
            last_ray, last_x, last_y = clusters[-1][-1]
            if ray - last_ray <= 4 and math.hypot(x - last_x, y - last_y) <= 0.16:
                clusters[-1].append((ray, x, y))
                continue
        clusters.append([(ray, x, y)])

    centers = []
    for cluster in clusters:
        if len(cluster) < 4:
            continue
        _, xs, ys = zip(*cluster)
        span = math.hypot(max(xs) - min(xs), max(ys) - min(ys))
        if 0.07 <= span <= 0.75:
            centers.append((fmean(xs), fmean(ys)))

    pairs = []
    for first, second in combinations(centers, 2):
        track_error = abs(math.dist(first, second) - TRACK_M)
        if track_error <= 0.24:
            pairs.append((track_error, first, second))
    pairs.sort()
    if not pairs or (len(pairs) > 1 and pairs[1][0] - pairs[0][0] < 0.05):
        return None
    _, first, second = pairs[0]
    return axle_angle(first, second)


@dataclass
class FrameMonitor:
    """Simulation model using a shared monotonic clock for source and receiver."""

    last_source_ms: int | None = None
    angle_deg: float | None = None

    def receive(self, now_ms, source_ms, angle_deg):
        if not 0 <= now_ms - source_ms < TIMEOUT_MS:
            return
        if self.last_source_ms is not None and source_ms <= self.last_source_ms:
            return
        self.last_source_ms = source_ms
        self.angle_deg = angle_deg

    def output(self, now_ms):
        if self.last_source_ms is None:
            return "waiting", None
        if now_ms - self.last_source_ms >= TIMEOUT_MS:
            return "stale", None
        if self.angle_deg is None:
            return "unobservable", None
        return "valid", self.angle_deg


def status_experiment():
    monitor = FrameMonitor()
    timeline = []
    cases = (
        (0, None, None, "waiting"),
        (100, 100, 12.0, "valid"),
        (200, 200, None, "unobservable"),
        (300, 300, 14.0, "valid"),
        (400, 300, 99.0, "valid"),
        (500, 250, 99.0, "valid"),
        (600, 300, 99.0, "stale"),
        (700, None, None, "stale"),
        (800, 900, 99.0, "stale"),
        (900, 900, 18.0, "valid"),
        (1000, None, None, "valid"),
        (1100, None, None, "valid"),
        (1200, None, None, "stale"),
    )
    expected_values = {100: 12.0, 300: 14.0, 400: 14.0, 500: 14.0,
                       900: 18.0, 1000: 18.0, 1100: 18.0}
    for now, source, angle, expected in cases:
        if source is not None:
            monitor.receive(now, source, angle)
        state, value = monitor.output(now)
        if (state, value) != (expected, expected_values.get(now)):
            raise RuntimeError(f"Unexpected status at {now} ms: {(state, value)}")
        timeline.append({"tick_ms": now, "source_ms": source,
                         "state": state, "angle_deg": value})
    return timeline


def wrapped_error(angle, truth):
    return abs((angle - truth + 90) % 180 - 90)


def summarize(rows):
    errors = sorted(row["abs_error_deg"] for row in rows
                    if row["abs_error_deg"] is not None)
    return {
        "frames": len(rows),
        "both_wheels_at_least_four_hits": sum(
            min(row["wheel_hits"]) >= 4 for row in rows
        ),
        "numeric_outputs": len(errors),
        "numeric_output_rate": round(len(errors) / len(rows), 4),
        "p95_abs_error_deg": round(errors[math.ceil(0.95 * len(errors)) - 1], 4)
        if errors else None,
        "max_abs_error_deg": round(errors[-1], 4) if errors else None,
        "outputs_over_1_5_deg": sum(error > 1.5 for error in errors),
        "outputs_without_four_hits_per_wheel": sum(
            row["angle_deg"] is not None and min(row["wheel_hits"]) < 4
            for row in rows
        ),
    }


def run():
    # Check angle convention and input order independently of the ray caster.
    for first, second, expected in (
        ((0, -1), (0, 1), 0),
        ((0, 1), (0, -1), 0),
        ((0, 0), (-1, 1), 45),
        ((0, 0), (1, 1), -45),
        ((0, 0), (1, 0), -90),
        ((0, 0), (0, 0), None),
    ):
        if axle_angle(first, second) != expected:
            raise RuntimeError("Axle-angle regression")

    rows = []
    distances, bearings, yaws = (1.5, 5, 10), (-60, 0, 60), (-80, -45, 0, 45, 80)
    repeats, seed, noise_m = 5, 42, 0.01
    scenarios = ("clear", "towbar", "self_occlusion")
    rng = random.Random(seed)
    for scenario, distance, bearing, yaw, repeat in product(
        scenarios, distances, bearings, yaws, range(repeats)
    ):
        points, wheel_hits = sample_scene(distance, bearing, yaw, scenario, rng, noise_m)
        angle = estimate(points)
        error = None if angle is None else wrapped_error(angle, yaw)
        rows.append({
            "scenario": scenario, "distance_m": distance, "bearing_deg": bearing,
            "wheel_yaw_deg": yaw, "repeat": repeat + 1, "wheel_hits": wheel_hits,
            "angle_deg": angle, "abs_error_deg": error,
        })
    return {
        "model": "synthetic_planar_first_return",
        "parameters": {
            "seed": seed, "distance_m": distances, "bearing_deg": bearings,
            "wheel_yaw_deg": yaws, "repeats": repeats, "range_noise_sigma_m": noise_m,
            "track_m": TRACK_M, "wheel_length_m": WHEEL_LENGTH_M,
            "wheel_width_m": WHEEL_WIDTH_M, "status_tick_ms": SAMPLE_MS,
            "status_timeout_ms": TIMEOUT_MS,
        },
        "summary": {
            scenario: summarize([row for row in rows if row["scenario"] == scenario])
            for scenario in scenarios
        },
        "status_timeline": status_experiment(),
        "frames": rows,
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, allow_nan=False))
