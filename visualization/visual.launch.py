"""Run rosbridge in the simulator's isolated DDS domain."""

from pathlib import Path
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    OpaqueFunction,
)
from launch.launch_description_sources import AnyLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare


def include(package, filename, **args):
    path = PathJoinSubstitution([FindPackageShare(package), "launch", filename])
    return IncludeLaunchDescription(
        AnyLaunchDescriptionSource(path), launch_arguments=args.items()
    )


def select(context):
    Path("/tmp/visual-mode").write_text(LaunchConfiguration("mode").perform(context))
    mode = LaunchConfiguration("mode").perform(context)
    if mode == "apron":
        return [
            IncludeLaunchDescription(
                AnyLaunchDescriptionSource("/visual/apron/apron.launch.py")
            )
        ]
    return [include("tug_perception", "managed.launch.py", mode=mode)]


def generate_launch_description():
    return LaunchDescription(
        [
            DeclareLaunchArgument(
                "mode", default_value="cpu", choices=["cpu", "gazebo", "apron"]
            ),
            OpaqueFunction(function=select),
            include(
                "rosbridge_server",
                "rosbridge_websocket_launch.xml",
                port="9090",
                address="0.0.0.0",
            ),
        ]
    )
