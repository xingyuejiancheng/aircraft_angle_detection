"""Process-local health probe for the managed service."""

import json
import math
import os
from pathlib import Path
import signal
from time import monotonic, time

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from tug_interfaces.msg import WheelEstimate

STATES = {
    WheelEstimate.WAITING: "WAITING",
    WheelEstimate.VALID: "VALID",
    WheelEstimate.UNOBSERVABLE: "UNOBSERVABLE",
    WheelEstimate.STALE: "STALE",
    WheelEstimate.BAD_INPUT: "BAD_INPUT",
}


class HealthProbe(Node):
    def __init__(self):
        super().__init__("tug_health_probe")
        self.path = Path(self.declare_parameter("status_path", "/tmp/tug-health.json").value)
        self.latest = None
        self.received = None
        self.create_subscription(WheelEstimate, "/tug/perception/health", self.on_health, 5)
        self.create_timer(0.25, self.write_status)

    def on_health(self, message):
        self.latest = message
        self.received = monotonic()

    def write_status(self):
        message = self.latest if self.received is not None and monotonic() - self.received < 1 else None
        state = STATES.get(message.state, "UNKNOWN") if message else "NO_HEARTBEAT"
        status = {"state": state, "wall_time": time(),
                  "angle_deg": message.angle_deg if message and math.isfinite(message.angle_deg) else None,
                  "alarm": message.alarm if message else None}
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(json.dumps(status, allow_nan=False) + "\n")
        os.replace(temporary, self.path)


def main(args=None):
    signal.signal(signal.SIGINT, lambda *_: None)
    rclpy.init(args=args)
    node = HealthProbe()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
