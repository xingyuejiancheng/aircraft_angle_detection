"""Point-cloud crop, ground removal, wheel pairing and joint cylinder fit."""

from collections import defaultdict
from dataclasses import dataclass
from itertools import combinations
import math
from statistics import fmean, median
from .geometry import WheelShape, wheel_centers, wrap_angle


@dataclass(frozen=True)
class Estimate:
    angle: float | None
    residual: float
    clusters: int
    center: tuple | None = None


@dataclass(frozen=True)
class Config:
    shape: WheelShape = WheelShape()
    lidar_height: float = 0.49
    lidar_pitch_deg: float = 0.0
    lidar_yaw_deg: float = 0.0
    min_range: float = 0.60
    max_range: float = 10.65
    half_fov_deg: float = 75.0
    min_height: float = 0.11
    cluster_radius: float = 0.145
    residual_limit: float = 0.025
    axle_exclusion_m: float = 0.0


def connected(points, radius):
    """Spatial hash followed by XY connected components."""
    cells = defaultdict(list)
    for index, (x, y, _) in enumerate(points):
        cells[math.floor(x / radius), math.floor(y / radius)].append(index)
    unseen = set(range(len(points)))
    radius_squared = radius ** 2
    for index in range(len(points)):
        if index not in unseen:
            continue
        unseen.remove(index)
        component, queue = [], [index]
        while queue:
            x, y, z = points[queue.pop()]
            component.append((x, y, z))
            cell_x, cell_y = math.floor(x / radius), math.floor(y / radius)
            for nx in range(cell_x - 1, cell_x + 2):
                for ny in range(cell_y - 1, cell_y + 2):
                    bucket = cells.get((nx, ny))
                    if not bucket:
                        continue
                    # Remove discovered returns immediately. A nearby van can put
                    # hundreds of samples into each XY bucket.
                    remaining = []
                    for other in bucket:
                        if other not in unseen:
                            continue
                        ox, oy, _ = points[other]
                        if (x - ox) ** 2 + (y - oy) ** 2 <= radius_squared:
                            unseen.remove(other)
                            queue.append(other)
                        else:
                            remaining.append(other)
                    cells[nx, ny] = remaining
        yield component


def wheel_candidates(points, config):
    result = []
    for comp in connected(points, config.cluster_radius):
        if len(comp) < 6:
            continue
        xs, ys, zs = zip(*comp)
        if not 0.07 <= max(zs) - min(zs):
            continue
        if math.hypot(max(xs) - min(xs), max(ys) - min(ys)) > 0.78:
            continue
        # Deterministic subsampling spreads the cost across the complete component.
        comp.sort(key=lambda point: (point[2], point[0], point[1]))
        step = max(1, math.ceil(len(comp) / 72))
        result.append((fmean(xs), fmean(ys), comp[::step]))
    return result


def fit_pair(first, second, config):
    shape = config.shape
    ax, ay, left = first
    bx, by, right = second
    if ay > by:
        ax, ay, bx, by, left, right = bx, by, ax, ay, right, left
    mx, my = (ax + bx) / 2, (ay + by) / 2
    yaw_guess = math.atan2(ax - bx, by - ay)
    range_to_pair = math.hypot(mx, my)
    if range_to_pair < 1e-9:
        return 0.0, math.inf, (mx, my)
    unit_x, unit_y = mx / range_to_pair, my / range_to_pair

    def residuals(x, y, yaw):
        cosine, sine = math.cos(yaw), math.sin(yaw)
        centers = wheel_centers(x, y, yaw, shape.track)
        errors = []
        for (cx, cy), group in zip(centers, (left, right)):
            for px, py, z in group:
                dx, dy = px - cx, py - cy
                u, v = cosine * dx + sine * dy, -sine * dx + cosine * dy
                radial = math.hypot(u, z - shape.radius) - shape.radius
                axial = abs(v) - shape.half_width
                # Signed distance to a finite cylinder, including both sidewalls.
                error = math.hypot(max(radial, 0), max(axial, 0)) + min(max(radial, axial), 0)
                # Penalize fits that place an observed far sidewall behind the near one.
                if abs(axial) < abs(radial) and v * (sine * cx - cosine * cy) < 0:
                    error = math.hypot(error, min(0.055, abs(radial)))
                errors.append(abs(error))
        return errors

    def score(pose):
        errors = residuals(*pose)
        delta = 0.035
        return fmean(error * error if error <= delta else 2 * delta * error - delta**2
                     for error in errors)

    start = [
        (mx + bias * unit_x, my + bias * unit_y, yaw_guess + math.radians(offset))
        for bias in (0.0, 0.13, 0.25)
        for offset in (-20, 0, 20)
    ]
    ranked = sorted((score(pose), pose) for pose in start)[:3]
    best = None
    for metric, pose in ranked:
        for translation, rotation in ((0.07, 10), (0.035, 5), (0.016, 2.5),
                                      (0.008, 1.25), (0.0035, 0.5)):
            for _ in range(3):
                improved = False
                for axis, step in enumerate((translation, translation, math.radians(rotation))):
                    for sign in (-1, 1):
                        candidate = list(pose)
                        candidate[axis] += sign * step
                        trial = score(candidate)
                        if trial < metric:
                            metric, pose = trial, tuple(candidate)
                            improved = True
                if not improved:
                    break
        candidate = (metric, pose)
        if best is None or candidate < best:
            best = candidate
    _, pose = best
    # A nearly frontal view has little sidewall support. Both front treads
    # satisfy x*cos(a)+y*sin(a)+sqrt(r²-(z-r)²) = constant. Balance both
    # wheels equally and ignore their outer edges to avoid axle/hub returns.
    if abs(pose[2]) < math.radians(12) and abs(my) < .2 * mx:
        x, y, a = pose
        for _ in range(3):
            offsets = []
            for (cx, cy), group in zip(wheel_centers(x,y,a,shape.track),(left,right)):
                depths = []
                for px,py,z in group:
                    v = -(px-cx)*math.sin(a)+(py-cy)*math.cos(a)
                    radial = shape.radius**2 - (z-shape.radius)**2
                    if abs(v)<shape.half_width*.78 and radial > (.35*shape.radius)**2:
                        depths.append((px-x)*math.cos(a)+(py-y)*math.sin(a)+math.sqrt(radial))
                if len(depths)>=4:
                    offsets.append(median(depths))
            if len(offsets)!=2:
                break
            a += math.atan2(offsets[0]-offsets[1],shape.track)
        if abs(a-pose[2]) < math.radians(4):
            pose = (x,y,a)
    errors = sorted(residuals(*pose))
    residual = errors[math.ceil(len(errors) * 0.85) - 1]
    return wrap_angle(math.degrees(pose[2])), residual, pose[:2]


def estimate(points, config=Config()):
    pitch = math.radians(config.lidar_pitch_deg)
    yaw = math.radians(config.lidar_yaw_deg)
    cp, sp, cy, sy = math.cos(pitch), math.sin(pitch), math.cos(yaw), math.sin(yaw)
    cropped = []
    for lx, ly, lz in points:
        x, z = cp * lx + sp * lz, -sp * lx + cp * lz + config.lidar_height
        x, y = cy * x - sy * ly, sy * x + cy * ly
        if abs(z - config.shape.radius) < config.axle_exclusion_m:
            continue
        if (config.min_height <= z <= 2 * config.shape.radius + 0.09
                and config.min_range <= math.hypot(x, y) <= config.max_range
                and abs(math.degrees(math.atan2(y, x))) <= config.half_fov_deg):
            cropped.append((x, y, z))
    candidates = wheel_candidates(cropped, config)
    pairs = []
    for first, second in combinations(candidates, 2):
        error = abs(math.hypot(first[0] - second[0], first[1] - second[1]) - config.shape.track)
        if error <= 0.32:
            pairs.append((error, first, second))
    fits = sorted(
        (residual, angle, center)
        for _, first, second in sorted(pairs, key=lambda pair: pair[0])[:4]
        for angle, residual, center in (fit_pair(first, second, config),)
    )
    if not fits:
        return Estimate(None, math.nan, len(candidates))
    residual, angle, center = fits[0]
    ambiguous = any(
        other_residual - residual < 0.008
        and abs(wrap_angle(other_angle - angle)) > 5
        for other_residual, other_angle, _ in fits[1:]
    )
    if residual > config.residual_limit or ambiguous:
        angle = None
    return Estimate(angle, residual, len(candidates), center if angle is not None else None)
