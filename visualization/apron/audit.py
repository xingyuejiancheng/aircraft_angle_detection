"""Independent time-aligned recorder, using only public ROS topics."""

import json
import math
import os
from gates import evaluate
from traffic_routes import perimeter_clear
from geometry_msgs.msg import PoseArray
import time
from pathlib import Path
import rclpy
from sensor_msgs.msg import Image, PointCloud2
from visualization_msgs.msg import MarkerArray
from PIL import Image as PIL
from tug_interfaces.msg import SimulationTruth, WheelEstimate
from tug_perception.nodes import stamp_ns
from tug_perception.geometry import wrap_angle
from tug_perception.cloud import decode

root = Path(os.environ["AUDIT_DIR"])
root.mkdir()
rclpy.init()
node = rclpy.create_node("apron_audit")
streams = {}
states = {"raw": {}, "fused": {}}
duplicates = []
tow_config = os.getenv("TOW_CONFIG", "towbar")


def listener(name):
    frames = streams[name] = {}

    def receive(msg):
        if name == "scene":
            frames[stamp_ns(msg.markers[0].header)] = len(msg.markers)
            return
        key = stamp_ns(msg.header)
        if key in frames:
            duplicates.append((name, key))
        if isinstance(msg, Image):
            if not frames or (
                name in ("recognition", "front") and key % 500000000 == 0
            ):
                PIL.frombytes("RGB", (msg.width, msg.height), bytes(msg.data)).save(
                    root / f"{name}-{key}.png"
                )
            frames[key] = len(msg.data)
        elif isinstance(msg, PointCloud2):
            frames[key] = (
                sum(
                    0.57 < x < 0.66 and abs(y) < 0.45 and -0.17 < z < 0.17
                    for x, y, z in decode(msg, 40000)
                )
                if tow_config == "towbarless"
                else len(msg.data)
            )
        elif isinstance(msg, PoseArray):
            frames[key] = [
                (
                    p.position.x,
                    p.position.y,
                    2 * math.atan2(p.orientation.z, p.orientation.w),
                )
                for p in msg.poses
            ]
        elif isinstance(msg, SimulationTruth):
            frames[key] = (msg.scenario, msg.wheel_angle_deg)
        else:
            states[name][key] = msg.state
            frames[key] = msg.angle_deg if msg.state == msg.VALID else None

    return receive


for name, cls, topic in [
    ("scene", MarkerArray, "sim/scene"),
    ("truth", SimulationTruth, "sim/truth"),
    ("traffic", PoseArray, "sim/traffic"),
    ("raw", WheelEstimate, "perception/estimate"),
    ("fused", WheelEstimate, "fusion/estimate"),
    ("front", Image, "camera/front"),
    ("overview", Image, "camera/overview"),
    ("recognition", Image, "camera/recognition"),
    ("cloud", PointCloud2, "lidar/points"),
]:
    node.create_subscription(
        cls,
        "/tug/" + topic,
        listener(name),
        30,
    )
deadline = time.monotonic() + 150
# Begin a new measurement window after all DDS readers have matched.
while not all(streams.values()) and time.monotonic() < deadline:
    rclpy.spin_once(node, timeout_sec=0.2)
for stream in streams.values():
    stream.clear()
duplicates.clear()
while time.monotonic() < deadline:
    rclpy.spin_once(node, timeout_sec=0.2)
    t = streams["truth"]
    if t and max(t) - min(t) > 32e9:
        break
counts = {k: len(v) for k, v in streams.items()}
print(counts)
rows = []
for key in sorted(streams["cloud"]):
    if not t or not min(t) + 1e9 < key < max(t) - 1e9:
        continue
    nearest = min(t, key=lambda i: abs(i - key))
    delta = nearest - key
    scenario, truth = t[nearest]
    traffic = streams["traffic"].get(nearest)
    raw, fused = [streams[s].get(key) for s in ("raw", "fused")]
    error = (
        None
        if abs(delta) > 30000000 or fused is None
        else abs(wrap_angle(fused - truth))
    )
    rows.append(
        dict(
            ns=key,
            truth_ns=nearest,
            dt_ms=delta / 1e6,
            scenario=scenario,
            truth=truth,
            bulkhead_returns=(
                streams["cloud"][key] if tow_config == "towbarless" else None
            ),
            traffic=traffic,
            traffic_clear=bool(
                traffic
                and len(traffic) == 3
                and perimeter_clear(traffic[:1], traffic[1:])
            ),
            raw=raw,
            fused=fused,
            error=error,
            raw_state=states["raw"].get(key),
            fused_state=states["fused"].get(key),
            missing=[
                s
                for s in ("front", "raw", "fused", "recognition")
                if key not in streams[s]
            ],
        )
    )
for name in ("clear", "capture_bay"):
    group = [r for r in rows if r["scenario"] == name]
    print(
        name,
        len(group),
        sum(r["raw"] is not None for r in group),
        sum(r["fused"] is not None for r in group),
        max((r["error"] for r in group if r["error"] is not None), default=None),
    )
report = dict(
    tow_config=tow_config,
    slew_deg_s=os.getenv("SLEW_DEG_S", "8"),
    seed=int(os.getenv("SCENE_SEED", "241")),
    counts=counts,
    rows=rows,
)
duration = (max(t) - min(t)) / 1e9 if t else 0
orphans = [
    k
    for k in streams["fused"]
    if t and min(t) + 1e9 < k < max(t) - 1e9 and k not in streams["cloud"]
]
report.update(evaluate(rows, counts, duration, duplicates, orphans, tow_config))
(root / "frames.json").write_text(json.dumps(report, indent=2, allow_nan=False))
print(report["checks"], report["clear_p95_deg"], report["max_error_deg"])
raise SystemExit(int(not report["passed"]))
