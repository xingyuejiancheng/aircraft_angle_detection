"""Run rosbridge in the simulator's isolated DDS domain."""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import AnyLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare


def include(package, filename, **args):
    path = PathJoinSubstitution([FindPackageShare(package), "launch", filename])
    return IncludeLaunchDescription(AnyLaunchDescriptionSource(path),
                                    launch_arguments=args.items())


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("mode", default_value="cpu", choices=["cpu", "gazebo"]),
        include("tug_perception", "managed.launch.py", mode=LaunchConfiguration("mode")),
        include("rosbridge_server", "rosbridge_websocket_launch.xml",
                port="9090", address="0.0.0.0"),
    ])
