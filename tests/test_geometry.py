import unittest

from tug_perception.estimator import estimate
from tug_perception.geometry import wrap_angle
from tug_perception.scene import LidarScene, Scene, stress_sequence


class GeometryTest(unittest.TestCase):
    def test_near_off_axis_keeps_whole_wheel_in_roi(self):
        world = LidarScene()
        for bearing in (-60, 60):
            yaw = 45 if bearing > 0 else -45
            with self.subTest(bearing=bearing):
                result = estimate(world.scan(Scene("near", 1.5, bearing, yaw)))
                self.assertIsNotNone(result.angle)
                self.assertLess(abs(wrap_angle(result.angle - yaw)), 1.5)

    def test_occluded_or_missing_wheel_has_no_angle(self):
        world = LidarScene()
        for obstruction in ("empty", "occluded"):
            with self.subTest(obstruction=obstruction):
                scene = Scene(obstruction, 4.0, 0, 15, obstruction)
                self.assertIsNone(estimate(world.scan(scene)).angle)

    def test_grid_layout(self):
        scenes = list(stress_sequence())
        self.assertEqual(len(scenes), 135)
        keys = {(s.distance, s.bearing, s.yaw) for s in scenes}
        self.assertEqual(len(keys), 45)
