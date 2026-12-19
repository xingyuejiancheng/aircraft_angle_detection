"""Drive model poses independently of perception. Read truth from Gazebo transport."""

from math import atan2, degrees
from gz.transport13 import Node as Transport
from gz.msgs10.pose_v_pb2 import Pose_V
import rclpy
from rclpy.node import Node
from tug_interfaces.msg import SimulationTruth
from visualization_msgs.msg import MarkerArray
from markers import render


class Scenario(Node):
    def __init__(self):
        super().__init__("apron_scenario")
        self.output = self.create_publisher(SimulationTruth, "/tug/sim/truth", 20)
        self.scene = self.create_publisher(MarkerArray, "/tug/sim/scene", 2)
        self.latest = None
        self.bus = Transport()
        self.bus.subscribe(Pose_V, "/world/tug/pose/info", self.on_pose)
        self.last = self.start = self.marked = -1
        self.create_timer(0.01, self.step)

    def on_pose(self, msg):
        self.latest = msg

    def step(self):
        msg = self.latest
        if msg is None:
            return
        poses = {
            p.name: p
            for p in msg.pose
            if p.name in ("nose_gear", "worker1", "van", "worker-1")
            or p.name.startswith(("worker1_", "worker-1_"))
        }
        if not {"nose_gear", "worker1", "van", "worker-1"} <= poses.keys():
            return
        stamp = msg.header.stamp
        t = stamp.sec + stamp.nsec / 1e9
        if t <= self.last:
            return
        self.last = t
        if self.start < 0:
            self.start = t
        gear = poses["nose_gear"].orientation
        truth = SimulationTruth()
        truth.header.stamp.sec, truth.header.stamp.nanosec = stamp.sec, stamp.nsec
        truth.header.frame_id = "tug_lidar"
        truth.wheel_angle_deg = degrees(2 * atan2(gear.z, gear.w))
        worker = abs(poses["worker1"].position.y) < 0.54
        van = abs(poses["van"].position.y) < 2.35
        truth.scenario = (
            "van_center"
            if abs(poses["van"].position.y) < 1.25
            else "van_edge" if van else "worker" if worker else "clear"
        )
        truth.expectation = truth.OCCLUDED if van or worker else truth.VISIBLE
        self.output.publish(truth)
        if t - self.marked >= 0.25:
            self.scene.publish(render(poses, truth.header))
            self.marked = t


if __name__ == "__main__":
    rclpy.init()
    rclpy.spin(Scenario())
