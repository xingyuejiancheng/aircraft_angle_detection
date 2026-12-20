"""Authoring helpers for apron markings and surrounding airport structures."""

import random


def decorate(ground, part):
    paint = ".88 .88 .82"
    yellow = ".88 .60 .12"
    rng = random.Random(7)
    for x in range(-60, 73, 6):
        for y in range(-54, 56, 6):
            shade = rng.uniform(0.38, 0.47)
            part(
                ground,
                f"panel_{x}_{y}",
                (x, y, 0.0504),
                (5.978, 5.978, 0.001),
                f"{shade:.3f} {shade+.009:.3f} {shade+.018:.3f}",
            )
    for i, x in enumerate(range(-32, 6, 4)):
        part(ground, f"service_dash_{i}", (x, -8, 0.055), (2.3, 0.13, 0.006), paint)
    for y in (-20.8, -15.2, -10.8, -5.2):
        part(ground, f"service_edge_{y}", (-14, y, 0.055), (38, 0.16, 0.006), paint)
    for i in range(7):
        part(
            ground,
            f"crosswalk_{i}",
            (-6 + i * 0.52, -8, 0.056),
            (0.24, 5.4, 0.006),
            paint,
        )
    for x in (-15, -12, -9):
        part(ground, f"stand_tick_{x}", (x, 0, 0.057), (0.12, 4.3, 0.006), yellow)


def terminal(model, part):
    link = model("terminal", (0, 0, 0, 0, 0, 0))
    cladding, glazing, frame = ".66 .71 .75", ".09 .20 .27", ".39 .49 .56"
    part(link, "main_concourse", (22, 29, 5.8), (103, 12, 11.6), cladding)
    part(link, "curtain_wall", (22, 22.96, 6), (102, 0.14, 7.6), glazing)
    part(link, "coping", (22, 22.66, 10), (103, 1, 0.32), frame)
    for x in range(-28, 74, 3):
        part(link, f"mullion_{x}", (x, 22.82, 6), (0.13, 0.13, 7.7), frame)
    for z in (2.1, 4.9, 7.6, 9.8):
        part(link, f"transom_{z}", (22, 22.82, z), (102, 0.15, 0.16), frame)
    for x in (3, 42):
        part(link, f"jetway_{x}", (x, 19, 4.9), (3.6, 8.5, 2.8), cladding)
        part(link, f"jetway_band_{x}", (x, 18.7, 5.24), (3.64, 7.5, 0.7), glazing)
        part(
            link, f"jetway_post_{x}", (x, 16, 2.12), (0.35, 4.2), frame, kind="cylinder"
        )
    for x in (-22, 8, 43, 69):
        part(link, f"light_mast_{x}", (x, 20, 8), (0.16, 16), frame, kind="cylinder")
        part(link, f"light_bank_{x}", (x, 19.6, 16), (1.7, 1.1, 0.32), cladding)
