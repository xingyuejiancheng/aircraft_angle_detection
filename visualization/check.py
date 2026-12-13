"""Check actual Rosbridge messages, including binary cloud payload and time pairing."""

import asyncio
import cbor2
from rclpy.serialization import deserialize_message
from sensor_msgs.msg import PointCloud2
from tug_interfaces.msg import WheelEstimate
import json
import math

import websockets


async def check():
    from pathlib import Path

    if (
        Path("/tmp/visual-mode").exists()
        and Path("/tmp/visual-mode").read_text() == "apron"
    ):
        from apron_check import run

        return await run()
    cloud = "/tug/lidar/points"
    estimate = "/tug/perception/estimate"
    samples = {cloud: {}, estimate: {}}
    async with websockets.connect("ws://127.0.0.1:9090", max_size=16000000) as ws:
        for topic in samples:
            await ws.send(
                json.dumps(
                    {
                        "op": "subscribe",
                        "topic": topic,
                        "queue_length": 1,
                        "compression": "cbor-raw",
                    }
                )
            )
        async for raw in ws:
            event = cbor2.loads(raw) if isinstance(raw, bytes) else json.loads(raw)
            if event.get("op") != "publish":
                continue
            topic, msg = event["topic"], event["msg"]
            msg = deserialize_message(
                msg["bytes"], PointCloud2 if topic == cloud else WheelEstimate
            )
            stamp = msg.header.stamp
            key = (stamp.sec, stamp.nanosec)
            if topic == cloud:
                size = len(msg.data)
                if not size or size != msg.row_step * msg.height:
                    continue
                samples[cloud][key] = msg.width * msg.height
            elif msg.state == 1 and math.isfinite(msg.angle_deg):
                samples[estimate][key] = msg.angle_deg
            pairs = samples[cloud].keys() & samples[estimate].keys()
            if len(pairs) >= 3:
                for stamp in sorted(pairs):
                    print(
                        stamp,
                        samples[cloud][stamp],
                        "points",
                        samples[estimate][stamp],
                        "deg",
                    )
                return
    raise RuntimeError("Rosbridge disconnected before three matched frames")


if __name__ == "__main__":
    asyncio.run(asyncio.wait_for(check(), timeout=30))
