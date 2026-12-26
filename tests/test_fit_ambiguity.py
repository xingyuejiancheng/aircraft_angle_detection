import unittest
from unittest.mock import patch

from tug_perception import estimator


class FitAmbiguityTest(unittest.TestCase):
    def evaluate(self, third_angle, third_error):
        candidates = [(2, 0), (2, 0.85), (2.736, 0.425)]
        fits = [(89, 0.010, (2, 0)), (-89, 0.011, (2, 0)),
                (third_angle, third_error, (2, 0))]
        with patch.object(estimator, "wheel_candidates", return_value=candidates), \
                patch.object(estimator, "fit_pair", side_effect=fits):
            return estimator.estimate([])

    def test_third_fit_can_conflict(self):
        result = self.evaluate(30, 0.012)
        self.assertIsNone(result.angle)
        self.assertIsNone(result.center)

    def test_equivalent_axis_across_wrap(self):
        self.assertEqual(self.evaluate(-88, 0.012).angle, 89)

    def test_poor_fit_does_not_veto(self):
        self.assertEqual(self.evaluate(30, 0.020).angle, 89)
