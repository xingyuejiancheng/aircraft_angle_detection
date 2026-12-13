"""Align estimates against measured simulator poses without feeding back truth."""

import math
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Vector3Stamped
from tug_interfaces.msg import SimulationTruth, WheelEstimate
from tug_perception.nodes import stamp_ns
from tug_perception.geometry import wrap_angle


class Compare(Node):
    def __init__(self):
        super().__init__("audit_comparison")
        self.truth = {}
        self.pending = {}
        self.out = self.create_publisher(Vector3Stamped, "/tug/audit/comparison", 10)
        self.create_subscription(SimulationTruth, "/tug/sim/truth", self.push, 50)
        self.create_subscription(WheelEstimate, "/tug/fusion/estimate", self.push, 30)

    def push(self, msg):
        stamp = stamp_ns(msg.header)
        cache = self.truth if isinstance(msg, SimulationTruth) else self.pending
        cache[stamp] = msg
        if len(cache) > 240:
            del cache[min(cache)]
        for key in sorted(self.pending):
            if not self.truth or max(self.truth) < key:
                break
            result = self.pending.pop(key)
            near = min(self.truth, key=lambda t: abs(t - key))
            if abs(near - key) > 30000000 or min(self.truth) > key:
                continue
            v = Vector3Stamped(header=result.header)
            v.vector.x = self.truth[near].wheel_angle_deg
            v.vector.y = result.angle_deg if result.state == result.VALID else math.nan
            v.vector.z = wrap_angle(v.vector.y - v.vector.x)
            self.out.publish(v)


if __name__ == "__main__":
    rclpy.init()
    rclpy.spin(Compare())
