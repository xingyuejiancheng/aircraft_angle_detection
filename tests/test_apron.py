import unittest
from visualization.apron.gates import evaluate


class Acceptance(unittest.TestCase):
    def setUp(self):
        self.rows = []
        for i in range(300):
            blocked = i < 10
            scenario = "van_center" if blocked else "worker" if i < 25 else "clear"
            self.rows.append(
                dict(
                    scenario=scenario,
                    truth=i % 25,
                    dt_ms=0,
                    raw=None if blocked else i % 25,
                    fused=None if blocked else i % 25,
                    raw_state=2 if blocked else 1,
                    fused_state=2 if blocked else 1,
                    error=None if blocked else 0,
                    missing=[],
                )
            )

    def passes(self, duplicates=()):
        return evaluate(self.rows, dict(overview=64, scene=120), 32, duplicates, [])[
            "passed"
        ]

    def test_positive_and_duplicates(self):
        self.assertTrue(self.passes())
        self.assertFalse(self.passes([1]))

    def test_worker_error(self):
        self.rows[12]["error"] = 80
        self.assertFalse(self.passes())

    def test_no_evidence(self):
        self.rows[0]["missing"] = ["front"]
        self.assertFalse(self.passes())

    def test_bad_input_is_not_occlusion(self):
        self.rows[0]["raw_state"] = 4
        self.assertFalse(self.passes())

    def test_truth_copy_without_lidar(self):
        self.rows[-1]["raw"] = None
        self.assertFalse(self.passes())

    def test_no_motion(self):
        for row in self.rows:
            row["truth"] = 0
        self.assertFalse(self.passes())
