from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    default = PathJoinSubstitution([FindPackageShare("tug_perception"), "config", "perception.yaml"])
    return LaunchDescription([
        DeclareLaunchArgument("config", default_value=default),
        Node(package="tug_perception", executable="wheel_perception", output="screen",
             parameters=[LaunchConfiguration("config")]),
    ])
