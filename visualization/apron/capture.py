import rclpy
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from PIL import Image as PIL
from time import monotonic
from pathlib import Path

rclpy.init()
node = rclpy.create_node("apron_capture")
pending = set(["front", "overview"])


def save(name, msg):
    if name in pending:
        print(name, msg.encoding, msg.width, msg.height, flush=True)
        PIL.frombytes("RGB", (msg.width, msg.height), bytes(msg.data)).save(
            "/tmp/" + name + ".jpg", quality=95
        )
        pending.remove(name)


for name in pending.copy():
    node.create_subscription(
        Image,
        "/tug/camera/" + name,
        lambda msg, n=name: save(n, msg),
        qos_profile_sensor_data,
    )
deadline = monotonic() + 30
while pending and monotonic() < deadline:
    rclpy.spin_once(node, timeout_sec=0.5)
raise SystemExit(int(bool(pending)))
