"""Parametric airframe surfaces. Coordinates are in metres in the apron frame."""

from math import cos, hypot, pi, sin
from pathlib import Path


def write_loft(path, rings):
    """Write a closed, consistently wound loft with smooth shading."""
    count = len(rings[0])
    with path.open("w") as stream:
        for ring in rings:
            for x, y, z in ring:
                stream.write(f"v {x:.5f} {y:.5f} {z:.5f}\n")
        for row, ring in enumerate(rings):
            for col in range(count):
                before, after = ring[(col - 1) % count], ring[(col + 1) % count]
                first = rings[max(0, row - 1)][col]
                last = rings[min(len(rings) - 1, row + 1)][col]
                ax, ay, az = (b - a for a, b in zip(before, after))
                bx, by, bz = (b - a for a, b in zip(first, last))
                normal = (ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx)
                mag = hypot(*normal)
                stream.write("vn " + " ".join(f"{v/mag:.6f}" for v in normal) + "\n")
        stream.write("s 1\n")
        for row in range(len(rings) - 1):
            for column in range(count):
                a = 1 + row * count + column
                b = 1 + row * count + (column + 1) % count
                for face in ((a, b, b + count), (a, b + count, a + count)):
                    stream.write("f " + " ".join(f"{i}//{i}" for i in face) + "\n")
        stream.write("s off\n")
        stream.write("f " + " ".join(map(str, range(count, 0, -1))) + "\n")
        start = 1 + (len(rings) - 1) * count
        stream.write("f " + " ".join(map(str, range(start, start + count))) + "\n")


def airframe_meshes(root):
    root = Path(root)
    root.mkdir(exist_ok=True)
    stations = [
        (0.15, 3.89, 0.08, 0.12),
        (0.42, 3.91, 0.42, 0.45),
        (1, 4.0, 0.94, 0.93),
        (1.8, 4.05, 1.42, 1.43),
        (3, 4.10, 1.85, 1.87),
        (4.65, 4.12, 2.02, 2.04),
        (26.5, 4.12, 2.02, 2.04),
        (28.9, 4.25, 1.84, 1.88),
        (31.2, 4.57, 1.38, 1.54),
        (33.7, 5.0, 0.67, 0.91),
        (35, 5.34, 0.25, 0.47),
        (35.5, 5.45, 0.08, 0.17),
    ]
    angles = [2 * pi * i / 32 for i in range(32)]
    path = root / "fuselage.obj"
    write_loft(
        path,
        [
            [(x, width * cos(a), z + height * sin(a)) for a in angles]
            for x, z, width, height in stations
        ],
    )
    yield "fuselage", path
    sections = [
        (1.62, 11.8, 7.1, 2.84),
        (4.6, 13.05, 5.65, 2.88),
        (8.4, 14.35, 4.15, 3.04),
        (13.6, 16.48, 2.40, 3.35),
        (17.05, 17.82, 1.48, 3.66),
    ]
    for side in (-1, 1):
        path = root / f"wing{side}.obj"
        rings = []
        for span, leading, chord, z in sections:
            ring = [
                (
                    leading + chord * (1 - cos(a)) / 2,
                    side * span,
                    z + chord * 0.063 * sin(a) * (1 + 0.35 * cos(a)),
                )
                for a in angles[::2]
            ]
            rings.append(ring if side == 1 else list(reversed(ring)))
        write_loft(path, rings)
        yield f"wing{side}", path
