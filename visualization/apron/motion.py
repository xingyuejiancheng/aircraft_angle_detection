"""Drive model poses independently of perception. Read truth from Gazebo transport."""

from math import sin, cos, radians, pi
import os
import random
from gz.transport13 import Node as Transport
from gz.msgs10.pose_pb2 import Pose
from gz.msgs10.boolean_pb2 import Boolean
import rclpy
from rclpy.node import Node


from rosgraph_msgs.msg import Clock
from rclpy.qos import qos_profile_sensor_data


class Motion(Node):
    def __init__(self):
        super().__init__("apron_motion")
        self.rng = random.Random(int(os.getenv("SCENE_SEED", "241")))
        self.bus = Transport()
        self.start = self.last_command = self.cycle = -1
        self.target = self.angle = 20
        self.rate = float(os.getenv("SLEW_DEG_S", "8"))
        self.side = {"worker": 1, "van": -1}
        self.create_subscription(Clock, "/clock", self.step, qos_profile_sensor_data)

    def move(self, name, x, y, yaw):
        p = Pose(name=name)
        p.position.x, p.position.y = x, y
        p.orientation.z, p.orientation.w = sin(yaw / 2), cos(yaw / 2)
        ok, res = self.bus.request("/world/tug/set_pose", p, Pose, Boolean, 500)
        if not ok or not res.data:
            self.get_logger().warning("pose request failed: " + name)

    def step(self, msg):
        t = msg.clock.sec + msg.clock.nanosec / 1e9
        if self.start < 0:
            self.start = t
        elapsed = t - self.start
        if elapsed - self.last_command < 0.04:
            return
        self.last_command = elapsed
        cycle = int(elapsed // 6)
        if cycle != self.cycle:
            if self.cycle >= 0:
                self.side[self.actor] *= -1
            self.cycle = cycle
            self.previous = self.angle
            self.target = self.rng.choice([-35, -25, -15, 0, 15, 25, 35])
            self.shift = self.rng.uniform(-0.5, 0.5)
            if cycle % 2 == 0:
                self.actor = self.rng.choice(["worker", "van"])
            else:
                self.actor = "van" if self.actor == "worker" else "worker"
        phase = elapsed % 6
        delta = self.target - self.previous
        self.angle = self.previous + max(
            -self.rate * phase, min(self.rate * phase, delta)
        )
        angle = self.angle
        self.move("nose_gear", 5.0, 0.0, radians(angle))
        for name, x, span, actor in [
            ("worker1", 2.0, 4.0, "worker"),
            ("van", 3.0, 6.0, "van"),
        ]:
            pos = span * self.side[actor]
            if actor == self.actor:
                pos *= max(-1, min(1, (3.3 + self.shift - phase) / 1.95))
            self.move(name, x, pos, pi / 2 if actor == "van" else 0.0)


if __name__ == "__main__":
    rclpy.init()
    rclpy.spin(Motion())
