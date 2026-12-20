import os
import sys
from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import ExecuteProcess
from launch.actions import RegisterEventHandler, Shutdown
from launch.event_handlers import OnProcessExit
from launch_ros.actions import Node

sys.path.insert(0, str(Path(__file__).parent))
from world import build


def generate_launch_description():
    detailed = (
        os.getenv("APRON_SCENE", "detailed") == "detailed"
        and os.getenv("COLLECT") != "1"
    )
    tow_config = os.getenv("TOW_CONFIG", "towbar")
    if tow_config not in ("towbar", "towbarless"):
        raise ValueError("TOW_CONFIG must be towbar or towbarless")
    root = Path(get_package_share_directory("tug_perception"))
    build(
        root / "worlds/tug.sdf",
        "/tmp/apron.sdf",
        float(os.getenv("WHEEL_YAW", "20")),
        detailed=detailed,
        tow_config=tow_config,
    )
    config = (root / "config/gazebo_bridge.yaml").read_text()
    config = config.replace("  qos_profile: SENSOR_DATA", "")
    for name in ("front", "overview"):
        config += f"""
- ros_topic_name: /tug/camera/{name}
  gz_topic_name: /tug/gz/{name}
  ros_type_name: sensor_msgs/msg/Image
  gz_type_name: gz.msgs.Image
  direction: GZ_TO_ROS
"""
    Path("/tmp/bridge.yaml").write_text(config)
    actions = [
        ExecuteProcess(
            cmd=["gz", "sim", "-r", "-s", "--headless-rendering", "/tmp/apron.sdf"],
            output="screen",
        ),
        Node(
            package="ros_gz_bridge",
            executable="parameter_bridge",
            parameters=[{"config_file": "/tmp/bridge.yaml"}],
            output="screen",
        ),
        Node(
            package="tug_perception",
            executable="wheel_perception",
            parameters=[
                {
                    "use_sim_time": True,
                    "ground_margin_m": 0.15,
                    "reliable_cloud": True,
                    "axle_exclusion_m": 0.07,
                }
            ],
            output="screen",
        ),
        Node(
            package="tug_perception",
            executable="health_probe",
            parameters=[{"status_path": "/tmp/tug-health.json"}],
            output="screen",
        ),
    ]
    actions += [
        ExecuteProcess(
            cmd=["python3", "/visual/apron/" + script + ".py"], output="screen"
        )
        for script in (
            ("scenario",)
            if os.getenv("COLLECT") == "1"
            else ("scenario", "motion", "fusion", "compare")
        )
    ]
    guards = [
        RegisterEventHandler(OnProcessExit(target_action=action, on_exit=[Shutdown()]))
        for action in actions
    ]
    return LaunchDescription(guards + actions)
