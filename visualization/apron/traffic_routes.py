"""Closed paths for apron traffic, outside the coupled aircraft/tug footprint."""

from math import atan2, cos, pi, sin


def route(time, phase, period, center_x, center_y, radius_x, radius_y):
    """Sample an oval with a continuous direction of travel through the turns."""
    angle = 2 * pi * (time / period + phase)
    return (
        center_x + radius_x * cos(angle),
        center_y + radius_y * sin(angle),
        atan2(radius_y * cos(angle), -radius_x * sin(angle)),
    )


def service_loop(time, phase, speed):
    """Two service lanes linked by 5 m turns outside the active stand."""
    west, east, near, radius = -33.0, 5.0, -8.0, 5.0
    straight = east - west
    arc = pi * radius
    distance = (time * speed + phase * (2 * (straight + arc))) % (2 * (straight + arc))
    if distance < straight:
        return west + distance, near, 0.0
    if distance < straight + arc:
        turn = (distance - straight) / radius
        return east + radius * sin(turn), near - radius + radius * cos(turn), -turn
    if distance < 2 * straight + arc:
        return east - (distance - straight - arc), near - 2 * radius, pi
    turn = (distance - 2 * straight - arc) / radius
    return west - radius * sin(turn), near - radius - radius * cos(turn), pi - turn


def plan(random):
    """Seed service-vehicle speed and pedestrian variation."""
    van = (random.random(), random.uniform(1.9, 2.5))
    workers = tuple(
        (
            random.random(),
            random.uniform(26, 34),
            cx,
            cy,
            random.uniform(3.4, 4.5),
            random.uniform(0.35, 0.60),
        )
        for cx, cy in ((-1.5, 4.1), (-4.0, -4.2))
    )
    return van, workers


def perimeter_clear(vehicles, people):
    for x, y, yaw in vehicles:
        extent = 2.18 * abs(sin(yaw)) + 0.97 * abs(cos(yaw))
        if y + extent > -5.2 or y - extent < -20.8:
            return False
        if -32.5 < x < 4.5 and not (
            -10.8 <= y - extent <= y + extent <= -5.2
            or -20.8 <= y - extent <= y + extent <= -15.2
        ):
            return False
    return all(abs(y) - 0.6 > 2.7 for _, y, _ in people)
