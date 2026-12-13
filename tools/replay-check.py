"""Deserialize a saved bag without a running simulator or ROS graph."""

from collections import Counter
import sys

import rosbag2_py
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message

reader = rosbag2_py.SequentialReader()
reader.open(
    rosbag2_py.StorageOptions(uri=sys.argv[1], storage_id="mcap"),
    rosbag2_py.ConverterOptions("cdr", "cdr"),
)
classes = {
    topic.name: get_message(topic.type) for topic in reader.get_all_topics_and_types()
}
counts = Counter()
sync = {
    topic: set()
    for topic in (
        "/tug/camera/front",
        "/tug/lidar/points",
        "/tug/perception/estimate",
        "/tug/fusion/estimate",
        "/tug/camera/recognition",
        "/tug/audit/comparison",
    )
}
from tug_perception.estimator import Config, estimate
from tug_perception.cloud import decode
from PIL import Image
from pathlib import Path
import json
import numpy as np

sys.path.insert(0, "/vision")
from vision import boxes, score, THRESHOLD

weights = np.array(json.loads(Path("/vision/wheel.json").read_text())["weights"])
config = Config(min_height=0.15, axle_exclusion_m=0.07)
inputs = {k: {} for k in sync}
while reader.has_next():
    name, payload, _ = reader.read_next()
    msg = deserialize_message(payload, classes[name])
    counts[name] += 1
    if name in sync:
        stamp = msg.header.stamp
        key = stamp.sec * 10**9 + stamp.nanosec
        sync[name].add(key)
        if name.endswith("points"):
            inputs[name][key] = estimate(decode(msg, 40000), config)
        elif name.endswith("front"):
            inputs[name][key] = bytes(msg.data)
        elif name.endswith("estimate"):
            inputs[name][key] = msg
paired = set.intersection(*sync.values())
print(dict(counts))
print(len(paired), "matched timestamps")
if len(paired) < 10 or not all(
    counts[t] for t in ("/tug/sim/truth", "/tug/sim/scene", "/tug/camera/overview")
):
    raise RuntimeError("missing evidence")
mismatches = []
for stamp in sorted(paired):
    fit = inputs["/tug/lidar/points"][stamp]
    angle = fit.angle
    raw = inputs["/tug/perception/estimate"][stamp]
    fused = inputs["/tug/fusion/estimate"][stamp]
    if angle is not None:
        img = Image.frombytes("RGB", (640, 360), inputs["/tug/camera/front"][stamp])
        scores = [score(img, b, weights) for b in boxes(*fit.center, angle)]
        passed = len(scores) == 2 and min(scores) > THRESHOLD
    else:
        passed = False
    if (
        raw.state != (1 if angle is not None else 2)
        or fused.state != (1 if passed else 2)
        or (angle is not None and not abs(raw.angle_deg - angle) < 0.0001)
        or (passed and not abs(fused.angle_deg - angle) < 0.0001)
    ):
        mismatches.append(stamp)
print(len(mismatches), "mismatched raw or fused results", mismatches[:10])
if mismatches:
    raise RuntimeError("offline replay differs from live results")
