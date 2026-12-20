"""Drive model poses independently of perception. Read truth from Gazebo transport."""

from math import sin, cos, radians, pi
import os
import random
from gz.transport13 import Node as Transport
from gz.msgs10.pose_v_pb2 import Pose_V
from gait import gait
from traffic_routes import plan, route, service_loop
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
        self.config = os.getenv("TOW_CONFIG", "towbar")
        self.routes = plan(self.rng)
        self.walk_distance = [0.0, 0.0]
        self.last_worker = [None, None]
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
            self.cycle = cycle
            self.previous = self.angle
            self.target = self.rng.choice([-35, -25, -15, 0, 15, 25, 35])
        phase = elapsed % 6
        delta = self.target - self.previous
        self.angle = self.previous + max(
            -self.rate * phase, min(self.rate * phase, delta)
        )
        angle = self.angle
        self.poses = Pose_V()
        if self.config == "towbar":
            self.move("nose_gear", 5.0, 0.0, radians(angle))
        van_plan, worker_plans = self.routes
        van = service_loop(elapsed, *van_plan)
        workers = [route(elapsed, *params) for params in worker_plans]
        self.move("van", *van)
        for index, (name, pose) in enumerate(zip(("worker1", "worker-1"), workers)):
            x, y, heading = pose
            last = self.last_worker[index]
            if last:
                self.walk_distance[index] += (
                    (x - last[0]) ** 2 + (y - last[1]) ** 2
                ) ** 0.5
            self.last_worker[index] = (x, y)
            if self.detailed:
                self.walk(name, x, y, heading, self.walk_distance[index], True)
            else:
                self.move(name, x, y, heading)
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
