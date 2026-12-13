"""Start a continuous simulator or live-input perception service."""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction, RegisterEventHandler
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def critical_exit(event, context):
    if context.is_shutdown:
        return []

    def fail(_):
        raise RuntimeError(f"Required ROS process {event.process_name} exited ({event.returncode})")

    return [OpaqueFunction(function=fail)]


def configure(context):
    mode = LaunchConfiguration("mode").perform(context)
    probe = Node(package="tug_perception", executable="health_probe", output="screen",
                 parameters=[{"status_path": LaunchConfiguration("status_path")}])
    nodes = [probe]
    if mode == "gazebo":
        launch_path = PathJoinSubstitution(
            [FindPackageShare("tug_perception"), "launch", "gazebo.launch.py"]
        )
        gazebo = IncludeLaunchDescription(PythonLaunchDescriptionSource(launch_path),
                                         launch_arguments={"verify": "false"}.items())
        return [
            RegisterEventHandler(OnProcessExit(target_action=probe, on_exit=critical_exit)),
            probe, gazebo,
        ]
    parameters = ([LaunchConfiguration("config")] if mode == "lidar" else
                  [{"warning_deg": 25.0, "limit_deg": 45.0}])
    nodes.append(Node(package="tug_perception", executable="wheel_perception",
                      output="screen", parameters=parameters))
    if mode == "cpu":
        nodes.append(Node(package="tug_perception", executable="lidar_sim", output="screen",
                          parameters=[{"repeat": True}]))
    return [*(RegisterEventHandler(OnProcessExit(target_action=node, on_exit=critical_exit))
              for node in nodes), *nodes]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("mode", default_value="cpu", choices=["cpu", "gazebo", "lidar"]),
        DeclareLaunchArgument("config", default_value="/run/tug/perception.yaml"),
        DeclareLaunchArgument("status_path", default_value="/tmp/tug-health.json"),
        OpaqueFunction(function=configure),
    ])
