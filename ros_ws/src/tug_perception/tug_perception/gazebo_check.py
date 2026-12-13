"""Verify the rendered 20-degree SDF fixture through ROS 2."""
import json
from time import monotonic

import rclpy
from rclpy.node import Node
from tug_interfaces.msg import WheelEstimate
from .geometry import wrap_angle


class FixtureCheck(Node):
    def __init__(self):
        super().__init__("gazebo_check")
        self.errors = []
        self.seen = set()
        self.create_subscription(WheelEstimate, "/tug/perception/estimate", self.on_estimate, 10)

    def on_estimate(self, result):
        stamp = result.header.stamp.sec * 10**9 + result.header.stamp.nanosec
        if result.state == result.VALID and stamp not in self.seen:
            self.seen.add(stamp)
            print("TUG_FRAME " + json.dumps(dict(scenario="gazebo", stamp_ns=stamp,
                  truth=20.0, estimate=result.angle_deg, state=result.state), allow_nan=False),
                  flush=True)
            self.errors.append(abs(wrap_angle(result.angle_deg - 20.0)))


def main(args=None):
    rclpy.init(args=args)
    node = FixtureCheck()
    try:
        deadline = monotonic() + 45.0
        while rclpy.ok() and monotonic() < deadline and len(node.errors) < 10:
            rclpy.spin_once(node, timeout_sec=0.3)
        maximum = max(node.errors, default=None)
        passed = len(node.errors) >= 10 and maximum <= 1.5
        print(json.dumps({"passed": passed, "gazebo_valid_frames": len(node.errors),
                          "max_abs_error_deg": maximum}), flush=True)
        return 0 if passed else 1
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
