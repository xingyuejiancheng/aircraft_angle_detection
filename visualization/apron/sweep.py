"""Acquire labelled simulated imagery at commanded articulation angles."""

import math
from pathlib import Path
import subprocess
import time
import rclpy
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from tug_interfaces.msg import SimulationTruth
from PIL import Image as PIL


def set_angle(degrees):
    half = math.radians(degrees) * 0.5
    pose = f'name:"nose_gear", position:{{x:5}}, orientation:{{w:{math.cos(half)},z:{math.sin(half)}}}'
    result = subprocess.check_output(
        [
            "gz",
            "service",
            "-s",
            "/world/tug/set_pose",
            "--reqtype",
            "gz.msgs.Pose",
            "--reptype",
            "gz.msgs.Boolean",
            "--timeout",
            "3000",
            "--req",
            pose,
        ],
        text=True,
    )
    if "true" not in result:
        raise RuntimeError(result)


if __name__ == "__main__":
    root = Path("/tmp/labels")
    root.mkdir(exist_ok=True)
    rclpy.init()
    node = rclpy.create_node("sweep")
    truth = []
    node.create_subscription(SimulationTruth, "/tug/sim/truth", truth.append, 30)
    images = []
    node.create_subscription(
        Image, "/tug/camera/front", images.append, qos_profile_sensor_data
    )
    try:
        for angle in range(-45, 46, 5):
            set_angle(angle)
            images.clear()
            deadline = time.monotonic() + 10
            while len(images) < 12 and time.monotonic() < deadline:
                rclpy.spin_once(node, timeout_sec=0.5)
            if len(images) < 12:
                raise TimeoutError("camera")
            msg = images[-1]
            if not truth or abs(truth[-1].wheel_angle_deg - angle) > 0.01:
                raise RuntimeError("command disagrees with Gazebo pose")
            PIL.frombytes("RGB", (msg.width, msg.height), bytes(msg.data)).save(
                root / f"{angle}.png"
            )
            print(angle, flush=True)
    finally:
        set_angle(20)
