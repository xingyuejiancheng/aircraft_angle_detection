import random
import unittest

from visualization.apron.gait import ankle
from visualization.apron.traffic_routes import perimeter_clear, plan, route, service_loop


class TrafficTest(unittest.TestCase):
    def test_perimeter_for_complete_routes(self):
        for seed in (0, 3, 241, 317, 719):
            van, workers = plan(random.Random(seed))
            for tick in range(1000):
                time = tick / 10
                self.assertTrue(
                    perimeter_clear(
                        [service_loop(time, *van)],
                        [route(time, *params) for params in workers],
                    ),
                    (seed, tick),
                )

    def test_crossing_between_tug_and_plane_is_rejected(self):
        self.assertFalse(perimeter_clear([(3.0, 0.0, 1.57)], []))
        self.assertFalse(perimeter_clear([], [(3.0, 2.8, 0.0)]))
        self.assertFalse(perimeter_clear([(-5.0, -10.5, 0.0)], []))

    def test_stance_does_not_slide_in_straight_walk(self):
        backward, height = ankle(0, 1)
        for distance in (0.1, 0.3, 0.6):
            stance, current_height = ankle(distance, 1)
            self.assertAlmostEqual(stance + distance, backward)
            self.assertAlmostEqual(current_height, height)
