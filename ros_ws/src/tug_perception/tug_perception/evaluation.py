"""Timestamp-paired ROS integration benchmark."""

from collections import defaultdict
from dataclasses import dataclass, field
import json
import math
from time import monotonic

import rclpy
from rclpy.node import Node
from tug_interfaces.msg import SimulationTruth, WheelEstimate

from .geometry import wrap_angle
from .nodes import stamp_ns


def p95(numbers):
    if not numbers:
        return None
    return round(sorted(numbers)[math.ceil(len(numbers) * 0.95) - 1], 3)


@dataclass
class Metrics:
    frames: int = 0
    valid: int = 0
    missing: int = 0
    false_valid: int = 0
    alarm_errors: int = 0
    errors: list = field(default_factory=list)
    processing: list = field(default_factory=list)


class Evaluator(Node):
    def __init__(self):
        super().__init__("tug_evaluator")
        self.suite = self.declare_parameter("suite", "dynamic").value
        self.truth = {}
        self.estimates = {}
        self.duplicate_estimates = 0
        self.health = []
        self.terminal = None
        self.created = monotonic()
        self.completed = False
        self.success = False
        self.create_subscription(SimulationTruth, "/tug/sim/truth", self.on_truth, 200)
        self.create_subscription(WheelEstimate, "/tug/perception/estimate", self.on_estimate, 200)
        self.create_subscription(WheelEstimate, "/tug/perception/health", self.on_health, 100)
        self.create_timer(0.1, self.check_finish)

    def on_truth(self, truth):
        if truth.terminal:
            self.terminal = monotonic()
        else:
            self.truth[stamp_ns(truth.header)] = truth

    def on_estimate(self, output):
        stamp = stamp_ns(output.header)
        if stamp in self.estimates:
            self.duplicate_estimates += 1
        self.estimates[stamp] = output

    def on_health(self, health):
        self.health.append((self.get_clock().now().nanoseconds, health.state,
                            stamp_ns(health.header), health.angle_deg))

    def report(self):
        by_scenario = defaultdict(Metrics)
        fault_windows = defaultdict(list)
        for timestamp, truth in sorted(self.truth.items()):
            metrics = by_scenario[truth.scenario]
            metrics.frames += 1
            result = self.estimates.get(timestamp)
            valid = result is not None and result.state == result.VALID
            trace = dict(scenario=truth.scenario, stamp_ns=timestamp,
                         truth=truth.wheel_angle_deg if truth.expectation == truth.VISIBLE else None,
                         estimate=result.angle_deg if valid else None,
                         state=result.state if result is not None else None)
            print("TUG_FRAME " + json.dumps(trace, allow_nan=False), flush=True)
            if truth.expectation in (truth.FROZEN, truth.DROPOUT):
                fault_windows[truth.scenario].append(timestamp)
                continue
            if result is None:
                metrics.missing += 1
                continue
            metrics.processing.append(result.processing_ms)
            if result.state != result.VALID:
                continue
            metrics.valid += 1
            if truth.expectation != truth.VISIBLE:
                metrics.false_valid += 1
                continue
            metrics.errors.append(abs(wrap_angle(result.angle_deg - truth.wheel_angle_deg)))
            absolute = abs(truth.wheel_angle_deg)
            if min(abs(absolute - 25.0), abs(absolute - 45.0)) > 1.5:
                expected = (result.ALARM_LIMIT if absolute >= 45.0 else
                            result.ALARM_WARNING if absolute >= 25.0 else result.ALARM_CLEAR)
                metrics.alarm_errors += result.alarm != expected
        faults = {}
        for name, stamps in fault_windows.items():
            first = next(((received, source, angle)
                          for received, state, source, angle in self.health
                          if stamps[0] <= received <= stamps[-1]
                          and state == WheelEstimate.STALE), None)
            faults[name] = None if first is None else {
                "last_source_to_stale_ms": round((first[0] - first[1]) / 1e6, 3),
                "first_missing_to_stale_ms": round((first[0] - stamps[0]) / 1e6, 3),
                "angle_invalid": math.isnan(first[2]),
            }
        summary = {
            name: {"frames": m.frames, "valid": m.valid, "missing": m.missing,
                   "false_valid": m.false_valid, "alarm_errors": m.alarm_errors,
                   "p95_error_deg": p95(m.errors), "max_error_deg": max(m.errors, default=None),
                   "p95_processing_ms": p95(m.processing)}
            for name, m in by_scenario.items()
        }
        if self.suite == "stress":
            total_valid = sum(m["valid"] for m in summary.values())
            checks = {
                "expected_grid": self.terminal is not None and len(summary) == 9
                and all(m["frames"] == 15 for m in summary.values()),
                "no_dropped_or_duplicate_estimates": self.duplicate_estimates == 0
                and all(m["missing"] == 0 for m in summary.values()),
                "observable_frames": total_valid >= 115,
                "no_large_errors_on_valid_frames": all(
                    m["max_error_deg"] is not None and m["max_error_deg"] <= 1.5
                    for m in summary.values()
                ),
            }
            return {"suite": "stress", "passed": all(checks.values()), "checks": checks,
                    "valid_frames": total_valid, "scenarios": summary}
        visible = {"near", "middle", "far", "left", "right", "towbar", "reacquired", "recovery"}
        hidden = {"occluded", "empty"}
        checks = {
            "expected_frames": self.terminal is not None and len(self.truth) == 144
            and all(m["frames"] == 12 for m in summary.values())
            and set(summary) == visible | hidden | {"frozen", "dropout"},
            "visible_geometry": all(
                s["valid"] >= 11 and s["missing"] == 0 and s["p95_error_deg"] <= 1.5
                and s["p95_processing_ms"] <= 100 and s["alarm_errors"] == 0
                for k, s in summary.items() if k in visible
            ),
            "occlusion_and_no_target": all(
                summary[k]["valid"] == 0 and summary[k]["missing"] == 0
                for k in hidden if k in summary
            ),
            "no_duplicate_estimates": self.duplicate_estimates == 0,
            "faults": set(faults) == {"frozen", "dropout"} and all(
                f and f["angle_invalid"] and 275 <= f["last_source_to_stale_ms"] <= 400
                for f in faults.values()
            ),
        }
        return {"suite": "dynamic", "passed": all(checks.values()), "checks": checks,
                "scenarios": summary, "faults": faults}

    def check_finish(self):
        if ((self.terminal is None or monotonic() - self.terminal < 0.4)
                and monotonic() - self.created < 35):
            return
        report = self.report()
        print(json.dumps(report, sort_keys=True, allow_nan=False), flush=True)
        self.success = report["passed"]
        self.completed = True


def main(args=None):
    rclpy.init(args=args)
    node = None
    try:
        node = Evaluator()
        while rclpy.ok() and not node.completed:
            rclpy.spin_once(node, timeout_sec=0.5)
        return 0 if node.success else 1
    finally:
        if node is not None:
            node.destroy_node()
        rclpy.try_shutdown()
