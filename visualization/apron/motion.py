"""Drive model poses independently of perception. Read truth from Gazebo transport."""

from math import sin, cos, radians, pi
import os
import random
from gz.transport13 import Node as Transport
from gz.msgs10.pose_v_pb2 import Pose_V
from gait import gait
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
        self.detailed = os.getenv("APRON_SCENE", "detailed") == "detailed"
        self.side = {"worker": 1, "van": -1}
        self.create_subscription(Clock, "/clock", self.step, qos_profile_sensor_data)

    def move(self, name, x, y, yaw, z=0.0, pitch=0.0):
        p = self.poses.pose.add(name=name)
        p.position.x, p.position.y, p.position.z = x, y, z
        sy, cy, sp, cp = sin(yaw / 2), cos(yaw / 2), sin(pitch / 2), cos(pitch / 2)
        p.orientation.x, p.orientation.y = -sy * sp, cy * sp
        p.orientation.z, p.orientation.w = sy * cp, cy * cp

    def walk(self, name, x, y, heading, distance, walking):
        self.move(name, x, y, heading)
        for limb, forward, lateral, z, pitch in gait(distance, walking):
            c, s = cos(heading), sin(heading)
            self.move(
                f"{name}_{limb}",
                x + forward * c - lateral * s,
                y + forward * s + lateral * c,
                heading,
                z,
                pitch,
            )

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
        self.poses = Pose_V()
        self.move("nose_gear", 5.0, 0.0, radians(angle))
        fraction = max(-1.0, min(1.0, (3.3 + self.shift - phase) / 1.95))
        car_progress = fraction if self.actor == "van" else 1.0
        self.move(
            "van",
            3.0,
            6.0 * self.side["van"] * car_progress,
            -self.side["van"] * pi / 2,
        )
        worker_progress = fraction if self.actor == "worker" else 1.0
        span = 3.2 if self.detailed else 4.0
        worker_y = span * self.side["worker"] * worker_progress
        if self.detailed:
            self.walk(
                "worker1",
                2.0,
                worker_y,
                -self.side["worker"] * pi / 2,
                span * (1 - worker_progress),
                self.actor == "worker" and abs(fraction) < 1,
            )
            # Ramp agent stays south of the active tow lane while pacing its perimeter.
            patrol = (elapsed / 12) % 2
            x = -7.0 + (1.0 - abs(patrol - 1.0)) * 8.0
            self.walk(
                "worker-1",
                x,
                -4.25,
                0 if patrol < 1 else pi,
                elapsed * (8.0 / 12),
                True,
            )
        else:
            self.move("worker1", 2.0, worker_y, 0)
        ok, response = self.bus.request(
            "/world/tug/set_pose_vector", self.poses, Pose_V, Boolean, 500
        )
        if not ok or not response.data:
            self.get_logger().warning(
                "Gazebo pose update failed", throttle_duration_sec=2.0
            )


if __name__ == "__main__":
    rclpy.init()
    rclpy.spin(Motion())
