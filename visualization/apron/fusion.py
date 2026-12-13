"""Confirm each fitted tyre against the actual synchronized RGB image."""

import copy
import json
import math
from pathlib import Path
from time import monotonic
import numpy as np
from PIL import Image as PIL, ImageDraw
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import PointStamped
from sensor_msgs.msg import Image
from tug_interfaces.msg import WheelEstimate
from tug_perception.nodes import stamp_ns
from vision import THRESHOLD, boxes, score


class Fusion(Node):
    def __init__(self):
        super().__init__("wheel_camera_confirmation")
        self.weights = np.array(
            json.loads(Path(__file__).with_name("wheel.json").read_text())["weights"]
        )
        self.frames = {}
        self.overlay = self.create_publisher(Image, "/tug/camera/recognition", 3)
        self.result = self.create_publisher(WheelEstimate, "/tug/fusion/estimate", 10)
        for kind, cls, topic in [
            ("image", Image, "camera/front"),
            ("pose", PointStamped, "perception/center"),
            ("laser", WheelEstimate, "perception/estimate"),
        ]:
            self.create_subscription(
                cls,
                "/tug/" + topic,
                lambda msg, k=kind: self.receive(k, msg),
                10,
            )
        self.create_timer(0.05, self.flush)

    def receive(self, kind, msg):
        key = stamp_ns(msg.header)
        self.frames.setdefault(key, {"received": monotonic()})[kind] = msg
        self.flush()

    def flush(self):
        while self.frames:
            key = min(self.frames)
            frame = self.frames[key]
            laser = frame.get("laser")
            ready = (
                laser
                and "image" in frame
                and (laser.state != laser.VALID or "pose" in frame)
            )
            if not ready and monotonic() - frame["received"] < 0.7:
                return
            del self.frames[key]
            if laser:
                self.publish(frame, ready)

    def publish(self, frame, ready):
        result = copy.deepcopy(frame["laser"])
        msg = frame.get("image")
        accepted = False
        if msg and (msg.width, msg.height, msg.encoding) == (640, 360, "rgb8"):
            image = PIL.frombytes("RGB", (640, 360), bytes(msg.data))
            draw = ImageDraw.Draw(image)
            scores = []
            if ready and result.state == result.VALID:
                center = frame["pose"].point
                for box in boxes(center.x, center.y, result.angle_deg):
                    prob = score(image, box, self.weights)
                    scores.append(prob)
                    color = "#00ffb0" if prob > THRESHOLD else "#ff5533"
                    draw.rectangle(box, outline=color, width=2)
                    draw.text((box[0], box[1] - 15), f"{prob:.2f}", fill=color)
                accepted = len(scores) == 2 and min(scores) > THRESHOLD
            draw.rectangle((0, 0, 640, 24), fill="#102032")
            text = (
                f"CAM + LIDAR    {result.angle_deg:+.2f} deg"
                if accepted
                else "NO CONFIRMED WHEEL PAIR"
            )
            draw.text((10, 5), text, fill="white")
            msg.data = image.tobytes()
            self.overlay.publish(msg)
        if not accepted and result.state == result.VALID:
            result.state = result.UNOBSERVABLE
            result.angle_deg = math.nan
            result.alarm = result.ALARM_UNKNOWN
        self.result.publish(result)


if __name__ == "__main__":
    rclpy.init()
    rclpy.spin(Fusion())
