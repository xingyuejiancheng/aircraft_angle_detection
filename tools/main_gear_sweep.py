"""Offline 2-D first-return study. Units m, deg. Python 3 + numpy.
+x points from tug toward tail at zero yaw. No ROS or actuation.
Run python3 main_gear_sweep.py > sweep.csv
"""
import itertools
import math
import random
import sys
import csv
import numpy as np

# Illustrative symmetrical gear strut sections, not aircraft specifications.
L, W, R = 13., 7.6, .13
MODEL = np.array([[L, -W/2], [L, W/2]])
BEAMS = np.radians(np.arange(-85, 85.01, .12))


def rot(a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return np.array([[c, -s], [s, c]])


def scan(sensor, objects, rng, yaw_bias, drop):
    origin, heading = sensor
    a = BEAMS + math.radians(heading)
    rays = np.stack([np.cos(a), np.sin(a)], axis=1)
    ranges = np.full(len(a), np.inf)
    for center, radius in objects:
        v = center - origin
        along = rays[:, 0]*v[0] + rays[:, 1]*v[1]
        disc = radius**2 - (v@v - along**2)
        near = along - np.sqrt(np.maximum(disc, 0))
        ok = (disc >= 0) & (near > .4)
        ranges[ok] = np.minimum(ranges[ok], near[ok])
    idx = np.flatnonzero((ranges < 32) & (rng.random(len(a)) >= drop))
    if len(idx) < 4:
        return []
    d = ranges[idx] + rng.normal(0, .016, len(idx))
    dirs = rays[idx] @ rot(yaw_bias).T
    hits = dirs*d[:, None]
    cuts = np.flatnonzero((np.diff(idx) > 3) | (np.abs(np.diff(d)) > .24))+1
    out = []
    for group in np.split(hits, cuts):
        if len(group) < 4 or np.linalg.norm(group[-1]-group[0]) > .34:
            continue
        mean = group.mean(axis=0)
        center = mean + R*mean/np.linalg.norm(mean)
        for _ in range(5):
            delta = center-group
            dist = np.linalg.norm(delta, axis=1)
            jac = delta/np.maximum(dist[:, None], 1e-8)
            center -= np.linalg.lstsq(jac, dist-R, rcond=None)[0]
        err = np.linalg.norm(group-center, axis=1)-R
        if np.sqrt(np.mean(err**2)) < .029 and center@mean > mean@mean:
            out.append(origin+center)
    return out


def estimate(points, pivot):
    # Unordered detections. Restrict directed heading to the study envelope.
    hypotheses = []
    for a, b in itertools.permutations(points, 2):
        dx, dy = b-a
        if abs(math.hypot(dx, dy)-W) > .18:
            continue
        angle = math.degrees(math.atan2(-dx, dy))
        if abs(angle) > 85:
            continue
        midpoint = (a+b)/2
        if pivot is not None:
            if np.linalg.norm(midpoint-pivot-rot(angle)[:, 0]*L) > .30:
                continue
            angle = math.degrees(math.atan2(*(midpoint-pivot)[::-1]))
        hypotheses.append(angle)
    if not hypotheses or np.ptp(hypotheses) > 1.5:
        return None
    return float(np.median(hypotheses))


def trial(angle, case, rng):
    base = np.array([4., 0.]) if case == 'bar' else np.zeros(2)
    gear = MODEL @ rot(angle).T + base
    objects = [(p, R) for p in gear]
    if case == 'blocked':
        objects.append((gear[0]*.65, .85))
    if case == 'lost':
        objects = []
    if case == 'clutter':
        objects += [(rng.uniform([3,-14], [19,14]), R) for _ in range(8)]
    if case in ('double', 'impostor'):
        fake = [(p, R) for p in MODEL @ rot(angle+9).T]
        objects = fake if case == 'impostor' else objects+fake
    sensors = [(np.array([.5, v]), 35*v) for v in (-1., 1.)]
    if case == 'one_sensor':
        sensors = sensors[:1]
    hits = []
    for sensor in sensors:
        hits.extend(scan(sensor, objects, rng, 2 if case in ('bias', 'common_bias') else 0,
                         .55 if case == 'sparse' else .06))
    random.Random(int(rng.integers(2**32))).shuffle(hits)
    pivot = np.array([0., .25 if case == 'pivot_error' else 0.])
    pair = estimate(hits, None)
    anchored = None if case == 'bar' else estimate(hits, pivot)
    assert pair == estimate(hits[::-1], None)
    return pair, anchored


def main():
    rng = np.random.default_rng(2031)
    check_rng = np.random.default_rng(811)
    writer = csv.writer(sys.stdout)
    writer.writerow(['case','truth_deg','pair_deg','anchored_deg','reference_deg','checked_deg'])
    for case in 'clear bar blocked lost clutter double impostor sparse one_sensor bias common_bias pivot_error'.split():
        rows = []
        for angle in range(-75, 76, 5):
            for _ in range(20):
                pair, anchored = trial(angle, case, rng)
                # Hypothetical independent heading reading, NOT a vision model.
                reference = angle + check_rng.normal(0, .35)
                if case == 'common_bias':
                    reference += 2
                primary = pair if case == 'bar' else anchored
                checked = primary if primary is not None and abs(primary-reference) <= 1 else None
                row = (angle, pair, anchored, reference, checked)
                writer.writerow((case, *row))
                rows.append(row)
        for k in (1, 2, 4):
            if case == 'bar' and k == 2:
                continue
            errors = [abs(r[k]-r[0]) for r in rows if r[k] is not None]
            print(case, k, len(errors), '/', len(rows),
                  'p95', round(np.percentile(errors,95),3) if errors else '-',
                  'over1.5', sum(e > 1.5 for e in errors), file=sys.stderr)
            if case == 'lost' or (case == 'impostor' and k == 4):
                assert not errors
            if case == 'clear':
                assert len(errors) > .95*len(rows) and max(errors) < 1.5


if __name__ == '__main__':
    main()
