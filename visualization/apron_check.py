"""Exercise the same binary WebSocket transport as the dashboard."""

import asyncio
import json
import math
import os
import cbor2
import websockets
from rclpy.serialization import deserialize_message
from sensor_msgs.msg import Image, PointCloud2
from tug_interfaces.msg import SimulationTruth, WheelEstimate
from visualization_msgs.msg import MarkerArray
from geometry_msgs.msg import Vector3Stamped


async def run():
    captured = os.getenv("TOW_CONFIG", "towbar") == "towbarless"
    topics = {
        "camera/overview": Image,
        "camera/recognition": Image,
        "sim/scene": MarkerArray,
        "audit/comparison": Vector3Stamped,
        "fusion/estimate": WheelEstimate,
        "sim/truth": SimulationTruth,
        "lidar/points": PointCloud2,
    }
    received = {k: set() for k in topics}
    async with websockets.connect("ws://127.0.0.1:9090", max_size=16000000) as ws:
        for topic in topics:
            await ws.send(
                json.dumps(
                    dict(
                        op="subscribe",
                        topic="/tug/" + topic,
                        compression="cbor-raw",
                        queue_length=1,
                    )
                )
            )
        async for raw in ws:
            msg = cbor2.loads(raw) if isinstance(raw, bytes) else json.loads(raw)
            if msg.get("op") != "publish":
                continue
            name = msg["topic"][5:]
            value = deserialize_message(msg["msg"]["bytes"], topics[name])
            if isinstance(value, MarkerArray):
                if len(value.markers) < 80:
                    raise ValueError("incomplete geometry")
                value = value.markers[0]
            elif isinstance(value, Vector3Stamped):
                if math.isfinite(value.vector.z) == captured:
                    continue
            elif isinstance(value, WheelEstimate) and value.state != (
                value.UNOBSERVABLE if captured else value.VALID
            ):
                continue
            elif isinstance(value, (Image, PointCloud2)) and not value.data:
                continue
            stamp = value.header.stamp
            received[name].add((stamp.sec, stamp.nanosec))
            pairs = set.intersection(
                *(
                    received[k]
                    for k in (
                        "camera/recognition",
                        "audit/comparison",
                        "fusion/estimate",
                        "lidar/points",
                    )
                )
            )
            if all(received.values()) and len(pairs) >= 3:
                print(
                    "Rosbridge",
                    {k: len(v) for k, v in received.items()},
                    "paired",
                    len(pairs),
                )
                return
    raise RuntimeError("WebSocket closed")


if __name__ == "__main__":
    asyncio.run(asyncio.wait_for(run(), 45))
